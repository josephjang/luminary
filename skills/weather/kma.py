#!/usr/bin/env python3
"""Read the forecast of a place in Korea from the Korea Meteorological Administration's site.

  kma.py find <name>                    areas whose name matches, with their codes (at most ten)
  kma.py hourly <code> --expect <name> [--date YYYY-MM-DD]
                                        hourly rows for about four days, or those of one date
  kma.py daily <code> --expect <name>   one row per day for about ten days

--expect is the area's full name, exactly as `find` prints it. The site answers an unknown code with
another area's forecast, and many cities share a neighbourhood's name, so a forecast is printed only
when the area is the expected one. A word that repeats the word before it is the only difference allowed.
When `find` prints ten areas, a note on stderr says that more may exist; that is not a failure.
On any failed check the script prints the reason to stderr and exits with 1.
"""
from __future__ import annotations  # `str | None` is evaluated without it, which fails before Python 3.10

import argparse
import http.client
import json
import math
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from typing import NamedTuple

SITE = "https://www.weather.go.kr/w"
KST = timezone(timedelta(hours=9))
MAX_AGE = timedelta(hours=6)
MAX_FOUND = 10  # the search returns no more areas than this and does not say when it left some out


class CheckFailed(Exception):
    pass


# Everything that a failed request, a failed check or a response that cannot be read raises here.
FAILURES = (
    CheckFailed, OSError, http.client.HTTPException, ValueError, TypeError, KeyError, AttributeError, ET.ParseError,
)


def reason(failure):
    # A response that is cut off or malformed is an HTTPException, which is not an OSError.
    if isinstance(failure, (CheckFailed, OSError, http.client.HTTPException)):
        return str(failure)
    # The text of any other error, such as 'dongCode', does not say by itself what failed.
    return f"the response cannot be read ({type(failure).__name__}: {failure})"


class Hour(NamedTuple):
    at: datetime
    temperature: float
    sky: str
    chance: float  # of rain or snow, in percent
    rain: float  # mm
    snow: float  # cm
    wind: float  # m/s
    humidity: float


class Hourly(NamedTuple):
    area: str
    issued: datetime
    hours: list[Hour]


class Day(NamedTuple):
    date: date
    low: str  # the temperatures and the chances are the service's own digits
    high: str
    morning: str | None  # None is a value that the service does not give
    afternoon: str | None
    morning_chance: str | None
    afternoon_chance: str | None
    whole: bool  # the service gives one forecast for the whole day


class Daily(NamedTuple):
    short_term_issued: datetime
    mid_term_issued: datetime
    days: list[Day]


def get(path, **params):
    url = f"{SITE}/{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8")


def find(name):
    return json.loads(get("renew2021/rest/main/place-search.do", query=name))


def same_area(one, other):
    # The search doubles the city's name for Sejong ("세종특별자치시 세종특별자치시 고운동") and the feed does not,
    # so a word equal to the word before it is dropped from both names. The rest must be equal.
    def form(name):
        words = name.split()
        return [word for word, before in zip(words, [None, *words]) if word != before]

    return form(one) == form(other)


def check_age(issued, now):
    if not timedelta(0) <= now - issued <= MAX_AGE:
        raise CheckFailed(f"the forecast was issued at {issued:%Y-%m-%d %H:%M}")


def read_feed(code, expect):
    # The feed answers an unknown code with another area, so its link must carry the code as well as its
    # category the name: with the name alone, every unknown code would pass as that area.
    root = ET.fromstring(get("rss/dfs/hr1-forecast.do", zone=code))
    area = root.findtext(".//item/category") or ""
    if not same_area(area, expect):
        raise CheckFailed(f"the response is for '{area}', not '{expect}'")
    link = root.findtext(".//item/link") or ""
    if not link.strip().endswith(f"#dong/{code}"):
        raise CheckFailed(f"the response is for the code in '{link}', not {code}")
    return root, area


def text_of(row, field):
    text = (row.findtext(field) or "").strip()
    if not text:
        raise CheckFailed(f"a row has no {field}")
    return text


def number(row, field):
    # The feed writes -999.0 for a value it does not have, so a figure that low is no figure.
    text = text_of(row, field)
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value) or value <= -900:
        raise CheckFailed(f"a row has no {field} that can be read: '{text}'")
    return value


def read_hourly(code, expect, now):
    root, area = read_feed(code, expect)
    issued = datetime.strptime(root.findtext(".//header/tm") or "", "%Y%m%d%H%M").replace(tzinfo=KST)
    check_age(issued, now)
    hours = []
    at, offset = issued, None
    for row in root.iterfind(".//data"):
        # The feed gives an hour from 1 to 24 and a day index; the date follows from the issue time.
        hour = int(row.findtext("hour")) % 24
        at += timedelta(hours=1)
        while at.hour != hour:
            at += timedelta(hours=1)
        # The day index checks the dates and never makes them. Hour 24 belongs to the day it ends, and what
        # the index counts from after midnight is not documented, so a first row of the next date may have 0 or 1.
        days = ((at - timedelta(hours=1)).date() - issued.date()).days
        index = int(row.findtext("day"))
        if offset is None and index in {0: (0,), 1: (0, 1)}.get(days, ()):
            offset = days - index
        if days - index != offset:
            raise CheckFailed(f"the rows' days do not follow the issue time {issued:%Y-%m-%d %H:%M}")
        hours.append(Hour(
            at, number(row, "temp"), text_of(row, "wfKor"), number(row, "pop"), number(row, "pcp"),
            number(row, "sno"), number(row, "ws"), number(row, "reh"),
        ))
    if not hours:
        raise CheckFailed("the response has no rows")
    return Hourly(area, issued, hours)


def hourly(code, expect, now, only=None):
    area, issued, hours = read_hourly(code, expect, now)
    lines = [
        f"{hour.at:%Y-%m-%d %H:%M}  {hour.temperature:g}C  {hour.sky}"
        f"  rain {hour.chance:g}%  {hour.rain:.1f}mm  snow {hour.snow:.1f}cm"
        f"  wind {hour.wind:.1f}m/s  humidity {hour.humidity:g}%"
        for hour in hours if only in (None, hour.at.date())
    ]
    if not lines:
        raise CheckFailed(f"the feed has no row on {only}; its last date is {hours[-1].at.date()}")
    return [f"{area} ({code}), issued {issued:%Y-%m-%d %H:%M} KST, source: KMA hourly", *lines]


def page_issued(page, kind, now):
    # The page states its issue times as "<kind>(<range>): MM.DD.(<weekday>) HH:MM", without a year.
    text = " ".join(re.sub(r"<[^>]*>", " ", page.partition("최근발표시각")[2]).split())
    match = re.search(rf"(?<!초){kind}(?:\([^)]*\))? ?: ?(\d\d)\.(\d\d)\.\(.\) (\d\d):(\d\d)", text)
    if not match:
        raise CheckFailed(f"the page has no issue time for {kind} that can be read")
    try:
        issued = datetime(now.year, *map(int, match.groups()), tzinfo=KST)
        return issued.replace(year=now.year - 1) if issued - now > timedelta(days=1) else issued
    except ValueError:
        raise CheckFailed(f"the page's issue time for {kind} is not a date: {match.group(0)}") from None


def read_days(page):
    # The page's own script draws its days from this list, so every day is in it, also one whose rain chance
    # the page shows as "-". A day that two forecasts cover is in it twice, one marked as duplicated.
    marker = "const rawDailyItems = "
    if marker not in page:
        raise CheckFailed("the page has no list of days")
    days, _ = json.JSONDecoder().raw_decode(page, page.index(marker) + len(marker))
    if not isinstance(days, list) or not all(isinstance(day, dict) for day in days):
        raise CheckFailed("the page's list of days cannot be read")
    return [day for day in days if not day.get("duplicated")]


def read_day(day, is_today):
    # Today's morning and afternoon are null once they are over, and late in the evening both are. They are
    # None here, as is a rain chance that the service gives as "-". Anything else that cannot be read fails.
    def field(key, pattern):
        value = day.get(key)
        if value is None and is_today and key[:3] in ("wea", "pop"):
            return None
        if value == "-" and key.startswith("pop"):
            return None
        if not isinstance(value, str) or not re.fullmatch(pattern, value.strip()):
            raise CheckFailed(f"the day {day.get('date')} has no {key} that can be read: {value!r}")
        return value.strip()

    if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(day.get("date"))):
        raise CheckFailed(f"a day has no date that can be read: {day.get('date')!r}")
    sky, rain, degrees = r"(?!-$).+", r"\d{1,3}", r"-?\d+(?:\.\d+)?℃"
    low, high = field("tmnText", degrees), field("tmxText", degrees)
    morning, afternoon = field("weatherAmKo", sky), field("weatherPmKo", sky)
    morning_chance, afternoon_chance = field("popAmText", rain), field("popPmText", rain)
    one_entry = day.get("midtermForecast") and len(day.get("items") or []) == 1
    whole = bool(one_entry and (morning, morning_chance) == (afternoon, afternoon_chance))
    return Day(date.fromisoformat(day["date"]), low[:-1], high[:-1],  # without the ℃ that `degrees` requires
               morning, afternoon, morning_chance, afternoon_chance, whole)


def chance_text(chance):
    # A chance that the service does not give is never shown as zero.
    return "-" if chance is None else f"{chance}%"


def day_row(day):
    low_and_high = f"최저 : {day.low}℃ 최고 : {day.high}℃"
    if day.whole:
        return f"{day.date}  종일 {day.morning}  {low_and_high}  강수확률 {chance_text(day.morning_chance)}"
    return (
        f"{day.date}  오전 {day.morning or '-'} 오후 {day.afternoon or '-'}  {low_and_high}"
        f"  오전 강수확률 {chance_text(day.morning_chance)} 오후 강수확률 {chance_text(day.afternoon_chance)}"
    )


def confirm_area(code, expect):
    # The search matches one word, the neighbourhood, and returns at most ten areas; it also finds no name
    # with dots and no whole city. Only an area it leaves out is confirmed by the hourly feed, so that `daily`
    # can stand in for the feed.
    found = find(expect.split()[-1].split("/")[0])
    if not any(a["dongCode"] == code and same_area(a["address"], expect) for a in found):
        try:
            read_feed(code, expect)
        except FAILURES as error:
            raise CheckFailed(
                f"neither a search nor the hourly feed confirms '{expect}' with the code {code}: {error}"
            ) from None


def read_daily(code, expect, now, confirmed=False):
    if not expect.strip():
        raise CheckFailed("--expect is empty")
    # The page carries no area name, so the code is confirmed first. A caller that has read the hourly feed
    # passes `confirmed`, because the feed has then confirmed the code already.
    if not confirmed:
        confirm_area(code, expect)
    page = get("wnuri-fct2021/main/digital-forecast.do", code=code, unit="m/s", hr1="Y")
    days = read_days(page)
    if not days:
        raise CheckFailed("the page has no days that can be read")
    # The mid-term forecast is issued about twice a day, so only the short-term one has a limit on its age.
    short = page_issued(page, "단기예보", now)
    check_age(short, now)
    mid = page_issued(page, "중기예보", now)
    today = f"{now:%Y-%m-%d}"
    if days[0].get("date") != today:
        raise CheckFailed(f"the page starts at {days[0].get('date')}, not today")
    return Daily(short, mid, [read_day(day, day["date"] == today) for day in days])


def daily(code, expect, now):
    short, mid, days = read_daily(code, expect, now)
    header = (
        f"{expect} ({code}), short-term issued {short:%Y-%m-%d %H:%M} KST,"
        f" mid-term issued {mid:%Y-%m-%d %H:%M} KST, source: KMA daily"
    )
    return [header, *map(day_row, days)]


def utf8_output():
    # The console's own encoding may not hold Korean, as a Western code page does not, so all output is UTF-8.
    # A new encoding alone would also make stderr strict, and a reason could then end in a traceback.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors=stream.errors)


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("find").add_argument("name")
    for name in ("hourly", "daily"):
        command = commands.add_parser(name)
        command.add_argument("code")
        command.add_argument("--expect", required=True)
        if name == "hourly":
            command.add_argument("--date", type=date.fromisoformat, metavar="YYYY-MM-DD")
    args = parser.parse_args()
    now = datetime.now(KST)
    try:
        if args.command == "find":
            lines = [f"{a['dongCode']}  {a['address']}" for a in find(args.name)]
            if not lines:
                raise CheckFailed(f"no area matches '{args.name}'")
            if len(lines) == MAX_FOUND:
                print(
                    f"kma.py: the search returns at most {MAX_FOUND} areas, so more may exist;"
                    " search a neighbourhood or a district",
                    file=sys.stderr,
                )
        else:
            if not args.expect.strip():
                raise CheckFailed("--expect is empty")
            expect = args.expect.strip()
            if args.command == "hourly":
                lines = hourly(args.code, expect, now, args.date)
            else:
                lines = daily(args.code, expect, now)
    except FAILURES as failure:
        print(f"kma.py: {args.command} failed: {reason(failure)}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())

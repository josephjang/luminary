#!/usr/bin/env python3
"""Draw the forecast of a place in Korea as one card, an SVG file.

  card.py <code> --expect <name> --place <label> --output <file.svg>
          [--days <YYYY-MM-DD>... | --week | --this-week] [--shape landscape|portrait] [--theme dark|light]

<code> and --expect are those of kma.py. --place is what the card calls the place. The days decide the card:

  none, or today   the next hours, then the week
  one other day    that day, then the week
  two days         one panel for each, then the week
  more days        the week, with these days marked
  --week           the week
  --this-week      the week, with the days that are left until Sunday marked

Every figure comes from the checked values of kma.py. On success the script writes the file and prints the facts
of the card for the text next to it. When a check fails or the file cannot be written, there is no card: the script
prints the reason to stderr and exits with 1. A write that fails midway leaves no part of the file. An argument that is
missing or cannot be read exits with 2 and the usage.
The rules are explained in docs/changes/2027-01-02-weather-card.md.
"""
import sys

if __name__ == "__main__":
    # The output is the only file that a run writes, so the imports below leave no __pycache__.
    sys.dont_write_bytecode = True

import argparse
import contextlib
from datetime import date, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple
from xml.sax.saxutils import escape, quoteattr

import kma

WEEK = 8  # days in the week block
CHART = 11  # hours in the chart of today
PAUSE = timedelta(hours=6)  # wet hours this far apart have a dry stretch of less than six hours between them

# A condition word has the kind of the first row that matches: one part of each group is in the word.
KINDS = (
    ("sleet", (("눈",), ("비", "빗방울"))),
    ("shower", (("소나기",),)),
    ("snow", (("눈",),)),
    ("rain", (("비", "빗방울"),)),
    ("overcast", (("흐림", "흐리"),)),
    ("cloudy", (("구름",),)),
    ("clear", (("맑",),)),
)
# The wet kinds, as a headline says them and as the week block and a panel do.
WET = {
    "sleet": ("비나 눈이", "비/눈"),
    "shower": ("소나기가", "소나기"),
    "snow": ("눈이", "눈"),
    "rain": ("비가", "비"),
}


class NoCard(Exception):
    pass


def kind_of(word):
    word = word.replace(" ", "")
    return next((kind for kind, groups in KINDS if all(any(part in word for part in group) for group in groups)), None)


def blend(kinds):
    """One wet kind for several: snow with anything else is sleet, and rain with a shower is rain."""
    kinds = set(kinds)
    if len(kinds) == 1:
        return kinds.pop()
    return "sleet" if kinds & {"snow", "sleet"} else "rain"


def part_of_day(hour):
    return "새벽" if hour < 6 else "오전" if hour < 12 else "오후" if hour < 18 else "저녁" if hour < 21 else "밤"


def clock(hour):
    return "낮 12시" if hour == 12 else f"{part_of_day(hour)} {hour if hour < 12 else hour - 12}시"


def weekday(day):
    return "월화수목금토일"[day.weekday()]


def degrees(value):
    return f"{float(value) + 0.0:g}°"  # adding zero turns -0.0 into 0.0


class Condition(NamedTuple):
    kind: str | None
    word: str
    half: str = ""  # the half of the day that the condition is of, when only that half is wet
    chance: str | None = None
    hour: int | None = None  # the hour that the condition is of, when it is of one hour


def condition_of_hour(hour):
    return Condition(kind_of(hour.sky), hour.sky, chance=f"{hour.chance:g}", hour=hour.at.hour)


class Forecast:
    """The hours from the next one on and the eight days from today, with what the rules ask of them."""

    def __init__(self, now, hourly, daily):
        self.now, self.hourly, self.daily = now, hourly, daily
        self.today = now.date()
        self.hours = [hour for hour in hourly.hours if hour.at > now]
        ahead = self.hours[:CHART]
        if len(ahead) < CHART or ahead[-1].at - ahead[0].at != timedelta(hours=CHART - 1):
            raise NoCard(f"hourly: fewer than {CHART} consecutive hours from the next one on")
        if any(later.at - hour.at != timedelta(hours=1) for hour, later in pairwise(self.hours)):
            raise NoCard("hourly: an hour is missing between the next one and the last one")
        self.days = daily.days[:WEEK]
        if [day.date for day in self.days] != [self.today + timedelta(days=n) for n in range(WEEK)]:
            raise NoCard("daily: fewer than eight consecutive days from today")
        self.wet = [kind_of(hour.sky) in WET for hour in self.hours]
        for one, other in pairwise([i for i, wet in enumerate(self.wet) if wet]):
            if self.hours[other].at - self.hours[one].at <= PAUSE:
                self.wet[one:other] = [True] * (other - one)
        # Whether rain or snow in the next hour has begun before it. The hours that are over say so, if the feed has them.
        # Just after an issue it has none and can start more than one hour from now: the time until then is unknown.
        over, next_hour = [hour for hour in hourly.hours if hour.at <= now], self.hours[0].at
        self.begun = ((next_hour - now <= timedelta(hours=1)
                       and all(hour.at != next_hour - timedelta(hours=1) for hour in over))
                      or any(kind_of(hour.sky) in WET and next_hour - hour.at <= PAUSE for hour in over))

    def day(self, date):
        """The day of a date in the week block."""
        return self.days[(date - self.today).days]

    def rows(self, days):
        return [i for i, hour in enumerate(self.hours) if hour.at.date() in days]

    def kinds(self, rows):
        return [kind for kind in (kind_of(self.hours[i].sky) for i in rows) if kind in WET]

    def wet_kind(self, rows):
        """The one wet kind of these rows, or None when they are dry."""
        kinds = self.kinds(rows)
        return blend(kinds) if kinds else None

    def stretch(self, start):
        """Whether the wet stretch that holds this row has begun before it, and the last row of the stretch."""
        end = start
        while end + 1 < len(self.hours) and self.wet[end + 1]:
            end += 1
        return self.begun if start == 0 else self.wet[start - 1], end

    def goes_on(self, end, last_day):
        """Whether a stretch that ends at this row can go on after the last row, up to this day: fewer than six dry
        hours follow it in the rows, and the daily forecast is wet in the half of the day that comes next."""
        if self.hours[-1].at - self.hours[end].at >= PAUSE:
            return False
        after = self.hours[-1].at + timedelta(hours=1)
        if after.date() > last_day:
            return False
        day = self.day(after.date())
        return kind_of((day.morning if after.hour < 12 else day.afternoon) or "") in WET

    def condition(self, day):
        """The daily forecast has two conditions for a day; this is the one that a card shows."""
        halves = [
            Condition(kind_of(word), word, half, chance)
            for half, word, chance in (("오전", day.morning, day.morning_chance), ("오후", day.afternoon, day.afternoon_chance))
            if word is not None
        ]
        wet = [half for half in halves if half.kind in WET]
        if len(wet) == 2:
            likely = max(wet, key=lambda half: -1 if half.chance is None else int(half.chance))
            kind = blend(half.kind for half in wet)
            same = wet[0].kind == wet[1].kind
            return Condition(kind, likely.word if same else WET[kind][1], "", likely.chance)
        if wet:
            return wet[0]
        if halves:
            return Condition(halves[-1].kind, halves[-1].word)
        hour = self.hours[0]
        if hour.at.date() == day.date:
            return condition_of_hour(hour)
        return Condition(None, "-")

    def name(self, day, tomorrow=False):
        """A day in a sentence. A week from today has the same weekday as today, so its date comes first."""
        ahead = (day - self.today).days
        if ahead == 0:
            return "오늘"
        if ahead == 1 and tomorrow:
            return "내일"
        return (f"{day.day}일 " if ahead == WEEK - 1 else "") + f"{weekday(day)}요일"


# A sentence is a list of (text, accent) parts, because the drawing gives the accent its own colour.


def plain(sentence):
    return "".join(text for text, _ in sentence)


class Rain(NamedTuple):
    sentence: list
    hourly: bool  # an hourly row gave it, not the daily forecast


def rain(view, rows, days, hour_named, tomorrow=False, daily=True):
    """Step 1 of the headline: the first rain or snow on these days, or None when they are dry."""

    def time(i):
        at = view.hours[i].at
        if hour_named:
            return ("내일 " if tomorrow and at.date() > view.today else "") + clock(at.hour)
        return f"{view.name(at.date(), tomorrow)} {part_of_day(at.hour)}"

    def said(when, particle):
        return Rain([(when, True), (f"{particle} {WET[blend(kinds)][0]} 옵니다", False)], True)

    for day in days:
        start = next((i for i in rows if view.hours[i].at.date() == day and view.wet[i]), None)
        if start is not None:
            begun, end = view.stretch(start)
            if not hour_named and view.goes_on(end, days[-1]):
                end = len(view.hours) - 1
            kinds = view.kinds(range(start, min(end, rows[-1]) + 1))
            if not begun:
                return said(time(start), "부터")
            if end < rows[-1]:
                return said(time(end), "까지")
            if start != rows[0]:
                return said(view.name(day), "에")
            # No row of the asked days ends it. The hours of a day between the asked ones can show the end.
            last = view.hours[end].at
            if end < len(view.hours) - 1 and last.date() < days[-1] and not hour_named:
                return said(time(end), "까지")
            # On days after the last hour, the daily forecast says how long it goes on.
            for later in view.days:
                if last.date() + timedelta(days=last.hour == 23) <= later.date <= days[-1] and not hour_named:
                    condition = view.condition(later)
                    if condition.kind not in WET:
                        if later.date == last.date():  # the hours of this day were wet up to the last one
                            return said(time(end), "까지")
                        return said(view.name(later.date - timedelta(days=1), tomorrow), "까지")
                    kinds.append(condition.kind)
            return Rain([(f"{WET[blend(kinds)][0]} ", False), ("계속", True), (" 옵니다", False)], True)
        if daily and day != view.today:
            condition = view.condition(view.day(day))
            if condition.kind in WET:
                name = "" if hour_named else view.name(day, tomorrow)
                when = f"{name} {condition.half}".strip()
                sentence = f"{WET[condition.kind][0]} 옵니다"
                if not when:
                    return Rain([(sentence, False)], False)
                return Rain([(when, True), (f"{'' if when == '내일' else '에'} {sentence}", False)], False)
    return None


def temperature_of_today(view, rows):
    hours = [view.hours[i] for i in rows]
    now = hours[0].temperature
    low = min(hours, key=lambda hour: hour.temperature)  # the first hour that has it
    high = max(hours, key=lambda hour: hour.temperature)
    down, up = now - low.temperature, high.temperature - now
    if not down and not up:
        return [("기온이 ", False), (degrees(now), True), ("에 머뭅니다", False)]
    falls = down > up or (down == up and low.at < high.at)
    extreme = low if falls else high
    when = ("내일 " if extreme.at.date() > view.today else "") + part_of_day(extreme.at.hour)
    return [(f"{when}에는 ", False), (degrees(extreme.temperature), True),
            (f"까지 {'내려갑니다' if falls else '올라갑니다'}", False)]


def temperature_of_days(view, days, named):
    """The lowest low or the highest high of the days after today, whichever differs more from today's."""
    today, later = view.days[0], [day for day in view.days if day.date in days and day.date > view.today]
    low = min(later, key=lambda day: float(day.low))
    high = max(later, key=lambda day: float(day.high))
    colder, warmer = (round(float(one) - float(other), 1) for one, other in ((low.low, today.low), (high.high, today.high)))
    if not colder and not warmer:
        return [("기온이 오늘과 같습니다", False)]
    day, label, value, change = (
        (low, "최저", low.low, colder) if abs(colder) >= abs(warmer) else (high, "최고", high.high, warmer))
    return [(f"{view.name(day.date)} {label} " if named else f"{label} ", False), (degrees(value), True),
            (f"로 오늘보다 {degrees(abs(change))} {'높습니다' if change > 0 else '낮습니다'}", False)]


def wind(view, rows):
    low, high = (pick(view.hours[i].wind for i in rows) for pick in (min, max))
    low, high = (f"{round(value, 1):g}" for value in (low, high))
    return f"바람 {low}m/s" if low == high else f"바람 {low}~{high}m/s"


class Point(NamedTuple):
    at: datetime
    temperature: float
    wet: str | None


class Panel(NamedTuple):
    day: kma.Day
    condition: Condition
    when: str  # the part of the day before the word, or "계속", or nothing
    particle: str  # "부터" or "까지" after the part of the day, or nothing
    word: str


class Plan(NamedTuple):
    """What a card shows, before any layout."""
    view: Forecast
    kind: str
    title: str
    headline: list
    line: str
    outlined: list  # the dates that the week block outlines
    chart: list
    chart_end: datetime | None
    reported: list  # the days whose low and high the text needs, and on a day card also the large figures
    panels: list
    source: str

    @property
    def headline_text(self):
        return plain(self.headline)


def month_and_day(day):
    return f"{day.month}월 {day.day}일"


def slash_date(day):
    return f"{day.month}/{day.day}"


def title_of(days):
    first, last = days[0], days[-1]
    shorter = lambda day: f"{day.day}일" if day.month == first.month else month_and_day(day)
    if len(days) == 2:
        return f"{month_and_day(first)}과 {shorter(last)}"
    if (last - first).days == len(days) - 1:
        return f"{month_and_day(first)}부터 {shorter(last)}까지"
    return ", ".join([month_and_day(first), *map(shorter, days[1:])])


def panel(view, day):
    condition, rows = view.condition(day), view.rows([day.date])
    start = next((i for i in rows if view.wet[i]), None)
    if start is None and condition.kind not in WET:
        return Panel(day, condition, "", "", condition.word)
    kind, when, particle = condition.kind, condition.half, ""
    if kind not in WET:
        # Only the hours show rain or snow. A dry word here would deny what the headline says.
        kind = view.wet_kind(rows)
    # Rows that end before the day does say nothing about the rest of it, but the daily forecast does.
    if start is not None and view.hours[rows[-1]].at.hour == 23:
        begun, end = view.stretch(start)
        returns = any(view.wet[i] for i in rows if i > end)
        if not (begun and returns):  # when it returns the same day, "until" would read as a dry rest
            kind = view.wet_kind(range(start, min(end, rows[-1]) + 1))  # the time and the kind have one source
            if not begun:
                when, particle = part_of_day(view.hours[start].at.hour), "부터"
            elif end >= rows[-1]:
                when = "계속"
            else:
                when, particle = part_of_day(view.hours[end].at.hour), "까지"
    if kind != condition.kind:
        condition = Condition(kind, WET[kind][1])
    return Panel(day, condition, when, particle, WET[kind][1])


def plan(view, days=(), week=None):
    """Decide the card from the asked days, and make its sentences. `week` is "all" or "this"."""
    block = [day.date for day in view.days]
    chart, rows, line, panels = [], [], "", []
    if week:
        kind, sunday = "week", view.today + timedelta(days=6 - view.today.weekday())
        outlined = [day for day in block if day <= sunday] if week == "this" else []
        # Today alone leaves no later day to compare it with, so the headline is then about the whole block.
        reported = outlined if len(outlined) > 1 else block
        title = ("이번 주 " if reported is outlined else "") + title_of(reported)
    else:
        reported = asked = sorted({day for day in days if day >= view.today}) if days else [view.today]
        if not asked:
            raise NoCard("every asked day is over")
        if asked[-1] > block[-1]:
            raise NoCard(f"{asked[-1]} is after {block[-1]}, the last day of the week block")
        kind = {1: "today" if asked == [view.today] else "day", 2: "two-day"}.get(len(asked), "week")
        title = title_of(asked) if len(asked) > 1 else ""
        outlined = [] if kind == "today" else asked

    if kind == "today":
        end = max([CHART - 1, *view.rows(asked)])
        rows = range(end + 1)
        chart = [Point(hour.at, hour.temperature, view.wet_kind([i])) for i, hour in enumerate(view.hours[:CHART])]
        next_hour = view.hours[0].at
        title = f"{month_and_day(next_hour)} {weekday(next_hour)}요일 {next_hour.hour}시"
        found = rain(view, rows, sorted({view.hours[i].at.date() for i in rows}), True, tomorrow=True, daily=False)
        temperature = temperature_of_today(view, rows)
        headline = found.sentence if found else temperature
        rest = temperature
        if not found:
            after = rain(view, range(end + 1, len(view.hours)), block[1:], False, tomorrow=True)
            rest = after.sentence if after else []
        line = ". ".join(filter(None, [plain(rest), wind(view, rows)]))
    else:
        rows = view.rows(reported)
        if kind == "day":
            day = view.day(asked[0])
            title = ("내일 " if block[1] == day.date else "") + f"{month_and_day(day.date)} {weekday(day.date)}요일"
            line = f"최고 {degrees(day.high)}, 최저 {degrees(day.low)}"
            if len(rows) == 24:
                chart = [Point(view.hours[i].at, view.hours[i].temperature, view.wet_kind((i, i + 1))) for i in rows[::2]]
                line += f". {wind(view, rows)}"
            else:
                rows = []
        elif kind == "two-day":
            panels = [panel(view, view.day(day)) for day in asked]
            title = ("주말 " if [day.weekday() for day in asked] == [5, 6] else "") + title
        found = rain(view, rows, reported, kind == "day")
        headline = found.sentence if found else temperature_of_days(view, reported, kind != "day")
    hourly = bool(chart or (found and found.hourly))
    chart_end = (chart[-1].at + timedelta(hours=kind == "day")) if chart else None
    return Plan(view, kind, title, [part for part in headline if part[0]], line, outlined, chart, chart_end,
                [day for day in view.days if day.date in reported], panels, "hourly + daily" if hourly else "daily")


# The drawing. All lengths are units of the SVG, and a position of a text is its baseline.

SHAPES = {"landscape": (1200, 720), "portrait": (720, 1280)}
THEMES = {
    "dark": {"paper": "#111726", "ink": "#ffffff", "mute": "#9aa4b8", "accent": "#6fc3ff", "bar": "#3d5f8f",
             "band": "#1d2a45", "sun": "#f5b301", "cloud": "#c7d0e0", "shade": "#7f8ba3"},
    "light": {"paper": "#fbfaf7", "ink": "#16181d", "mute": "#5b606b", "accent": "#1f5fd6", "bar": "#a9bfe6",
              "band": "#e6edfb", "sun": "#f5b301", "cloud": "#8fa0bd", "shade": "#c3ccdc"},
}
FONTS = "Pretendard, 'Noto Sans CJK KR', 'Noto Sans KR', sans-serif"
TIGHT = -0.038  # the letter spacing of the largest figures, in parts of their size

# The widths of characters in parts of the type size. Each is the largest of Pretendard and Noto Sans KR from
# regular to black, because the standard library cannot measure a text. Hangul is 0.92, and anything else is 1.04.
WIDTHS = {
    **dict.fromkeys("023456789", 0.69), "1": 0.61, " ": 0.26, "-": 0.46, "°": 0.45, "~": 0.67, "%": 1.0,
    **dict.fromkeys(".,:", 0.36), "/": 0.4, **dict.fromkeys("()", 0.41), **dict.fromkeys("iIjl", 0.36),
    **dict.fromkeys("frt", 0.47), **dict.fromkeys("abcdeghknopqsuvxyz", 0.67), **dict.fromkeys("ABCDEFGHJKLNOPQRSTUVXYZ", 0.8),
    **{chr(code): 0.92 for code in range(ord("가"), ord("힣") + 1)},
}


def width(text, size, spacing=0):
    return sum(WIDTHS.get(character, 1.04) for character in text) * size + spacing * len(text)


def fit(text, size, room):
    """The type size, made smaller when the text is wider than its room."""
    return min(size, size * room / width(text, size))


CLOUD = '<path d="M13 {0}a9 9 0 0 1 1-18a12 12 0 0 1 22 3a8 8 0 0 1-1 15z" fill="{1}"/>'
STROKE = '<path d="{}" stroke="{}" stroke-width="4" stroke-linecap="round" fill="none"/>'
# Each icon is drawn in a box of 48 by 48.
ICONS = {
    "clear": lambda c: f'<circle cx="24" cy="24" r="10" fill="{c["sun"]}"/>' + STROKE.format(
        "M24 3v6M24 39v6M3 24h6M39 24h6M9 9l4 4M35 35l4 4M39 9l-4 4M13 35l-4 4", c["sun"]),
    "clear-night": lambda c: f'<path d="M27 6a18 18 0 1 0 15 25a15 15 0 0 1-15-25z" fill="{c["sun"]}"/>',
    "cloudy": lambda c: CLOUD.format(36, c["cloud"]),
    "overcast": lambda c: f'<g transform="translate(9,-7)">{CLOUD.format(34, c["shade"])}</g>'
                          f'<g transform="translate(-3,0)">{CLOUD.format(40, c["cloud"])}</g>',
    "rain": lambda c: CLOUD.format(31, c["cloud"]) + STROKE.format("M14 38v5M24 38v5M34 38v5", c["accent"]),
    "shower": lambda c: CLOUD.format(29, c["cloud"]) + STROKE.format("M17 35l-5 10M27 35l-5 10M37 35l-5 10", c["accent"]),
    "snow": lambda c: CLOUD.format(31, c["cloud"]) + "".join(
        f'<circle cx="{x}" cy="{y}" r="3" fill="{c["accent"]}"/>' for x, y in ((14, 39), (24, 43), (34, 39))),
    "sleet": lambda c: CLOUD.format(31, c["cloud"]) + STROKE.format("M14 38v5M34 38v5", c["accent"])
                       + f'<circle cx="24" cy="42" r="3" fill="{c["accent"]}"/>',
}


def icon_of(condition):
    night = condition.hour is not None and not 6 <= condition.hour < 19
    return "clear-night" if condition.kind == "clear" and night else condition.kind


class Drawing:
    def __init__(self, colours):
        self.colours, self.parts = colours, []

    def text(self, x, y, text, size, colour="ink", anchor="start", weight=400, spacing=0, room=None):
        parts = [(text, False)] if isinstance(text, str) else text
        if room is not None:
            size = fit(plain(parts), size, room)
        inner = "".join(f'<tspan fill="{self.colours["accent"]}">{escape(part)}</tspan>' if accent else escape(part)
                        for part, accent in parts)
        tight = f' letter-spacing="{spacing * size:.2f}"' if spacing else ""
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:.1f}" font-weight="{weight}" '
                          f'fill="{self.colours[colour]}" text-anchor="{anchor}"{tight}>{inner}</text>')

    def rect(self, x, y, across, down, radius=0, colour="ink", outline=False):
        paint = f'fill="none" stroke="{self.colours[colour]}" stroke-width="3"' if outline else f'fill="{self.colours[colour]}"'
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{across:.1f}" height="{down:.1f}" rx="{radius}" {paint}/>')

    def icon(self, kind, x, y, size):
        """An icon around the point (x, y)."""
        self.parts.append(f'<g data-icon="{kind}" transform="translate({x - size / 2:.1f},{y - size / 2:.1f}) '
                          f'scale({size / 48:.4f})">{ICONS[kind](self.colours)}</g>')

    def condition(self, condition, x, y, size):
        """The icon of a condition, or the word alone when it has none."""
        if condition.kind:
            self.icon(icon_of(condition), x, y, size)
        else:
            self.text(x, y + 6, condition.word, 18, anchor="middle", weight=800, room=size * 2)


def figures(drawing, plan, *, x, y, size, room, icon_size, icon_y, word_y, word_size, icon_x):
    """The largest type on a today card or a day card, each item placed after the one before. Returns the right edge."""
    if plan.kind == "today":
        hour = plan.view.hours[0]
        large, small, condition = degrees(hour.temperature), "", condition_of_hour(hour)
    else:
        day = plan.reported[0]
        large, small, condition = degrees(day.high), degrees(day.low), plan.view.condition(day)
    gap = 18
    across = [width(large, size, TIGHT * size), width(small, size * 0.45), max(icon_size, width(condition.word, word_size))]
    scale = min(1, room / (sum(across) + gap * (2 if small else 1)))
    size, icon_size, word_size, gap, across = size * scale, icon_size * scale, word_size * scale, gap * scale, [w * scale for w in across]
    drawing.text(x, y, large, size, weight=800, spacing=TIGHT)
    right = x + across[0] + gap
    if small:
        drawing.text(right, y, small, size * 0.45, "mute", weight=800)
        right += across[1] + gap
    middle = max(right + across[2] / 2, min(icon_x, x + room - across[2] / 2))
    if condition.kind:
        drawing.icon(icon_of(condition), middle, icon_y, icon_size)
    drawing.text(middle, word_y, condition.word, word_size, anchor="middle", weight=800)
    return middle + across[2] / 2


def curve(drawing, chart, x0, across, top, height, value_size, label_size):
    low, high = (pick(point.temperature for point in chart) for pick in (min, max))
    base, step = top + height + 26, across / (len(chart) - 1)
    if any(point.wet for point in chart):
        height -= 16  # room for an icon below the lowest point
    spots = [(x0 + i * step, top + (high - point.temperature) / max(high - low, 1) * height) for i, point in enumerate(chart)]
    line, accent = " ".join(f"{x:.1f},{y:.1f}" for x, y in spots), drawing.colours["accent"]
    drawing.parts.append(f'<polygon points="{line} {spots[-1][0]:.1f},{base} {x0:.1f},{base}" fill="{accent}" fill-opacity="0.10"/>'
                         f'<polyline points="{line}" fill="none" stroke="{accent}" stroke-width="5" stroke-linejoin="round" '
                         'stroke-linecap="round"/>')
    widest = max((degrees(point.temperature) for point in chart), key=lambda text: width(text, 1))
    value_size = fit(widest, value_size, step - 3)
    for (x, y), point in zip(spots, chart):
        drawing.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{drawing.colours["paper"]}" stroke="{accent}" '
                             'stroke-width="3"/>')
        drawing.text(x, y - 15, degrees(point.temperature), value_size, anchor="middle", weight=800)
        drawing.text(x, base + label_size + 8, f"{point.at.hour}시", label_size, "accent" if point.wet else "mute", "middle",
                     800 if point.wet else 400)
        if point.wet:
            drawing.icon(point.wet, x, base - 16, 30)


def scale_of(days):
    low, high = min(float(day.low) for day in days), max(float(day.high) for day in days)
    return low, high, max(high - low, 1)


def at_least(start, end, first, last, length=16):
    """A bar of at least this length, kept between the first and the last point of its scale."""
    length = max(end - start, length)
    return min(max((start + end - length) / 2, first), last - length), length


def highlight(drawing, plan, i, day, condition, box):
    """The band of a wet day and the outline of an asked one, in both shapes of the week block. Returns whether the day is
    wet, and whether its name is emphasized, as that of today also is."""
    wet, outlined = condition.kind in WET, day.date in plan.outlined
    if wet:
        drawing.rect(*box, "band")
    if outlined:
        drawing.rect(*box, "accent", outline=True)
    return wet, wet or outlined or i == 0


def week_in_columns(drawing, plan, y0, height, high_size, day_size, icons):
    days, x0, across = plan.view.days, 48, 1104
    _, highest, spread = scale_of(days)
    column = across / len(days)
    low_size = high_size - 5
    drop = max(24, 0.74 * low_size + 6)
    # The lowest low ends 32 above the edge, clear of the chance below it.
    top, bottom = y0 + (78 if icons else 40) + high_size, y0 + height - 32 - drop
    for i, day in enumerate(days):
        middle, condition = x0 + column * (i + 0.5), plan.view.condition(day)
        wet, strong = highlight(drawing, plan, i, day, condition, (middle - column / 2 + 5, y0, column - 10, height, 14))
        drawing.text(middle, y0 + 26, f"{weekday(day.date)} {slash_date(day.date)}", day_size,
                     "ink" if strong else "mute", "middle", 800 if strong else 500, room=column - 14)
        if icons:
            drawing.condition(condition, middle, y0 + 52, 34)
        ends = (top + (highest - float(value)) / spread * (bottom - top) for value in (day.high, day.low))
        start, length = at_least(*ends, top, bottom)
        drawing.rect(middle - 8, start, 16, length, 8, "accent" if wet else "bar")
        drawing.text(middle, start - 8, degrees(day.high), high_size, anchor="middle", weight=800, room=column - 14)
        drawing.text(middle, start + length + drop, degrees(day.low), low_size, "mute", "middle")
        if wet:
            drawing.text(middle, y0 + height - 8, note(condition), 16, "accent", "middle", 800, room=column - 14)


def note(condition, chance_only=False):
    chance = kma.chance_text(condition.chance)
    return chance if chance_only else " ".join(filter(None, [condition.half, WET[condition.kind][1], chance]))


def week_in_rows(drawing, plan, y0, row):
    days, left, right, gap = plan.view.days, 44, 682, 14
    conditions = [plan.view.condition(day) for day in days]
    names = [f"{weekday(day.date)} {slash_date(day.date)}" for day in days]
    notes = [note(condition, True) if condition.kind in WET else "" for condition in conditions]
    widest = lambda texts, size: max(width(text, size) for text in texts)
    icon_x = max(160, left + widest(names, 26) + gap + 20)
    note_x = icon_x + 30
    lowest, _, spread = scale_of(days)
    start_x = max(330, note_x + widest(notes, 20) + 2 * gap + widest([degrees(day.low) for day in days], 24))
    end_x = min(590, right - gap - widest([degrees(day.high) for day in days], 26))
    for i, (day, condition) in enumerate(zip(days, conditions)):
        top, middle = y0 + i * row, y0 + (i + 0.5) * row
        wet, strong = highlight(drawing, plan, i, day, condition, (24, top + 3, 672, row - 6, 14))
        drawing.text(left, middle + 9, names[i], 26, "ink" if strong else "mute", weight=800 if strong else 500)
        drawing.condition(condition, icon_x, middle, 40)
        if wet:
            drawing.text(note_x, middle + 7, notes[i], 20, "accent", weight=800)
        ends = (start_x + (float(value) - lowest) / spread * (end_x - start_x) for value in (day.low, day.high))
        start, length = at_least(*ends, start_x, end_x)
        drawing.text(start - gap, middle + 9, degrees(day.low), 24, "mute", "end")
        drawing.rect(start, middle - 8, length, 16, 8, "accent" if wet else "bar")
        drawing.text(start + length + gap, middle + 9, degrees(day.high), 26, weight=800)


def panels(drawing, plan, shape, x0, y, across, gap):
    """One panel for each of two days: the high on the left, and the icon with its word on the right."""
    wide, names = (across - gap) / 2, {plan.view.today: "오늘 ", plan.view.today + timedelta(days=1): "내일 "}
    # The narrow panel drops "from". It keeps "until", because without it a snow that ends reads as one that starts.
    dropped = "부터" if shape == "portrait" else ""
    words = [f"{panel.when}{panel.particle.removeprefix(dropped)} {panel.word}".strip() for panel in plan.panels]
    # A long word gets smaller type, so that the high stays the largest text.
    word_size = min(fit(word, 26, 0.45 * wide) for word in words)
    group = max(96, *(width(word, word_size) for word in words))
    high_size = min(fit(degrees(panel.day.high), 108, wide - 24 - 12 - group - 20) for panel in plan.panels)
    for i, (panel, word) in enumerate(zip(plan.panels, words)):
        x, day, wet = x0 + i * (wide + gap), panel.day, panel.condition.kind in WET
        name, short = names.get(day.date, ""), f"{slash_date(day.date)} "
        drawing.rect(x, y, wide, 236, 22, "band")
        drawing.text(x + 28, y + 44, f"{name}{short if shape == 'landscape' or not name else ''}{weekday(day.date)}", 26, weight=800)
        middle = x + wide - max(78, 20 + group / 2)
        if panel.condition.kind:
            drawing.icon(icon_of(panel.condition), middle, y + 82, 96)
        drawing.text(middle, y + 162, word, word_size, "accent" if wet else "ink", "middle", 800)
        drawing.text(x + 24, y + 166, degrees(day.high), high_size, weight=800, spacing=TIGHT)
        drawing.text(x + 30, y + 212, f"최저 {degrees(day.low)}", 30, "mute", weight=800)


def landscape(drawing, plan, title):
    full = {"high_size": 34, "day_size": 22, "icons": True}
    if plan.kind in ("today", "day"):
        edge = figures(drawing, plan, x=52, y=170, size=156, room=620, icon_size=104, icon_y=95, word_y=182,
                       word_size=32 if plan.kind == "today" else 30, icon_x=0)
        for y, text, size, colour, weight in ((81, title, 19, "mute", 400), (131, plan.headline, 46, "ink", 800),
                                              (163, plan.line, 19, "mute", 400)):
            drawing.text(1152, y, text, size, colour, "end", weight, room=1152 - edge - 40)
        if plan.chart:
            curve(drawing, plan.chart, 78, 1044, 292, 100, 26, 16)
            drawing.rect(48, 458, 1104, 3)
            week_in_columns(drawing, plan, 472, 198, 22, 17, icons=False)
        else:
            drawing.rect(48, 222, 1104, 3)
            week_in_columns(drawing, plan, 240, 430, **full)
        return
    drawing.text(48, 66, title, 22, "mute", room=1104)
    drawing.text(48, 128, plan.headline, 50, weight=800, room=1104)
    if plan.panels:
        panels(drawing, plan, "landscape", 48, 162, 1104, 16)
        week_in_columns(drawing, plan, 424, 248, 24, 18, icons=True)
    else:
        week_in_columns(drawing, plan, 170, 500, **full)


def portrait(drawing, plan, title):
    drawing.text(40, 62, title, 24, "mute", room=640)
    if plan.kind in ("today", "day"):
        figures(drawing, plan, x=40, y=248, size=176, room=640, icon_size=130, icon_y=148, word_y=258,
                word_size=38 if plan.kind == "today" else 34, icon_x=560 if plan.kind == "today" else 580)
        drawing.text(40, 326, plan.headline, 44, weight=800, room=640)
        drawing.text(40, 366, plan.line, 22, "mute", room=640)
        if plan.chart:
            curve(drawing, plan.chart, 56, 608, 452, 96, 26, 19 if plan.kind == "today" else 17)
            drawing.rect(40, 628, 640, 3)
            week_in_rows(drawing, plan, 640, 74)
        else:
            drawing.rect(40, 402, 640, 3)
            week_in_rows(drawing, plan, 418, 101)
        return
    drawing.text(40, 126, plan.headline, 44 if plan.panels else 40, weight=800, room=640)
    if plan.panels:
        panels(drawing, plan, "portrait", 40, 160, 640, 16)
        week_in_rows(drawing, plan, 424, 100)
    else:
        week_in_rows(drawing, plan, 170, 132)


def source_line(view):
    times = {"단기": view.daily.short_term_issued, "시간별": view.hourly.issued, "중기": view.daily.mid_term_issued}
    times = {name: f"{month_and_day(at)} {at:%H:%M}" for name, at in times.items()}
    if times["단기"] == times["시간별"]:
        return f"기상청, {times['단기']} 발표. 중기 예보는 {times['중기']} 발표"
    return "기상청, " + ", ".join(f"{name} 예보는 {time} 발표" for name, time in times.items())


def draw(plan, place, shape, theme):
    across, down = SHAPES[shape]
    drawing, title = Drawing(THEMES[theme]), f"{place}, {plan.title}"
    drawing.rect(0, 0, across, down, colour="paper")
    (landscape if shape == "landscape" else portrait)(drawing, plan, title)
    edge, size = (48, 12) if shape == "landscape" else (40, 16)
    drawing.text(edge, down - 24, source_line(plan.view), size, "mute", room=across - 2 * edge)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{across}" height="{down}" viewBox="0 0 {across} {down}" role="img" '
            f"font-family={quoteattr(FONTS)}><title>{escape(f'{title}. {plan.headline_text}')}</title>{''.join(drawing.parts)}</svg>\n")


def facts(plan, shape):
    """What the text next to the card and the record need, so that no figure is read off the picture."""
    view = plan.view
    yield f"card: {plan.kind}, {shape}"
    yield f"chart: {plan.chart[0].at:%Y-%m-%d %H:%M} to {plan.chart_end:%Y-%m-%d %H:%M}" if plan.chart else "chart: none"
    yield f"headline: {plan.headline_text}"
    if plan.line:
        yield f"line: {plan.line}"
    for day in plan.reported:
        hours = [view.hours[i] for i in view.rows([day.date])]
        outside = ""
        if hours:
            low, high = min(hours, key=lambda hour: hour.temperature), max(hours, key=lambda hour: hour.temperature)
            if low.temperature < float(day.low):
                outside += f", hourly low {low.temperature:g} at {low.at:%H:%M}"
            if high.temperature > float(day.high):
                outside += f", hourly high {high.temperature:g} at {high.at:%H:%M}"
        yield f"day: {day.date} low {day.low} high {day.high}{outside}"
    yield (f"issued: hourly {view.hourly.issued:%Y-%m-%d %H:%M} KST; short-term {view.daily.short_term_issued:%Y-%m-%d %H:%M} KST;"
           f" mid-term {view.daily.mid_term_issued:%Y-%m-%d %H:%M} KST")
    yield f"source: {plan.source}"


def read(code, expect, now):
    def checked(source, reader, **given):
        try:
            return reader(code, expect, now, **given)
        except kma.FAILURES as failure:
            raise NoCard(f"{source}: {kma.reason(failure)}") from None

    hourly = checked("hourly", kma.read_hourly)
    # The hourly feed has confirmed the area, so a search for it could only lose the card.
    return Forecast(now, hourly, checked("daily", kma.read_daily, confirmed=True))


def write(path, text):
    """Write the whole file or leave none. A path that cannot be opened stays as it is."""
    content = text.encode("utf-8")
    file = open(path, "wb")
    try:
        with file:
            file.write(content)
    except OSError:
        # The reason to report is the failed write, also when the part that it left cannot be removed.
        # Behind a link, that part is in the file that the link leads to.
        with contextlib.suppress(OSError):
            path.resolve().unlink()
        raise


def main(arguments=None):
    kma.utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    for name in ("--expect", "--place", "--output"):
        parser.add_argument(name, required=True)
    days = parser.add_mutually_exclusive_group()
    days.add_argument("--days", type=date.fromisoformat, nargs="+", default=(), metavar="YYYY-MM-DD")
    days.add_argument("--week", action="store_const", const="all")
    days.add_argument("--this-week", action="store_const", const="this", dest="week")
    parser.add_argument("--shape", choices=SHAPES, default="landscape")
    parser.add_argument("--theme", choices=THEMES, default="dark")
    args = parser.parse_args(arguments)
    try:
        for name in ("expect", "place"):
            if not getattr(args, name).strip():
                raise NoCard(f"--{name} is empty")
        card = plan(read(args.code, args.expect.strip(), datetime.now(kma.KST)), args.days, args.week)
        write(Path(args.output), draw(card, args.place.strip(), args.shape, args.theme))
    except (NoCard, OSError) as failure:
        print(f"card.py: no card: {failure}", file=sys.stderr)
        return 1
    print("\n".join(facts(card, args.shape)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

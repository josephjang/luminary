"""The weather card: its rules, its layouts and its failures, on fixed forecasts. No network."""

import contextlib
import io
import itertools
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "weather"))
import card
import kma
from test_weather_kma import MYEONGDONG, NOW, captured, saved

SATURDAY = date(2027, 1, 2)
PLACE = "시청(명동)"
# What the daily forecast has for a day whose two halves are over.
OVER = {"morning": None, "afternoon": None, "morning_chance": None, "afternoon_chance": None}


def day(number):
    return SATURDAY + timedelta(days=number)


def forecast(wet=None, temperature=None, days=None, now=(2, 12, 30), rows=84, hourly_issued=11, skies="맑음"):
    """A dry forecast from Saturday 2027-01-02 13:00 on. `wet` maps (day number, hour) to a condition word."""
    wet, temperature, days = wet or {}, temperature or {}, days or {}
    at = lambda *when: datetime(2027, 1, *when, tzinfo=kma.KST)
    hours = []
    for step in range(rows):
        when = at(2, 13) + timedelta(hours=step)
        key = ((when.date() - SATURDAY).days, when.hour)
        hours.append(kma.Hour(when, temperature.get(key, -5.0), wet.get(key, skies), 60, 0, 0, 2.0 + step % 3, 50))
    week = []
    for number in range(now[0] - 2, now[0] + 8):  # the daily forecast starts today
        given = {"low": "-9", "high": "-3", "morning": "맑음", "afternoon": "맑음",
                 "morning_chance": "0", "afternoon_chance": "0", "whole": False, **days.get(number, {})}
        week.append(kma.Day(day(number), **given))
    return card.Forecast(at(*now), kma.Hourly("서울특별시 중구 명동", at(2, hourly_issued), hours),
                         kma.Daily(at(2, 11), at(1, 18), week))


def span(number, first, last, word):
    return {(number, hour): word for hour in range(first, last + 1)}


def headline(view, *days, **week):
    return card.plan(view, days, **week).headline_text


class ConditionWordTests(unittest.TestCase):
    def test_words_of_the_service(self):
        words = {
            "sleet": ["비/눈", "가끔 비 또는 눈", "비 또는 눈 계속", "빗방울/눈날림", "진눈깨비"],
            "shower": ["소나기", "흐리고 소나기"],
            "snow": ["눈", "한때 눈", "가끔 눈", "눈 계속", "흐리고 눈"],
            "rain": ["비", "한때 비", "가끔 비", "비 계속", "구름많고 비", "빗방울"],
            "overcast": ["흐림"],
            "cloudy": ["구름 많음", "구름많음"],
            "clear": ["맑음"],
            None: ["황사", "-"],
        }
        for kind, given in words.items():
            for word in given:
                with self.subTest(word):
                    self.assertEqual(card.kind_of(word), kind)


class DayConditionTests(unittest.TestCase):
    def condition(self, now=(2, 12, 30), number=1, **given):
        view = forecast(days={number: given}, now=now)
        return view.condition(view.days[number])

    def test_dry_day_shows_the_afternoon(self):
        self.assertEqual(self.condition(morning="흐림", afternoon="구름많음").word, "구름많음")

    def test_dry_day_without_an_afternoon_shows_the_morning(self):
        self.assertEqual(self.condition(number=0, morning="흐림", afternoon=None).word, "흐림")

    def test_wet_half_wins_and_is_named(self):
        found = self.condition(morning="한때 눈", morning_chance="60", afternoon="맑음")
        self.assertEqual((found.kind, found.word, found.half, found.chance), ("snow", "한때 눈", "오전", "60"))

    def test_two_wet_halves_take_the_higher_chance_and_name_no_half(self):
        found = self.condition(morning="한때 눈", morning_chance="30", afternoon="눈 계속", afternoon_chance="80")
        self.assertEqual((found.word, found.half, found.chance), ("눈 계속", "", "80"))

    def test_tie_takes_the_morning(self):
        found = self.condition(morning="한때 비", morning_chance="60", afternoon="비 계속", afternoon_chance="60")
        self.assertEqual(found.word, "한때 비")

    def test_missing_chance_ranks_lowest(self):
        found = self.condition(morning="흐리고 눈", morning_chance=None, afternoon="눈", afternoon_chance="0")
        self.assertEqual((found.word, found.chance), ("눈", "0"))

    def test_snow_and_another_kind_is_sleet(self):
        found = self.condition(morning="한때 눈", morning_chance="60", afternoon="비 계속", afternoon_chance="60")
        self.assertEqual((found.kind, found.word), ("sleet", "비/눈"))

    def test_rain_and_a_shower_is_rain(self):
        found = self.condition(morning="한때 비", morning_chance="60", afternoon="소나기", afternoon_chance="60")
        self.assertEqual((found.kind, found.word), ("rain", "비"))

    def test_late_evening_shows_the_next_hour_of_today(self):
        view = forecast(days={0: OVER}, now=(2, 21, 30), wet={(0, 22): "흐림"})
        self.assertEqual(view.condition(view.days[0]).word, "흐림")

    def test_last_minutes_of_today_have_no_condition(self):
        found = self.condition(number=0, now=(2, 23, 30), **OVER)
        self.assertEqual((found.kind, found.word), (None, "-"))


class RainHeadlineTests(unittest.TestCase):
    def test_start_names_the_hour_on_the_today_and_the_day_card(self):
        self.assertEqual(headline(forecast(span(0, 22, 23, "눈"))), "밤 10시부터 눈이 옵니다")
        self.assertEqual(headline(forecast(span(1, 12, 23, "소나기")), day(1)), "낮 12시부터 소나기가 옵니다")

    def test_start_names_the_part_of_the_day_on_the_other_cards(self):
        view = forecast(span(1, 22, 23, "눈"))
        self.assertEqual(headline(view, day(0), day(1)), "일요일 밤부터 눈이 옵니다")
        self.assertEqual(headline(view, week="all"), "일요일 밤부터 눈이 옵니다")

    def test_rain_that_has_begun_names_its_last_hour(self):
        view = forecast(span(0, 13, 15, "비"))
        self.assertEqual(headline(view), "오후 3시까지 비가 옵니다")
        self.assertEqual(headline(view, day(0), day(1)), "오늘 오후까지 비가 옵니다")

    def test_rain_that_goes_on(self):
        view = forecast(skies="비", days={n: {"morning": "비", "afternoon": "비"} for n in range(10)})
        for days in ((), (day(1),), (day(0), day(1))):
            with self.subTest(days):
                self.assertEqual(headline(view, *days), "비가 계속 옵니다")
        self.assertEqual(headline(view, week="all"), "비가 계속 옵니다")

    def test_daily_forecast_continues_the_hourly_rows(self):
        # The hourly rows end on Wednesday 0:00, and Friday is the first dry day.
        wet = {"morning": "흐리고 눈", "afternoon": "흐리고 눈", "morning_chance": None, "afternoon_chance": None}
        view = forecast(skies="눈", days={4: wet, 5: {**wet, "afternoon": "구름많음"}})
        self.assertEqual(headline(view, week="all"), "목요일까지 눈이 옵니다")
        self.assertEqual(headline(view, day(2), day(3)), "눈이 계속 옵니다")

    def test_only_the_daily_forecast_has_it(self):
        half = {"afternoon": "구름많고 비", "afternoon_chance": "70"}
        whole = {"morning": "비", "afternoon": "비", "whole": True}
        self.assertEqual(headline(forecast(days={5: half}), day(5)), "오후에 비가 옵니다")
        self.assertEqual(headline(forecast(days={5: whole}), day(5)), "비가 옵니다")
        self.assertEqual(headline(forecast(days={5: half}), week="all"), "목요일 오후에 비가 옵니다")
        self.assertEqual(headline(forecast(days={5: whole}), week="all"), "목요일에 비가 옵니다")

    def test_daily_rain_of_today_does_not_count(self):
        view = forecast(days={0: {"afternoon": "한때 비"}})
        self.assertNotIn("비", headline(view))
        self.assertNotIn("비", headline(view, day(0), day(1)))

    def test_short_pause_does_not_end_the_snow(self):
        pause = lambda hours: forecast({**span(0, 13, 14, "눈"), (0, 15 + hours): "눈"})
        self.assertEqual(headline(pause(5)), "저녁 8시까지 눈이 옵니다")
        self.assertEqual(headline(pause(6)), "오후 2시까지 눈이 옵니다")

    def test_pause_at_the_end_of_the_rows_counts_what_follows(self):
        view = forecast({**span(0, 13, 21, "눈"), **span(1, 2, 3, "눈")})
        self.assertEqual(headline(view), "눈이 계속 옵니다")

    def test_snow_that_starts_at_the_first_hour_of_the_asked_day(self):
        view = forecast(span(1, 0, 3, "눈"))
        self.assertEqual(headline(view, day(1)), "새벽 0시부터 눈이 옵니다")
        begun = forecast({(0, 23): "눈", **span(1, 0, 3, "눈")})
        self.assertEqual(headline(begun, day(1)), "새벽 3시까지 눈이 옵니다")

    def test_kinds_that_differ(self):
        self.assertEqual(headline(forecast({(0, 15): "비", (0, 16): "눈"})), "오후 3시부터 비나 눈이 옵니다")
        self.assertEqual(headline(forecast({(0, 15): "비", (0, 16): "소나기"})), "오후 3시부터 비가 옵니다")

    def test_today_card_names_tomorrow(self):
        view = forecast({(1, 2): "눈"}, now=(2, 21, 30))
        self.assertEqual(headline(view), "내일 새벽 2시부터 눈이 옵니다")

    def test_week_later_day_is_named_by_its_date(self):
        view = forecast(days={7: {"morning": "비", "morning_chance": "60"}})
        self.assertEqual(headline(view, week="all"), "9일 토요일 오전에 비가 옵니다")

    def test_marked_days_alone_decide(self):
        view = forecast(span(1, 9, 12, "눈"), days={4: {"morning": "비"}})
        self.assertEqual(headline(view, day(3), day(4), day(5)), "수요일 오전에 비가 옵니다")

    def test_rain_over_an_unasked_day_is_not_cut_short(self):
        view = forecast({**span(0, 13, 23, "비"), **span(1, 0, 23, "비"), **span(2, 0, 8, "비")})
        self.assertEqual(headline(view, day(0), day(3)), "월요일 오전까지 비가 옵니다")


class TemperatureHeadlineTests(unittest.TestCase):
    def test_today_names_the_farther_extreme(self):
        self.assertEqual(headline(forecast(temperature={(0, 15): -3.0, (0, 22): -10.0, (0, 23): -10.0})),
                         "밤에는 -10°까지 내려갑니다")
        self.assertEqual(headline(forecast(temperature={(0, 15): 3.0, (0, 22): -10.0})),
                         "오후에는 3°까지 올라갑니다")

    def test_today_takes_the_earlier_on_a_tie(self):
        self.assertEqual(headline(forecast(temperature={(0, 15): -3.0, (0, 22): -7.0})),
                         "오후에는 -3°까지 올라갑니다")

    def test_today_without_a_change(self):
        self.assertEqual(headline(forecast()), "기온이 -5°에 머뭅니다")

    def test_today_looks_to_midnight_in_the_morning_and_past_it_at_night(self):
        view = forecast(temperature={(1, 3): -12.0}, now=(2, 21, 30))
        self.assertEqual(headline(view), "내일 새벽에는 -12°까지 내려갑니다")

    def test_day_is_compared_with_today(self):
        self.assertEqual(headline(forecast(days={1: {"low": "-13"}}), day(1)), "최저 -13°로 오늘보다 4° 낮습니다")
        self.assertEqual(headline(forecast(days={1: {"high": "4"}}), day(1)), "최고 4°로 오늘보다 7° 높습니다")

    def test_day_takes_the_low_on_a_tie(self):
        self.assertEqual(headline(forecast(days={1: {"low": "-11", "high": "-1"}}), day(1)),
                         "최저 -11°로 오늘보다 2° 낮습니다")

    def test_days_and_week_name_the_day(self):
        view = forecast(days={6: {"high": "4"}})
        self.assertEqual(headline(view, week="all"), "금요일 최고 4°로 오늘보다 7° 높습니다")
        self.assertEqual(headline(view, day(0), day(6)), "금요일 최고 4°로 오늘보다 7° 높습니다")

    def test_same_as_today(self):
        self.assertEqual(headline(forecast(), day(1)), "기온이 오늘과 같습니다")


class LineBelowTests(unittest.TestCase):
    def line(self, view, *days):
        return card.plan(view, days).line

    def test_today_after_a_temperature_names_the_next_rain(self):
        self.assertEqual(self.line(forecast(span(1, 22, 23, "눈"))), "내일 밤부터 눈이 옵니다. 바람 2~4m/s")
        self.assertEqual(self.line(forecast(days={5: {"afternoon": "비"}})), "목요일 오후에 비가 옵니다. 바람 2~4m/s")

    def test_today_says_from_when_the_first_row_after_the_chart_is_wet(self):
        self.assertEqual(self.line(forecast(span(1, 0, 3, "비/눈"))), "내일 새벽부터 비나 눈이 옵니다. 바람 2~4m/s")

    def test_tomorrow_without_a_time_takes_no_particle(self):
        view = forecast(days={1: {"morning": "비", "afternoon": "비"}})
        self.assertEqual(self.line(view), "내일 비가 옵니다. 바람 2~4m/s")

    def test_today_after_rain_names_the_temperature(self):
        view = forecast(span(0, 15, 16, "비"), temperature={(0, 22): -10.0})
        self.assertEqual(self.line(view), "밤에는 -10°까지 내려갑니다. 바람 2~4m/s")

    def test_today_without_rain_has_only_the_wind(self):
        self.assertEqual(self.line(forecast()), "바람 2~4m/s")

    def test_day_names_the_high_and_the_low(self):
        self.assertEqual(self.line(forecast(), day(1)), "최고 -3°, 최저 -9°. 바람 2~4m/s")
        self.assertEqual(self.line(forecast(), day(5)), "최고 -3°, 최저 -9°")


class PlanTests(unittest.TestCase):
    def test_which_card_a_question_gets(self):
        view = forecast()
        cases = [((), {}, "today"), ((day(0),), {}, "today"), ((day(1),), {}, "day"), ((day(0), day(1)), {}, "two-day"),
                 ((day(1), day(2), day(3)), {}, "week"), ((), {"week": "all"}, "week"), ((), {"week": "this"}, "week")]
        for days, week, kind in cases:
            with self.subTest(days=days, **week):
                self.assertEqual(card.plan(view, days, **week).kind, kind)

    def test_days_that_are_over_are_left_out(self):
        self.assertEqual(card.plan(forecast(), (day(-1), day(0))).kind, "today")
        with self.assertRaisesRegex(card.NoCard, "over"):
            card.plan(forecast(), (day(-1),))

    def test_day_after_the_week_block(self):
        self.assertEqual(card.plan(forecast(), (day(7),)).kind, "day")
        with self.assertRaisesRegex(card.NoCard, "2027-01-10 is after"):
            card.plan(forecast(), (day(6), day(7), day(8)))

    def test_this_week_marks_its_remaining_days(self):
        self.assertEqual(card.plan(forecast(), week="this").outlined, [day(0), day(1)])
        self.assertEqual(card.plan(forecast(), week="all").outlined, [])

    def test_this_week_on_a_sunday_is_about_all_eight_days(self):
        plan = card.plan(forecast(days={6: {"high": "4"}}, now=(3, 12, 30)), week="this")
        self.assertEqual(plan.outlined, [day(1)])
        self.assertEqual(plan.headline_text, "금요일 최고 4°로 오늘보다 7° 높습니다")

    def test_today_card_reports_today_and_outlines_no_day(self):
        plan = card.plan(forecast())
        self.assertEqual((plan.outlined, [given.date for given in plan.reported]), ([], [day(0)]))

    def test_chart_of_today_has_the_next_eleven_hours(self):
        points = card.plan(forecast(), ()).chart
        self.assertEqual([point.at.hour for point in points], [*range(13, 24)])

    def test_next_hour_is_later_than_now(self):
        points = card.plan(forecast(now=(2, 13, 2)), ()).chart
        self.assertEqual((points[0].at.hour, points[-1].at.hour), (14, 0))

    def test_chart_of_a_day_marks_a_point_for_both_of_its_hours(self):
        points = card.plan(forecast({(1, 23): "눈", (1, 8): "비", (1, 9): "눈"}), (day(1),)).chart
        self.assertEqual([point.at.hour for point in points], [*range(0, 24, 2)])
        self.assertEqual({point.at.hour: point.wet for point in points if point.wet}, {8: "sleet", 22: "snow"})

    def test_day_without_all_its_hours_has_no_chart(self):
        self.assertEqual(card.plan(forecast(), (day(4),)).chart, [])
        self.assertEqual(len(card.plan(forecast(), (day(3),)).chart), 12)

    def test_source_follows_the_rows_that_were_used(self):
        self.assertEqual(card.plan(forecast(), ()).source, "hourly + daily")
        self.assertEqual(card.plan(forecast(), (day(5),)).source, "daily")
        self.assertEqual(card.plan(forecast(), week="all").source, "daily")
        self.assertEqual(card.plan(forecast(span(1, 9, 9, "눈")), week="all").source, "hourly + daily")

    def test_titles(self):
        titles = {
            (): "1월 2일 토요일 13시",
            (day(1),): "내일 1월 3일 일요일",
            (day(3),): "1월 5일 화요일",
            (day(0), day(1)): "주말 1월 2일과 3일",
            (day(2), day(4)): "1월 4일과 6일",
            (day(2), day(3), day(4)): "1월 4일부터 6일까지",
            (day(2), day(4), day(6)): "1월 4일, 6일, 8일",
        }
        for days, title in titles.items():
            with self.subTest(title):
                self.assertEqual(card.plan(forecast(), days).title, title)
        self.assertEqual(card.plan(forecast(), week="all").title, "1월 2일부터 9일까지")
        self.assertEqual(card.plan(forecast(), week="this").title, "이번 주 1월 2일과 3일")


class CheckTests(unittest.TestCase):
    def test_week_block_needs_eight_consecutive_days(self):
        view = forecast()
        for days in (view.daily.days[:7], view.daily.days[:3] + view.daily.days[4:]):
            with self.subTest(len(days)), self.assertRaises(card.NoCard) as failure:
                card.Forecast(view.now, view.hourly, view.daily._replace(days=days))
            self.assertIn("daily: fewer than eight consecutive days", str(failure.exception))

    def test_chart_needs_eleven_consecutive_hours(self):
        view = forecast()
        for hours in (view.hourly.hours[:10], view.hourly.hours[:4] + view.hourly.hours[5:], []):
            with self.subTest(len(hours)), self.assertRaises(card.NoCard) as failure:
                card.Forecast(view.now, view.hourly._replace(hours=hours), view.daily)
            self.assertIn("hourly: fewer than 11 consecutive hours", str(failure.exception))


def boxes(svg):
    """The estimated box of each text and icon in a drawing: (left, top, right, bottom, what)."""
    found = []
    for item in ET.fromstring(svg).iter():
        name = item.tag.rpartition("}")[2]
        if name == "text":
            text, size = "".join(item.itertext()), float(item.get("font-size"))
            width = card.width(text, size, float(item.get("letter-spacing", 0)))
            left = float(item.get("x")) - {"start": 0, "middle": width / 2, "end": width}[item.get("text-anchor")]
            below = 0 if re.fullmatch(r"[-\d.°%]+", text) else 0.14
            y = float(item.get("y"))
            found.append((left, y - 0.74 * size, left + width, y + below * size, text))
        elif item.get("data-icon"):
            x, y, scale = map(float, re.findall(r"-?[\d.]+", item.get("transform")))
            found.append((x, y, x + 48 * scale, y + 48 * scale, item.get("data-icon")))
    return found


def sized_texts(svg):
    """Each text of a drawing with its font size, in drawing order."""
    return [("".join(item.itertext()), float(item.get("font-size")))
            for item in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text")]


EXTREMES = {
    "cold": ("-30", "-30", -30.0), "hot": ("45", "45", 45.0), "wide range": ("-30", "45", -30.0),
}
LONG_WORD = "비 또는 눈 계속"


class DrawingTests(unittest.TestCase):
    def views(self):
        wet = {"morning": LONG_WORD, "morning_chance": "100", "afternoon": "맑음"}
        for name, (low, high, temperature) in EXTREMES.items():
            every = {n: {"low": low, "high": high, **wet} for n in range(10)}
            hours = {(n, h): temperature for n in range(5) for h in range(24)}
            yield name, forecast(temperature=hours, days=every, skies="비/눈", hourly_issued=12)
            yield name + ", later", forecast(temperature=hours, days=every, wet=span(1, 22, 23, "비/눈"))
            shower = {n: {"low": low, "high": high, "morning": "소나기", "morning_chance": "100"} for n in range(10)}
            yield name + ", until", forecast(temperature=hours, days=shower, wet=span(0, 13, 15, "소나기"))
        yield "ordinary", forecast(span(1, 22, 23, "눈"), days={1: {"afternoon": "한때 눈", "afternoon_chance": "60"}})

    def cards(self):
        for name, view in self.views():
            for days, week in (((), None), ((day(1),), None), ((day(5),), None), ((day(0), day(1)), None),
                               ((day(2), day(3), day(4)), None), ((), "all"), ((), "this")):
                plan = card.plan(view, days, week=week)
                for shape, theme in itertools.product(card.SHAPES, card.THEMES):
                    with self.subTest(name, kind=plan.kind, days=len(days), week=week, shape=shape, theme=theme):
                        yield plan, shape, card.draw(plan, "가나다라마바사(아자차카제3동)", shape, theme)

    def test_every_text_and_icon_has_its_own_space_on_the_card(self):
        for plan, shape, svg in self.cards():
            width, height = card.SHAPES[shape]
            placed = boxes(svg)
            self.assertGreater(len(placed), 20)
            for left, top, right, bottom, what in placed:
                self.assertTrue(0 <= left and right <= width and 0 <= top and bottom <= height, f"{what} leaves the card")
            for one, other in itertools.combinations(placed, 2):
                apart = (one[2] <= other[0] or other[2] <= one[0] or one[3] <= other[1] or other[3] <= one[1])
                self.assertTrue(apart, f"{one} covers {other}")

    def test_low_keeps_clear_of_the_chance_below_it(self):
        for plan, shape, svg in self.cards():
            if shape == "portrait":
                continue
            placed = boxes(svg)
            for left, top, right, _, what in placed:
                if what.endswith("%"):
                    above = [bottom for l, _, r, bottom, other in placed if l < right and left < r and bottom <= top and other.endswith("°")]
                    self.assertGreaterEqual(top - max(above), 8, what)

    def test_text_stays_large_enough_to_read(self):
        for plan, shape, svg in self.cards():
            sizes = dict(sized_texts(svg))
            self.assertGreaterEqual(min(sizes.values()), 11)
            self.assertGreaterEqual(sizes[plan.headline_text], 24)

    def draw(self, view, *days, shape="landscape", theme="dark", place=PLACE, week=None):
        return card.draw(card.plan(view, days, week=week), place, shape, theme)

    def texts(self, svg):
        return [text for text, _ in sized_texts(svg)]

    def test_same_forecast_gives_the_same_card(self):
        self.assertEqual(self.draw(forecast()), self.draw(forecast()))

    def test_themes_have_their_own_colours(self):
        dark, light = (self.draw(forecast(), theme=theme) for theme in ("dark", "light"))
        self.assertIn('fill="#111726"', dark)
        self.assertIn('fill="#fbfaf7"', light)
        self.assertNotIn("#111726", light)
        self.assertEqual(self.texts(dark), self.texts(light))

    def test_place_is_text_and_not_markup(self):
        self.assertIn("A&B <동>, 1월 2일 토요일 13시", self.texts(self.draw(forecast(), place="A&B <동>")))

    def test_today_shows_the_next_hour_large(self):
        svg = self.draw(forecast(temperature={(0, 13): -7.0}))
        largest, _ = max(sized_texts(svg), key=lambda pair: pair[1])
        self.assertEqual(largest, "-7°")

    def test_clear_has_a_night_form_by_the_hour(self):
        for now, icon in (((2, 17, 30), "clear"), ((2, 18, 30), "clear-night")):
            with self.subTest(now):
                self.assertEqual([what for *_, what in boxes(self.draw(forecast(now=now))) if what.startswith("clear")], [icon])

    def test_clear_has_a_night_form_where_the_next_hour_stands_for_today(self):
        for now, icon in (((2, 12, 30), "clear"), ((2, 21, 30), "clear-night")):
            for shape in card.SHAPES:
                with self.subTest(now, shape=shape):
                    view = forecast(days={0: OVER}, now=now)
                    icons = lambda *days, **week: [what for *_, what in boxes(self.draw(view, *days, shape=shape, **week))
                                                   if what.startswith("clear")]
                    self.assertEqual(icons(week="all"), [icon] + ["clear"] * 7)
                    # The two panels come first, then the eight days of the week block.
                    self.assertEqual(icons(day(0), day(1)), [icon, "clear", icon] + ["clear"] * 7)

    def test_week_block_marks_a_wet_day(self):
        view = forecast(days={1: {"afternoon": "한때 눈", "afternoon_chance": "60"}, 2: {"morning": "비", "afternoon": "비"}})
        self.assertIn("오후 눈 60%", self.texts(self.draw(view)))
        self.assertIn("비 0%", self.texts(self.draw(view)))
        self.assertIn("60%", self.texts(self.draw(view, shape="portrait")))

    def test_missing_chance_is_not_zero(self):
        view = forecast(days={4: {"morning": "흐리고 눈", "morning_chance": None}})
        self.assertIn("오전 눈 -", self.texts(self.draw(view)))
        self.assertIn("-", self.texts(self.draw(view, shape="portrait")))

    def test_panels_name_the_part_of_the_day(self):
        snow = {1: {"afternoon": "한때 눈", "afternoon_chance": "60"}}
        both = (day(0), day(1))
        self.assertIn("밤부터 눈", self.texts(self.draw(forecast(span(1, 22, 23, "눈"), days=snow), *both)))
        self.assertIn("밤 눈", self.texts(self.draw(forecast(span(1, 22, 23, "눈"), days=snow), *both, shape="portrait")))
        self.assertIn("오후 눈", self.texts(self.draw(forecast(days=snow), *both)))

    def test_portrait_panel_keeps_until_and_drops_from(self):
        snow = {number: {"afternoon": "한때 눈", "afternoon_chance": "60"} for number in (0, 1)}
        view = forecast({**span(0, 13, 15, "눈"), **span(1, 22, 23, "눈")}, days=snow)
        for shape, words in (("landscape", ["오후까지 눈", "밤부터 눈"]), ("portrait", ["오후까지 눈", "밤 눈"])):
            with self.subTest(shape=shape):
                texts = self.texts(self.draw(view, day(0), day(1), shape=shape))
                self.assertEqual([text for text in texts if text.endswith(" 눈")], words)

    def test_long_word_leaves_the_high_of_a_portrait_panel_large(self):
        view = forecast(span(0, 13, 15, "소나기"), days={n: {"low": "21", "high": "28", "afternoon": "소나기"} for n in range(8)})
        svg = self.draw(view, day(0), day(1), shape="portrait")
        sizes = dict(reversed(sized_texts(svg)))  # the first of equal texts wins: the panels come before the week block
        self.assertGreaterEqual(sizes["28°"], 2 * sizes["최저 21°"])
        self.assertGreaterEqual(sizes["오후까지 소나기"], 20)

    def test_panel_says_that_snow_goes_on_only_when_the_rows_reach_the_end_of_the_day(self):
        snow = {3: {"afternoon": "한때 눈", "afternoon_chance": "60"}, 4: {"morning": "한때 눈", "morning_chance": "60"}}
        for rows, last, words in ((84, 0, "오전 눈"), (106, 22, "오전 눈"), (107, 23, "계속 눈")):
            with self.subTest(last=last):
                view = forecast({**span(3, 18, 23, "눈"), **span(4, 0, 23, "눈")}, days=snow, rows=rows)
                self.assertEqual((view.hours[-1].at.date(), view.hours[-1].at.hour), (day(4), last))
                for shape in card.SHAPES:
                    self.assertIn(words, self.texts(self.draw(view, day(3), day(4), shape=shape)))

    def test_unknown_condition_word_is_shown_without_an_icon(self):
        for shape in card.SHAPES:
            svg = self.draw(forecast(skies="황사", days={1: {"afternoon": "황사"}}), shape=shape)
            self.assertIn("황사", self.texts(svg))
            self.assertIn("황사", self.texts(self.draw(forecast(days={1: {"afternoon": "황사"}}), shape=shape, week="all")))

    def test_issue_times(self):
        self.assertIn("기상청, 1월 2일 11:00 발표. 중기 예보는 1월 1일 18:00 발표", self.texts(self.draw(forecast())))
        self.assertIn("기상청, 단기 예보는 1월 2일 11:00 발표, 시간별 예보는 1월 2일 12:00 발표, 중기 예보는 1월 1일 18:00 발표",
                      self.texts(self.draw(forecast(hourly_issued=12))))


class CommandTests(unittest.TestCase):
    def run_card(self, *args, get=saved, now=NOW):
        with tempfile.TemporaryDirectory() as folder, captured(card, get, now) as texts:
            path = Path(folder) / "card.svg"
            code = card.main([MYEONGDONG[0], "--expect", MYEONGDONG[1], "--place", PLACE, "--output", str(path), *args])
            written = {p.name: p.read_text(encoding="utf-8") for p in Path(folder).iterdir()}
        return (code, *texts, written)

    def test_facts_for_the_text(self):
        code, out, err, written = self.run_card("--days", "2027-01-03")
        self.assertEqual((code, err, list(written)), (0, "", ["card.svg"]))
        self.assertEqual(out, (
            "card: day, landscape\n"
            "chart: 2027-01-03 00:00 to 2027-01-03 23:00\n"
            "headline: 밤 11시부터 눈이 옵니다\n"
            "line: 최고 -1°, 최저 -12°. 바람 0.1~2.1m/s\n"
            "day: 2027-01-03 low -12 high -1\n"
            "issued: hourly 2027-01-02 11:00 KST; short-term 2027-01-02 11:00 KST; mid-term 2027-01-01 18:00 KST\n"
            "source: hourly + daily\n"
        ))

    def test_hourly_temperature_outside_the_daily_range_is_told(self):
        def colder(path, **params):
            return saved(path, **params).replace('"tmnText":"-12\\u2103"', '"tmnText":"-10\\u2103"')
        _, out, _, _ = self.run_card("--days", "2027-01-03", get=colder)
        self.assertIn("day: 2027-01-03 low -10 high -1, hourly low -11 at 03:00\n", out)

    def test_card_without_a_chart_says_so(self):
        _, out, _, _ = self.run_card("--week", "--shape", "portrait")
        self.assertIn("card: week, portrait\nchart: none\n", out)

    def assert_no_card(self, reason, *args, **kwargs):
        code, out, err, written = self.run_card(*args, **kwargs)
        self.assertEqual((code, out, written), (1, "", {}))
        self.assertEqual(err, f"card.py: no card: {reason}\n")

    def test_failed_check_of_either_source_writes_nothing(self):
        def old_feed(path, **params):
            return saved(path, **params).replace("<tm>202701021100</tm>", "<tm>202701020500</tm>")

        def broken_page(path, **params):
            return saved(path, **params).replace("const rawDailyItems", "const items")

        def no_network(path, **params):
            raise OSError("no network")

        self.assert_no_card("hourly: the forecast was issued at 2027-01-02 05:00", get=old_feed)
        self.assert_no_card("daily: the page has no list of days", "--week", get=broken_page)
        self.assert_no_card("hourly: no network", get=no_network)

    def test_card_does_not_need_the_place_search(self):
        requests = []

        def without_search(path, **params):
            requests.append(path.rsplit("/", 1)[1])
            if path.endswith("place-search.do"):
                raise OSError("search timed out")
            return saved(path, **params)

        code, _, err, written = self.run_card(get=without_search)
        self.assertEqual((code, err, list(written)), (0, "", ["card.svg"]))
        self.assertEqual(requests, ["hr1-forecast.do", "digital-forecast.do"])

    def test_day_that_no_card_can_show(self):
        self.assert_no_card("every asked day is over", "--days", "2027-01-01")
        self.assert_no_card("2027-01-10 is after 2027-01-09, the last day of the week block", "--days", "2027-01-10")

    def test_run_leaves_nothing_beside_the_script(self):
        with tempfile.TemporaryDirectory() as folder:
            for module in (card, kma):
                shutil.copy(module.__file__, folder)
            # These variables of the caller would hide a cache that the script writes.
            clean = {name: value for name, value in os.environ.items()
                     if name not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
            subprocess.run([sys.executable, str(Path(folder) / "card.py"), "--help"], env=clean, check=True, stdout=subprocess.DEVNULL)
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()), ["card.py", "kma.py"])

    def test_both_scripts_print_korean_on_a_console_that_does_not_hold_it(self):
        arguments = {kma: ["daily", "1", "--expect", " "], card: ["1", "--expect", " ", "--place", PLACE, "--output", "unused.svg"]}
        for module, given in arguments.items():
            with self.subTest(module.__name__):
                out, err = (io.TextIOWrapper(io.BytesIO(), encoding="ascii", errors=errors) for errors in ("strict", "backslashreplace"))
                with (contextlib.redirect_stdout(out), contextlib.redirect_stderr(err),
                      patch.object(sys, "argv", [f"{module.__name__}.py", *given])):
                    self.assertEqual(module.main(), 1)
                self.assertEqual([(stream.encoding, stream.errors) for stream in (out, err)],
                                 [("utf-8", "strict"), ("utf-8", "backslashreplace")])

    def test_output_that_cannot_be_written(self):
        code, out, err, _ = self.run_card("--output", "/nowhere/card.svg")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("card.py: no card: ", err)


if __name__ == "__main__":
    unittest.main()

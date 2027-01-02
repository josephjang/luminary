"""The weather card: how its words follow rain or snow, how its drawing follows the plan, and how it fails, on fixed forecasts. No network."""

import errno
import io
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from test_weather_card import card, day, forecast, headline, span
from test_weather_kma import MYEONGDONG, NOW, captured, saved


def panels(view, *days):
    return card.plan(view, days).panels


class PanelWordTests(unittest.TestCase):
    def assert_words(self, panel, *words):
        self.assertEqual((panel.when, panel.particle, panel.word), words)

    def test_until_is_not_said_when_snow_returns_the_same_day(self):
        night = {**span(0, 23, 23, "눈"), **span(1, 0, 1, "눈")}
        halves = {"both halves": ({"morning": "한때 눈", "afternoon": "눈 계속"}, ""), "one half": ({"afternoon": "눈 계속"}, "오후")}
        for name, (given, half) in halves.items():
            with self.subTest(name):
                _, sunday = panels(forecast({**night, **span(1, 15, 23, "눈")}, days={1: given}), day(0), day(1))
                self.assert_words(sunday, half, "", "눈")

    def test_until_is_said_when_snow_returns_on_another_day(self):
        wet = {**span(0, 23, 23, "눈"), **span(1, 0, 1, "눈"), **span(2, 0, 3, "눈")}
        _, sunday = panels(forecast(wet, days={1: {"morning": "한때 눈"}}), day(0), day(1))
        self.assert_words(sunday, "새벽", "까지", "눈")

    def test_from_is_said_also_when_snow_returns_the_same_day(self):
        wet = {**span(1, 2, 3, "눈"), **span(1, 15, 16, "눈")}
        _, sunday = panels(forecast(wet, days={1: {"morning": "한때 눈", "afternoon": "한때 눈"}}), day(0), day(1))
        self.assert_words(sunday, "새벽", "부터", "눈")

    def test_snow_that_only_the_hours_show(self):
        _, sunday = panels(forecast(span(1, 1, 4, "눈")), day(0), day(1))
        self.assert_words(sunday, "새벽", "부터", "눈")
        self.assertEqual((sunday.condition.kind, card.icon_of(sunday.condition)), ("snow", "snow"))

    def test_kinds_that_differ_in_the_hours_of_a_day_that_is_dry_in_the_daily_forecast(self):
        _, sunday = panels(forecast({(1, 9): "비", (1, 10): "눈"}), day(0), day(1))
        self.assert_words(sunday, "오전", "부터", "비/눈")
        self.assertEqual(sunday.condition.kind, "sleet")

    def test_hours_alone_give_the_word_without_a_time_when_they_do_not_settle_it(self):
        returns = {**span(0, 23, 23, "눈"), **span(1, 0, 1, "눈"), **span(1, 15, 23, "눈")}
        _, sunday = panels(forecast(returns), day(0), day(1))
        self.assert_words(sunday, "", "", "눈")
        # The hourly rows end on Wednesday 0:00, in a snow that began on Tuesday.
        _, wednesday = panels(forecast({**span(3, 18, 23, "눈"), (4, 0): "눈"}), day(3), day(4))
        self.assert_words(wednesday, "", "", "눈")

    def test_daily_forecast_gives_the_words_of_a_day_that_the_hours_do_not_cover_to_its_end(self):
        # After 84 rows the last one is Wednesday 0:00, after 106 it is 22:00, and after 107 it is 23:00.
        start, end = {(4, 0): "눈"}, {**span(3, 18, 23, "눈"), **span(4, 0, 2, "눈")}
        cases = [("from", start, 84, ("오후", "", "눈")), ("from", start, 106, ("오후", "", "눈")), ("from", start, 107, ("새벽", "부터", "눈")),
                 ("until", end, 106, ("오후", "", "눈")), ("until", end, 107, ("새벽", "까지", "눈"))]
        for form, wet, rows, words in cases:
            with self.subTest(form, rows=rows):
                _, wednesday = panels(forecast(wet, days={4: {"afternoon": "눈"}}, rows=rows), day(3), day(4))
                self.assert_words(wednesday, *words)

    def test_hours_that_do_not_cover_a_dry_day_to_its_end_give_their_kind_without_a_time(self):
        view = forecast({(4, 0): "눈"})
        _, wednesday = panels(view, day(3), day(4))
        self.assert_words(wednesday, "", "", "눈")
        self.assertEqual(wednesday.condition.kind, "snow")
        self.assertEqual(headline(view, day(3), day(4)), "수요일 새벽부터 눈이 옵니다")  # the headline keeps the start that the hour shows

    def test_time_and_kind_of_a_panel_have_one_source(self):
        night = {**span(0, 23, 23, "비"), **span(1, 0, 1, "비")}
        cases = {
            "from": (span(1, 9, 10, "비"), ("오전", "부터", "비"), "일요일 오전부터 비가 옵니다"),
            "until": (night, ("새벽", "까지", "비"), "오늘 밤부터 비가 옵니다"),
            "goes on": ({**night, **span(1, 2, 23, "비")}, ("계속", "", "비"), "오늘 밤부터 비가 옵니다"),
            "no time": ({**night, **span(1, 15, 23, "비")}, ("오전", "", "눈"), "오늘 밤부터 비가 옵니다"),
        }
        for name, (wet, words, sentence) in cases.items():
            with self.subTest(name):
                view = forecast(wet, days={1: {"morning": "눈"}})
                _, sunday = panels(view, day(0), day(1))
                self.assert_words(sunday, *words)
                self.assertEqual(card.WET[sunday.condition.kind][1], sunday.word)  # the icon is of the same kind
                self.assertEqual(headline(view, day(0), day(1)), sentence)
                self.assertEqual(view.condition(view.day(day(1))).kind, "snow")  # the week block keeps the daily forecast

    def test_kind_of_a_panel_is_that_of_the_stretch_that_its_time_names(self):
        wet = {**span(1, 2, 3, "비"), **span(1, 15, 16, "눈")}
        for name, days in (("wet in the daily forecast", {1: {"afternoon": "눈"}}), ("dry in the daily forecast", {})):
            with self.subTest(name):
                _, sunday = panels(forecast(wet, days=days), day(0), day(1))
                self.assert_words(sunday, "새벽", "부터", "비")
                self.assertEqual(sunday.condition.kind, "rain")

    def test_day_that_is_dry_in_both_forecasts_shows_the_word_of_the_service(self):
        _, sunday = panels(forecast(span(2, 0, 3, "눈"), days={1: {"afternoon": "구름많음"}}), day(0), day(1))
        self.assert_words(sunday, "", "", "구름많음")
        self.assertEqual(sunday.condition.kind, "cloudy")


class DayOfDateTests(unittest.TestCase):
    def test_every_day_of_the_week_block_is_found_by_its_date(self):
        # The forecast starts on Sunday, so a day number counted from Saturday would be one off.
        view = forecast(now=(3, 0, 30))
        dates = [day(number) for number in range(1, 9)]
        self.assertEqual([view.day(date).date for date in dates], dates)


class WetKindTests(unittest.TestCase):
    def test_rows_have_one_wet_kind_or_none(self):
        view = forecast({(0, 14): "눈", (0, 15): "비", (0, 16): "소나기"})  # row 0 is 13:00
        for rows, kind in (((), None), ((0,), None), ((0, 4), None), ((1,), "snow"), ((0, 1), "snow"), ((1, 2), "sleet"),
                           ((2, 3), "rain"), ((3,), "shower")):
            with self.subTest(rows):
                self.assertEqual(view.wet_kind(rows), kind)

    def test_chart_of_today_has_the_kind_of_each_hour(self):
        # The dry hour at 15:00 is within the stretch of snow, and its point is dry all the same.
        points = card.plan(forecast({(0, 14): "눈", (0, 16): "비/눈"})).chart
        self.assertEqual([point.wet for point in points], [None, "snow", None, "sleet"] + [None] * 7)


class BarTests(unittest.TestCase):
    def test_bar_has_its_least_length_and_stays_on_its_scale(self):
        bars = {"long enough": ((40, 70), (40, 30)), "exactly the least": ((40, 56), (40, 16)), "short": ((48, 52), (42, 16)),
                "no length": ((50, 50), (42, 16)), "short at the first point": ((0, 4), (0, 16)),
                "short at the last point": ((98, 100), (84, 16)), "the whole scale": ((0, 100), (0, 100))}
        for name, (ends, bar) in bars.items():
            with self.subTest(name):
                self.assertEqual(card.at_least(*ends, 0, 100), bar)


class DaysApartTests(unittest.TestCase):
    """Saturday and Thursday are asked, and the hourly rows reach Wednesday 0:00."""

    def test_end_that_the_hours_show_is_not_continued_by_the_daily_forecast(self):
        daily = {
            "rain on the next day": {1: {"afternoon": "비"}},
            "snow up to Thursday": {number: {"morning": "눈", "afternoon": "눈"} for number in range(6)},
            "nothing later": {},
        }
        for name, days in daily.items():
            with self.subTest(name):
                view = forecast(span(0, 13, 23, "눈"), days=days)
                self.assertEqual(headline(view, day(0), day(5)), "오늘 밤까지 눈이 옵니다")

    def test_end_on_an_unasked_day_is_named(self):
        view = forecast({**span(0, 13, 23, "눈"), **span(1, 0, 8, "눈")}, days={1: {"morning": "눈", "afternoon": "눈"}})
        self.assertEqual(headline(view, day(0), day(5)), "일요일 오전까지 눈이 옵니다")

    def test_daily_forecast_continues_snow_that_reaches_the_last_hour(self):
        snow = {number: {"morning": "눈", "afternoon": "눈"} for number in range(6)}
        self.assertEqual(headline(forecast(skies="눈", days=snow), day(0), day(5)), "눈이 계속 옵니다")
        self.assertEqual(headline(forecast(skies="눈", days={4: snow[4]}), day(0), day(5)), "수요일까지 눈이 옵니다")

    def test_snow_through_the_last_asked_day_still_goes_on(self):
        view = forecast({**span(0, 13, 23, "눈"), **span(1, 0, 23, "눈")})
        self.assertEqual(headline(view, day(0), day(1)), "눈이 계속 옵니다")


class WetLastHourTests(unittest.TestCase):
    """It snows up to the last hourly row, and the daily forecast is dry on the day of that row."""

    def test_last_hour_ends_the_snow_and_not_the_day_before(self):
        snow = {**span(2, 12, 23, "눈"), **span(3, 0, 23, "눈"), (4, 0): "눈"}
        view = forecast(snow, days={2: {"afternoon": "눈"}, 3: {"morning": "눈", "afternoon": "눈"}})
        self.assertEqual(headline(view, day(3), day(4)), "수요일 새벽까지 눈이 옵니다")
        self.assertEqual([panel.word for panel in panels(view, day(3), day(4))], ["눈", "눈"])  # no panel denies the headline

    def test_last_hour_of_today_does_not_name_yesterday(self):
        view = forecast(skies="눈", now=(3, 0, 30), rows=23)  # the last row is Sunday 11:00
        self.assertEqual(headline(view, day(1), day(2)), "오늘 오전까지 눈이 옵니다")

    def test_last_hour_at_the_end_of_a_day_still_names_that_day(self):
        view = forecast(skies="눈", rows=83)  # the last row is Tuesday 23:00
        self.assertEqual(headline(view, day(3), day(4)), "화요일까지 눈이 옵니다")


class DryTailTests(unittest.TestCase):
    """It snows from Saturday on, and the hourly rows end dry, on Wednesday 0:00 unless a test says otherwise."""

    SNOW = {"morning": "눈", "afternoon": "눈"}

    def view(self, dry, days, rows=84):
        last = datetime(2027, 1, 2, 13) + timedelta(hours=rows - 1)
        tail = [last - timedelta(hours=back) for back in range(dry)]
        return forecast({(at.day - 2, at.hour): "흐림" for at in tail}, skies="눈", days=days, rows=rows)

    def test_daily_forecast_continues_snow_over_a_short_dry_tail(self):
        daily = {number: self.SNOW for number in range(6)}
        for dry in (1, 3, 5):
            with self.subTest(dry=dry):
                self.assertEqual(headline(self.view(dry, daily), week="all"), "목요일까지 눈이 옵니다")
                self.assertEqual(headline(self.view(dry, daily), day(0), day(5)), "눈이 계속 옵니다")

    def test_dry_tail_of_six_hours_ends_the_snow(self):
        daily = {number: self.SNOW for number in range(6)}
        self.assertEqual(headline(self.view(6, daily), week="all"), "화요일 저녁까지 눈이 옵니다")

    def test_half_of_the_next_hour_decides(self):
        # After 84 rows the next hour is Wednesday 1:00, and after 95 rows it is Wednesday 12:00.
        cases = [(84, "morning", "수요일까지"), (84, "afternoon", "화요일 밤까지"),
                 (95, "morning", "수요일 오전까지"), (95, "afternoon", "수요일까지")]
        for rows, half, until in cases:
            with self.subTest(rows=rows, half=half):
                self.assertEqual(headline(self.view(2, {4: {half: "눈"}}, rows), week="all"), f"{until} 눈이 옵니다")

    def test_day_after_the_asked_ones_does_not_continue_the_snow(self):
        # After 83 rows the next hour is Wednesday 0:00.
        view = self.view(2, {number: self.SNOW for number in range(6)}, rows=83)
        self.assertEqual(headline(view, day(0), day(3)), "화요일 밤까지 눈이 옵니다")
        self.assertEqual(headline(view, day(0), day(4)), "눈이 계속 옵니다")

    def test_kind_of_the_daily_forecast_counts(self):
        self.assertEqual(headline(self.view(2, {4: {"morning": "비", "afternoon": "비"}}), week="all"), "수요일까지 비나 눈이 옵니다")


class AccentTests(unittest.TestCase):
    """The time in a headline about rain or snow has the accent, and the rest of the sentence has none."""

    def test_time_has_the_accent(self):
        snow = {"morning": "눈", "afternoon": "눈"}
        two_days = {**span(1, 12, 23, "눈"), **span(2, 0, 23, "눈")}
        cases = {
            "start": (forecast(span(1, 15, 16, "눈")), (day(0), day(1)), "일요일 오후", "부터 눈이 옵니다"),
            "end in the asked days": (forecast(span(0, 13, 16, "눈")), (day(0), day(1)), "오늘 오후", "까지 눈이 옵니다"),
            "end between the asked days": (forecast(span(0, 13, 23, "눈")), (day(0), day(5)), "오늘 밤", "까지 눈이 옵니다"),
            "end in the daily forecast": (forecast(skies="눈", days={4: snow}), (day(0), day(5)), "수요일", "까지 눈이 옵니다"),
            "begun on a day that is not asked": (forecast(two_days), (day(0), day(2)), "월요일", "에 눈이 옵니다"),
        }
        for name, (view, days, when, rest) in cases.items():
            with self.subTest(name):
                self.assertEqual(card.plan(view, days).headline, [(when, True), (rest, False)])


class NumericDateTests(unittest.TestCase):
    """The week block puts the weekday before the date, and a panel puts it after."""

    def test_date_in_the_week_block_and_the_panels(self):
        week = ["토 1/2", "일 1/3", "월 1/4", "화 1/5", "수 1/6", "목 1/7", "금 1/8", "토 1/9"]
        for shape, first in (("landscape", "내일 1/3 일"), ("portrait", "내일 일")):
            with self.subTest(shape=shape):
                svg = card.draw(card.plan(forecast(), (day(1), day(3))), "명동", shape, "dark")
                texts = ["".join(node.itertext()) for node in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text")]
                self.assertEqual([text for text in texts if text in {*week, first, "1/5 화"}], [first, "1/5 화", *week])


class LargeDayTests(unittest.TestCase):
    def test_outlined_days_do_not_decide_which_day_is_large(self):
        plan = card.plan(forecast(days={1: {"high": "4"}, 2: {"high": "7"}}), [day(1)])
        for shape in card.SHAPES:
            for outlined in ([day(1)], [day(2)]):
                with self.subTest(shape=shape, outlined=outlined):
                    svg = card.draw(plan._replace(outlined=outlined), "명동", shape, "dark")
                    texts = ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text")
                    self.assertEqual(max(texts, key=lambda node: float(node.get("font-size"))).text, "4°")


class WeekEmphasisTests(unittest.TestCase):
    """Today, a wet day and an asked day stand out in the week block, in both shapes alike."""

    def test_days_that_stand_out(self):
        plan = card.plan(forecast(days={2: {"afternoon": "눈"}, 5: {"morning": "비"}}), [day(3), day(4), day(5)])
        colours = card.THEMES["dark"]
        for shape in card.SHAPES:
            with self.subTest(shape=shape):
                nodes = list(ET.fromstring(card.draw(plan, "명동", shape, "dark")))
                names = [node for node in nodes if node.tag.endswith("}text") and node.text and node.text[1:4] == " 1/"]
                self.assertEqual(len(names), 8)
                self.assertEqual([node.text for node in names if node.get("font-weight") == "800" and node.get("fill") == colours["ink"]],
                                 ["토 1/2", "월 1/4", "화 1/5", "수 1/6", "목 1/7"])
                rects = [node for node in nodes if node.tag.endswith("}rect")]
                holds = lambda box, name: all(0 < float(name.get(axis)) - float(box.get(axis)) < float(box.get(side))
                                              for axis, side in (("x", "width"), ("y", "height")))
                within = lambda paint, value: [name.text for box in rects if box.get(paint) == value for name in names if holds(box, name)]
                self.assertEqual(within("fill", colours["band"]), ["월 1/4", "목 1/7"])
                self.assertEqual(within("stroke", colours["accent"]), ["화 1/5", "수 1/6", "목 1/7"])


class NextHourTests(unittest.TestCase):
    """The hourly rows start at 13:00. From then on, the forecast still holds hours that the card leaves out."""

    def assert_today(self, view, today, two_days, *words):
        self.assertEqual(headline(view), today)
        self.assertEqual(headline(view, day(0), day(1)), two_days)
        first = panels(view, day(0), day(1))[0]
        self.assertEqual((first.when, first.particle, first.word), words)

    def test_snow_starts_after_a_dry_current_hour(self):
        self.assert_today(forecast(span(0, 14, 16, "눈"), now=(2, 13, 2)),
                          "오후 2시부터 눈이 옵니다", "오늘 오후부터 눈이 옵니다", "오후", "부터", "눈")

    def test_snow_goes_on_after_a_wet_current_hour(self):
        self.assert_today(forecast(span(0, 13, 16, "눈"), now=(2, 13, 2)),
                          "오후 4시까지 눈이 옵니다", "오늘 오후까지 눈이 옵니다", "오후", "까지", "눈")

    def test_wet_next_hour_has_begun_when_the_forecast_does_not_hold_the_current_hour(self):
        self.assert_today(forecast(span(0, 13, 16, "눈")),
                          "오후 4시까지 눈이 옵니다", "오늘 오후까지 눈이 옵니다", "오후", "까지", "눈")

    def test_wet_next_hour_more_than_one_hour_away_starts_the_snow(self):
        snow = span(0, 13, 16, "눈")
        self.assert_today(forecast(snow, now=(2, 11, 59)),
                          "오후 1시부터 눈이 옵니다", "오늘 오후부터 눈이 옵니다", "오후", "부터", "눈")
        self.assertEqual(headline(forecast(snow, now=(2, 12, 0))), "오후 4시까지 눈이 옵니다")  # exactly one hour away

    def test_short_pause_up_to_now_does_not_start_the_snow_again(self):
        again = lambda hour: headline(forecast({(0, 13): "눈", (0, hour): "눈"}, now=(2, hour - 1, 2)))
        self.assertEqual(again(19), "저녁 7시까지 눈이 옵니다")
        self.assertEqual(again(20), "저녁 8시부터 눈이 옵니다")

    def test_hour_that_is_over_does_not_make_a_dry_next_hour_wet(self):
        view = forecast({(0, 13): "눈", (0, 15): "눈"}, now=(2, 13, 2))
        self.assertEqual(headline(view), "오후 3시부터 눈이 옵니다")
        self.assertEqual([point.at.hour for point in card.plan(view).chart if point.wet], [15])


class MissingHourTests(unittest.TestCase):
    """A forecast without one of its later hours is a failed check, whatever card was asked for."""

    def without(self, *missing):
        view = forecast({**span(0, 13, 23, "눈"), **span(1, 12, 14, "눈")})
        hours = [hour for hour in view.hourly.hours if (hour.at.day - 2, hour.at.hour) not in missing]
        return card.Forecast(view.now, view.hourly._replace(hours=hours), view.daily)

    def test_gap_after_the_chart_of_today(self):
        gaps = {"half a day": [(1, hour) for hour in range(12)], "the first hour after the chart": [(1, 0)], "the last but one": [(3, 23)]}
        for name, missing in gaps.items():
            with self.subTest(name), self.assertRaisesRegex(card.NoCard, "hourly: an hour is missing between the next one and the last one"):
                self.without(*missing)

    def test_gap_within_the_chart_of_today_has_its_own_reason(self):
        with self.assertRaisesRegex(card.NoCard, "hourly: fewer than 11 consecutive hours from the next one on"):
            self.without((0, 20))

    def test_rows_that_end_early_are_no_gap(self):
        view = self.without(*((number, hour) for number in (1, 2, 3, 4) for hour in range(24)))
        self.assertEqual(len(view.hours), 11)


class ExitCodeTests(unittest.TestCase):
    """The exit codes that the help of the script names."""

    def run_card(self, *args):
        with tempfile.TemporaryDirectory() as folder, captured(card, saved, NOW) as texts:
            path = Path(folder) / "card.svg"
            try:
                code = card.main([MYEONGDONG[0], "--expect", MYEONGDONG[1], "--output", str(path), *args])
            except SystemExit as stop:
                code = stop.code
            written = path.exists()
        return (code, *texts, written)

    def test_argument_that_is_missing_or_cannot_be_read(self):
        place = ("--place", "명동")
        cases = {"--place": (), "--days": (*place, "--days", "2027-13-01"), "--shape": (*place, "--shape", "round")}
        for name, args in cases.items():
            with self.subTest(name):
                code, out, err, written = self.run_card(*args)
                self.assertEqual((code, out, written), (2, "", False))
                self.assertIn("usage: ", err)
                self.assertIn(name, err.splitlines()[-1])

    def test_failed_check(self):
        cases = {"--place": ("--place", " "), "--expect": ("--place", "명동", "--expect", " ")}
        for name, args in cases.items():
            with self.subTest(name):
                code, out, err, written = self.run_card(*args)
                self.assertEqual((code, out, err, written), (1, "", f"card.py: no card: {name} is empty\n", False))


class FullDisk(io.FileIO):
    """A file that takes the first 4 KiB, as on a disk that is then full."""

    def write(self, content):
        super().write(content[:4096])
        raise OSError(errno.ENOSPC, "No space left on device")


class FailedWriteTests(unittest.TestCase):
    """A card that cannot be written in full. An earlier file stands at the output path."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "card.svg"
        self.path.write_text("an earlier card", encoding="utf-8")

    def assert_no_card(self, reason, opened):
        with captured(card, saved, NOW) as texts, patch.object(card, "open", opened, create=True):
            code = card.main([MYEONGDONG[0], "--expect", MYEONGDONG[1], "--place", "명동", "--output", str(self.path)])
        self.assertEqual((code, *texts), (1, "", f"card.py: no card: {reason}\n"))

    def test_write_that_fails_midway_leaves_no_file(self):
        self.assert_no_card("[Errno 28] No space left on device", FullDisk)
        self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_write_that_fails_midway_behind_a_link_leaves_no_file(self):
        target = self.path.rename(self.path.with_name("target.svg"))
        self.path.symlink_to(target)
        self.assert_no_card("[Errno 28] No space left on device", FullDisk)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])  # the link, which now leads to nothing
        self.assertTrue(self.path.is_symlink())

    def test_failed_removal_does_not_hide_the_failed_write(self):
        with patch.object(Path, "unlink", side_effect=PermissionError(errno.EACCES, "Permission denied")) as unlink:
            self.assert_no_card("[Errno 28] No space left on device", FullDisk)
        unlink.assert_called_once_with()

    def test_path_that_cannot_be_opened_keeps_its_file(self):
        self.assert_no_card("[Errno 13] Permission denied", Mock(side_effect=PermissionError(errno.EACCES, "Permission denied")))
        self.assertEqual(self.path.read_text(encoding="utf-8"), "an earlier card")


if __name__ == "__main__":
    unittest.main()

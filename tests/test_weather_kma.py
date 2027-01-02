"""The commands of the national weather reader, on responses saved on 2027-01-02. No network."""

import contextlib
import io
import re
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "weather"))
import kma

SAVED = Path(__file__).parent / "fixtures" / "weather"
MYEONGDONG = ("1114055000", "서울특별시 중구 명동")
BUKMYEON = ("4794032000", "경상북도 울릉군 북면")  # the search leaves this area out, so the feed confirms it
NAMES = {"1114055000": "myeongdong", "4794032000": "bukmyeon", "명동": "myeongdong", "북면": "bukmyeon"}
NOW = datetime(2027, 1, 2, 13, 2, tzinfo=kma.KST)


def saved(path, **params):
    name = NAMES[params.get("zone") or params.get("code") or params["query"]]
    kind = {"hr1-forecast.do": "feed.xml", "digital-forecast.do": "page.html", "place-search.do": "search.json"}
    return (SAVED / f"{name}-{kind[path.rsplit('/', 1)[1]]}").read_text(encoding="utf-8")


@contextlib.contextmanager
def captured(module, get, now):
    """Answer the requests of `module` with `get` at the time `now`. After the block, the list has its output and errors."""
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    out, err = (io.TextIOWrapper(io.BytesIO(), encoding="utf-8") for _ in range(2))
    texts = []
    with (patch.object(kma, "get", get), patch.object(module, "datetime", Clock),
          contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
        yield texts
    for stream in (out, err):
        stream.flush()
        texts.append(stream.buffer.getvalue().decode("utf-8"))


def run(*args, get=saved, now=NOW):
    with captured(kma, get, now) as texts, patch.object(sys, "argv", ["kma.py", *args]):
        code = kma.main()
    return (code, *texts)


class CommandOutputTests(unittest.TestCase):
    """What other skills read from the commands stays the same, to the byte."""

    def assert_saved(self, name, *args):
        code, out, err = run(*args)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, (SAVED / name).read_text(encoding="utf-8"))

    def test_hourly(self):
        for name, (code, area) in {"myeongdong": MYEONGDONG, "bukmyeon": BUKMYEON}.items():
            with self.subTest(name):
                self.assert_saved(f"{name}-hourly.txt", "hourly", code, "--expect", area)

    def test_hourly_of_one_date(self):
        code, area = MYEONGDONG
        self.assert_saved("myeongdong-hourly-2027-01-03.txt",
                          "hourly", code, "--expect", area, "--date", "2027-01-03")

    def test_daily(self):
        for name, (code, area) in {"myeongdong": MYEONGDONG, "bukmyeon": BUKMYEON}.items():
            with self.subTest(name):
                self.assert_saved(f"{name}-daily.txt", "daily", code, "--expect", area)

    def test_find(self):
        self.assert_saved("myeongdong-find.txt", "find", "명동")


class CommandFailureTests(unittest.TestCase):
    def assert_fails(self, reason, *args, **kwargs):
        code, out, err = run(*args, **kwargs)
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, f"kma.py: {args[0]} failed: {reason}\n")

    def test_date_outside_the_feed(self):
        code, area = MYEONGDONG
        self.assert_fails("the feed has no row on 2027-01-09; its last date is 2027-01-06",
                          "hourly", code, "--expect", area, "--date", "2027-01-09")

    def test_another_area(self):
        self.assert_fails("the response is for '서울특별시 중구 명동', not '서울특별시 중구 필동'",
                          "hourly", MYEONGDONG[0], "--expect", "서울특별시 중구 필동")

    def test_old_forecast(self):
        late = datetime(2027, 1, 2, 18, 0, tzinfo=kma.KST)
        for command in ("hourly", "daily"):
            with self.subTest(command):
                self.assert_fails("the forecast was issued at 2027-01-02 11:00",
                                  command, MYEONGDONG[0], "--expect", MYEONGDONG[1], now=late)

    def test_value_that_the_feed_does_not_have(self):
        def without_wind(path, **params):
            return saved(path, **params).replace("<ws>", "<ws>-999.0</ws><old>", 1).replace("</ws>\n<wd>", "</old>\n<wd>", 1)
        self.assert_fails("a row has no ws that can be read: '-999.0'",
                          "hourly", MYEONGDONG[0], "--expect", MYEONGDONG[1], get=without_wind)

    def test_day_that_cannot_be_read(self):
        def without_low(path, **params):
            return saved(path, **params).replace('"tmnText":"-11\\u2103"', '"tmnText":"-"', 1)
        self.assert_fails("the day 2027-01-02 has no tmnText that can be read: '-'",
                          "daily", MYEONGDONG[0], "--expect", MYEONGDONG[1], get=without_low)

    def test_daily_confirms_the_area_with_the_search(self):
        def without_search(path, **params):
            if path.endswith("place-search.do"):
                raise OSError("search timed out")
            return saved(path, **params)
        self.assert_fails("search timed out", "daily", MYEONGDONG[0], "--expect", MYEONGDONG[1], get=without_search)

    def test_search_result_without_an_address(self):
        def null_address(path, **params):
            return re.sub(r'"address" ?: ?"[^"]*"', '"address":null', saved(path, **params))
        self.assert_fails("the response cannot be read (AttributeError: 'NoneType' object has no attribute 'split')",
                          "daily", MYEONGDONG[0], "--expect", MYEONGDONG[1], get=null_address)

    def test_malformed_response(self):
        self.assert_fails("the response cannot be read (ParseError: syntax error: line 1, column 0)",
                          "hourly", MYEONGDONG[0], "--expect", MYEONGDONG[1], get=lambda path, **params: "no feed")

    def test_empty_area_name(self):
        for command in ("hourly", "daily"):
            with self.subTest(command):
                self.assert_fails("--expect is empty", command, MYEONGDONG[0], "--expect", " ")


class ReaderTests(unittest.TestCase):
    def test_daily_checks_an_empty_area_name_for_every_caller(self):
        for name in ("", " "):
            for confirmed in (False, True):
                with self.subTest(name=name, confirmed=confirmed), patch.object(kma, "get", saved):
                    with self.assertRaises(kma.FAILURES) as caught:
                        kma.read_daily(MYEONGDONG[0], name, NOW, confirmed=confirmed)
                    self.assertEqual(kma.reason(caught.exception), "--expect is empty")


if __name__ == "__main__":
    unittest.main()

"""The weather card: how its words follow rain or snow through a day and past it, on fixed forecasts. No network."""

import unittest

from test_weather_card import card, day, forecast, span


def panels(view, *days):
    return card.plan(view, days).panels


class PanelWordTests(unittest.TestCase):
    def assert_words(self, panel, landscape, portrait=None):
        self.assertEqual(panel.words, {"landscape": landscape, "portrait": portrait or landscape})

    def test_until_is_not_said_when_snow_returns_the_same_day(self):
        night = {**span(0, 23, 23, "눈"), **span(1, 0, 1, "눈")}
        halves = {"both halves": ({"morning": "한때 눈", "afternoon": "눈 계속"}, "눈"), "one half": ({"afternoon": "눈 계속"}, "오후 눈")}
        for name, (given, word) in halves.items():
            with self.subTest(name):
                _, sunday = panels(forecast({**night, **span(1, 15, 23, "눈")}, days={1: given}), day(0), day(1))
                self.assert_words(sunday, word)

    def test_until_is_said_when_snow_returns_on_another_day(self):
        wet = {**span(0, 23, 23, "눈"), **span(1, 0, 1, "눈"), **span(2, 0, 3, "눈")}
        _, sunday = panels(forecast(wet, days={1: {"morning": "한때 눈"}}), day(0), day(1))
        self.assert_words(sunday, "새벽까지 눈")

    def test_from_is_said_also_when_snow_returns_the_same_day(self):
        wet = {**span(1, 2, 3, "눈"), **span(1, 15, 16, "눈")}
        _, sunday = panels(forecast(wet, days={1: {"morning": "한때 눈", "afternoon": "한때 눈"}}), day(0), day(1))
        self.assert_words(sunday, "새벽부터 눈", "새벽 눈")


if __name__ == "__main__":
    unittest.main()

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

    def test_snow_that_only_the_hours_show(self):
        _, sunday = panels(forecast(span(1, 1, 4, "눈")), day(0), day(1))
        self.assert_words(sunday, "새벽부터 눈", "새벽 눈")
        self.assertEqual((sunday.condition.kind, card.icon_of(sunday.condition)), ("snow", "snow"))

    def test_kinds_that_differ_in_the_hours_of_a_day_that_is_dry_in_the_daily_forecast(self):
        _, sunday = panels(forecast({(1, 9): "비", (1, 10): "눈"}), day(0), day(1))
        self.assert_words(sunday, "오전부터 비/눈", "오전 비/눈")
        self.assertEqual(sunday.condition.kind, "sleet")

    def test_hours_alone_give_the_word_without_a_time_when_they_do_not_settle_it(self):
        returns = {**span(0, 23, 23, "눈"), **span(1, 0, 1, "눈"), **span(1, 15, 23, "눈")}
        _, sunday = panels(forecast(returns), day(0), day(1))
        self.assert_words(sunday, "눈")
        # The hourly rows end on Wednesday 0:00, in a snow that began on Tuesday.
        _, wednesday = panels(forecast({**span(3, 18, 23, "눈"), (4, 0): "눈"}), day(3), day(4))
        self.assert_words(wednesday, "눈")

    def test_day_that_is_dry_in_both_forecasts_shows_the_word_of_the_service(self):
        _, sunday = panels(forecast(span(2, 0, 3, "눈"), days={1: {"afternoon": "구름많음"}}), day(0), day(1))
        self.assert_words(sunday, "구름많음")
        self.assertEqual(sunday.condition.kind, "cloudy")


if __name__ == "__main__":
    unittest.main()

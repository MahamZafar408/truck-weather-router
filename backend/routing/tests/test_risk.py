from django.test import SimpleTestCase

from routing.services import risk


class RiskThresholdTests(SimpleTestCase):
    def test_wind_bands(self):
        cases = {10: 0, 25: 1, 34: 1, 35: 2, 44: 2, 45: 3, 54: 3, 55: 4, 80: 4}
        for mph, expected in cases.items():
            self.assertEqual(risk.wind_level(mph), expected, mph)

    def test_rain_bands(self):
        cases = {0.05: 0, 0.10: 1, 0.25: 1, 0.30: 2, 0.50: 2, 0.75: 3, 1.0: 3, 1.2: 4}
        for val, expected in cases.items():
            self.assertEqual(risk.rain_level(val), expected, val)

    def test_snow_bands(self):
        cases = {0.2: 0, 0.5: 1, 1.0: 1, 1.5: 2, 2.0: 2, 2.5: 3, 3.0: 3, 3.5: 4}
        for val, expected in cases.items():
            self.assertEqual(risk.snow_level(val), expected, val)


class LoadRuleTests(SimpleTestCase):
    def test_55_mph_is_no_travel_for_any_load(self):
        self.assertEqual(risk.assess(55, 0, 0, 0)["level"], risk.NO_TRAVEL)

    def test_45_to_54_heavy_load_is_no_travel(self):
        self.assertEqual(risk.assess(48, 0, 0, 30_001)["level"], risk.NO_TRAVEL)
        self.assertEqual(risk.assess(48, 0, 0, 30_000)["level"], risk.SEVERE)

    def test_35_to_44_very_heavy_load_is_severe(self):
        self.assertEqual(risk.assess(40, 0, 0, 40_001)["level"], risk.SEVERE)
        self.assertEqual(risk.assess(40, 0, 0, 40_000)["level"], risk.HIGH)

    def test_overall_level_is_worst_component(self):
        result = risk.assess(10, 0.3, 2.5, 10_000)
        self.assertEqual(result["level"], risk.SEVERE)
        self.assertEqual(len(result["drivers"]), 2)

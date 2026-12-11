from django.test import SimpleTestCase

from routing.services.geo import METERS_PER_MILE
from routing.services.planner import recommend, sample_checkpoints


def fake_route(rid, severe, high, avg, hours, blocked=False):
    return {
        "id": rid,
        "metrics": {
            "severe_miles": severe,
            "high_miles": high,
            "avg_risk": avg,
            "duration_hours": hours,
            "no_travel_miles": 10 if blocked else 0,
            "blocked": blocked,
        },
    }


class RecommendTests(SimpleTestCase):
    def test_fewest_severe_miles_wins_over_speed(self):
        routes = [fake_route("a", 40, 0, 1.0, 5), fake_route("b", 0, 30, 1.2, 7)]
        self.assertEqual(recommend(routes)["route_id"], "b")

    def test_blocked_routes_are_excluded_when_alternatives_exist(self):
        routes = [fake_route("a", 0, 0, 0.1, 5, blocked=True), fake_route("b", 20, 20, 2.0, 9)]
        self.assertEqual(recommend(routes)["route_id"], "b")

    def test_time_breaks_ties(self):
        routes = [fake_route("a", 0, 0, 0.5, 8), fake_route("b", 0, 0, 0.5, 6)]
        self.assertEqual(recommend(routes)["route_id"], "b")

    def test_all_blocked_warns(self):
        routes = [fake_route("a", 0, 0, 0.1, 5, blocked=True), fake_route("b", 0, 0, 0.1, 6, blocked=True)]
        self.assertTrue(recommend(routes)["warnings"])


class SamplingTests(SimpleTestCase):
    def test_segment_miles_sum_to_route_length(self):
        coords = [(40.0, -100.0 + i * 0.01) for i in range(2000)]  # ~ 17 mi per 0.25 deg
        total_m = 0.0
        from routing.services.geo import cumulative_m

        total_m = cumulative_m(coords)[-1]
        cps, _ = sample_checkpoints(coords, total_m, 25)
        self.assertAlmostEqual(sum(c["segment_miles"] for c in cps), total_m / METERS_PER_MILE, places=3)
        self.assertEqual(cps[0]["mile"], 0)
        self.assertAlmostEqual(cps[-1]["mile"], total_m / METERS_PER_MILE, places=3)

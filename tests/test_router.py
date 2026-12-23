from dataclasses import replace
import unittest

from demo import scenarios
from router import Evidence, Grant, Lane, Request, route


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.req = Request("operator-a", "summarize", "restricted", frozenset({"read"}), 10, True)
        self.grant = Grant("operator-a", "summarize", frozenset({"restricted"}),
                          frozenset({"device"}), frozenset({"read"}),
                          frozenset({"lane-a", "lane-b"}), True)
        self.lane = Lane("lane-a", "device", frozenset({"restricted"}),
                         frozenset({"read"}), True, 5, Evidence("summarize", 3, 3))

    def check_blocked(self, **kwargs):
        lane = replace(self.lane, **kwargs)
        return route(self.req, self.grant, (lane,))

    def test_demo(self):
        outcomes = scenarios()
        self.assertEqual(outcomes["privacy_gate_overrides_quality_and_cost"].selected, "lane-b")
        self.assertEqual(outcomes["privacy_gate_overrides_quality_and_cost"].trace[0]["reason_codes"], ["inference_location"])
        self.assertNotIn("quality", outcomes["privacy_gate_overrides_quality_and_cost"].trace[0])
        self.assertEqual(outcomes["equal_quality_cheaper_lane"].selected, "lane-a")
        for case in ("revoked_grant", "no_safe_lane", "insufficient_evidence"):
            self.assertEqual(outcomes[case].status, "human_review")

    def test_missing_or_revoked_grant(self):
        for grant in (None, replace(self.grant, active=False), replace(self.grant, actor="operator-b")):
            self.assertIsNone(route(self.req, grant, (self.lane,)).selected)

    def test_no_consent(self):
        self.assertIsNone(route(replace(self.req, consent=False), self.grant, (self.lane,)).selected)

    def test_wrong_task(self):
        self.assertIsNone(route(replace(self.req, task="draft"), self.grant, (self.lane,)).selected)

    def test_unknown_data_class(self):
        self.assertIsNone(route(replace(self.req, data_class="unknown"), self.grant, (self.lane,)).selected)

    def test_not_granted(self):
        self.assertIn("lane_not_granted", self.check_blocked(id="lane-z").trace[0]["reason_codes"])

    def test_location(self):
        self.assertIsNone(self.check_blocked(inference_location="unknown").selected)
        self.assertIsNone(self.check_blocked(inference_location="approved_service").selected)

    def test_data_class(self):
        self.assertIsNone(self.check_blocked(data_classes=frozenset({"public"})).selected)

    def test_tool_authority(self):
        self.assertIsNone(route(replace(self.req, tools=frozenset({"write"})), self.grant, (self.lane,)).selected)
        self.assertIsNone(self.check_blocked(tools=frozenset()).selected)

    def test_availability(self):
        self.assertIsNone(self.check_blocked(available=False).selected)

    def test_budget(self):
        for cost in (None, -1, 11, True):
            self.assertIsNone(self.check_blocked(cost_cents=cost).selected)
        self.assertEqual(self.check_blocked(cost_cents=10).selected, "lane-a")

    def test_evidence(self):
        for evidence in (None, Evidence("other-task", 3, 3), Evidence("summarize", 2, 2),
                         Evidence("summarize", 6, 3), Evidence("summarize", -1, 3),
                         Evidence("summarize", True, 3)):
            self.assertIsNone(self.check_blocked(evidence=evidence).selected)

    def test_quality_beats_cost(self):
        better = self.lane
        lower = replace(self.lane, id="lane-b", cost_cents=1, evidence=Evidence("summarize", 2, 3))
        self.assertEqual(route(self.req, self.grant, (lower, better)).selected, "lane-a")

    def test_equal_quality_then_cost(self):
        cheap = replace(self.lane, id="lane-b", cost_cents=1, evidence=Evidence("summarize", 4, 4))
        self.assertEqual(route(self.req, self.grant, (self.lane, cheap)).selected, "lane-b")

    def test_stable_tie(self):
        second = replace(self.lane, id="lane-b")
        self.assertEqual(route(self.req, self.grant, (second, self.lane)).selected, "lane-a")

    def test_conflicting_catalog(self):
        self.assertEqual(route(self.req, self.grant, (self.lane, self.lane)).reason, "invalid_lane_catalog")

    def test_empty_catalog(self):
        self.assertEqual(route(self.req, self.grant, ()).status, "human_review")

    def test_no_score_for_hard_gate_failure(self):
        trace = self.check_blocked(available=False).trace[0]
        self.assertNotIn("quality", trace)
        self.assertNotIn("cost_cents", trace)
        self.assertFalse(trace["eligible"])


if __name__ == "__main__":
    unittest.main()

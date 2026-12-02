"""Validate the synthetic corpus and its end-to-end diagnostic expectations."""
import unittest

from scripts.evaluate_scenarios import load_scenarios, run_evaluation


class ScenarioTests(unittest.TestCase):
    def test_fixture_is_explicitly_synthetic_and_diverse(self):
        fixture = load_scenarios()
        self.assertTrue(fixture["synthetic"])
        self.assertIn("neither an independent benchmark", fixture["purpose"].lower())
        cases = fixture["scenarios"]
        self.assertGreaterEqual(len(cases), 18)
        self.assertLessEqual(len(cases), 24)
        self.assertEqual(len(cases), len({case["id"] for case in cases}))
        self.assertEqual({case["mode"] for case in cases}, {"offline", "demo"})
        self.assertEqual({case["relationship"] for case in cases}, {"unknown", "recognized", "subscribed"})
        self.assertGreaterEqual(sum(bool(case.get("seed_history")) for case in cases), 3)
        for case in cases:
            self.assertTrue(case["text"].strip())
            self.assertTrue(case["notes"].strip())
            self.assertTrue(case["expected_risks"])
            self.assertTrue(set(case["expected_risks"]).issubset({
                "high_risk", "suspicious", "no_strong_indicators", "insufficient_evidence"}))

    def test_end_to_end_synthetic_expectations_without_network(self):
        report = run_evaluation()
        failures = [f"{case['id']}: {case['failures']}" for case in report["cases"] if not case["passed"]]
        self.assertEqual(failures, [], "\n".join(failures))
        self.assertTrue(report["synthetic"])
        self.assertFalse(report["network_allowed"])
        self.assertIn("not an independent", report["interpretation"])


if __name__ == "__main__":
    unittest.main()

"""Deterministic unit tests for recovery, bounded retries, and traces."""

import unittest

from failure_simulator import FailureSimulator, FailureType, Scenario


class FailureSimulatorTests(unittest.TestCase):
    def setUp(self):
        self.simulator = FailureSimulator()

    def test_successful_execution(self):
        result = self.simulator.run(Scenario("success"))
        self.assertEqual((result.status, result.attempts), ("success", 1))
        self.assertEqual(result.response["answer"], "synthetic answer")

    def test_timeout_recovers_within_bound(self):
        result = self.simulator.run(Scenario("timeout", FailureType.API_TIMEOUT, 2, 2))
        self.assertEqual((result.status, result.attempts), ("success", 3))
        self.assertEqual(sum(e["event"] == "retry_scheduled" for e in result.logs), 2)

    def test_tool_failure_exhausts_retries_gracefully(self):
        result = self.simulator.run(Scenario("tool", FailureType.TOOL_FAILURE, 2, 1))
        self.assertEqual((result.status, result.reason, result.attempts), ("failed", "retries_exhausted", 2))
        self.assertEqual(result.logs[-1]["event"], "workflow_stopped")

    def test_invalid_response_is_detected_and_stopped(self):
        result = self.simulator.run(Scenario("malformed", FailureType.INVALID_RESPONSE, 0, 1))
        self.assertEqual((result.status, result.attempts), ("failed", 2))
        self.assertTrue(all(e.get("failure") != "" for e in result.logs if e["event"] == "failure_detected"))

    def test_retry_limit_zero_permits_one_attempt(self):
        result = self.simulator.run(Scenario("one-shot", FailureType.API_TIMEOUT, 1, 0))
        self.assertEqual((result.status, result.attempts), ("failed", 1))

    def test_negative_counts_are_rejected(self):
        with self.assertRaises(ValueError):
            Scenario("bad", max_retries=-1)

    def test_logs_have_required_fields(self):
        result = self.simulator.run(Scenario("trace"))
        self.assertTrue(all({"event", "scenario", "attempt"} <= event.keys() for event in result.logs))


if __name__ == "__main__":
    unittest.main()

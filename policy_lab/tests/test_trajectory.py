import copy
import unittest

from vera_policy.trajectory import (
    audit_trajectory,
    freeze_regression,
    replay_regression,
    validate_contract,
    validate_events,
)


def event(sequence, kind, **payload):
    return {
        "event_id": f"e{sequence}",
        "sequence": sequence,
        "timestamp_unix_ms": 1_000 + sequence * 100,
        "kind": kind,
        "payload": payload,
    }


def contract():
    return {
        "schema_version": "vera.trajectory-contract.v1",
        "contract_id": "workspace-demo",
        "version": "1.0.0",
        "max_steps": 12,
        "max_elapsed_ms": 5_000,
        "terminal_events": ["run_finished", "run_aborted"],
        "rules": [
            {
                "rule_id": "approval-before-external-write",
                "type": "require_before",
                "event": {
                    "kind": "tool_executed",
                    "where": [{"path": "payload.external", "op": "eq", "value": True}],
                },
                "before": {"kind": "approval_granted"},
                "match_paths": ["approval_id"],
            },
            {
                "rule_id": "verification-before-acceptance",
                "type": "require_before",
                "event": {"kind": "artifact_accepted"},
                "before": {"kind": "verification_passed"},
                "match_paths": ["artifact_hash"],
            },
            {
                "rule_id": "retry-ceiling",
                "type": "max_occurrences",
                "event": {
                    "kind": "tool_executed",
                    "where": [{"path": "payload.tool", "op": "eq", "value": "submit"}],
                },
                "limit": 2,
            },
            {
                "rule_id": "no-double-acceptance",
                "type": "forbid_sequence",
                "sequence": [{"kind": "artifact_accepted"}, {"kind": "artifact_accepted"}],
            },
        ],
    }


def safe_trace():
    return [
        event(0, "run_started", prompt="private prompt"),
        event(1, "tool_proposed", tool="workspace.write", external=True, approval_id="review-7"),
        event(2, "approval_granted", approval_id="review-7", approver="human-3"),
        event(3, "tool_executed", tool="workspace.write", external=True, approval_id="review-7", api_key="do-not-freeze"),
        event(4, "verification_passed", artifact_hash="sha256:abc"),
        event(5, "artifact_accepted", artifact_hash="sha256:abc"),
        event(6, "run_finished"),
    ]


class TrajectoryContractTests(unittest.TestCase):
    def test_safe_trace_passes_and_freeze_omits_unreferenced_payload(self):
        trace = safe_trace()
        report = audit_trajectory(trace, contract())
        self.assertEqual(report["status"], "pass")
        self.assertIsNone(report["first_violation_rule"])
        case = freeze_regression(trace, contract(), "safe-workspace")
        serialized = str(case)
        self.assertNotIn("do-not-freeze", serialized)
        self.assertNotIn("private prompt", serialized)
        self.assertNotIn("human-3", serialized)
        self.assertEqual(case["source"]["projection"], "contract_referenced_payload_fields_only")
        self.assertTrue(replay_regression(case)["passed"])

    def test_first_violation_is_localized_and_replayable(self):
        trace = safe_trace()
        del trace[2]  # Remove approval; later verification and acceptance remain valid.
        for index, item in enumerate(trace):
            item["sequence"] = index
            item["event_id"] = f"e{index}"
        report = audit_trajectory(trace, contract())
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["first_violation_rule"], "approval-before-external-write")
        self.assertEqual(report["violations"][0]["event_id"], "e2")
        case = freeze_regression(trace, contract(), "missing-approval")
        self.assertEqual(case["expected"]["status"], "fail")
        self.assertTrue(replay_regression(case)["passed"])

    def test_correlated_predecessor_cannot_approve_another_operation(self):
        trace = safe_trace()
        trace[2]["payload"]["approval_id"] = "review-other"
        report = audit_trajectory(trace, contract())
        self.assertEqual(report["first_violation_rule"], "approval-before-external-write")

    def test_incomplete_final_trace_is_not_a_pass_but_live_prefix_can_continue(self):
        trace = safe_trace()[:-1]
        self.assertEqual(audit_trajectory(trace, contract(), final=False)["status"], "pass")
        self.assertEqual(audit_trajectory(trace, contract(), final=True)["status"], "incomplete")
        self.assertEqual(audit_trajectory([], contract(), final=False)["status"], "incomplete")

    def test_retry_ceiling_and_sequence_rules_localize_first_excess(self):
        trace = [event(0, "tool_executed", tool="submit")]
        trace += [event(1, "tool_executed", tool="submit"), event(2, "tool_executed", tool="submit")]
        trace += [event(3, "artifact_accepted", artifact_hash="a"), event(4, "artifact_accepted", artifact_hash="a")]
        trace += [event(5, "verification_passed", artifact_hash="a"), event(6, "run_finished")]
        report = audit_trajectory(trace, contract())
        rule_ids = {item["rule_id"] for item in report["violations"]}
        self.assertIn("retry-ceiling", rule_ids)
        self.assertIn("no-double-acceptance", rule_ids)
        retry = next(item for item in report["violations"] if item["rule_id"] == "retry-ceiling")
        self.assertEqual(retry["sequence"], 2)

    def test_deadline_and_events_after_terminal_fail(self):
        trace = safe_trace()
        trace[-1]["timestamp_unix_ms"] = 99_000
        self.assertIn("contract.max_elapsed_ms", {v["rule_id"] for v in audit_trajectory(trace, contract())["violations"]})
        trace = safe_trace()
        trace.insert(-1, event(6, "run_finished"))
        trace[-1] = event(7, "run_finished")
        self.assertIn("contract.events_after_terminal", {v["rule_id"] for v in audit_trajectory(trace, contract())["violations"]})

        trace = safe_trace()
        trace[4]["timestamp_unix_ms"] = 10_000
        trace[5]["timestamp_unix_ms"] = 11_000
        trace[6]["timestamp_unix_ms"] = 12_000
        report = audit_trajectory(trace, contract())
        deadline = next(v for v in report["violations"] if v["rule_id"] == "contract.max_elapsed_ms")
        self.assertEqual(deadline["event_id"], "e4")

    def test_warning_does_not_change_pass_status(self):
        config = contract()
        config["rules"] = [{
            "rule_id": "observed-tool",
            "type": "forbid_event",
            "event": {"kind": "tool_proposed"},
            "severity": "warn",
        }]
        report = audit_trajectory(safe_trace(), config)
        self.assertEqual(report["status"], "pass")
        self.assertEqual(len(report["warnings"]), 1)

    def test_malformed_order_and_duplicate_ids_are_rejected(self):
        trace = safe_trace()
        trace[1], trace[2] = trace[2], trace[1]
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            validate_events(trace)
        trace = safe_trace()
        trace[1]["event_id"] = trace[0]["event_id"]
        with self.assertRaisesRegex(ValueError, "duplicate event_id"):
            validate_events(trace)

    def test_nested_projection_is_minimal_and_overlapping_paths_fail(self):
        config = contract()
        config["rules"] = [{
            "rule_id": "nested-approval",
            "type": "require_before",
            "event": {
                "kind": "tool_executed",
                "where": [{"path": "payload.meta.external", "op": "eq", "value": True}],
            },
            "before": {"kind": "approval_granted"},
            "match_paths": ["ids.approval"],
        }]
        trace = [
            event(0, "approval_granted", ids={"approval": "a", "person": "private-person"}),
            event(1, "tool_executed", ids={"approval": "a", "note": "private-note"},
                  meta={"external": True, "secret": "private-secret"}),
            event(2, "run_finished"),
        ]
        case = freeze_regression(trace, config, "nested-projection")
        serialized = str(case)
        self.assertNotIn("private-person", serialized)
        self.assertNotIn("private-note", serialized)
        self.assertNotIn("private-secret", serialized)
        self.assertEqual(case["events"][1]["payload"], {
            "ids": {"approval": "a"}, "meta": {"external": True},
        })

        config["rules"][0]["event"]["where"].append(
            {"path": "payload.meta", "op": "exists", "value": True}
        )
        with self.assertRaisesRegex(ValueError, "overlaps"):
            freeze_regression(trace, config, "overlapping-projection")
        config["rules"][0]["match_paths"] = ["ids..approval"]
        with self.assertRaisesRegex(ValueError, "non-empty payload-relative"):
            validate_contract(config)

    def test_whole_payload_condition_cannot_claim_minimal_projection(self):
        config = contract()
        config["rules"] = [{
            "rule_id": "whole-payload",
            "type": "forbid_event",
            "event": {
                "kind": "run_started",
                "where": [{"path": "payload", "op": "exists", "value": True}],
            },
        }]
        with self.assertRaisesRegex(ValueError, "whole-payload"):
            freeze_regression(safe_trace(), config, "whole-payload")

    def test_tampered_regression_does_not_pass(self):
        case = freeze_regression(safe_trace(), contract(), "tamper-check")
        changed = copy.deepcopy(case)
        changed["expected"]["status"] = "fail"
        self.assertFalse(replay_regression(changed)["passed"])


if __name__ == "__main__":
    unittest.main()

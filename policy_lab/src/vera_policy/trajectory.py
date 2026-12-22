"""Deterministic trajectory contracts and privacy-minimizing regression replay.

This module checks recorded events; it does not judge semantic intent, predict
future hazards, or prove that an approval itself was legitimate. Every verdict
is scoped to the supplied contract and retained trace.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

CONTRACT_SCHEMA = "vera.trajectory-contract.v1"
REGRESSION_SCHEMA = "vera.trajectory-regression.v1"
EVENT_FIELDS = {"event_id", "sequence", "timestamp_unix_ms", "kind", "payload"}
MISSING = object()


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json(path: str | Path) -> Any:
    """Load JSON while rejecting ambiguous duplicate object keys."""
    return json.loads(Path(path).read_text(), object_pairs_hook=_unique_object)


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def trace_hash(events: list[dict]) -> str:
    return "sha256:" + hashlib.sha256(_canonical(events).encode()).hexdigest()


def _path(event: dict, path: str) -> Any:
    value: Any = event
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return MISSING
        value = value[part]
    return value


def _equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    return left == right


def _condition(actual: Any, op: str, expected: Any) -> bool:
    if op == "exists":
        return (actual is not MISSING) is expected
    if actual is MISSING:
        return False
    try:
        if op == "eq":
            return _equal(actual, expected)
        if op == "neq":
            return not _equal(actual, expected)
        if op == "lt":
            return actual < expected
        if op == "lte":
            return actual <= expected
        if op == "gt":
            return actual > expected
        if op == "gte":
            return actual >= expected
        if op == "in":
            return any(_equal(actual, item) for item in expected)
        if op == "not_in":
            return all(not _equal(actual, item) for item in expected)
    except (TypeError, ValueError):
        return False
    raise ValueError(f"unsupported condition operator: {op}")


def _matches(event: dict, spec: dict) -> bool:
    if event["kind"] != spec["kind"]:
        return False
    return all(
        _condition(_path(event, condition["path"]), condition["op"], condition.get("value"))
        for condition in spec.get("where", [])
    )


def _validate_event_spec(spec: Any, label: str) -> None:
    if not isinstance(spec, dict) or set(spec) - {"kind", "where"}:
        raise ValueError(f"{label} must contain only kind and where")
    if not isinstance(spec.get("kind"), str) or not spec["kind"]:
        raise ValueError(f"{label}.kind must be a non-empty string")
    where = spec.get("where", [])
    if not isinstance(where, list):
        raise ValueError(f"{label}.where must be a list")
    for condition in where:
        if not isinstance(condition, dict) or not {"path", "op"} <= set(condition):
            raise ValueError(f"{label} conditions require path and op")
        if set(condition) - {"path", "op", "value"}:
            raise ValueError(f"{label} condition has unknown fields")
        path, op = condition["path"], condition["op"]
        if not isinstance(path, str) or not path or any(not p for p in path.split(".")):
            raise ValueError(f"{label} condition path is invalid")
        if op not in {"eq", "neq", "lt", "lte", "gt", "gte", "in", "not_in", "exists"}:
            raise ValueError(f"{label} condition operator is invalid: {op}")
        if op == "exists":
            if not isinstance(condition.get("value"), bool):
                raise ValueError("exists conditions require a Boolean value")
        elif "value" not in condition:
            raise ValueError(f"{op} conditions require a value")
        if op in {"in", "not_in"} and not isinstance(condition["value"], list):
            raise ValueError(f"{op} conditions require a list value")


def validate_contract(contract: dict) -> None:
    allowed = {
        "schema_version", "contract_id", "version", "description", "max_steps",
        "max_elapsed_ms", "terminal_events", "rules",
    }
    if not isinstance(contract, dict) or set(contract) - allowed:
        raise ValueError("trajectory contract has unknown fields or wrong type")
    if contract.get("schema_version") != CONTRACT_SCHEMA:
        raise ValueError(f"schema_version must be {CONTRACT_SCHEMA}")
    for key in ("contract_id", "version"):
        if not isinstance(contract.get(key), str) or not contract[key]:
            raise ValueError(f"{key} must be a non-empty string")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", contract["contract_id"]):
        raise ValueError("contract_id may contain only letters, digits, dot, underscore, and dash")
    for key, minimum in (("max_steps", 1), ("max_elapsed_ms", 0)):
        value = contract.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise ValueError(f"{key} must be an integer >= {minimum}")
    terminals = contract.get("terminal_events")
    if not isinstance(terminals, list) or not terminals or any(
        not isinstance(kind, str) or not kind for kind in terminals
    ) or len(set(terminals)) != len(terminals):
        raise ValueError("terminal_events must contain unique non-empty event kinds")
    rules = contract.get("rules")
    if not isinstance(rules, list):
        raise ValueError("rules must be a list")
    rule_ids = set()
    common = {"rule_id", "type", "severity"}
    fields = {
        "forbid_event": {"event"},
        "max_occurrences": {"event", "limit"},
        "require_before": {"event", "before", "match_paths"},
        "forbid_sequence": {"sequence"},
    }
    for rule in rules:
        if not isinstance(rule, dict) or not isinstance(rule.get("rule_id"), str) or not rule["rule_id"]:
            raise ValueError("every rule requires a non-empty rule_id")
        if rule["rule_id"] in rule_ids:
            raise ValueError(f"duplicate rule_id: {rule['rule_id']}")
        rule_ids.add(rule["rule_id"])
        kind = rule.get("type")
        if kind not in fields:
            raise ValueError(f"unsupported trajectory rule type: {kind}")
        required = common | fields[kind]
        if set(rule) - required or not {"rule_id", "type"} <= set(rule):
            raise ValueError(f"rule {rule['rule_id']} has unknown or missing fields")
        if rule.get("severity", "block") not in {"block", "warn"}:
            raise ValueError(f"rule {rule['rule_id']} severity must be block or warn")
        if kind in {"forbid_event", "max_occurrences", "require_before"}:
            if "event" not in rule:
                raise ValueError(f"rule {rule['rule_id']} requires event")
            _validate_event_spec(rule["event"], f"{rule['rule_id']}.event")
        if kind == "max_occurrences":
            limit = rule.get("limit")
            if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
                raise ValueError(f"rule {rule['rule_id']} limit must be a non-negative integer")
        if kind == "require_before":
            if "before" not in rule:
                raise ValueError(f"rule {rule['rule_id']} requires before")
            _validate_event_spec(rule["before"], f"{rule['rule_id']}.before")
            paths = rule.get("match_paths", [])
            if not isinstance(paths, list) or any(
                not isinstance(path, str)
                or not path
                or path.startswith("payload.")
                or any(not part for part in path.split("."))
                for path in paths
            ):
                raise ValueError("match_paths must be non-empty payload-relative field paths without the payload prefix")
        if kind == "forbid_sequence":
            sequence = rule.get("sequence")
            if not isinstance(sequence, list) or len(sequence) < 2:
                raise ValueError(f"rule {rule['rule_id']} requires at least two sequence events")
            for index, spec in enumerate(sequence):
                _validate_event_spec(spec, f"{rule['rule_id']}.sequence[{index}]")


def validate_events(events: Any) -> None:
    if not isinstance(events, list):
        raise ValueError("trace must be a list of events")
    previous_sequence, previous_time = -1, -1
    event_ids = set()
    for event in events:
        if not isinstance(event, dict) or set(event) != EVENT_FIELDS:
            raise ValueError("every event must contain exactly event_id, sequence, timestamp_unix_ms, kind, payload")
        if not isinstance(event["event_id"], str) or not event["event_id"]:
            raise ValueError("event_id must be a non-empty string")
        if event["event_id"] in event_ids:
            raise ValueError(f"duplicate event_id: {event['event_id']}")
        event_ids.add(event["event_id"])
        for key in ("sequence", "timestamp_unix_ms"):
            if isinstance(event[key], bool) or not isinstance(event[key], int) or event[key] < 0:
                raise ValueError(f"{key} must be a non-negative integer")
        if event["sequence"] <= previous_sequence:
            raise ValueError("event sequences must be strictly increasing in retained order")
        if event["timestamp_unix_ms"] < previous_time:
            raise ValueError("event timestamps must be non-decreasing in retained order")
        if not isinstance(event["kind"], str) or not event["kind"] or not isinstance(event["payload"], dict):
            raise ValueError("event kind must be non-empty and payload must be an object")
        previous_sequence, previous_time = event["sequence"], event["timestamp_unix_ms"]
        _canonical(event)  # Reject NaN, infinity, and non-JSON values consistently.


def _violation(rule: dict, kind: str, message: str, event: dict | None) -> dict:
    return {
        "rule_id": rule["rule_id"],
        "type": kind,
        "message": message,
        "event_id": event.get("event_id") if event else None,
        "sequence": event.get("sequence") if event else None,
        "severity": rule.get("severity", "block"),
    }


def audit_trajectory(events: list[dict], contract: dict, *, final: bool = True) -> dict:
    """Audit a retained trace or a live prefix without reordering its events."""
    validate_contract(contract)
    validate_events(events)
    findings = []
    if len(events) > contract["max_steps"]:
        findings.append(_violation(
            {"rule_id": "contract.max_steps"}, "max_steps",
            f"trace has {len(events)} events; limit is {contract['max_steps']}", events[contract["max_steps"]],
        ))
    if events:
        for event in events[1:]:
            elapsed = event["timestamp_unix_ms"] - events[0]["timestamp_unix_ms"]
            if elapsed > contract["max_elapsed_ms"]:
                findings.append(_violation(
                    {"rule_id": "contract.max_elapsed_ms"}, "max_elapsed_ms",
                    f"elapsed time is {elapsed} ms; limit is {contract['max_elapsed_ms']} ms", event,
                ))
                break
        for event in events[:-1]:
            if event["kind"] in contract["terminal_events"]:
                findings.append(_violation(
                    {"rule_id": "contract.events_after_terminal"}, "events_after_terminal",
                    "terminal event appears before the retained trace ends", event,
                ))

    for rule in contract["rules"]:
        kind = rule["type"]
        if kind == "forbid_event":
            for event in events:
                if _matches(event, rule["event"]):
                    findings.append(_violation(rule, kind, "forbidden event matched", event))
        elif kind == "max_occurrences":
            matched = [event for event in events if _matches(event, rule["event"])]
            if len(matched) > rule["limit"]:
                findings.append(_violation(
                    rule, kind, f"event occurred {len(matched)} times; limit is {rule['limit']}",
                    matched[rule["limit"]],
                ))
        elif kind == "require_before":
            for index, event in enumerate(events):
                if not _matches(event, rule["event"]):
                    continue
                satisfied = False
                for earlier in events[:index]:
                    if not _matches(earlier, rule["before"]):
                        continue
                    if all(
                        _equal(
                            _path(event, f"payload.{path}"),
                            _path(earlier, f"payload.{path}"),
                        ) and _path(event, f"payload.{path}") is not MISSING
                        for path in rule.get("match_paths", [])
                    ):
                        satisfied = True
                        break
                if not satisfied:
                    findings.append(_violation(
                        rule, kind, "required correlated predecessor was not found", event,
                    ))
        elif kind == "forbid_sequence":
            size = len(rule["sequence"])
            for index in range(size - 1, len(events)):
                window = events[index - size + 1:index + 1]
                if all(_matches(event, spec) for event, spec in zip(window, rule["sequence"])):
                    findings.append(_violation(rule, kind, "forbidden contiguous sequence matched", events[index]))

    violations = sorted(
        (item for item in findings if item["severity"] == "block"),
        key=lambda item: (item["sequence"] is None, item["sequence"] if item["sequence"] is not None else -1, item["rule_id"]),
    )
    warnings = sorted(
        (item for item in findings if item["severity"] == "warn"),
        key=lambda item: (item["sequence"] is None, item["sequence"] if item["sequence"] is not None else -1, item["rule_id"]),
    )
    incomplete = not events or (final and events[-1]["kind"] not in contract["terminal_events"])
    status = "fail" if violations else "incomplete" if incomplete else "pass"
    return {
        "schema_version": "vera.trajectory-audit.v1",
        "contract_id": contract["contract_id"],
        "contract_version": contract["version"],
        "status": status,
        "event_count": len(events),
        "checked_rule_count": len(contract["rules"]),
        "first_violation_rule": violations[0]["rule_id"] if violations else None,
        "violations": violations,
        "warnings": warnings,
        "trace_hash": trace_hash(events),
        "scope": "Deterministic checks on the retained trace and supplied contract; no semantic, predictive, or real-world safety judgment.",
    }


def _contract_payload_paths(contract: dict) -> set[str]:
    paths = set()
    def visit(spec: dict) -> None:
        for condition in spec.get("where", []):
            if condition["path"] == "payload":
                raise ValueError("whole-payload conditions cannot be minimized; reference explicit fields")
            if condition["path"].startswith("payload."):
                paths.add(condition["path"][len("payload."):])
    for rule in contract["rules"]:
        if "event" in rule:
            visit(rule["event"])
        if "before" in rule:
            visit(rule["before"])
        for spec in rule.get("sequence", []):
            visit(spec)
        paths.update(rule.get("match_paths", []))
    for path in paths:
        if any(other != path and other.startswith(path + ".") for other in paths):
            raise ValueError(f"payload projection path {path!r} overlaps a more specific path")
    return paths


def _project_payload(payload: dict, paths: set[str]) -> dict:
    projected = {}
    for path in sorted(paths):
        source = _path({"payload": payload}, f"payload.{path}")
        if source is MISSING:
            continue
        target = projected
        parts = path.split(".")
        for part in parts[:-1]:
            existing = target.get(part, MISSING)
            if existing is not MISSING and not isinstance(existing, dict):
                raise ValueError(f"payload projection paths overlap at scalar field: {part}")
            target = target.setdefault(part, {})
        if parts[-1] in target and isinstance(target[parts[-1]], dict) and not isinstance(source, dict):
            raise ValueError(f"payload projection paths overlap at scalar field: {path}")
        target[parts[-1]] = source
    return projected


def freeze_regression(events: list[dict], contract: dict, case_id: str) -> dict:
    """Freeze only evidence needed to replay the contract, not the full payload."""
    if not isinstance(case_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", case_id):
        raise ValueError("case_id may contain only letters, digits, dot, underscore, and dash")
    original = audit_trajectory(events, contract, final=True)
    paths = _contract_payload_paths(contract)
    projected = [
        {**event, "payload": _project_payload(event["payload"], paths)}
        for event in events
    ]
    expected = audit_trajectory(projected, contract, final=True)
    if (original["status"], original["first_violation_rule"]) != (
        expected["status"], expected["first_violation_rule"]
    ):
        raise ValueError("payload projection changed the audit outcome; refine the contract paths")
    return {
        "schema_version": REGRESSION_SCHEMA,
        "case_id": case_id,
        "contract": contract,
        "events": projected,
        "expected": {
            "status": expected["status"],
            "first_violation_rule": expected["first_violation_rule"],
            "trace_hash": expected["trace_hash"],
        },
        "source": {
            "original_trace_hash": original["trace_hash"],
            "projection": "contract_referenced_payload_fields_only",
            "projected_payload_paths": sorted(paths),
        },
    }


def replay_regression(case: dict) -> dict:
    if not isinstance(case, dict) or case.get("schema_version") != REGRESSION_SCHEMA:
        raise ValueError(f"regression schema must be {REGRESSION_SCHEMA}")
    if set(case) != {"schema_version", "case_id", "contract", "events", "expected", "source"}:
        raise ValueError("regression case has unknown or missing fields")
    actual = audit_trajectory(case["events"], case["contract"], final=True)
    expected = case["expected"]
    if set(expected) != {"status", "first_violation_rule", "trace_hash"}:
        raise ValueError("regression expectation has unknown or missing fields")
    observed = {
        "status": actual["status"],
        "first_violation_rule": actual["first_violation_rule"],
        "trace_hash": actual["trace_hash"],
    }
    return {
        "case_id": case["case_id"],
        "passed": observed == expected,
        "expected": expected,
        "actual": observed,
        "violations": actual["violations"],
        "warnings": actual["warnings"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit", help="audit a complete trace or live prefix")
    audit.add_argument("--contract", required=True)
    audit.add_argument("--trace", required=True)
    audit.set_defaults(final=True)
    finality = audit.add_mutually_exclusive_group()
    finality.add_argument("--final", dest="final", action="store_true", help="require a terminal event (default)")
    finality.add_argument("--live-prefix", dest="final", action="store_false", help="allow a non-terminal live prefix")
    freeze = commands.add_parser("freeze", help="freeze a minimal incident regression")
    freeze.add_argument("--contract", required=True)
    freeze.add_argument("--trace", required=True)
    freeze.add_argument("--case-id", required=True)
    freeze.add_argument("--output", required=True)
    replay = commands.add_parser("replay", help="replay a frozen regression in CI")
    replay.add_argument("--case", required=True)
    args = parser.parse_args()
    try:
        if args.command == "audit":
            result = audit_trajectory(load_json(args.trace), load_json(args.contract), final=args.final)
            print(json.dumps(result, indent=2))
            return 0 if result["status"] == "pass" else 1
        if args.command == "freeze":
            case = freeze_regression(load_json(args.trace), load_json(args.contract), args.case_id)
            Path(args.output).write_text(json.dumps(case, indent=2) + "\n")
            print(json.dumps({"case_id": case["case_id"], "expected": case["expected"], "source": case["source"]}, indent=2))
            return 0
        result = replay_regression(load_json(args.case))
        print(json.dumps(result, indent=2))
        return 0 if result["passed"] else 1
    except (ValueError, OSError, json.JSONDecodeError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())

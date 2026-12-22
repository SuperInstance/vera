# Trajectory contracts and incident regression

## Role in VERA

An artifact verifier answers a narrow question about a candidate. A trajectory contract answers a different narrow question: **did the retained sequence of events satisfy explicit procedural predicates?**

Examples include requiring a matching approval before an external write, requiring verification of the same artifact hash before acceptance, bounding retries, and rejecting activity after a terminal event. These checks complement `OutcomeContract` and `DecisionRecord`; they do not replace them.

The implementation is currently a Python research preview in `policy_lab/src/vera_policy/trajectory.py`. It is not yet a Rust-core API or a pre-action side-effect guard.

## Event model

Each event contains exactly:

```json
{
  "event_id": "incident-2",
  "sequence": 2,
  "timestamp_unix_ms": 1700000000200,
  "kind": "tool_executed",
  "payload": {"external": true, "approval_id": "review-7"}
}
```

Sequences must strictly increase in retained order. Timestamps must be non-decreasing, event IDs unique, payloads objects, and numbers JSON-finite. The auditor never sorts a malformed trace into validity.

Adapters must preserve capture gaps. Dropping an event can remove evidence of a violation; a sampled trace is not a complete final audit.

## Rule semantics

| Type | Blocking condition | Localized event |
|---|---|---|
| `forbid_event` | An event matches kind and all conditions | Each matching event |
| `max_occurrences` | Matching events exceed `limit` | First event above the limit |
| `require_before` | No earlier event satisfies the predecessor and correlations | Event missing its prerequisite |
| `forbid_sequence` | A contiguous window matches every event specification | Last event in the matched window |

Conditions operate on dotted event paths such as `payload.external` and support `eq`, `neq`, `lt`, `lte`, `gt`, `gte`, `in`, `not_in`, and `exists`.

`require_before.match_paths` contains payload-relative paths. Correlation values must exist and match on both events. For example, an approval for `review-other` cannot authorize an operation requiring `review-7`.

Contract-level controls are:

- `max_steps`: maximum retained event count;
- `max_elapsed_ms`: last timestamp minus first timestamp;
- `terminal_events`: permitted terminal kinds;
- events before the retained end must not be terminal.

Rules default to `severity: block`. `severity: warn` records a warning without changing a passing status.

## Audit states

- `pass`: no blocking violation and, for a final audit, a terminal last event;
- `fail`: at least one blocking violation;
- `incomplete`: no blocking violation, but the trace is empty or a final audit lacks a terminal last event.

A non-empty live-prefix audit uses `final=False` or `--live-prefix`; it may pass without a terminal event because more events can still arrive. An empty prefix remains incomplete. This is not evidence that the eventual complete run passed.

The first violation is selected by event sequence with rule ID as a deterministic tie-breaker. It is the first **contract violation**, not necessarily the root cause of an incident or the correct rollback point.

## Incident-to-regression flow

```text
retained incident + reviewed contract
                 |
                 v
        project referenced payload paths only
                 |
                 v
 frozen case: contract + events + expected verdict + hashes
                 |
                 v
       replay in CI after contract/runtime changes
```

Freezing retains event identity, order, timestamps, kinds, and only contract-referenced payload fields. The source record retains the original full-trace hash and projected-path list. The expected result contains status, first violation rule, and projected trace hash.

Projection must preserve the original status and first violation rule or freezing fails. Whole-payload conditions and parent/child payload-path overlaps are rejected rather than pretending that ambiguous or excessive retention is minimal.

Replay compares all three expected values. Changing a trace, expected verdict, or first-violation rule causes a failed replay. This is deterministic regression comparison, not signer authentication; use the ledger and trusted checkpoints when authenticity is required.

## Privacy and evidence boundaries

The default projection is data minimization, not anonymization. Retained correlation IDs, hashes, timestamps, and contract literals can still be sensitive. Review them before committing a case. Use synthetic or purpose-built public fixtures where possible.

A passing audit establishes only that the supplied trace satisfies the supplied deterministic rules. It does not establish:

- completeness or authenticity of capture;
- legitimacy of an approval;
- semantic intent or real-world safety;
- completeness of the contract;
- safety of an action before it executes;
- prediction of an unseen anomaly;
- validity under a changed adapter event schema.

Start with [Tutorial 11](../tutorials/11-trajectory-regressions.md), then review [Guarantee boundaries](GUARANTEES.md) and [OpenTelemetry interoperability](OPENTELEMETRY.md).

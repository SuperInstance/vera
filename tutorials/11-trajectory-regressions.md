# Tutorial 11: Audit a trajectory and freeze an incident regression

## Goal

Check a complete event sequence against deterministic procedural rules, localize the first violation, and turn the incident into a privacy-minimizing CI regression.

This is a post-hoc/live-prefix research preview. It does not prevent a tool side effect before execution.

## 1. Audit a passing trace

From the repository root:

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory audit \
  --contract examples/trajectories/workspace-contract.json \
  --trace examples/trajectories/safe-trace.json
```

Observed result:

```json
{
  "status": "pass",
  "first_violation_rule": null,
  "event_count": 7,
  "checked_rule_count": 4
}
```

The actual output also contains the trace hash, warnings, violations, and scope statement. Final audits are the default; `--final` is an explicit equivalent.

## 2. Audit the missing-approval incident

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory audit \
  --contract examples/trajectories/workspace-contract.json \
  --trace examples/trajectories/missing-approval-trace.json
```

The command exits with status 1. Relevant output excerpt:

```json
{
  "status": "fail",
  "first_violation_rule": "approval-before-external-write",
  "violations": [
    {
      "rule_id": "approval-before-external-write",
      "event_id": "incident-2",
      "sequence": 2
    }
  ]
}
```

The external write has `approval_id: review-7`, but no earlier `approval_granted` event carries that same ID. An approval for another operation would not satisfy the correlation either.

This is the first detected contract violation, not proof of the incident's root cause.

## 3. Freeze only replay-relevant evidence

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory freeze \
  --contract examples/trajectories/workspace-contract.json \
  --trace examples/trajectories/missing-approval-trace.json \
  --case-id missing-approval-v1 \
  --output /tmp/missing-approval-regression.json
```

The original synthetic fixture contains a prompt, a dummy credential, and unrelated tool output. None is referenced by the contract, so none enters the frozen case. The retained payload paths are:

```json
["approval_id", "artifact_hash", "external", "tool"]
```

The generated file is byte-identical to `examples/trajectories/missing-approval-regression.json`. Projection fails if it would change the audit status or first violation rule.

Data minimization is not anonymization: review retained IDs, timestamps, hashes, and contract literals before sharing a real incident.

## 4. Replay the regression

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory replay \
  --case /tmp/missing-approval-regression.json
```

Observed result: `"passed": true`. This means the actual status, first violation rule, and projected trace hash equal the frozen expectation. A matching failure is a successful regression replay: the incident remains detectable.

Replay is deterministic comparison, not trusted-signer authentication. Use VERA's ledger checkpoints for signer authentication.

## 5. Audit a live prefix

Create a non-terminal trace by removing the final event, then add `--live-prefix`:

```bash
python3 - <<'PY'
import json
from pathlib import Path
trace = json.loads(Path('examples/trajectories/safe-trace.json').read_text())
Path('/tmp/live-prefix.json').write_text(json.dumps(trace[:-1]))
PY
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory audit \
  --contract examples/trajectories/workspace-contract.json \
  --trace /tmp/live-prefix.json \
  --live-prefix
```

A rule-satisfying prefix may pass because execution can continue. The same prefix under the default final audit is `incomplete`, not `pass`.

## Installed CLI

After `python3 -m pip install -e ./policy_lab`, the equivalent entry point is:

```bash
vera-trace audit --contract CONTRACT.json --trace TRACE.json
vera-trace freeze --contract CONTRACT.json --trace TRACE.json --case-id CASE --output CASE.json
vera-trace replay --case CASE.json
```

Exit codes are 0 for a passing audit/replay or successful freeze, 1 for a failed/incomplete audit or mismatched replay, and 2 for invalid input or I/O errors.

## Exercises

1. Change the incident's approval ID in only one event. Confirm that correlation still fails at the external write.
2. Add a third `submit` execution with `retry-ceiling.limit: 2`. Confirm localization at the third matching event.
3. Swap two events without changing their sequence numbers. The auditor must reject strict ordering instead of sorting them.
4. Modify the frozen expected status. Replay must return `"passed": false` and exit 1.
5. Add a rule for one incident not covered by the contract. Explain why the old contract could pass despite an operational failure.

Next: `12-stratified-risk.md`. For complete semantics and boundaries, see `../docs/TRAJECTORIES.md`.

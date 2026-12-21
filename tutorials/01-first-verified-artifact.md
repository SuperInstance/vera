# Tutorial 01: Produce and inspect a scoped artifact

## Goal

Run one complete VERA decision: contract creation, plan selection, untrusted generation, deterministic verification, assurance evaluation, ledger append, and checkpoint creation.

## Run

Use a temporary location so repeated experiments do not modify your working directory:

```bash
mkdir -p /tmp/vera-tutorial-01
cargo run -p vera-cli -- demo \
  --ledger /tmp/vera-tutorial-01/ledger.jsonl \
  --checkpoint /tmp/vera-tutorial-01/checkpoint.json
```

Observed behavior:

- `accepted` is `true`.
- `decision_replay` is `local-mock`.
- The output includes an entry hash and a demonstration public key.
- The candidate is `{"answer":"verified-demo","value":42}`.

## What each component did

1. **OutcomeContract** named the goal, mandatory check, risk class, resource budgets, cloud policy, capsule identity, and fallback.
2. **Policy engine** found one feasible local plan and assigned it probability 1.0.
3. **Mock generator** proposed a JSON artifact. The generator is not trusted merely because it is local.
4. **ExactJsonVerifier** compared the candidate with one expected JSON value.
5. **AssuranceReport** accepted the artifact because the mandatory check passed and the low-risk contract required no statistical certificate.
6. **Decision ledger** stored the contract, offers, propensities, candidate, report, and provenance.

## Understand the proof scope

The claim is `artifact.exact_json_match`. It means:

> The candidate JSON equals the verifier's expected JSON value.

It does **not** mean:

- The expected JSON was the right real-world answer.
- The generator will work on another task.
- The artifact is physically safe.
- The task's semantic goal has been completely verified.

This distinction is the foundation of VERA.

## Inspect the record

```bash
python3 -m json.tool /tmp/vera-tutorial-01/ledger.jsonl
```

For a multi-entry ledger, parse it as JSON Lines rather than one JSON document:

```bash
python3 - <<'PY'
import json
for line in open('/tmp/vera-tutorial-01/ledger.jsonl'):
    entry = json.loads(line)
    print(entry['sequence'], entry['entry_hash'])
    print(entry['record']['assurance']['verified_claims'])
PY
```

## Exercise

Change the verifier's expected value in `crates/vera-cli/src/common.rs`, run the demo again, and explain the rejection. Restore the source afterward with `git restore crates/vera-cli/src/common.rs`.

Next: `02-rejection-and-fallback.md`.

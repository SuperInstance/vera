# Tutorial 05: Tampering, truncation, and evidence limits

## Goal

Test what the ledger can detect—and avoid claiming that it detects everything.

This tutorial builds on the two-entry ledger from Tutorial 04.

## Modify an old record

```bash
WORK=/tmp/vera-ledger-tutorial
KEY=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["demo_public_key"])' "$WORK/run2.json")

python3 examples/ledger/mutate_ledger.py \
  --input "$WORK/ledger.jsonl" \
  --output "$WORK/tampered.jsonl" \
  --mode tamper
```

The script changes the first contract's goal and writes a separate file.

```bash
cargo run -p vera-cli -- verify-ledger \
  --ledger "$WORK/tampered.jsonl" \
  --checkpoint "$WORK/checkpoint.json" \
  --trusted-key "$KEY"
```

Expected result: nonzero exit and an entry validation/hash error. The changed bytes no longer match the recorded entry hash, and subsequent linkage is also invalid.

## Truncate the newest entry

```bash
python3 examples/ledger/mutate_ledger.py \
  --input "$WORK/ledger.jsonl" \
  --output "$WORK/truncated.jsonl" \
  --mode truncate

cargo run -p vera-cli -- verify-ledger \
  --ledger "$WORK/truncated.jsonl" \
  --checkpoint "$WORK/checkpoint.json" \
  --trusted-key "$KEY"
```

Expected result: nonzero exit because the retained checkpoint says sequence 2 and identifies a different head.

Without an independently retained checkpoint, deleting the newest suffix can leave a perfectly valid shorter chain. This is why checkpoint custody matters.

## Signer substitution

The Rust test `trusted_key_rejects_valid_signature_from_substituted_key` demonstrates three separate facts:

1. A replacement key can produce a mathematically valid signature.
2. Embedded-key `verify()` accepts that self-consistency.
3. `verify_with_trusted_key()` rejects the substituted signer.

Run it directly:

```bash
cargo test -p vera-ledger trusted_key_rejects_valid_signature_from_substituted_key
```

## What remains outside the guarantee

A valid authenticated ledger does not prove:

- Sensors reported physical reality.
- Every event was logged.
- A privileged operator did not selectively omit records.
- The model's semantics were correct.
- A physical counterfactual is known.
- Fresh GPU execution will be bit-identical.

Use the ledger as an evidence-integrity mechanism inside a larger assurance case.

## Automated path

`bash examples/run_all.sh` performs both negative checks and succeeds only when verification rejects the modified fixtures.

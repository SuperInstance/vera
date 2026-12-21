# Tutorial 04: Ledger verification, signer authentication, and replay

## Goal

Create multiple linked records, authenticate the checkpoint signer, and reproduce one policy decision.

## Build two entries

```bash
WORK=/tmp/vera-ledger-tutorial
rm -rf "$WORK" && mkdir -p "$WORK"

cargo run -p vera-cli -- demo \
  --ledger "$WORK/ledger.jsonl" --checkpoint "$WORK/checkpoint.json" \
  > "$WORK/run1.json"
cargo run -p vera-cli -- demo \
  --ledger "$WORK/ledger.jsonl" --checkpoint "$WORK/checkpoint.json" \
  > "$WORK/run2.json"
```

The second run loads and verifies the existing chain before appending. Each entry stores the previous entry's hash, and the checkpoint binds sequence 2 to the final head.

## Verify with a trusted key

The demo prints `demo_public_key`. Extract it:

```bash
KEY=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["demo_public_key"])' "$WORK/run2.json")

cargo run -p vera-cli -- verify-ledger \
  --ledger "$WORK/ledger.jsonl" \
  --checkpoint "$WORK/checkpoint.json" \
  --trusted-key "$KEY"
```

Observed output includes `"signer_authenticated": true`.

Without `--trusted-key`, VERA verifies only self-consistency using the key embedded in the checkpoint and reports `"signer_authenticated": false`.

### Why the distinction matters

An attacker who can replace a checkpoint can generate a new key and validly sign the same root with it. Embedded-key verification alone accepts that self-consistent substitution. Trusted-key pinning rejects it. Production systems must obtain the trusted key independently and protect key rotation and revocation.

## Replay a decision

```bash
cargo run -p vera-cli -- replay --ledger "$WORK/ledger.jsonl" --sequence 0
```

Observed result: `selected` and `replayed` are both `local-mock`.

Replay uses the lexicographically ordered propensity map and recorded random draw. It does not rerun the model. This is **decision replay**, not universal inference replay.

## Canonical encoding lesson

VERA hashes canonical JSON with sorted object keys and recursive rejection of NaN and infinity. An external signer must use the same encoding. During development, a manual signature initially failed because it used struct declaration order; sorting keys fixed the external test.

## Exercise

Call `verify-ledger` with a different 32-byte public key. It should fail even though the checkpoint file itself remains unchanged.

Next: `05-tampering-and-truncation.md`.

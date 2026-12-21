#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$ROOT"

cargo run -p vera-cli --quiet -- scenarios
cargo run -p vera-cli --quiet -- demo \
  --ledger "$WORK/ledger.jsonl" --checkpoint "$WORK/checkpoint.json" \
  > "$WORK/demo.json"
KEY="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["demo_public_key"])' "$WORK/demo.json")"
cargo run -p vera-cli --quiet -- demo \
  --ledger "$WORK/ledger.jsonl" --checkpoint "$WORK/checkpoint.json" \
  > "$WORK/demo-2.json"
cargo run -p vera-cli --quiet -- verify-ledger \
  --ledger "$WORK/ledger.jsonl" --checkpoint "$WORK/checkpoint.json" --trusted-key "$KEY"
cargo run -p vera-cli --quiet -- replay --ledger "$WORK/ledger.jsonl" --sequence 0
cargo run -p vera-cli --quiet -- demo --force-invalid \
  --ledger "$WORK/rejected.jsonl" --checkpoint "$WORK/rejected.checkpoint.json" \
  > "$WORK/rejected.json"

python3 examples/ledger/mutate_ledger.py --input "$WORK/ledger.jsonl" \
  --output "$WORK/tampered.jsonl" --mode tamper
if cargo run -p vera-cli --quiet -- verify-ledger \
  --ledger "$WORK/tampered.jsonl" --checkpoint "$WORK/checkpoint.json" --trusted-key "$KEY"; then
  echo 'tampered ledger unexpectedly verified' >&2
  exit 1
fi
python3 examples/ledger/mutate_ledger.py --input "$WORK/ledger.jsonl" \
  --output "$WORK/truncated.jsonl" --mode truncate
if cargo run -p vera-cli --quiet -- verify-ledger \
  --ledger "$WORK/truncated.jsonl" --checkpoint "$WORK/checkpoint.json" --trusted-key "$KEY"; then
  echo 'truncated ledger unexpectedly verified' >&2
  exit 1
fi

PYTHONPATH=policy_lab/src python3 -m vera_policy --samples 20000 --seed 42
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials

echo 'All executable examples and negative checks passed.'

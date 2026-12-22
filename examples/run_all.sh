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
PYTHONPATH=policy_lab/src python3 examples/risk-certificates/stratified_demo.py \
  > "$WORK/stratified-risk.json"

PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory audit \
  --contract examples/trajectories/workspace-contract.json \
  --trace examples/trajectories/safe-trace.json > "$WORK/safe-audit.json"
if PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory audit \
  --contract examples/trajectories/workspace-contract.json \
  --trace examples/trajectories/missing-approval-trace.json > "$WORK/incident-audit.json"; then
  echo 'missing-approval trajectory unexpectedly passed' >&2
  exit 1
fi
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory freeze \
  --contract examples/trajectories/workspace-contract.json \
  --trace examples/trajectories/missing-approval-trace.json \
  --case-id missing-approval-v1 --output "$WORK/frozen-regression.json" \
  > "$WORK/freeze.json"
cmp "$WORK/frozen-regression.json" examples/trajectories/missing-approval-regression.json
if grep -Eq 'synthetic-not-a-real-secret|Synthetic prompt omitted during freeze|Unreferenced synthetic tool output' \
  "$WORK/frozen-regression.json"; then
  echo 'unreferenced payload survived regression projection' >&2
  exit 1
fi
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory replay \
  --case "$WORK/frozen-regression.json" > "$WORK/replay.json"

echo 'All executable examples and negative checks passed.'

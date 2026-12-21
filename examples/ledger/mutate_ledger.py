"""Create non-destructive tampered/truncated ledger fixtures for tutorials."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=["tamper", "truncate"], required=True)
    args = parser.parse_args()
    lines = args.input.read_text().splitlines()
    if not lines:
        raise ValueError("input ledger is empty")
    if args.output.resolve() == args.input.resolve():
        raise ValueError("use a separate output path; tutorials are non-destructive")

    if args.mode == "tamper":
        entry = json.loads(lines[0])
        entry["record"]["contract"]["goal"] = "TUTORIAL TAMPERING"
        lines[0] = json.dumps(entry, sort_keys=True, separators=(",", ":"))
    else:
        if len(lines) < 2:
            raise ValueError("truncation tutorial needs at least two entries")
        lines = lines[:-1]
    args.output.write_text("\n".join(lines) + "\n")
    print(f"created {args.mode} fixture at {args.output}")


if __name__ == "__main__":
    main()

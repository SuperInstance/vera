"""Check local Markdown links without contacting external services."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "#")


def destinations(value: str) -> str:
    value = value.strip()
    if value.startswith("<") and ">" in value:
        return value[1 : value.index(">")]
    return value.split(maxsplit=1)[0]


def main() -> None:
    failures: list[str] = []
    documents = sorted(ROOT.glob("*.md"))
    for directory in ("docs", "tutorials", "examples", "policy_lab", "field_lab"):
        documents.extend(sorted((ROOT / directory).rglob("*.md")))
    for document in documents:
        text = document.read_text()
        for match in LINK.finditer(text):
            raw = destinations(match.group(1))
            if not raw or raw.startswith(SKIP_PREFIXES):
                continue
            parsed = urlsplit(raw)
            relative = unquote(parsed.path)
            if not relative:
                continue
            candidates = [document.parent / relative, ROOT / relative.lstrip("/")]
            if not any(candidate.exists() for candidate in candidates):
                line = text.count("\n", 0, match.start()) + 1
                failures.append(f"{document.relative_to(ROOT)}:{line}: {raw}")
    if failures:
        print("Broken local Markdown links:", file=sys.stderr)
        print("\n".join(failures), file=sys.stderr)
        raise SystemExit(1)
    print(f"Checked local links in {len(documents)} Markdown documents.")


if __name__ == "__main__":
    main()

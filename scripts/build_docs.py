"""Stage documentation without changing the repository's source layout."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGING = ROOT / ".docs-src"


def copy_file(source: str, destination: str) -> None:
    target = STAGING / destination
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / source, target)


def main() -> None:
    if STAGING.exists():
        shutil.rmtree(STAGING)
    STAGING.mkdir()
    copy_file("README.md", "index.md")
    index = STAGING / "index.md"
    text = index.read_text()
    for name in ("examples/run_all.sh", "CONTRIBUTING.md", "SECURITY.md"):
        text = text.replace(
            f"]({name})",
            f"](https://github.com/SuperInstance/vera/blob/main/{name})",
        )
    index.write_text(text)
    for directory in ("docs", "tutorials"): 
        shutil.copytree(ROOT / directory, STAGING / directory)
    copy_file("examples/README.md", "examples/index.md")
    copy_file("examples/run_all.sh", "examples/run_all.sh")
    copy_file("policy_lab/README.md", "policy_lab/index.md")
    copy_file("CONTRIBUTING.md", "CONTRIBUTING.md")
    copy_file("SECURITY.md", "SECURITY.md")
    try:
        subprocess.run(
            [sys.executable, "-m", "mkdocs", "build", "--strict", "--site-dir", "site"],
            cwd=ROOT,
            check=True,
        )
    finally:
        shutil.rmtree(STAGING)


if __name__ == "__main__":
    main()

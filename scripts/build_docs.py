"""Stage documentation without changing the repository's source layout."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from mkdocs.commands.build import build
from mkdocs.config import load_config

ROOT = Path(__file__).resolve().parents[1]


def copy_file(staging: Path, source: str, destination: str) -> None:
    target = staging / destination
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / source, target)


def main() -> None:
    # A local temporary directory avoids intermittent directory-listing behavior
    # on mounted workspace filesystems during MkDocs discovery.
    with tempfile.TemporaryDirectory(prefix="vera-docs-") as temporary:
        staging = Path(temporary) / "docs"
        staging.mkdir()
        copy_file(staging, "README.md", "index.md")
        index = staging / "index.md"
        text = index.read_text()
        for name in ("examples/run_all.sh", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md"):
            text = text.replace(
                f"]({name})",
                f"](https://github.com/SuperInstance/vera/blob/main/{name})",
            )
        index.write_text(text)
        for directory in ("docs", "tutorials"):
            shutil.copytree(ROOT / directory, staging / directory)
        copy_file(staging, "examples/README.md", "examples/index.md")
        copy_file(staging, "examples/run_all.sh", "examples/run_all.sh")
        copy_file(staging, "policy_lab/README.md", "policy_lab/index.md")
        copy_file(staging, "CONTRIBUTING.md", "CONTRIBUTING.md")
        copy_file(staging, "SECURITY.md", "SECURITY.md")

        config = load_config(
            config_file=str(ROOT / "mkdocs.yml"),
            docs_dir=str(staging),
            site_dir=str(ROOT / "site"),
            strict=True,
        )
        build(config)


if __name__ == "__main__":
    main()

"""Collect a privacy-minimizing, cross-platform VERA environment inventory."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_VERSION = "vera.environment-inventory.v1"
TOOL_VERSIONS = {
    "git": ["git", "--version"],
    "rustc": ["rustc", "--version"],
    "cargo": ["cargo", "--version"],
    "bash": ["bash", "--version"],
    "tegrastats": ["tegrastats", "--help"],
    "nvpmodel": ["nvpmodel", "--help"],
    "nvidia-smi": ["nvidia-smi", "--version"],
    "systemctl": ["systemctl", "--version"],
    "wsl.exe": ["wsl.exe", "--version"],
    "pwsh": ["pwsh", "--version"],
    "oci": ["oci", "--version"],
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def command_version(argv: list[str], cwd: Path) -> str | None:
    try:
        result = subprocess.run(
            argv,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    output = (result.stdout or result.stderr).strip().splitlines()
    return output[0][:300] if output else None


def tool_inventory(cwd: Path) -> dict[str, dict[str, Any]]:
    tools = {}
    for name, argv in TOOL_VERSIONS.items():
        present = shutil.which(argv[0]) is not None
        tools[name] = {
            "present": present,
            "version": command_version(argv, cwd) if present else None,
        }
    return tools


def os_release() -> tuple[str | None, str | None]:
    values: dict[str, str] = {}
    path = Path("/etc/os-release")
    if not path.exists():
        return None, None
    for line in path.read_text(errors="replace").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            if key in {"ID", "VERSION_ID"}:
                values[key] = value.strip().strip('"')[:120]
    return values.get("ID"), values.get("VERSION_ID")


def jetson_model() -> str | None:
    path = Path("/proc/device-tree/model")
    if not path.exists():
        return None
    model = path.read_bytes().split(b"\0", 1)[0].decode(errors="replace").strip()
    return model[:200] if "jetson" in model.lower() or "thor" in model.lower() else None


def memory_bytes() -> int | None:
    try:
        return int(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"))
    except (AttributeError, OSError, ValueError):
        return None


def repository_state(cwd: Path) -> dict[str, Any]:
    if shutil.which("git") is None:
        return {"commit_sha": None, "dirty": None}
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True, check=False
    )
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True, check=False
    )
    return {
        "commit_sha": commit.stdout.strip() if commit.returncode == 0 else None,
        "dirty": bool(status.stdout.strip()) if status.returncode == 0 else None,
    }


def collect(environment_label: str, cwd: Path = ROOT) -> dict[str, Any]:
    """Collect only environment facts; never read credentials or metadata endpoints."""
    release_id, release_version = os_release()
    wsl = bool(os.environ.get("WSL_DISTRO_NAME")) or (
        Path("/proc/version").exists()
        and "microsoft" in Path("/proc/version").read_text(errors="replace").lower()
    )
    model = jetson_model()
    return {
        "schema_version": SCHEMA_VERSION,
        "environment_label": environment_label,
        "collected_at_utc": utc_now(),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python_implementation": platform.python_implementation(),
            "os_release_id": release_id,
            "os_release_version_id": release_version,
        },
        "python": {"version": platform.python_version(), "executable_name": Path(sys.executable).name},
        "repository": repository_state(cwd),
        "tools": tool_inventory(cwd),
        "capabilities": {
            "is_wsl": wsl,
            "is_jetson": model is not None or Path("/etc/nv_tegra_release").exists(),
            "jetson_model": model,
            "systemd_running": Path("/run/systemd/system").exists(),
            "cpu_count": os.cpu_count(),
            "memory_bytes": memory_bytes(),
        },
        "collection_notes": [
            "No environment-variable values, hostnames, usernames, IP addresses, or cloud metadata responses were collected.",
            "Tool presence does not prove functional hardware access or production isolation.",
        ],
    }


def write_json(document: dict[str, Any], output: Path | None) -> None:
    encoded = json.dumps(document, indent=2, sort_keys=True) + "\n"
    if output is None:
        print(encoded, end="")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(encoded)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", required=True, help="Non-sensitive label such as jetson-thor-01")
    parser.add_argument("--repository", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    write_json(collect(args.environment, args.repository.resolve()), args.output)


if __name__ == "__main__":
    main()

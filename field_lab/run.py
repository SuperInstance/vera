"""Run allowlisted VERA field experiments and emit schema-valid evidence reports."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from field_lab.common import (
    ENVIRONMENT_LABEL,
    ROOT,
    bytes_hash,
    document_hash,
    experiments_by_id,
    load_catalog,
    write_json,
)
from field_lab.probe import collect


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def python_argv(*arguments: str) -> list[str]:
    return [sys.executable, *arguments]


def display_argv(argv: list[str]) -> list[str]:
    return [Path(argv[0]).name if argv[0] == sys.executable else argv[0], *argv[1:]]


def command_specs(runner: str) -> list[dict[str, Any]]:
    python_path = str(ROOT / "policy_lab" / "src")
    environment = dict(os.environ)
    environment["PYTHONPATH"] = python_path + os.pathsep + environment.get("PYTHONPATH", "")
    specs = {
        "rust-tests": [["cargo", "test", "--workspace", "--locked"]],
        "python-tests": [python_argv("-m", "unittest", "discover", "-s", "policy_lab/tests", "-v")],
        "examples": [["bash", "examples/run_all.sh"]],
        "schemas": [python_argv("scripts/validate_examples.py")],
        "docs": [
            python_argv("scripts/check_markdown_links.py"),
            python_argv("scripts/build_docs.py"),
        ],
        "scenarios": [["cargo", "run", "-p", "vera-cli", "--locked", "--", "scenarios"]],
    }
    return [
        {
            "argv": argv,
            "env": environment if runner in {"python-tests", "examples"} else None,
        }
        for argv in specs.get(runner, [])
    ]


def missing_dependencies(runner: str) -> list[str]:
    missing = []
    if runner in {"rust-tests", "examples", "scenarios"} and shutil.which("cargo") is None:
        missing.append("cargo")
    if runner == "examples" and shutil.which("bash") is None:
        missing.append("bash (native Windows may report this experiment blocked)")
    required_modules = {
        "python-tests": ["numpy"],
        "examples": ["numpy"],
        "schemas": ["jsonschema", "referencing"],
        "docs": ["jsonschema", "referencing", "mkdocs"],
    }
    for module in required_modules.get(runner, []):
        if importlib.util.find_spec(module) is None:
            missing.append(f"Python module {module}")
    return missing


def execute_command(spec: dict[str, Any], run_directory: Path, index: int, timeout: int) -> tuple[dict[str, Any], bool]:
    argv = spec["argv"]
    started = time.monotonic()
    timed_out = False
    try:
        result = subprocess.run(
            argv,
            cwd=ROOT,
            env=spec["env"],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        stdout, stderr, exit_code = result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout or b""
        stderr = error.stderr or b""
        if isinstance(stdout, str):
            stdout = stdout.encode()
        if isinstance(stderr, str):
            stderr = stderr.encode()
        exit_code = None
        timed_out = True
    duration_ms = round((time.monotonic() - started) * 1000)
    (run_directory / f"command-{index}.stdout.log").write_bytes(stdout)
    (run_directory / f"command-{index}.stderr.log").write_bytes(stderr)
    record = {
        "argv": display_argv(argv),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_ms": duration_ms,
        "stdout_sha256": bytes_hash(stdout),
        "stderr_sha256": bytes_hash(stderr),
        "stdout_bytes": len(stdout),
        "stderr_bytes": len(stderr),
    }
    return record, exit_code == 0


def run_experiment(
    experiment: dict[str, Any],
    catalog_version: int,
    environment_label: str,
    output_root: Path,
    timeout: int,
    platform: str = "generic",
) -> tuple[dict[str, Any], Path]:
    started_at = utc_now()
    inventory = collect(environment_label, ROOT)
    inventory_sha256 = document_hash(inventory)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    report_id = f"{experiment['id']}-{environment_label}-{timestamp}-{uuid.uuid4().hex[:8]}"
    run_directory = output_root / report_id
    run_directory.mkdir(parents=True, exist_ok=False)
    write_json(run_directory / "inventory.json", inventory)
    commands: list[dict[str, Any]] = []
    missing = []
    if platform not in experiment["platforms"]:
        missing.append(f"platform {platform} is not declared for this experiment")
    missing.extend(missing_dependencies(experiment["runner"]))
    status = "pass"
    observations: dict[str, Any] = {
        "title": experiment["title"],
        "runner": experiment["runner"],
        "environment_platform": platform,
        "missing_dependencies": missing,
    }
    if missing:
        status = "blocked"
    elif experiment["runner"] != "inventory":
        for index, spec in enumerate(command_specs(experiment["runner"])):
            record, passed = execute_command(spec, run_directory, index, timeout)
            commands.append(record)
            if record["timed_out"]:
                status = "error"
                observations["stopped_at_command"] = index
                break
            if not passed:
                status = "fail"
                observations["stopped_at_command"] = index
                break
    observations["command_count"] = len(commands)
    limitations = list(experiment["limitations"])
    if inventory["repository"]["dirty"]:
        limitations.append("The repository was dirty; report consumers must inspect the exact source diff before reproducing or promoting this result.")
    next_ids = experiment["next_on_pass"] if status == "pass" else experiment["next_on_fail"]
    next_actions = [f"Evaluate catalog experiment: {identifier}" for identifier in next_ids]
    if status == "blocked":
        next_actions.insert(0, "Resolve the recorded dependency or platform blocker, or document why this host is unsupported, then rerun.")
    report = {
        "schema_version": "vera.field-report.v1",
        "report_id": report_id,
        "experiment_id": experiment["id"],
        "catalog_version": catalog_version,
        "environment_platform": platform,
        "environment_inventory": inventory,
        "environment_inventory_sha256": inventory_sha256,
        "repository_commit": inventory["repository"]["commit_sha"],
        "repository_dirty": inventory["repository"]["dirty"],
        "started_at_utc": started_at,
        "finished_at_utc": utc_now(),
        "status": status,
        "evidence_origin": "deterministic_recheck",
        "commands": commands,
        "observations": observations,
        "claims": [
            f"For {environment_label} at this exact repository state: {criterion}"
            for criterion in experiment["success_criteria"]
        ] if status == "pass" else [],
        "limitations": limitations,
        "next_actions": next_actions,
    }
    report_path = run_directory / "report.json"
    write_json(report_path, report)
    return report, report_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", help="Non-sensitive environment label")
    parser.add_argument("--platform", choices=["generic", "jetson-thor", "oracle-oci", "wsl", "windows"], default="generic")
    parser.add_argument("--experiment", action="append", default=[], help="Experiment ID; repeat as needed")
    parser.add_argument("--all-safe", action="store_true", help="Run all safe automatic experiments for this platform")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--output-root", type=Path, default=ROOT / "field_lab" / "runs")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()
    catalog = load_catalog()
    by_id = experiments_by_id(catalog)
    if args.list:
        for experiment in catalog["experiments"]:
            automatic = "auto" if experiment["auto_run"] else "manual"
            approval = " owner-approval" if experiment["owner_approval_required"] else ""
            print(f"{experiment['id']}: {experiment['risk']} {automatic}{approval} — {experiment['question']}")
        return
    if not args.environment or not ENVIRONMENT_LABEL.fullmatch(args.environment):
        parser.error("--environment is required and must be a non-sensitive lowercase label")
    if args.timeout < 1 or args.timeout > 3600:
        parser.error("--timeout must be between 1 and 3600 seconds")
    unknown = set(args.experiment) - set(by_id)
    if unknown:
        parser.error(f"unknown experiments: {sorted(unknown)}")
    selected = [by_id[identifier] for identifier in dict.fromkeys(args.experiment)]
    if args.all_safe:
        selected.extend(
            experiment for experiment in catalog["experiments"]
            if experiment["auto_run"] and args.platform in experiment["platforms"]
        )
    if not selected:
        parser.error("select --all-safe or at least one --experiment")
    selected = list({item["id"]: item for item in selected}.values())
    exit_code = 0
    for experiment in selected:
        if not experiment["auto_run"]:
            print(f"{experiment['id']}: manual experiment; follow its catalog evidence requirements", file=sys.stderr)
            exit_code = max(exit_code, 2)
            continue
        report, path = run_experiment(
            experiment, catalog["catalog_version"], args.environment, args.output_root, args.timeout, args.platform
        )
        print(json.dumps({"experiment_id": experiment["id"], "status": report["status"], "report": str(path)}))
        if report["status"] == "blocked":
            exit_code = max(exit_code, 2)
        elif report["status"] != "pass":
            exit_code = 1
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()

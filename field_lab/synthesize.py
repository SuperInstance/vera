"""Synthesize append-only field reports without promoting code or erasing conflicts."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from field_lab.common import ROOT, experiments_by_id, load_catalog, load_json, write_json


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def load_reports(directory: Path) -> list[dict[str, Any]]:
    reports = []
    identifiers = set()
    for path in sorted(directory.rglob("*.json")):
        report = load_json(path)
        if report.get("schema_version") != "vera.field-report.v1":
            raise ValueError(f"unsupported report schema: {path}")
        report_id = report["report_id"]
        if report_id in identifiers:
            raise ValueError(f"duplicate report ID: {report_id}")
        identifiers.add(report_id)
        report["_source_name"] = str(path.relative_to(directory))
        reports.append(report)
    reports.sort(key=lambda item: (item["finished_at_utc"], item["report_id"]))
    return reports


def synthesize(catalog: dict[str, Any], reports: list[dict[str, Any]]) -> dict[str, Any]:
    reports = sorted(reports, key=lambda item: (item["finished_at_utc"], item["report_id"]))
    coverage = []
    recommendations = []
    by_id = experiments_by_id(catalog)
    platform_sets: dict[str, set[str]] = {}
    for item in reports:
        platform_sets.setdefault(item["environment_inventory"]["environment_label"], set()).add(
            item["environment_platform"]
        )
    ambiguous = {label: values for label, values in platform_sets.items() if len(values) != 1}
    if ambiguous:
        raise ValueError(f"environment labels with multiple platform selectors: {sorted(ambiguous)}")
    label_platforms = {label: next(iter(values)) for label, values in platform_sets.items()}
    all_labels = sorted(label_platforms)

    def current_pass(label: str, experiment_id: str) -> bool:
        if label_platforms[label] not in by_id[experiment_id]["platforms"]:
            return False
        local = [
            item for item in reports
            if item["environment_inventory"]["environment_label"] == label
            and item["experiment_id"] == experiment_id
        ]
        return bool(local) and local[-1]["status"] == "pass"
    for order, experiment in enumerate(catalog["experiments"]):
        matching = [item for item in reports if item["experiment_id"] == experiment["id"]]
        environments = {}
        for label in all_labels:
            applicable = label_platforms[label] in experiment["platforms"]
            local = [item for item in matching if item["environment_inventory"]["environment_label"] == label]
            if not local:
                environments[label] = {
                    "report_count": 0,
                    "status_counts": {},
                    "latest_status": "untested",
                    "latest_report_id": None,
                    "latest_repository_commit": None,
                    "conflicting_same_commit_results": False,
                    "applicable_to_environment": applicable,
                }
                dependencies_met = applicable and all(
                    current_pass(label, dependency)
                    for dependency in experiment["depends_on"]
                )
                if dependencies_met:
                    recommendations.append({
                        "priority": 4,
                        "catalog_order": order,
                        "experiment_id": experiment["id"],
                        "environment_label": label,
                        "owner_approval_required": experiment["owner_approval_required"],
                        "action": "Run the experiment and attach a complete field report.",
                    })
                continue
            latest = local[-1]
            statuses = Counter(item["status"] for item in local)
            by_commit: dict[str, set[str]] = {}
            for item in local:
                by_commit.setdefault(str(item["repository_commit"]), set()).add(item["status"])
            conflicting = "pass" in statuses and "fail" in statuses and any(
                {"pass", "fail"}.issubset(values) for values in by_commit.values()
            )
            environments[label] = {
                "report_count": len(local),
                "status_counts": dict(sorted(statuses.items())),
                "latest_status": latest["status"],
                "latest_report_id": latest["report_id"],
                "latest_repository_commit": latest["repository_commit"],
                "conflicting_same_commit_results": conflicting,
                "applicable_to_environment": applicable,
            }
            if not applicable:
                priority = 0
                action = "Repeat this experiment on a declared platform; this report cannot satisfy its platform gate."
            elif conflicting:
                priority = 0
                action = "Resolve same-commit pass/fail conflicts before drawing a conclusion."
            elif latest["status"] in {"fail", "error"}:
                priority = 1
                action = "Reproduce the latest failure, identify its smallest cause, and rerun the same experiment."
            elif latest["status"] == "blocked":
                priority = 2
                action = "Resolve the recorded dependency or platform blocker, or document the host as unsupported."
            elif latest["status"] == "pass":
                priority = None
                action = ""
            else:
                priority = 3
                action = "Complete the inconclusive experiment with the required evidence."
            if priority is not None:
                recommendations.append({
                    "priority": priority,
                    "catalog_order": order,
                    "experiment_id": experiment["id"],
                    "environment_label": label,
                    "owner_approval_required": experiment["owner_approval_required"],
                    "action": action,
                })
        coverage.append({
            "experiment_id": experiment["id"],
            "title": experiment["title"],
            "maturity_gate": experiment["maturity_gate"],
            "risk": experiment["risk"],
            "report_count": len(matching),
            "status_counts": dict(sorted(Counter(item["status"] for item in matching).items())),
            "environments": environments,
        })
    for order, experiment in enumerate(catalog["experiments"]):
        if experiment["depends_on"] or any(
            recommendation["experiment_id"] == experiment["id"] for recommendation in recommendations
        ):
            continue
        for platform in experiment["platforms"]:
            if platform == "generic":
                continue
            recommendations.append({
                "priority": 5,
                "catalog_order": order,
                "experiment_id": experiment["id"],
                "environment_label": f"<{platform}-label>",
                "owner_approval_required": experiment["owner_approval_required"],
                "action": "Establish this environment's baseline; a pass on another host is not evidence here.",
            })
    recommendations.sort(key=lambda item: (item["priority"], item["catalog_order"], item["environment_label"]))
    return {
        "schema_version": "vera.field-knowledge.v1",
        "generated_at_utc": utc_now(),
        "catalog_version": catalog["catalog_version"],
        "report_count": len(reports),
        "source_reports": [item["_source_name"] for item in reports],
        "coverage": coverage,
        "recommended_actions": recommendations,
        "interpretation_limits": [
            "A passing result is scoped to one environment, repository state, experiment, and evidence origin.",
            "Conflicting and failing reports remain in the corpus; synthesis never deletes or upgrades them.",
            "Recommendations are deterministic triage, not authorization to deploy, merge, spend money, or operate equipment.",
        ],
    }


def markdown(knowledge: dict[str, Any]) -> str:
    lines = [
        "# VERA field-lab next actions",
        "",
        f"Generated from {knowledge['report_count']} append-only reports using catalog version {knowledge['catalog_version']}.",
        "",
        "These are experiment recommendations, not deployment authorization. A pass on one host never certifies another host.",
        "",
        "| Priority | Environment | Experiment | Owner approval | Next action |",
        "|---:|---|---|---|---|",
    ]
    for item in knowledge["recommended_actions"]:
        approval = "required" if item["owner_approval_required"] else "no"
        lines.append(f"| {item['priority']} | {item['environment_label']} | `{item['experiment_id']}` | {approval} | {item['action']} |")
    if not knowledge["recommended_actions"]:
        lines.append("| — | — | — | — | No uncovered executable action was identified; review the catalog for new known-unknowns. |")
    lines.extend(["", "## Interpretation limits", ""])
    lines.extend(f"- {item}" for item in knowledge["interpretation_limits"])
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, default=ROOT / "field_lab" / "reports")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "field_lab" / "knowledge")
    args = parser.parse_args()
    catalog = load_catalog()
    knowledge = synthesize(catalog, load_reports(args.reports))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / "knowledge.json", knowledge)
    (args.output_dir / "NEXT_ACTIONS.md").write_text(markdown(knowledge))
    print(json.dumps({
        "reports": knowledge["report_count"],
        "recommendations": len(knowledge["recommended_actions"]),
        "output": str(args.output_dir),
    }))


if __name__ == "__main__":
    main()

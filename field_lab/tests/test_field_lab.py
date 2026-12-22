import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from field_lab.common import ROOT, document_hash, load_catalog, validate_document, write_json
from field_lab.probe import collect
from field_lab.run import run_experiment
from field_lab.synthesize import load_reports, synthesize


def inventory(label="host-a"):
    return {
        "schema_version": "vera.environment-inventory.v1",
        "environment_label": label,
        "collected_at_utc": "2026-12-23T00:00:00Z",
        "platform": {
            "system": "ExampleOS",
            "release": "1",
            "machine": "example64",
            "python_implementation": "CPython",
            "os_release_id": "example",
            "os_release_version_id": "1",
        },
        "python": {"version": "3.12.0", "executable_name": "python3"},
        "repository": {
            "commit_sha": "0123456789abcdef0123456789abcdef01234567",
            "dirty": False,
        },
        "tools": {},
        "capabilities": {
            "is_wsl": False,
            "is_jetson": False,
            "jetson_model": None,
            "systemd_running": False,
            "cpu_count": 4,
            "memory_bytes": 1024,
        },
        "collection_notes": ["Synthetic test inventory."],
    }


def report(experiment_id="environment.inventory", label="host-a", status="pass", sequence=0, platform="generic"):
    env = inventory(label)
    return {
        "schema_version": "vera.field-report.v1",
        "report_id": f"report-{label}-{experiment_id}-{sequence}",
        "experiment_id": experiment_id,
        "catalog_version": 1,
        "environment_platform": platform,
        "environment_inventory": env,
        "environment_inventory_sha256": document_hash(env),
        "repository_commit": env["repository"]["commit_sha"],
        "repository_dirty": False,
        "started_at_utc": f"2026-12-23T00:00:0{sequence}Z",
        "finished_at_utc": f"2026-12-23T00:01:0{sequence}Z",
        "status": status,
        "evidence_origin": "synthetic",
        "commands": [],
        "observations": {},
        "claims": [],
        "limitations": ["Synthetic unit-test evidence."],
        "next_actions": [],
        "_source_name": f"{label}/{experiment_id}-{sequence}.json",
    }


class FieldLabTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog()
        self.by_id = {item["id"]: item for item in self.catalog["experiments"]}

    def test_catalog_is_schema_valid_and_automatic_work_is_safe(self):
        validate_document(self.catalog, "experiment-catalog.schema.json")
        self.assertGreaterEqual(len(self.catalog["experiments"]), 25)
        for experiment in self.catalog["experiments"]:
            if experiment["auto_run"]:
                self.assertEqual(experiment["risk"], "safe")
                self.assertFalse(experiment["owner_approval_required"])

    def test_probe_is_schema_valid_and_does_not_collect_environment_values(self):
        with mock.patch.dict(os.environ, {"WSL_DISTRO_NAME": "private-distro-name", "SECRET_TOKEN": "do-not-collect"}):
            document = collect("test-host", ROOT)
        validate_document(document, "environment-inventory.schema.json")
        encoded = json.dumps(document)
        self.assertNotIn("private-distro-name", encoded)
        self.assertNotIn("do-not-collect", encoded)
        self.assertNotIn("SECRET_TOKEN", encoded)

    def test_inventory_runner_emits_valid_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            result, path = run_experiment(
                self.by_id["environment.inventory"], 1, "test-host", Path(temporary), 10
            )
            self.assertEqual(result["status"], "pass")
            self.assertTrue(path.exists())
            validate_document(result, "field-report.schema.json")

    def test_missing_tool_blocks_without_running_a_command(self):
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch("field_lab.run.shutil.which", return_value=None), mock.patch(
                "field_lab.run.subprocess.run"
            ) as execute:
                result, _ = run_experiment(
                    self.by_id["build.rust-tests"], 1, "test-host", Path(temporary), 10
                )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["commands"], [])
        self.assertFalse(result["claims"])
        execute.assert_not_called()
        validate_document(result, "field-report.schema.json")

    def test_unsupported_platform_is_blocked_without_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch("field_lab.run.execute_command") as execute:
                result, _ = run_experiment(
                    self.by_id["build.examples"], 1, "test-host", Path(temporary), 10, "windows"
                )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["commands"], [])
        execute.assert_not_called()
        validate_document(result, "field-report.schema.json")

    def test_failed_command_is_not_a_claim(self):
        command_record = {
            "argv": ["cargo", "test"],
            "exit_code": 1,
            "timed_out": False,
            "duration_ms": 1,
            "stdout_sha256": "sha256:" + "0" * 64,
            "stderr_sha256": "sha256:" + "1" * 64,
            "stdout_bytes": 0,
            "stderr_bytes": 0,
        }
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch("field_lab.run.missing_dependencies", return_value=[]), mock.patch(
                "field_lab.run.command_specs", return_value=[{"argv": ["cargo", "test"], "env": None}]
            ), mock.patch("field_lab.run.execute_command", return_value=(command_record, False)):
                result, _ = run_experiment(
                    self.by_id["build.rust-tests"], 1, "test-host", Path(temporary), 10
                )
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["claims"], [])
        validate_document(result, "field-report.schema.json")

    def test_synthesis_unlocks_only_local_dependencies(self):
        reports = [
            report("environment.inventory", "host-a"),
            report("environment.inventory", "host-b"),
            report("build.rust-tests", "host-a"),
        ]
        knowledge = synthesize(self.catalog, reports)
        recommendations = {
            (item["environment_label"], item["experiment_id"])
            for item in knowledge["recommended_actions"]
        }
        self.assertIn(("host-a", "build.scenarios"), recommendations)
        self.assertIn(("host-b", "build.rust-tests"), recommendations)
        self.assertNotIn(("host-b", "build.scenarios"), recommendations)
        self.assertNotIn(("host-a", "jetson.resource-telemetry"), recommendations)
        self.assertNotIn(("host-a", "windows.native-build"), recommendations)

    def test_platform_specific_experiment_unlocks_only_on_that_platform(self):
        reports = [
            report("environment.inventory", "jetson-a", platform="jetson-thor"),
            report("build.examples", "jetson-a", sequence=1, platform="jetson-thor"),
        ]
        knowledge = synthesize(self.catalog, reports)
        recommendations = {
            (item["environment_label"], item["experiment_id"])
            for item in knowledge["recommended_actions"]
        }
        self.assertIn(("jetson-a", "jetson.resource-telemetry"), recommendations)
        self.assertNotIn(("jetson-a", "windows.native-build"), recommendations)

    def test_latest_dependency_failure_blocks_downstream_work(self):
        reports = [
            report("environment.inventory", "host-a"),
            report("build.rust-tests", "host-a", "pass", 1),
            report("build.rust-tests", "host-a", "fail", 2),
        ]
        knowledge = synthesize(self.catalog, reports)
        recommendations = {
            (item["environment_label"], item["experiment_id"])
            for item in knowledge["recommended_actions"]
        }
        self.assertNotIn(("host-a", "build.scenarios"), recommendations)
        self.assertIn(("host-a", "build.rust-tests"), recommendations)

    def test_same_commit_conflict_outranks_latest_pass(self):
        reports = [
            report("environment.inventory", "host-a", "fail", 0),
            report("environment.inventory", "host-a", "pass", 1),
        ]
        knowledge = synthesize(self.catalog, reports)
        conflict = next(
            item for item in knowledge["recommended_actions"]
            if item["experiment_id"] == "environment.inventory" and item["environment_label"] == "host-a"
        )
        self.assertEqual(conflict["priority"], 0)

    def test_environment_label_cannot_change_platform_silently(self):
        reports = [
            report("environment.inventory", "shared-label", platform="generic"),
            report("build.rust-tests", "shared-label", sequence=1, platform="jetson-thor"),
        ]
        with self.assertRaisesRegex(ValueError, "multiple platform selectors"):
            synthesize(self.catalog, reports)

    def test_duplicate_report_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            duplicate = report()
            write_json(root / "a.json", duplicate)
            write_json(root / "b.json", duplicate)
            with self.assertRaisesRegex(ValueError, "duplicate report ID"):
                load_reports(root)

    def test_example_documents_match_schemas(self):
        validate_document(self.catalog, "experiment-catalog.schema.json")
        environment = json.loads((ROOT / "field_lab/examples/environment-inventory.json").read_text())
        field_report = json.loads((ROOT / "field_lab/examples/field-report.json").read_text())
        validate_document(environment, "environment-inventory.schema.json")
        validate_document(field_report, "field-report.schema.json")


if __name__ == "__main__":
    unittest.main()

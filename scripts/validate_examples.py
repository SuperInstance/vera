"""Validate public JSON fixtures and reject ambiguous duplicate keys."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
PAIRS = [
    ("examples/contracts/exact-json.json", "schemas/outcome-contract.schema.json"),
    ("examples/contracts/high-risk-certified.json", "schemas/outcome-contract.schema.json"),
    ("examples/capsules/capability-v1.json", "schemas/skill-capsule.schema.json"),
    ("examples/capsules/verifier-change-v1.json", "schemas/skill-capsule.schema.json"),
    ("examples/risk-certificates/synthetic-demo.json", "schemas/risk-certificate.schema.json"),
    ("examples/trajectories/workspace-contract.json", "schemas/trajectory-contract.schema.json"),
    ("examples/trajectories/safe-trace.json", "schemas/trajectory-trace.schema.json"),
    ("examples/trajectories/missing-approval-trace.json", "schemas/trajectory-trace.schema.json"),
    ("examples/trajectories/missing-approval-regression.json", "schemas/trajectory-regression.schema.json"),
    ("field_lab/experiment_catalog.json", "schemas/experiment-catalog.schema.json"),
    ("field_lab/examples/environment-inventory.json", "schemas/environment-inventory.schema.json"),
    ("field_lab/examples/field-report.json", "schemas/field-report.schema.json"),
]


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load(path: Path) -> object:
    return json.loads(path.read_text(), object_pairs_hook=unique_object)


def main() -> None:
    schema_documents = {
        path.name: load(path)
        for path in sorted((ROOT / "schemas").glob("*.schema.json"))
    }
    for schema in schema_documents.values():
        jsonschema.Draft202012Validator.check_schema(schema)
    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema))
        for schema in schema_documents.values()
    )
    for document_name, schema_name in PAIRS:
        document = load(ROOT / document_name)
        schema = schema_documents[Path(schema_name).name]
        validator = jsonschema.Draft202012Validator(schema, registry=registry)
        validator.validate(document)
        print(f"valid: {document_name}")
    for name in (
        "examples/plans/certified-local.json",
        "examples/plans/uncertified-local.json",
        "examples/plans/cloud-specialist.json",
    ):
        load(ROOT / name)
        print(f"valid JSON: {name} (Rust fixture tests check typed behavior)")
    print(f"Validated {len(PAIRS)} schema/document pairs without duplicate keys.")


if __name__ == "__main__":
    main()

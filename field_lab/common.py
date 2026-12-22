"""Shared validation and canonical-encoding helpers for the VERA field lab."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "field_lab" / "experiment_catalog.json"
ENVIRONMENT_LABEL = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
SAFE_AUTO_RUNNERS = {"inventory", "rust-tests", "python-tests", "examples", "schemas", "docs", "scenarios"}


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(), object_pairs_hook=unique_object)


def canonical_bytes(document: Any) -> bytes:
    return json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def document_hash(document: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_bytes(document)).hexdigest()


def bytes_hash(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def write_json(path: Path, document: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")


def validate_document(document: Any, schema_name: str) -> None:
    """Validate with the repository registry when jsonschema is installed."""
    try:
        import jsonschema
        from referencing import Registry, Resource
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "schema validation requires jsonschema; install requirements-dev.txt"
        ) from error
    schemas = {
        path.name: load_json(path)
        for path in sorted((ROOT / "schemas").glob("*.schema.json"))
    }
    schema = schemas[schema_name]
    jsonschema.Draft202012Validator.check_schema(schema)
    registry = Registry().with_resources(
        (item["$id"], Resource.from_contents(item)) for item in schemas.values()
    )
    validator = jsonschema.Draft202012Validator(
        schema, registry=registry, format_checker=jsonschema.FormatChecker()
    )
    validator.validate(document)


def validate_catalog(catalog: dict[str, Any]) -> None:
    if catalog.get("schema_version") != "vera.experiment-catalog.v1":
        raise ValueError("unsupported experiment catalog schema")
    experiments = catalog.get("experiments")
    if not isinstance(experiments, list) or not experiments:
        raise ValueError("experiment catalog must contain experiments")
    identifiers = [item.get("id") for item in experiments]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("duplicate experiment ID")
    known = set(identifiers)
    for experiment in experiments:
        identifier = experiment["id"]
        if experiment.get("auto_run") and (
            experiment.get("risk") != "safe"
            or experiment.get("owner_approval_required")
            or experiment.get("runner") not in SAFE_AUTO_RUNNERS
        ):
            raise ValueError(f"unsafe automatic experiment: {identifier}")
        for field in ("depends_on", "next_on_pass", "next_on_fail"):
            missing = set(experiment.get(field, [])) - known
            if missing:
                raise ValueError(f"{identifier} has unknown {field}: {sorted(missing)}")
        if identifier in experiment.get("depends_on", []):
            raise ValueError(f"self-dependency: {identifier}")
    by_id = {item["id"]: item for item in experiments}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(identifier: str) -> None:
        if identifier in visiting:
            raise ValueError(f"dependency cycle at {identifier}")
        if identifier in visited:
            return
        visiting.add(identifier)
        for dependency in by_id[identifier].get("depends_on", []):
            visit(dependency)
        visiting.remove(identifier)
        visited.add(identifier)

    for identifier in known:
        visit(identifier)


def load_catalog(path: Path = CATALOG_PATH) -> dict[str, Any]:
    catalog = load_json(path)
    validate_catalog(catalog)
    return catalog


def experiments_by_id(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in catalog["experiments"]}

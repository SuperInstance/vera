# Field-lab implementation

Start with the repository-root [agent guide](../AGENTS.md) and the [field-lab documentation](../docs/field-lab/README.md).

```text
probe.py                    Privacy-minimizing environment inventory
run.py                      Allowlisted safe experiment runner
synthesize.py               Environment-scoped coverage and next actions
common.py                   Canonical encoding, catalog, and schema helpers
experiment_catalog.json     Known-unknowns, dependencies, and approval gates
examples/                   Synthetic schema fixtures, not host evidence
reports/                    Sanitized append-only reports intended for handoff
tests/                      Unit and adversarial orchestration tests
runs/                       Local raw logs and reports; ignored by Git
knowledge/                  Local generated synthesis; ignored by Git
```

Useful commands from the repository root:

```bash
python3 field_lab/run.py --list
python3 field_lab/run.py --environment dev-01 --platform generic --all-safe
python3 field_lab/synthesize.py
python3 -m unittest discover -s field_lab/tests -v
```

Do not add arbitrary shell commands to the catalog. New automatic runners require reviewed code, dependency detection, and tests. Do not commit `runs/` or `knowledge/`, and do not overwrite reports to improve the apparent outcome.

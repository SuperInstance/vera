# Append-only field reports

Place schema-valid `vera.field-report.v1` documents below this directory, grouped by non-sensitive environment label. Do not place raw command logs, credentials, prompts, cloud metadata responses, private keys, hostnames, or production traces here.

Reports are evidence, not votes. Never overwrite a report to make a later result look better; add a new report and let the synthesizer retain the conflict. Generated knowledge belongs in `field_lab/knowledge/`, which is local-only. Raw command output belongs in `field_lab/runs/`, also local-only.

Before submitting a report, run:

```bash
python3 scripts/validate_examples.py
python3 field_lab/synthesize.py
```

Review `field_lab/knowledge/NEXT_ACTIONS.md`, but do not treat its recommendations as permission to merge, deploy, spend money, change cloud policy, or operate equipment.

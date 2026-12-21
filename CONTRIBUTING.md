# Contributing to VERA

Thank you for improving the reference implementation. Changes should make an execution guarantee clearer, safer, more testable, or easier to reproduce—not merely broaden a claim.

## Before editing

- Read [Guarantee boundaries](docs/GUARANTEES.md) and [Security notes](docs/SECURITY.md).
- For a behavior change, open an issue describing the contract, threat model, expected observation, and failure behavior.
- Keep reference adapters separate from claims about production hardware, cloud services, or physical safety.
- Note that the repository is currently marked `UNLICENSED`; no redistribution or contribution license is implied by this guide.

## Development setup

```bash
git clone https://github.com/SuperInstance/vera.git
cd vera
python3 -m pip install -r requirements-dev.txt
cargo test --workspace --locked
PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
```

## Required checks

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
cargo run -p vera-cli --locked -- scenarios
python3 scripts/validate_examples.py
python3 scripts/check_markdown_links.py
bash examples/run_all.sh
python3 scripts/build_docs.py
```

## Evidence rules for pull requests

1. Add a failing test or executable scenario before fixing a defect where practical.
2. Treat expected rejections as test outcomes only when the process actually fails for the intended reason.
3. Do not silently reclassify simulation, model judgment, or synthetic output as physical evidence.
4. Bind statistical evidence to its method, loss, population, calibration set, and capsule version.
5. Record complete behavior propensities and rejected-plan reasons for routing changes.
6. Route verifier semantic changes through independent review; do not bundle them invisibly with capability updates.
7. Update tutorials only from reproduced behavior and add observations to `docs/PLAYTEST_LOG.md`.
8. Never commit production private keys, cloud credentials, sensitive ledgers, or private repository contents.

## Documentation-only changes

Run the local-link checker and strict documentation build. Use direct, use-case-first language and distinguish what works in the reference runtime from what requires an adapter.

## Reporting security issues

Do not include secrets or an unmitigated exploit in a public issue. Contact the repository owner privately through GitHub and include only the minimum reproduction information needed for coordinated investigation. The threat model and deployment controls are in [Security notes](docs/SECURITY.md).

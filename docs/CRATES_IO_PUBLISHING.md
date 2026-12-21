# crates.io publication readiness

## Current decision gate

The repository is being prepared for publication, but no crates.io release has occurred. Publication is permanent and versions cannot be overwritten.

As checked on 2026-12-22:

| Item | Observed state | Required owner decision or action |
|---|---|---|
| Package version | All workspace crates are `0.2.0`. | Confirm that the first public registry version should remain `0.2.0`. |
| Publication flag | Workspace crates inherit `publish = false`. | Change deliberately only after the other gates pass. |
| License | Workspace crates inherit `UNLICENSED`. | Select an SPDX license expression or a specific license file. Do not let automation choose it. |
| `vera-core` name | Already registered by an unrelated graphics project. | Select a different package name. |
| Other current names | `vera-policy`, `vera-ledger`, `vera-runtime`, and `vera-cli` returned “does not exist.” | Recheck immediately before publication; availability is not reserved. |
| Candidate names | `vera-ai-core`, `vera-ai-policy`, `vera-ai-ledger`, `vera-ai-runtime`, and `vera-ai-cli` returned “does not exist” in the same check. | These are candidates, not an owner-approved naming scheme. |
| Package metadata | Descriptions, crate READMEs, repository, keywords, categories, and internal dependency versions are present. | Review wording after any rename. |
| GitHub releases and Pages | Prepared workflows are not observed as active. | Activate separately; registry publication does not prove GitHub deployment. |

`UNLICENSED` is a visible source-status marker, not an approved SPDX release expression. If the owner selects a nonstandard license, use `license-file` and include the actual file in every published package.

## Safe rename pattern

A package rename does not require changing every Rust `use` statement. For example, if the owner selects `vera-ai-core`, a dependent manifest can retain its existing import name:

```toml
vera-core = { package = "vera-ai-core", path = "../vera-core", version = "0.2.0" }
```

Apply the corresponding package name and dependency mapping consistently. Update crate READMEs, release documentation, tags, and installation commands. Do not point documentation or docs.rs links at the unrelated `vera-core` package.

## Required local validation

From a clean checkout with the selected Rust toolchain:

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
cargo run -p vera-cli --locked -- scenarios
python3 -m pip install -r requirements-dev.txt
PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials
python3 scripts/validate_examples.py
python3 scripts/check_markdown_links.py
bash examples/run_all.sh
python3 scripts/build_docs.py
```

Then inspect package contents and perform registry dry runs in dependency order:

1. core;
2. ledger;
3. policy;
4. runtime;
5. CLI.

Use `cargo package --list` to detect unintended files and `cargo publish --dry-run --locked` to exercise the actual publication metadata path. `--no-verify` is acceptable only as a separately labeled package-assembly diagnostic, never as a substitute for the pre-publication dry run.

On 2026-12-22, `cargo package --list` succeeded for all five current packages and showed only manifests, crate READMEs, and Rust sources. A non-publishing `cargo package -p vera-core --no-verify` assembly passed with 12 files. Equivalent assembly of each dependent crate stopped before packaging because its `vera-core = "^0.2.0"` registry dependency found only the unrelated project's `0.3.0`. This is not a successful five-crate dry run and does not authorize publication. After the owner approves names and license, run the full dry runs in dependency order; later packages require the selected core package/version to be available from the registry.

## Token and failure handling

- Provide the token through a secret environment or credential mechanism supported by Cargo; never write it into source, logs, issues, prompts, or shell history.
- Do not print credentials or use a token in a command line visible to process listings.
- Use the minimum token scope and expiration supported by the registry account.
- A timeout is unknown publication state: query the registry before retrying. Never assume it is unpublished.
- Authentication, permission, name ownership, validation, rate limiting, and network failures are different outcomes.
- Do not yank, add owners, change teams, or publish another version to repair a failed attempt without explicit approval.

## Post-publication acceptance

For each selected crate, record the crate URL, version, owning account, published commit, and observed registry response. After index propagation:

1. Create a fresh temporary consumer or installation environment.
2. Install the CLI from the registry rather than a local path.
3. Run `vera --help` and `vera scenarios` with that installed binary.
4. Verify that each library resolves to the intended newly published package and version.
5. Confirm that packaged READMEs and metadata belong to VERA, not a name-collision project.
6. Tag the exact published source commit and create the GitHub release through the separately authorized release path.
7. Update this document and `docs/PUBLIC_TESTING.md` from observed results.

A dry run, a registry index entry, a GitHub tag, and a successful installed-binary acceptance test are separate receipts. Do not collapse them into one “released” claim.

## Credentialed-agent handoff

Use [the crates.io release-agent prompt](CRATES_IO_AGENT_PROMPT.md). It contains explicit stop conditions for the license, package names, token handling, dry runs, permanent publication, and post-publication verification.

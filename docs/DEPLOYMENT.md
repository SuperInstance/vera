# Deployment and release operations

## Delivery model

VERA is a library and CLI reference implementation, not a hosted execution service. Continuous delivery therefore publishes two useful artifacts:

1. **Documentation:** a versioned public site built from the repository's README, architecture notes, examples, and tutorials.
2. **Releases:** native `vera` CLI archives for supported desktop/server targets, a tagged source archive, and SHA-256 checksums.

No cloud credentials, model-provider keys, or production signing keys are required by these workflows. The fixed CLI demonstration key must never become a deployment secret.

## Workflow inventory

| Workflow | Trigger | Result |
|---|---|---|
| `.github/workflows/ci.yml` | Every push and pull request | Formatting, strict Clippy, locked Rust tests, package-content checks, dependency-free core package assembly, Python tests, schemas, local links, source installation, scenarios, and positive/negative examples |
| `.github/workflows/docs.yml` | Documentation changes on `main`, or manual dispatch | Strict MkDocs build and GitHub Pages deployment |
| `.github/workflows/release.yml` | `v*` tag, or manual build-only dispatch | Native release builds, eleven-scenario smoke tests, binary/source archives, and checksums |

## One-time repository settings

A maintainer must configure GitHub itself as well as commit workflow files:

1. Under **Settings → Actions → General**, allow the required actions and set **Workflow permissions** to **Read and write** so the release job can publish a release. Workflow files request only the permissions they need.
2. Under **Settings → Pages**, choose **GitHub Actions** as the source. The documentation workflow then creates the `github-pages` deployment automatically.
3. If publication uses a GitHub App or OAuth connection, grant both repository **contents: write** and the separate **workflow** permission. A token that can push source files may still be forbidden from creating or updating `.github/workflows/*`.
4. Confirm that the public repository URL is `https://github.com/SuperInstance/vera` and that `main` is the default branch.

These settings cannot be inferred from a successful local build. Inspect the actual Actions and Pages status after activation.

## Activate CI

CI starts automatically once `.github/workflows/ci.yml` exists on the default branch. From a maintainer workstation:

```bash
git add .github/workflows/ci.yml
git commit -m "Enable continuous integration"
git push origin main
```

Then inspect the run rather than assuming success:

```bash
gh run list --workflow ci --limit 5
gh run watch
```

A useful first public check is to open the Actions page in a private browser window. If it is inaccessible, the repository or run visibility is not yet public.

## Publish documentation

The documentation workflow stages a temporary copy of the README, guides, tutorials, and example indexes while preserving their relative directory structure. It does not duplicate those sources in version control. Build it locally before pushing:

```bash
python3 -m pip install -r requirements-dev.txt
python3 scripts/check_markdown_links.py
python3 scripts/build_docs.py
```

After the Pages settings above are complete, push a documentation change to `main` or manually dispatch **documentation**. Verify both the successful deployment run and the returned public `page_url` in a fresh, unauthenticated browser session.

## Create a release

First ensure the main-branch CI run is green and that crate versions match the intended tag. The current reference package version is 0.2.0.

```bash
git checkout main
git pull --ff-only
cargo test --workspace --locked
git tag -a v0.2.0 -m "VERA reference implementation 0.2.0"
git push origin v0.2.0
```

The release workflow tests the workspace on every target, builds the release binary, runs `vera --help` and all eleven scenarios with that binary, and packages:

```text
vera-v0.2.0-x86_64-unknown-linux-gnu.zip
vera-v0.2.0-aarch64-unknown-linux-gnu.zip
vera-v0.2.0-x86_64-apple-darwin.zip
vera-v0.2.0-aarch64-apple-darwin.zip
vera-v0.2.0-x86_64-pc-windows-msvc.zip
vera-v0.2.0-source.zip
SHA256SUMS
```

Manual `workflow_dispatch` builds and smoke-tests archives without publishing a release. This is useful for validating the release pipeline before tagging.

## Verify from outside

Do not use the maintainer's credential cache for acceptance testing:

```bash
git clone https://github.com/SuperInstance/vera.git /tmp/vera-public-check
cd /tmp/vera-public-check
cargo test --workspace --locked
PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
bash examples/run_all.sh
```

For a published release, download `SHA256SUMS` and one archive using the public release URL, then verify the checksum on the target platform. A checksum detects accidental corruption and provides a comparison value; it is **not** an independent release signature. Production consumers should add their own trusted release-signing and provenance policy.

## Failure handling

- **Workflow file push returns 403 / insufficient scopes:** reconnect the publishing integration with workflow permission; do not rename a workflow to pretend that CI is active.
- **Release job cannot create a release:** enable read/write workflow permissions and retain the release job's `contents: write` declaration.
- **Pages build succeeds but no public site appears:** select GitHub Actions as the Pages source and inspect the `github-pages` environment deployment.
- **An archive fails on its target:** do not publish it as supported. Fix the native smoke test or remove that target until it passes.
- **A guide changes behavior claims:** reproduce the behavior, update its test or fixture, and record the result in `docs/PLAYTEST_LOG.md` before publishing the claim.

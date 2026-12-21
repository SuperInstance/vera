# Public-repository acceptance testing

## Method and limits

This document records external-style tests against the public `SuperInstance/vera` repository on 2026-12-22. The developer and newcomer perspectives below are **structured simulated personas backed by real commands**, not interviews or studies with human participants. A successful local command is not presented as a successful GitHub Actions run, release, or Pages deployment.

## Baseline public clone

The repository was cloned through its unauthenticated HTTPS URL into an empty directory. No GitHub credential or private source path was used by the checkout.

Observed on the first public clone:

- Public clone: passed.
- Rust compilation and 17 unit/scenario tests: passed after applying rustfmt to the transferred tree.
- Python policy laboratory: 9 tests passed.
- Formatting gate as initially published: failed on condensed transferred Rust modules.
- Front page: empty at the time of the baseline clone.
- Lockfile: absent at the time of the baseline clone.

These observations led to source synchronization, a use-case-first README, explicit clone and dependency instructions, a lockfile, and an installable binary named `vera`.

## Final fresh-clone developer test

A second anonymous clone was made after publication fixes. The public tree matched the validated local source byte-for-byte apart from the workflow directory awaiting GitHub authorization and the evolving test report itself.

The following were run from that fresh checkout:

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
cargo install --path crates/vera-cli --locked --root /tmp/vera-final-install
/tmp/vera-final-install/bin/vera --help
/tmp/vera-final-install/bin/vera scenarios
bash examples/run_all.sh
python3 scripts/validate_examples.py
python3 scripts/check_markdown_links.py
python3 scripts/build_docs.py
```

Observed results:

- Formatting and strict Clippy passed without modifying the checkout.
- All 17 Rust tests passed.
- All 9 Python tests passed.
- Locked source installation produced an executable named `vera`.
- The installed binary passed all 11 scenarios.
- The complete example collection passed, including expected-negative tamper and truncation checks.
- Five schema/document pairs validated with duplicate-key rejection enabled.
- Local Markdown links passed across 23 documents.
- The strict documentation build produced 25 HTML pages.

## Refined public source acceptance

After residency hardening and release preparation, the public non-workflow tree was compared with the validated local refinement and then cloned anonymously at commit `8e8b9851fa510da34a233249ebf0ff786578fe29`.

Observed from that clean public checkout:

- Formatting and strict Clippy passed.
- All 18 Rust tests passed, including double-release rejection with another lease still active.
- All 9 Python tests and the statistical tutorials passed.
- Cargo and the locked, source-installed `vera` binary each passed all 11 scenarios.
- All executable examples and expected-negative checks passed.
- Five schema/document pairs validated with duplicate-key rejection enabled.
- Package file-list inspection passed for all five crates; dependency-free core assembly packaged 12 files without publishing.
- Local Markdown links passed across 26 documents.
- The strict documentation build produced 27 HTML pages.

The anonymous clone had no `.github/workflows` directory. A separate workflow publication attempt returned `403: Forbidden: insufficient scopes`, so these source results are not presented as hosted CI, Pages, or release success.

## Persona outcomes

| Perspective | Real task performed | Outcome |
|---|---|---|
| Rust systems developer | Fresh clone, locked lint/tests, CLI installation, installed-binary scenario run | Passed; no source edits or local path patches needed |
| Edge-AI / robotics engineer | Read the opening non-goals, adapter boundaries, residency model, and virtual-queue guarantee limits | Passed for expectation-setting; no hardware or hard-real-time capability was inferred |
| AI assurance evaluator | Run trusted-signer verification, replay, forced rejection, tamper and truncation checks, and inconsistent-report scenario | Passed; self-consistency and signer authentication remained visibly distinct |
| Data scientist | Install `policy_lab` into a clean virtual environment and invoke both console scripts | Passed; DM/IPS/DR, calibration, audit, and queue outputs were produced |
| Generic tool seeker | Run generic GitHub and web searches without including `VERA` in the query | Mixed; details below |

These are task-based inspections, not claims about human satisfaction, long-term usability, or production readiness.

## Discovery tests

GitHub repository search was tested both with default metadata search and explicit `in:readme` search:

| Generic query | Observed result |
|---|---|
| Default: `"fail-closed" "AI execution"` | VERA appeared among six results |
| Default: `"verifiable AI runtime"` | No results |
| Default: `"auditable edge AI"` | No results |
| Default: `"off-policy evaluation" "risk calibration"` | No results |
| `in:readme "verifiable AI runtime"` | VERA appeared among six results after the README opening was improved |
| `in:readme "auditable edge AI"` | VERA appeared among nine results in the refined retest |
| `in:readme "off-policy evaluation" "risk calibration"` | VERA appeared |

The README opening now includes “verifiable AI runtime” naturally. A post-publication GitHub README search on 2026-12-22 returned VERA among six results for that phrase; general web indexing remains a separate check.

General web searches for the generic phrases and for `site:github.com/SuperInstance/vera` did not return the new repository during this test. This is an indexing/discoverability limitation, not a repository accessibility failure.

## Improvements made from public testing

1. Lead with problems the toolkit solves, not internal architecture terminology.
2. Add explicit “when to use,” “when not to use,” and role-specific entry paths.
3. Provide anonymous clone commands and install Python prerequisites explicitly.
4. Add a lockfile and locked CI/install commands.
5. Make source installation produce the documented `vera` executable.
6. Link statistical users directly to off-policy evaluation and calibration tutorials.
7. Add contribution, security-reporting, deployment, and external-testing guides.
8. Add strict schema, duplicate-key, Markdown-link, and documentation-build checks.
9. Keep status badges absent until their CI targets actually pass.
10. Keep the `UNLICENSED` status visible. Choosing a redistribution license is an owner decision and remains an adoption consideration; automation must not silently select one.

## Public endpoint and deployment ledger

| Check | Observed evidence |
|---|---|
| Public repository HTTPS response | 200 |
| Public Actions page response | 200; this only proves page accessibility |
| Public Actions workflow inventory | 1 workflow, `Dependabot Updates`; VERA CI, documentation, and release workflows are absent |
| Public Releases page response | 200 |
| Public Releases API | 0 releases; no binary release is claimed |
| Presumed GitHub Pages URL | 404; no documentation deployment is claimed |
| GitHub Actions CI definitions | Prepared and locally exercised; activation requires workflow-capable repository authorization |
| Tagged release workflow | Prepared; no public release or checksum test has occurred |
| Strict documentation build | Passed from the refined anonymous clone with 27 HTML pages |
| Public release archive and checksum | Pending an actual release |
| Public Pages deployment | Pending workflow authorization and Pages configuration |

The remaining activation steps are in [Deployment and release operations](DEPLOYMENT.md). This table should be updated only from observed public results.

## VERA Native visibility check

On 2026-12-22, `https://github.com/SuperInstance/vera-native` returned anonymous HTTP 404 and an unauthenticated HTTPS clone failed. No repository-visibility or administration operation is available through the connected integration. The owner must use **Settings → General → Danger Zone → Change visibility → Make public**, or reconnect an integration with repository-administration authorization. The nine-probe Native laboratory cannot be externally acceptance-tested until that visibility change is actually observed.

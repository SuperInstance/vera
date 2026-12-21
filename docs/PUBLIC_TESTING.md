# Public-repository acceptance testing

## Method and limits

This document records external-style tests against the public `SuperInstance/vera` repository. The developer and newcomer perspectives below are **structured simulated personas backed by real commands**, not interviews or studies with human participants. A successful local command is not presented as a successful GitHub Actions run, release, or Pages deployment.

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

## Persona test matrix

| Perspective | Discovery or task | Acceptance criterion |
|---|---|---|
| Rust systems developer | Clone, run locked tests, install the CLI, invoke it by name | Clean checkout works without local path edits; installed command is `vera` |
| Edge-AI / robotics engineer | Determine whether VERA provides hard-real-time or physical safety | Limitations and required adapters are visible before integration |
| AI assurance evaluator | Find evidence grades, signer authentication, tamper tests, and assurance recomputation | Positive and negative checks are executable and scoped |
| Data scientist | Find DM/IPS/DR, calibration, overlap, and queue experiments without knowing VERA | Python entry points and statistical assumptions are directly linked |
| Generic tool seeker | Search for fail-closed AI execution, verifiable AI runtime, or auditable edge AI | Repository description and opening use terms matching the problem rather than only the project acronym |

## Public improvement themes

1. Lead with problems the toolkit solves, not internal architecture terminology.
2. Provide both source installation and `cargo run` paths.
3. Install Python prerequisites explicitly; do not assume NumPy is present.
4. Link statistical users directly to off-policy evaluation and calibration tutorials.
5. Make production non-goals and adapter boundaries visible above the first command.
6. Keep status badges absent until their CI targets actually pass.
7. Treat CI workflow activation, release download, and Pages response as separate acceptance checks.

## Deployment acceptance ledger

| Check | Current evidence |
|---|---|
| Unauthenticated public clone | Passed |
| Rust and Python suites from public source | Passed after formatting correction; final synchronized tree requires a fresh rerun |
| GitHub Actions CI | Workflow definition prepared; activation requires workflow-capable repository authorization |
| Tagged release workflow | Definition prepared; no release is claimed until a public release exists |
| Public release archive and checksum | Not yet tested |
| Strict documentation build | Passed locally; 24 HTML pages produced |
| GitHub Pages deployment | Not yet tested; Pages source must select GitHub Actions |

The table is intentionally explicit about pending checks. It should be updated only from observed public results.

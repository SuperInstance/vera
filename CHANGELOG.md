# Changelog

All notable changes to the VERA reference toolkit are recorded here. Versions follow Semantic Versioning once published; a crates.io release is not currently claimed.

## Unreleased

### Fixed

- Artifact residency now tracks unique active lease IDs. Releasing a cloned lease twice fails instead of hiding another outstanding lease and permitting premature eviction.

### Added

- Deterministic trajectory contracts for prerequisites, correlated approvals, retry ceilings, forbidden sequences, deadlines, and terminal state, with first-violation localization and explicit incomplete-trace handling.
- `vera-trace` audit, privacy-minimizing incident freeze, and deterministic regression replay commands, plus strict trajectory schemas and safe/incident fixtures.
- Stratified mean-risk calibration with simultaneous named-group budgets, whole-certificate failure when any group is infeasible, and no pooled threshold for unknown groups.
- Executable trajectory and stratified-risk tutorials, a dated runtime-assurance research snapshot, and version-pinned OpenTelemetry interoperability guidance.
- Crate-specific READMEs, scoped package descriptions, repository metadata, keywords, categories, and explicit versions for internal path dependencies.
- A crates.io readiness guide and a security-conscious handoff prompt for a credentialed release agent.
- GitHub issue and pull-request templates, CODEOWNERS, and dependency-update configuration.
- A fresh anonymous-clone acceptance run and a public-registry name-collision finding.
- An evidence-gated productionization program with a root coding-agent guide, Jetson Thor/OCI/WSL/Windows runbooks, and a reusable new-environment template.
- A cross-platform field lab with privacy-minimizing inventories, allowlisted safe experiments, strict schemas, append-only reports, environment-scoped knowledge synthesis, and dependency-aware next actions.

### Changed

- Prepared GitHub workflows now reference immutable action commit SHAs rather than movable tags.
- Release documentation distinguishes local package assembly, dry-run publication, permanent registry publication, GitHub releases, and Pages deployment.

## 0.2.0

- Rust reference workspace for outcome contracts, fail-closed policy selection, decision evidence, runtime verification, artifact residency, and Skill Capsules.
- `vera` CLI with demonstrations, eleven scenarios, trusted-key ledger verification, and decision replay.
- Python policy laboratory with direct, IPS, and doubly robust estimators plus risk-calibration experiments.
- Positive and negative examples, ten tutorials, schemas, strict documentation build, and prepared CI/release/Pages workflows.

# Prompt for a credentialed crates.io release agent

Copy the following prompt to an agent that has the crates.io credential. The bracketed owner decisions must be filled or explicitly obtained by that agent before permanent publication.

```text
You are the release engineer for https://github.com/SuperInstance/vera. Your task is to make the Rust workspace packages ready for crates.io, publish one approved version of each crate, and verify the published result from a clean external consumer environment.

SECURITY AND OWNERSHIP
- Publication is effectively permanent: versions cannot be overwritten. Do not publish until the owner explicitly supplies the license and package-name decisions below.
- Never reveal, commit, log, or place the crates.io token in source, prompts, issues, shell history, or command lines visible in process listings. Use the secure credential environment provided to you. Do not send the token to any service other than the intended registry.
- Do not choose a license, claim an existing crate name, add owners, yank a release, change repository visibility, or publish a second corrective version without explicit owner approval.
- Do not use --no-verify for actual publication. Do not bypass permission or authentication errors.

KNOWN STARTING STATE
- Workspace version: 0.2.0.
- All five crates currently inherit publish = false and license = "UNLICENSED".
- On 2026-12-22, vera-core was already owned by an unrelated graphics project. The current names vera-policy, vera-ledger, vera-runtime, and vera-cli returned “does not exist”; availability must be rechecked.
- Candidate replacement names vera-ai-core, vera-ai-policy, vera-ai-ledger, vera-ai-runtime, and vera-ai-cli also returned “does not exist” on that date. These are suggestions only, not approved names.
- Package descriptions, crate READMEs, repository metadata, keywords/categories, and internal dependency versions have been prepared in the current main branch. Review them rather than assuming they are correct after renaming.
- Package file-list inspection passed for all five crates, and dependency-free core package assembly passed. Dependent package assembly is currently blocked by the unresolved core registry dependency; this is not a completed five-crate dry run.

REQUIRED OWNER DECISIONS BEFORE PUBLICATION
- Approved SPDX license expression or exact license-file arrangement: [OBTAIN EXPLICIT ANSWER]
- Approved package name for each of core, ledger, policy, runtime, and CLI: [OBTAIN EXPLICIT ANSWER]
- Approved release version: [OBTAIN EXPLICIT ANSWER]
- Approved crates.io owner/account and token scope: [VERIFY WITHOUT EXPOSING THE TOKEN]
Stop if any item is unresolved.

EXECUTION
1. Clone the public repository anonymously into a clean directory. Record the source commit and ensure the working tree is clean. Read README.md, docs/CRATES_IO_PUBLISHING.md, docs/GUARANTEES.md, docs/DEPLOYMENT.md, and SECURITY.md.
2. Recheck every proposed registry name using an identified, rate-limit-respecting request. If a name is occupied, stop and request another owner decision. Do not treat network/authorization failures as availability.
3. Apply the approved license and package mapping. Keep existing Rust import names stable where practical with dependency rename syntax, for example:
   vera-core = { package = "vera-ai-core", path = "../vera-core", version = "0.2.0" }
   Update all internal path dependencies to include the approved version. Enable publication deliberately only after all metadata is correct. Update crate READMEs and release/install documentation.
4. Inspect cargo package --list for every crate. Ensure no credentials, private evidence, build output, unrelated assets, or unintended files are packaged. Inspect generated .crate contents and sizes.
5. Run and pass:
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
6. Run cargo publish --dry-run --locked for each crate in dependency order: core, ledger, policy, runtime, CLI. Fix metadata or package construction and rerun until every dry run succeeds. Do not permanently publish from a dirty or unreviewed tree.
7. Commit the exact release source and obtain owner confirmation of the final diff, version, names, and license if your operating instructions require it. Then publish each crate once in the same dependency order. Wait for registry index propagation between dependent publications using bounded read-only checks.
8. If any publish call times out or disconnects, treat publication state as unknown. Query the registry before retrying. Never issue a blind second publish. Report authentication, permission, validation, name-collision, rate-limit, and transport failures separately.
9. After all five packages are visible, create a fresh temporary consumer environment. Resolve each library to the intended package/version and install the CLI from crates.io, not from a local path. Run the installed `vera --help` and `vera scenarios`; require all eleven scenarios to pass. Check that crate pages/READMEs belong to this VERA project.
10. Report the exact source commit, approved license, package mapping, version, five crate URLs, owner account, dry-run receipts, publish receipts, external install command, and scenario totals. Clearly separate completed, failed, and unmeasured steps. Do not claim a GitHub release, Pages deployment, or CI success unless separately observed.

Finish by updating CHANGELOG.md, docs/CRATES_IO_PUBLISHING.md, README.md, and docs/PUBLIC_TESTING.md with only observed release facts. Keep the token out of every artifact.
```

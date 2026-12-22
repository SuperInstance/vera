# Security and assurance notes

## Threat model

The reference design assumes generators, retrieval content, cloud responses, and proposed capsules may be incorrect or adversarial. It also assumes recorded files may be modified after execution. It does not attempt to solve compromised hardware, a compromised root signing key, malicious privileged operators, or unmodeled physics.

## Mandatory deployment controls

- Run model-generated code and verifiers in separate, resource-limited sandboxes.
- Use explicit capability permissions for tools, retrieval, network, and actuators.
- Keep the safety fallback independent of generative execution.
- Protect signing keys with an approved key-management adapter; rotate and revoke them.
- Pin independently trusted public keys for checkpoint authentication.
- Retain signed checkpoints outside the writable ledger namespace.
- Authenticate capsule authors and reviewers, and record their approvals.
- Apply size limits, deadlines, cancellation, and output validation to every external call.
- Redact and minimize cloud-bound evidence according to contract policy.
- Treat synthetic teacher cases as unverified candidates until independently checked.
- Put a reviewed enforcement adapter in the action path when a rule must prevent side effects; the trajectory audit preview alone is not an interceptor.

## Checkpoint self-consistency versus authenticity

`LedgerCheckpoint::verify()` uses the public key embedded in the checkpoint. It proves that the signature is valid for that embedded key and payload. It does not prove that a trusted signer created the checkpoint.

Playtesting confirmed that a replacement key and valid replacement signature pass this self-consistency check. Use `verify_with_trusted_key()` or CLI `--trusted-key` to authenticate the signer. The trusted key must arrive through an independent, protected configuration path.

## Ledger limitations

A local attacker able to rewrite the entire ledger can also replace its head. A checkpoint retained only beside the ledger therefore provides limited protection against such an attacker. Export checkpoints to append-only or independently administered storage. A fixed CLI demonstration key is not a deployment mechanism.

A valid chain proves consistency of retained records, not completeness of sensing or the absence of selective logging. Operational controls must address those risks.

## Verifier changes

Verification is a separate trust domain. Do not bundle automatic verifier modification with capability promotion. Review semantic predicate changes independently, retain old adversarial suites, and compare results under a frozen evaluation policy.

## Evidence validation

Decision-record ingestion now recomputes assurance reports against their contract and candidate. This prevents inconsistent internal acceptance or claims, but it does not prove that a malicious generator produced useful evidence in the first place. Authenticate producers and protect execution environments.

## Trajectory and regression data

Trajectory checks cannot detect events omitted from the retained trace. Protect capture completeness and ordering, mark sampled or uncertain telemetry incomplete, and never sort malformed events into a passing sequence. Review event-schema changes as assurance-policy changes.

Regression freezing minimizes payload fields but does not anonymize identifiers, timestamps, hashes, or contract literals. Review real incident cases before export or publication. Replay hashes provide tamper comparison, not trusted provenance; use authenticated ledger evidence where required.

## Statistical misuse

Do not expose an unversioned risk number to an operator. A certificate must name its population and evidence origin. If the certificate is absent, stale, or for another capsule, the fail-closed path is required. A stratified certificate must not lend a threshold to an unknown group, and one failed group cannot be removed to manufacture a passing result. Simulation and synthetic labels must remain identifiable throughout training and incident review.

## Supply chain

Pin Rust and Python dependencies in deployment, review lockfile changes, generate software bills of materials, sign release artifacts, and test adapter binaries in their actual runtime environments. Repository CI checks reference-code behavior, not the security of a downstream deployment.

# Oracle Cloud Infrastructure agent runbook

## Mission

Establish a portable server baseline on OCI or Oracle Linux, then prototype one least-privilege evidence service with trusted key custody, independent checkpoint retention, restoration, and explicit degraded-network behavior. The baseline requires no cloud resources and incurs no cloud cost.

## Agent assignment

Use the copy-paste prompt in the [field-lab guide](README.md) with:

```text
environment label: oracle-oci-aarch64-01 or oracle-linux-x86-01
platform: oracle-oci
runbook: docs/field-lab/ORACLE_OCI.md
```

Record architecture and image version; do not put tenancy OCIDs, instance OCIDs, compartment names, public IPs, hostnames, or metadata responses in public reports.

## Local-first baseline

```bash
uname -m
cat /etc/os-release
python3 --version
rustc --version
cargo --version
python3 -m pip install -r requirements-dev.txt
python3 field_lab/run.py --environment oracle-oci-aarch64-01 --platform oracle-oci --all-safe
python3 field_lab/synthesize.py
```

Use the actual environment label consistently. An OCI CLI installation is not needed for this baseline. The inventory probe deliberately does not contact instance metadata or enumerate credentials.

Do not create instances, buckets, vaults, keys, dynamic groups, IAM policies, retention rules, or network changes without an owner-approved experiment plan, budget, compartment, and cleanup procedure.

## Experiment sequence

| Order | Experiment | First deliverable |
|---:|---|---|
| 1 | `ledger.crash-consistency` | Disposable filesystem and restart results for the actual image |
| 2 | `keys.trusted-signer` | Local trusted-key substitution, rotation, and revocation tests |
| 3 | `oci.kms-signer` | Owner-approved algorithm and custody design with negative IAM tests |
| 4 | `oci.checkpoint-retention` | Disposable bucket, independent checkpoint, truncation detection, restore |
| 5 | `oci.network-partition` | Owner-approved DNS/timeout/partition tests with idempotency evidence |
| 6 | `risk.shift-response` | Version invalidation and recalibration using real pilot data when available |

## Critical OCI known-unknowns

### Signer algorithms and custody

VERA's demonstration checkpoint uses Ed25519. OCI Vault documents RSA and ECDSA asymmetric signing options; do not silently replace Ed25519 or claim direct compatibility. `oci.kms-signer` must introduce a versioned algorithm policy and migration tests, or document why a different custody design is appropriate.

Separate:

- workload identity allowed to request a signature;
- verification principals holding trusted public keys;
- key administrators allowed rotation or management;
- deployment approvers;
- audit-log readers.

The workload should not be able to approve its own verifier, rotate its trust root, or delete independent evidence.

### Retention and restoration

OCI Object Storage retention can protect objects, but **locking a retention rule is irreversible**. Do not lock a rule in an experiment. Start with an owner-approved disposable bucket and an unlocked time-bound configuration, and document cleanup. Retention is not signer authentication and does not prove that the retained evidence is complete.

Test restoration, not only upload. Modify and truncate local evidence, substitute keys, expire credentials, and verify that stale or incomplete evidence fails closed.

### Metadata and identity

Where supported, use current OCI guidance for IMDSv2 and least-privilege workload identity. Do not query metadata during the default probe. If an approved adapter requires metadata, collect only necessary non-secret fields, protect responses, and test denial paths. Never include session tokens, certificates, private keys, or full metadata responses in a field report.

## First production candidate

A good first OCI candidate is an **offline ledger/checkpoint verification and restore service** with no authority to execute model-proposed actions. It should demonstrate:

1. trusted verification with versioned signer policy;
2. independently retained checkpoints and tested restoration;
3. least-privilege workload identity and audit logs;
4. bounded network retries with no duplicate side effects;
5. explicit behavior when KMS, Object Storage, DNS, or time synchronization is unavailable;
6. resource, cost, retention, and incident-runbook measurements.

A model-execution gateway is a later candidate and additionally requires pre-action mediation and domain-specific acceptance evidence.

## OCI handoff additions

Include:

- image, architecture, kernel, Rust, Python, and OCI SDK/CLI versions where used;
- resource shapes and counts without tenancy identifiers;
- IAM capability tests described by permission, not secret policy dumps;
- signer algorithm/version and rotation/revocation observations;
- bucket retention state without irreversible changes;
- restore, truncation, timeout, retry, and duplicate-execution results;
- measured cost and cleanup status;
- unavailable-region, availability, durability, and compliance non-claims.

## Official references

- [OCI Vault and Key Management overview](https://docs.oracle.com/iaas/Content/KeyManagement/Concepts/keyoverview.htm)
- [OCI Vault IAM policy reference](https://docs.oracle.com/iaas/Content/Identity/Reference/keypolicyreference.htm)
- [Object Storage retention rules and irreversible locking](https://docs.oracle.com/iaas/Content/Object/Tasks/usingretentionrules.htm)
- [OCI guidance on upgrading instances to IMDSv2](https://docs.oracle.com/en/learn/update-compute-imds/index.html)

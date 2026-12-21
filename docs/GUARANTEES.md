# Guarantee boundaries

VERA separates what is proven from what is estimated or assumed. This document is normative for interpreting repository outputs.

## Evidence classes

`ProofGrade` has four values:

- `proven`: a deterministic predicate under listed assumptions.
- `calibrated`: a statistical statement for a named population, method, and version.
- `tested`: empirical evidence without a probability guarantee.
- `assumed`: an unverified operational assumption.

`EvidenceOrigin` independently identifies physical observation, deterministic recheck, recorded replay, simulation, model judgment, or synthetic generation. A high grade cannot upgrade the origin of the underlying evidence.

## Deterministic verification

A passing check establishes only its `predicate_id` and `scope`. For example, `artifact.exact_json_match` establishes equality with one expected JSON value. It says nothing about physical safety, semantic completeness, or whether the expected value was appropriate.

Implementing `DeterministicVerifier` does not itself prove determinism. Production verifiers require controlled binaries, inputs, environment, and resource limits.

## Risk certificates

A `RiskCertificate` binds:

- loss definition;
- upper mean loss and target `alpha`;
- uncertainty parameter `delta` where applicable;
- calibration-set hash;
- capsule hash;
- risk class and sample size.

The Python lab selects an acceptance threshold using a simultaneous Hoeffding upper bound over a fixed threshold grid. Under independent, identically distributed calibration samples and bounded loss, this provides a high-probability statement about **mean unsafe-acceptance rate on the calibration population**.

It does not provide:

- conditional risk for each task;
- coverage after arbitrary distribution shift;
- automatic validity for a new capsule;
- physical ground truth from model-judged labels;
- safety when mandatory deterministic checks are incomplete.

If no threshold meets the requirement, calibration returns `None`. Any capsule or operating-domain change invalidates the certificate unless a separately reviewed analysis establishes otherwise.

## Off-policy evaluation

The Python lab implements target-policy mean-loss estimators.

For logged action \(A\), behavior propensity \(e(A\mid X)\), target policy \(\pi\), observed loss \(L\), and outcome model \(\hat Q\):

\[
\hat V_{DR}=\frac1N\sum_i\left[\sum_a\pi(a\mid X_i)\hat Q(X_i,a)+\frac{\pi(A_i\mid X_i)}{e(A_i\mid X_i)}(L_i-\hat Q(X_i,A_i))\right].
\]

Validity depends on assumptions including accurate logged behavior probabilities, adequate overlap, well-defined potential outcomes, and appropriate outcome-model estimation. The demo uses uniform behavior and an oracle-plus-noise model solely to exercise estimator mechanics.

The estimator does not reveal physical counterfactuals, guarantee finite-sample regret, or make clipped updates unbiased. Importance-weight caps return biased weights by design; deployments must report that bias and effective sample size.

Multi-step adaptive execution requires sequential off-policy methods or treatment of a complete deterministic plan as the logged action. Do not apply the single-step formula to adaptive traces without that analysis.

## Virtual queues and deadlines

`VirtualQueue` implements:

\[
Z_{k+1}=\max(0,Z_k+g_k-b_k).
\]

This is a building block for average-budget control. It does not prove worst-case latency, hard deadlines, thermal safety, or freedom from overload. Those require admission control, resource reservation, load shedding, and domain-specific schedulability analysis.

## Ledger and replay

Hashing binds retained bytes. Ed25519 checkpoints bind a sequence and head hash to a key. `verify()` checks self-consistency with the embedded key; signer authentication requires `verify_with_trusted_key()` and an independently trusted public key. These mechanisms do not establish sensor authenticity, complete capture, correct semantics, or secure key custody. Independently retain checkpoints and protect keys through a deployment adapter.

Decision replay is deterministic by construction. Universal GPU and physical-world replay are explicitly not claimed.

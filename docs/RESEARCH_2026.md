# Runtime assurance research snapshot — 2026-12-23

## Scope and method

This is a dated, qualitative research snapshot for VERA, not a leaderboard or a claim of comprehensive coverage. The search covered runtime agent enforcement, trajectory verification, incident replay, conformal and group-aware risk control, agent observability, and evaluation tooling. Candidates were selected for architectural fit, executable ideas, and explicit failure boundaries—not repository stars.

The central conclusion is that VERA should remain a **verifiable control and evidence plane**. It should not become another agent framework, trace viewer, evaluation suite, or learned judge.

## High-value findings

### 1. Artifact checks need trajectory context

[AgentSpec](https://arxiv.org/abs/2503.18666), accepted at ICSE 2026, specifies runtime rules through triggers, predicates, and enforcement. Its [reference repository](https://github.com/haoyuwang99/AgentSpec) demonstrates integration with agent execution. The useful lesson is that declarative rules can be small, inspectable, and separate from the model.

[TrajAD](https://arxiv.org/abs/2602.06443) formulates trajectory anomaly detection with precise error localization for rollback-and-retry. It reports that general-purpose LLMs struggle to localize procedural anomalies and trains a specialized process verifier instead.

**Adopted:** a deterministic trajectory-contract research preview in `policy_lab/src/vera_policy/trajectory.py`. It checks event order, prerequisites, correlated approvals, retry ceilings, contiguous forbidden sequences, deadlines, and terminal state. Audits localize the first blocking rule and event.

**Deliberately different:** VERA does not call a learned anomaly score a proof. Its current preview audits retained events or live prefixes; it does not intercept a tool call before side effects. Malformed ordering is rejected rather than repaired by sorting.

### 2. Incident evidence should become executable regression input

Evaluation and observability systems increasingly make traces available for inspection and dataset construction. Relevant ecosystems include [Langfuse](https://github.com/langfuse/langfuse), [MLflow](https://github.com/mlflow/mlflow), [Opik](https://github.com/comet-ml/opik), and [Arize Phoenix](https://github.com/Arize-ai/phoenix). Evaluation and red-teaming tools such as [Promptfoo](https://github.com/promptfoo/promptfoo), [DeepEval](https://github.com/confident-ai/deepeval), [Ragas](https://github.com/explodinggradients/ragas), [garak](https://github.com/NVIDIA/garak), and [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) cover complementary testing workflows.

**Adopted:** `vera-trace freeze` turns an incident and its contract into a versioned regression case. `vera-trace replay` checks status, first violation rule, and projected trace hash. Only payload fields referenced by the contract are retained; unrelated prompts, credentials, approver identities, and tool output are excluded by default.

**Boundary:** the regression bundle is not a signed incident ledger, a complete forensic capture, or proof that the contract contains every important rule. Contract literals are retained and must also be reviewed for sensitivity.

### 3. Aggregate calibration can hide a failing population

[Beyond Aggregate Risk: Role-Stratified Conformal Risk Control for LLM Tool Calls](https://arxiv.org/abs/2607.24343) motivates role/field-specific risk budgets and direct certification of high-risk groups. It also emphasizes that certificates do not automatically survive distribution shift.

**Adopted:** `calibrate_stratified_acceptance_thresholds` divides global `delta` equally across named strata, then applies VERA's existing fixed-grid Hoeffding union bound within each group. Every group must meet the same `alpha`; one infeasible group invalidates the entire certificate. Unknown groups receive no threshold.

**Boundary:** this is stratified bounded-mean calibration, not a claim to reproduce the paper's conformal method or empirical results. It does not certify individual tasks, unseen groups, shifted populations, or noisy labels. See [Tutorial 12](../tutorials/12-stratified-risk.md).

### 4. Telemetry interoperability is not acceptance evidence

The [OpenTelemetry GenAI semantic conventions](https://github.com/open-telemetry/semantic-conventions-genai) now live in a dedicated repository covering GenAI spans, metrics, events, MCP, and provider conventions. Its development schema URLs make version identity explicit.

**Adopted:** an [integration mapping](OPENTELEMETRY.md) for VERA-owned evidence attributes and trajectory normalization.

**Deferred:** a live OTLP exporter. Adapters should pin exact instrumentation and semantic-convention versions, test golden spans, keep prompt content opt-in, and treat sampled or incomplete telemetry as incomplete evidence. A pretty trace is not a verification result.

## Decision table

| Idea | Decision | Reason |
|---|---|---|
| Declarative trajectory rules | Adopt in Python research preview | Deterministic, inspectable, useful with existing evidence model |
| First-violation localization | Adopt | Makes rollback and regression triage concrete |
| Learned trajectory anomaly detector | Defer | Requires datasets, calibration, and separate evidence labels |
| Automatic LLM-generated policy deployment | Reject | Generation cannot grant itself enforcement authority |
| Full-payload incident archives | Reject as default | Unnecessary secret and privacy exposure |
| Incident-to-CI bundles | Adopt | Converts observed failures into repeatable checks |
| Pooled threshold for every group | Reject for named strata | Weak minorities can disappear inside aggregate performance |
| Equal `delta` split across groups | Adopt as transparent baseline | Simple simultaneous bound; adaptive allocation can come later |
| New observability backend | Reject | Outside VERA's differentiator |
| OTLP interoperability | Document now; implement later | Useful, but moving conventions need pinning and contract tests |
| Rust-core trajectory promotion | Defer | Prove semantics and fixtures in the lab before expanding core API |

## Next research gates

1. Compare deterministic first-violation localization with incident-labeled rollback points; do not assume they are identical.
2. Measure rule coverage against real adapter incidents and record missed-failure cases.
3. Evaluate group-specific utility cost, sample requirements, and intersectional strata before adding adaptive `delta` allocation.
4. Investigate anytime-valid or sequential risk control for monitored streams without reusing a fixed-batch certificate.
5. Prototype an OTel adapter against one pinned convention version with golden-span and incomplete-trace tests.
6. Promote trajectory checks to Rust only after the Python schema and semantics stabilize through use.

No external implementation code was copied into the repository.

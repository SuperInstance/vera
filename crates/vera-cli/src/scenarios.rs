use std::collections::BTreeMap;

use anyhow::Result;
use serde_json::{Value, json};
use vera_core::{CloudPolicy, EvidenceOrigin, EvidenceRef, RiskClass};
use vera_policy::{PolicyError, PolicyWeights, select_plan};
use vera_runtime::{
    ArtifactResidency, CapsuleController, CapsuleError, CapsuleKind, CapsuleManifest,
    ResidencyError,
};

use crate::common::{demo_certificate, demo_contract, demo_plan, demo_runtime};

fn outcome(name: &str, passed: bool, observed: Value) -> Value {
    json!({"name": name, "passed": passed, "observed": observed})
}

pub async fn run_all() -> Result<Vec<Value>> {
    let mut results = Vec::new();

    let low = demo_contract(RiskClass::Low, CloudPolicy::Forbidden, None);
    let local = demo_plan("local");
    let choice = select_plan(
        &low,
        std::slice::from_ref(&local),
        PolicyWeights::default(),
        0.0,
        0.25,
    )?;
    let (_, report) = demo_runtime()
        .execute_plan(&low, &local, &json!({}))
        .await?;
    results.push(outcome(
        "accepted_local_artifact",
        report.accepted() && choice.selected_plan_id == "local",
        json!({"accepted": report.accepted(), "claims": report.verified_claims.len()}),
    ));

    let (_, rejected) = demo_runtime()
        .execute_plan(&low, &local, &json!({"force_invalid": true}))
        .await?;
    results.push(outcome(
        "rejected_invalid_artifact",
        !rejected.accepted() && !rejected.rejection_reasons.is_empty(),
        json!({"accepted": rejected.accepted(), "reasons": rejected.rejection_reasons}),
    ));

    let high = demo_contract(RiskClass::High, CloudPolicy::Forbidden, None);
    let mut too_slow = demo_plan("too_slow");
    too_slow.predicted.latency_ms = 1_001;
    let no_deadline_plan = select_plan(&high, &[too_slow], PolicyWeights::default(), 0.0, 0.25);
    results.push(outcome(
        "infeasible_deadline_fails_closed",
        matches!(no_deadline_plan, Err(PolicyError::NoFeasiblePlan(_))),
        json!({"error": no_deadline_plan.err().map(|e| e.to_string())}),
    ));

    let gated = demo_contract(RiskClass::High, CloudPolicy::Forbidden, Some(0.1));
    let missing_certificate = select_plan(
        &gated,
        std::slice::from_ref(&local),
        PolicyWeights::default(),
        0.0,
        0.25,
    );
    results.push(outcome(
        "missing_risk_certificate_fails_closed",
        matches!(missing_certificate, Err(PolicyError::NoFeasiblePlan(_))),
        json!({"error": missing_certificate.err().map(|e| e.to_string())}),
    ));

    let mut certified = demo_plan("certified_local");
    certified.risk_certificate = Some(demo_certificate(0.05, RiskClass::High));
    let certified_choice = select_plan(
        &gated,
        std::slice::from_ref(&certified),
        PolicyWeights::default(),
        0.0,
        0.25,
    )?;
    let (_, certified_report) = demo_runtime()
        .execute_plan(&gated, &certified, &json!({}))
        .await?;
    results.push(outcome(
        "version_bound_certificate_permits_plan",
        certified_choice.selected_plan_id == "certified_local" && certified_report.accepted(),
        json!({"selected": certified_choice.selected_plan_id, "accepted": certified_report.accepted()}),
    ));

    let mut cloud = demo_plan("cloud_lower_predicted_loss");
    cloud.uses_cloud = true;
    cloud.predicted.expected_loss = 0.0;
    cloud.predicted.cloud_cost_usd = Some(0.001);
    let cloud_choice = select_plan(
        &low,
        &[local.clone(), cloud],
        PolicyWeights::default(),
        0.0,
        0.25,
    )?;
    results.push(outcome(
        "cloud_forbidden_rejected_with_reason",
        cloud_choice.selected_plan_id == "local"
            && cloud_choice
                .rejected_plans
                .contains_key("cloud_lower_predicted_loss"),
        json!({"selected": cloud_choice.selected_plan_id, "rejected": cloud_choice.rejected_plans}),
    ));

    let plan_a = demo_plan("a");
    let plan_b = demo_plan("b");
    let exploratory = select_plan(
        &low,
        &[plan_a.clone(), plan_b.clone()],
        PolicyWeights::default(),
        1.0,
        0.9,
    )?;
    let high_no_exploration =
        select_plan(&high, &[plan_a, plan_b], PolicyWeights::default(), 1.0, 0.9)?;
    results.push(outcome(
        "exploration_is_risk_aware_and_replayable",
        exploratory.selected_plan_id == "b"
            && exploratory.replay_selected_plan()? == "b"
            && high_no_exploration.selected_plan_id == "a"
            && high_no_exploration.propensities["b"] == 0.0,
        json!({
            "low_risk": exploratory.propensities,
            "high_risk": high_no_exploration.propensities,
        }),
    ));

    let mut unknown_energy = demo_plan("unknown_energy");
    unknown_energy.predicted.energy_joules = None;
    let unknown_result = select_plan(&low, &[unknown_energy], PolicyWeights::default(), 0.0, 0.25);
    results.push(outcome(
        "unknown_resource_does_not_satisfy_hard_budget",
        matches!(unknown_result, Err(PolicyError::NoFeasiblePlan(_))),
        json!({"error": unknown_result.err().map(|e| e.to_string())}),
    ));

    let mut artifact = ArtifactResidency::cold("model-a");
    let generation = artifact.begin_load()?;
    artifact.finish_load(generation)?;
    let lease = artifact.acquire_lease()?;
    let blocked = artifact.begin_eviction() == Err(ResidencyError::OutstandingLeases);
    artifact.release_lease(lease)?;
    artifact.begin_eviction()?;
    artifact.finish_eviction()?;
    results.push(outcome(
        "residency_lease_blocks_then_permits_eviction",
        blocked && artifact.state == vera_runtime::ResidencyState::ColdOnNvme,
        json!({"blocked_with_lease": blocked, "final_state": artifact.state}),
    ));

    let manifest = CapsuleManifest {
        schema_version: "vera.capsule.v1".into(),
        capsule_id: "verifier-change".into(),
        version: "1".into(),
        kind: CapsuleKind::VerifierChangeRequest,
        created_by: "author".into(),
        artifact_hashes: BTreeMap::from([("verifier".into(), "hash".into())]),
        evaluation_evidence: vec![EvidenceRef {
            evidence_id: "shadow-suite".into(),
            evidence_hash: "evidence-hash".into(),
            origin: EvidenceOrigin::Simulation,
        }],
        parent_hash: None,
    };
    let mut capsule = CapsuleController::new(manifest)?;
    capsule.begin_shadow_replay()?;
    let self_review_blocked = matches!(
        capsule.approve_canary("author"),
        Err(CapsuleError::IndependentReviewRequired)
    );
    capsule.approve_canary("independent-reviewer")?;
    capsule.activate("independent-reviewer")?;
    results.push(outcome(
        "verifier_change_requires_independent_review",
        self_review_blocked && capsule.state == vera_runtime::CapsuleState::Active,
        json!({"self_review_blocked": self_review_blocked, "state": capsule.state}),
    ));

    let (candidate, mut inconsistent_report) = demo_runtime()
        .execute_plan(&low, &local, &json!({}))
        .await?;
    inconsistent_report.contract_hash = "forged".into();
    results.push(outcome(
        "inconsistent_assurance_report_is_rejected",
        inconsistent_report.validate_for(&low, &candidate).is_err(),
        json!({"validation_failed_as_expected": true}),
    ));

    Ok(results)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn every_documented_scenario_passes() {
        let results = run_all().await.unwrap();
        assert_eq!(results.len(), 11);
        assert!(results.iter().all(|result| result["passed"] == true));
    }
}

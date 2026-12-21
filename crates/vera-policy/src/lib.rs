//! Deterministic, fail-closed plan selection.
//!
//! The router prices predicted loss and resource use. Statistical estimates
//! remain predictions; hard contract constraints are checked independently.

use std::collections::{BTreeMap, BTreeSet};

use serde::{Deserialize, Serialize};
use thiserror::Error;
use vera_core::{
    CloudPolicy, CoreError, ExecutionPlan, OutcomeContract, PolicyChoice, RiskClass,
    replay_categorical_choice,
};

#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct PolicyWeights {
    pub failure_cost: f64,
    pub latency_per_ms: f64,
    pub energy_per_joule: f64,
    pub cloud_per_usd: f64,
    pub memory_per_byte: f64,
}

impl Default for PolicyWeights {
    fn default() -> Self {
        Self {
            failure_cost: 100.0,
            latency_per_ms: 0.001,
            energy_per_joule: 0.01,
            cloud_per_usd: 1.0,
            memory_per_byte: 0.0,
        }
    }
}

#[derive(Debug, Error)]
pub enum PolicyError {
    #[error(transparent)]
    Core(#[from] CoreError),
    #[error("invalid policy: {0}")]
    Invalid(String),
    #[error("no feasible plan; contract fallback is required: {0:?}")]
    NoFeasiblePlan(Vec<String>),
}

/// Selects a plan and records the full categorical distribution needed for
/// deterministic decision replay and off-policy evaluation.
pub fn select_plan(
    contract: &OutcomeContract,
    offers: &[ExecutionPlan],
    weights: PolicyWeights,
    requested_epsilon: f64,
    random_draw: f64,
) -> Result<PolicyChoice, PolicyError> {
    contract.validate()?;
    validate_weights(weights)?;
    if !requested_epsilon.is_finite() || !(0.0..=1.0).contains(&requested_epsilon) {
        return Err(PolicyError::Invalid("epsilon must be in [0, 1]".into()));
    }
    if !random_draw.is_finite() || !(0.0..1.0).contains(&random_draw) {
        return Err(PolicyError::Invalid("random_draw must be in [0, 1)".into()));
    }

    let mut unique = BTreeSet::new();
    let mut feasible = BTreeMap::new();
    let mut costs = BTreeMap::new();
    let mut rejected_plans = BTreeMap::new();

    for plan in offers {
        if !unique.insert(plan.plan_id.clone()) {
            return Err(PolicyError::Invalid(format!(
                "duplicate plan_id: {}",
                plan.plan_id
            )));
        }
        if let Err(error) = plan.predicted.validate() {
            rejected_plans.insert(plan.plan_id.clone(), error.to_string());
            continue;
        }
        if let Err(reason) = check_hard_constraints(contract, plan) {
            rejected_plans.insert(plan.plan_id.clone(), reason);
            continue;
        }
        match expected_cost(plan, weights)? {
            Some(cost) => {
                costs.insert(plan.plan_id.clone(), cost);
                feasible.insert(plan.plan_id.clone(), plan);
            }
            None => {
                rejected_plans.insert(
                    plan.plan_id.clone(),
                    "missing resource prediction needed for pricing".into(),
                );
            }
        }
    }

    if feasible.is_empty() {
        return Err(PolicyError::NoFeasiblePlan(
            rejected_plans
                .iter()
                .map(|(id, reason)| format!("{id}: {reason}"))
                .collect(),
        ));
    }

    let best_id = feasible
        .keys()
        .min_by(|left, right| {
            costs[*left]
                .total_cmp(&costs[*right])
                .then_with(|| left.cmp(right))
        })
        .expect("non-empty feasible set")
        .clone();

    // Never explore live high-risk or safety-critical actions. Audits for
    // those classes must use an approved shadow/test environment.
    let epsilon = match contract.risk_class {
        RiskClass::High | RiskClass::SafetyCritical => 0.0,
        RiskClass::Low | RiskClass::Medium => requested_epsilon,
    };
    let count = feasible.len() as f64;
    let propensities: BTreeMap<String, f64> = feasible
        .keys()
        .map(|id| {
            let probability = epsilon / count + if id == &best_id { 1.0 - epsilon } else { 0.0 };
            (id.clone(), probability)
        })
        .collect();
    let selected_plan_id = replay_categorical_choice(&propensities, random_draw)?;

    Ok(PolicyChoice {
        policy_version: "vera.policy.value-of-computation.v1".into(),
        candidate_plan_ids: feasible.keys().cloned().collect(),
        rejected_plans,
        propensities,
        selected_plan_id,
        random_draw,
    })
}

fn validate_weights(weights: PolicyWeights) -> Result<(), PolicyError> {
    let values = [
        weights.failure_cost,
        weights.latency_per_ms,
        weights.energy_per_joule,
        weights.cloud_per_usd,
        weights.memory_per_byte,
    ];
    if values.iter().any(|v| !v.is_finite() || *v < 0.0) {
        return Err(PolicyError::Invalid(
            "policy weights must be finite and non-negative".into(),
        ));
    }
    Ok(())
}

fn check_hard_constraints(contract: &OutcomeContract, plan: &ExecutionPlan) -> Result<(), String> {
    if plan.uses_cloud && contract.cloud_policy != CloudPolicy::Allowed {
        return Err("synchronous cloud execution is forbidden by contract".into());
    }
    let predicted = &plan.predicted;
    if predicted.latency_ms > contract.budget.deadline_ms {
        return Err("predicted latency exceeds deadline".into());
    }
    check_upper_bound(
        "energy",
        predicted.energy_joules,
        contract.budget.max_energy_joules,
    )?;
    check_upper_bound(
        "memory",
        predicted.memory_bytes.map(|v| v as f64),
        contract.budget.max_memory_bytes.map(|v| v as f64),
    )?;
    if plan.uses_cloud {
        check_upper_bound(
            "cloud cost",
            predicted.cloud_cost_usd,
            contract.budget.max_cloud_cost_usd,
        )?;
    }
    if let Some(ceiling) = contract.risk_ceiling {
        let cert = plan
            .risk_certificate
            .as_ref()
            .ok_or("missing required risk certificate")?;
        cert.validate().map_err(|error| error.to_string())?;
        if !cert.applies_to(&contract.capsule_hash, contract.risk_class) {
            return Err("risk certificate version or risk class mismatch".into());
        }
        if cert.upper_mean_loss > ceiling {
            return Err("risk certificate exceeds contract ceiling".into());
        }
    }
    Ok(())
}

fn check_upper_bound(name: &str, predicted: Option<f64>, limit: Option<f64>) -> Result<(), String> {
    match (predicted, limit) {
        (Some(value), Some(limit)) if value <= limit => Ok(()),
        (Some(_), Some(_)) => Err(format!("predicted {name} exceeds budget")),
        (None, Some(_)) => Err(format!("missing {name} prediction for hard budget")),
        _ => Ok(()),
    }
}

fn expected_cost(plan: &ExecutionPlan, weights: PolicyWeights) -> Result<Option<f64>, PolicyError> {
    let predicted = &plan.predicted;
    let mut cost = predicted.expected_loss * weights.failure_cost
        + predicted.latency_ms as f64 * weights.latency_per_ms;
    for (value, weight) in [
        (predicted.energy_joules, weights.energy_per_joule),
        (predicted.cloud_cost_usd, weights.cloud_per_usd),
        (
            predicted.memory_bytes.map(|v| v as f64),
            weights.memory_per_byte,
        ),
    ] {
        if weight > 0.0 {
            let Some(value) = value else {
                return Ok(None);
            };
            cost += value * weight;
        }
    }
    if !cost.is_finite() {
        return Err(PolicyError::Invalid("non-finite expected cost".into()));
    }
    Ok(Some(cost))
}

#[cfg(test)]
mod tests {
    use vera_core::{
        ExecutionStep, FallbackAction, PredictedResources, ResourceBudget, RiskCertificate,
    };

    use super::*;

    fn contract(risk_class: RiskClass, ceiling: Option<f64>) -> OutcomeContract {
        OutcomeContract {
            schema_version: "vera.contract.v1".into(),
            contract_id: "test".into(),
            goal: "test".into(),
            artifact_type: "json".into(),
            mandatory_checks: vec!["exact".into()],
            risk_class,
            cloud_policy: CloudPolicy::Forbidden,
            budget: ResourceBudget {
                deadline_ms: 100,
                max_energy_joules: Some(10.0),
                max_memory_bytes: Some(1_000),
                max_cloud_cost_usd: Some(0.0),
            },
            fallback: FallbackAction::AbstainWithDiagnostics,
            risk_ceiling: ceiling,
            capsule_hash: "capsule-a".into(),
        }
    }

    fn plan(id: &str) -> ExecutionPlan {
        ExecutionPlan {
            plan_id: id.into(),
            steps: vec![ExecutionStep::Generate {
                generator_id: "mock".into(),
                max_output_bytes: 1024,
            }],
            predicted: PredictedResources {
                latency_ms: 10,
                energy_joules: Some(1.0),
                memory_bytes: Some(100),
                cloud_cost_usd: Some(0.0),
                expected_loss: 0.1,
            },
            uses_cloud: false,
            risk_certificate: None,
        }
    }

    #[test]
    fn fails_closed_when_nothing_is_feasible() {
        let mut impossible = plan("too-slow");
        impossible.predicted.latency_ms = 101;
        let error = select_plan(
            &contract(RiskClass::High, None),
            &[impossible],
            PolicyWeights::default(),
            0.0,
            0.5,
        )
        .unwrap_err();
        assert!(matches!(error, PolicyError::NoFeasiblePlan(_)));
    }

    #[test]
    fn high_risk_policy_never_explores() {
        let choice = select_plan(
            &contract(RiskClass::High, None),
            &[plan("a"), plan("b")],
            PolicyWeights::default(),
            0.9,
            0.99,
        )
        .unwrap();
        assert_eq!(choice.propensities["a"], 1.0);
        assert_eq!(choice.propensities["b"], 0.0);
    }

    #[test]
    fn certificate_must_match_capsule() {
        let mut candidate = plan("certified");
        candidate.risk_certificate = Some(RiskCertificate {
            certificate_id: "cert".into(),
            method: "test".into(),
            loss_definition: "unsafe_accept".into(),
            upper_mean_loss: 0.05,
            alpha: 0.1,
            delta: Some(0.05),
            calibration_set_hash: "calibration".into(),
            capsule_hash: "other-capsule".into(),
            risk_class: RiskClass::High,
            sample_size: 100,
            issued_at_unix_ms: 0,
        });
        let result = select_plan(
            &contract(RiskClass::High, Some(0.1)),
            &[candidate],
            PolicyWeights::default(),
            0.0,
            0.5,
        );
        assert!(matches!(result, Err(PolicyError::NoFeasiblePlan(_))));
    }

    #[test]
    fn documented_plan_fixtures_behave_as_tutorials_claim() {
        let high: OutcomeContract = serde_json::from_str(include_str!(
            "../../../examples/contracts/high-risk-certified.json"
        ))
        .unwrap();
        let certified: ExecutionPlan =
            serde_json::from_str(include_str!("../../../examples/plans/certified-local.json"))
                .unwrap();
        let uncertified: ExecutionPlan = serde_json::from_str(include_str!(
            "../../../examples/plans/uncertified-local.json"
        ))
        .unwrap();
        assert!(select_plan(&high, &[certified], PolicyWeights::default(), 0.0, 0.5).is_ok());
        assert!(select_plan(&high, &[uncertified], PolicyWeights::default(), 0.0, 0.5).is_err());

        let low = contract(RiskClass::Low, None);
        let cloud: ExecutionPlan = serde_json::from_str(include_str!(
            "../../../examples/plans/cloud-specialist.json"
        ))
        .unwrap();
        let choice = select_plan(
            &low,
            &[plan("local"), cloud],
            PolicyWeights::default(),
            0.0,
            0.5,
        )
        .unwrap();
        assert!(choice.rejected_plans.contains_key("cloud-specialist"));
    }
}

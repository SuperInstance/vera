use std::collections::{BTreeMap, BTreeSet};

use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::{
    AssuranceReport, CoreError, EvidenceOrigin, FallbackAction, OutcomeContract, RiskCertificate,
    content_hash,
};

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum ExecutionStep {
    DeterministicTool {
        tool_id: String,
        params: Value,
    },
    RetrieveContext {
        index_id: String,
        top_k: usize,
    },
    Generate {
        generator_id: String,
        max_output_bytes: usize,
    },
    Verify {
        check_ids: Vec<String>,
    },
    Repair {
        generator_id: String,
        max_retries: u8,
    },
    CloudTeacher {
        provider_id: String,
        model_id: String,
    },
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PredictedResources {
    pub latency_ms: u64,
    pub energy_joules: Option<f64>,
    pub memory_bytes: Option<u64>,
    pub cloud_cost_usd: Option<f64>,
    pub expected_loss: f64,
}

impl PredictedResources {
    pub fn validate(&self) -> Result<(), CoreError> {
        if !self.expected_loss.is_finite() || !(0.0..=1.0).contains(&self.expected_loss) {
            return Err(CoreError::Invalid("expected_loss must be in [0, 1]".into()));
        }
        for (name, value) in [
            ("energy_joules", self.energy_joules),
            ("cloud_cost_usd", self.cloud_cost_usd),
        ] {
            if value.is_some_and(|v| !v.is_finite() || v < 0.0) {
                return Err(CoreError::Invalid(format!(
                    "{name} must be finite and non-negative"
                )));
            }
        }
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ExecutionPlan {
    pub plan_id: String,
    pub steps: Vec<ExecutionStep>,
    pub predicted: PredictedResources,
    pub uses_cloud: bool,
    pub risk_certificate: Option<RiskCertificate>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PolicyChoice {
    pub policy_version: String,
    pub candidate_plan_ids: Vec<String>,
    /// Offers rejected before selection, with deterministic human-readable reasons.
    pub rejected_plans: BTreeMap<String, String>,
    pub propensities: BTreeMap<String, f64>,
    pub selected_plan_id: String,
    pub random_draw: f64,
}

impl PolicyChoice {
    pub fn selected_propensity(&self) -> Option<f64> {
        self.propensities.get(&self.selected_plan_id).copied()
    }

    pub fn replay_selected_plan(&self) -> Result<String, CoreError> {
        crate::replay_categorical_choice(&self.propensities, self.random_draw)
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct CandidateArtifact {
    pub payload: Value,
    pub generator_id: String,
    pub generator_version_hash: String,
    pub generator_config_hash: String,
    pub telemetry_features: BTreeMap<String, f64>,
}

impl CandidateArtifact {
    pub fn content_hash(&self) -> Result<String, CoreError> {
        if self
            .telemetry_features
            .values()
            .any(|value| !value.is_finite())
        {
            return Err(CoreError::Invalid(
                "telemetry features must be finite".into(),
            ));
        }
        content_hash(self)
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct OutcomeObservation {
    pub action_id: String,
    pub loss: f64,
    pub origin: EvidenceOrigin,
    pub environment_hash: String,
    pub details: String,
}

impl OutcomeObservation {
    pub fn validate(&self) -> Result<(), CoreError> {
        if !self.loss.is_finite() || self.loss < 0.0 {
            return Err(CoreError::Invalid(
                "observed loss must be finite and non-negative".into(),
            ));
        }
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DecisionRecord {
    pub schema_version: String,
    pub record_id: String,
    pub timestamp_unix_ms: u64,
    pub contract: OutcomeContract,
    pub state_features: BTreeMap<String, f64>,
    pub offers: Vec<ExecutionPlan>,
    pub choice: Option<PolicyChoice>,
    pub fallback: Option<FallbackAction>,
    pub candidate: Option<CandidateArtifact>,
    pub assurance: Option<AssuranceReport>,
    pub observations: Vec<OutcomeObservation>,
}

impl DecisionRecord {
    pub fn validate(&self) -> Result<(), CoreError> {
        if self.schema_version != "vera.decision.v2" {
            return Err(CoreError::Invalid("unsupported decision schema".into()));
        }
        self.contract.validate()?;
        if self.choice.is_none() && self.fallback.is_none() {
            return Err(CoreError::Invalid(
                "a decision without a selected plan must record a fallback".into(),
            ));
        }
        if self.state_features.values().any(|v| !v.is_finite()) {
            return Err(CoreError::Invalid("state features must be finite".into()));
        }
        let mut plan_ids = BTreeSet::new();
        for offer in &self.offers {
            offer.predicted.validate()?;
            if let Some(certificate) = &offer.risk_certificate {
                certificate.validate()?;
            }
            if !plan_ids.insert(&offer.plan_id) {
                return Err(CoreError::Invalid(
                    "duplicate plan IDs in decision offers".into(),
                ));
            }
        }
        for observation in &self.observations {
            observation.validate()?;
        }
        if let Some(choice) = &self.choice {
            if !plan_ids.contains(&choice.selected_plan_id) {
                return Err(CoreError::Invalid(
                    "selected plan is absent from offers".into(),
                ));
            }
            if choice.replay_selected_plan()? != choice.selected_plan_id {
                return Err(CoreError::Invalid(
                    "choice does not replay to selected_plan_id".into(),
                ));
            }
            if choice.candidate_plan_ids.iter().collect::<BTreeSet<_>>()
                != choice.propensities.keys().collect::<BTreeSet<_>>()
                || choice.rejected_plans.contains_key(&choice.selected_plan_id)
                || choice
                    .rejected_plans
                    .keys()
                    .any(|id| !plan_ids.contains(id))
            {
                return Err(CoreError::Invalid(
                    "policy choice has inconsistent feasible or rejected plan sets".into(),
                ));
            }
        }
        if let Some(assurance) = &self.assurance {
            let candidate = self.candidate.as_ref().ok_or_else(|| {
                CoreError::Invalid("an assurance report requires its candidate artifact".into())
            })?;
            assurance.validate_for(&self.contract, candidate)?;
        }
        Ok(())
    }
}

/// Replays a categorical draw using a stable, lexicographically ordered map.
pub fn replay_categorical_choice(
    propensities: &BTreeMap<String, f64>,
    random_draw: f64,
) -> Result<String, CoreError> {
    if propensities.is_empty() || !random_draw.is_finite() || !(0.0..1.0).contains(&random_draw) {
        return Err(CoreError::Invalid(
            "replay requires actions and a draw in [0, 1)".into(),
        ));
    }
    let total: f64 = propensities.values().sum();
    if !total.is_finite() || (total - 1.0).abs() > 1e-9 {
        return Err(CoreError::Invalid("propensities must sum to one".into()));
    }
    let mut cumulative = 0.0;
    for (action, probability) in propensities {
        if !probability.is_finite() || *probability < 0.0 {
            return Err(CoreError::Invalid("invalid action propensity".into()));
        }
        cumulative += probability;
        if random_draw < cumulative {
            return Ok(action.clone());
        }
    }
    Err(CoreError::Invalid(
        "random draw fell outside normalized distribution".into(),
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn replay_is_stable() {
        let probabilities = BTreeMap::from([("local".into(), 0.8), ("specialist".into(), 0.2)]);
        assert_eq!(
            replay_categorical_choice(&probabilities, 0.85).unwrap(),
            "specialist"
        );
        assert_eq!(
            replay_categorical_choice(&probabilities, 0.1).unwrap(),
            "local"
        );
    }
}

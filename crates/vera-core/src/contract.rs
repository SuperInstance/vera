use std::collections::BTreeSet;

use serde::{Deserialize, Serialize};

use crate::{CoreError, content_hash};

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum RiskClass {
    Low,
    Medium,
    High,
    SafetyCritical,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum CloudPolicy {
    Forbidden,
    AsyncOnly,
    Allowed,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum FallbackAction {
    ControlledStop,
    SafeHoldState,
    AbstainWithDiagnostics,
    RevertToLastVerifiedArtifact { artifact_hash: String },
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ResourceBudget {
    pub deadline_ms: u64,
    pub max_energy_joules: Option<f64>,
    pub max_memory_bytes: Option<u64>,
    pub max_cloud_cost_usd: Option<f64>,
}

impl ResourceBudget {
    pub fn validate(&self) -> Result<(), CoreError> {
        if self.deadline_ms == 0 {
            return Err(CoreError::Invalid("deadline_ms must be positive".into()));
        }
        for (name, value) in [
            ("max_energy_joules", self.max_energy_joules),
            ("max_cloud_cost_usd", self.max_cloud_cost_usd),
        ] {
            if value.is_some_and(|v| !v.is_finite() || v < 0.0) {
                return Err(CoreError::Invalid(format!(
                    "{name} must be finite and non-negative"
                )));
            }
        }
        if self.max_memory_bytes == Some(0) {
            return Err(CoreError::Invalid(
                "max_memory_bytes must be positive".into(),
            ));
        }
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct OutcomeContract {
    pub schema_version: String,
    pub contract_id: String,
    pub goal: String,
    pub artifact_type: String,
    pub mandatory_checks: Vec<String>,
    pub risk_class: RiskClass,
    pub cloud_policy: CloudPolicy,
    pub budget: ResourceBudget,
    pub fallback: FallbackAction,
    /// Optional ceiling on a calibrated mean loss. This is not a per-task
    /// conditional probability of failure.
    pub risk_ceiling: Option<f64>,
    pub capsule_hash: String,
}

impl OutcomeContract {
    pub fn validate(&self) -> Result<(), CoreError> {
        if self.schema_version != "vera.contract.v1" {
            return Err(CoreError::Invalid("unsupported schema_version".into()));
        }
        if self.contract_id.trim().is_empty() || self.capsule_hash.trim().is_empty() {
            return Err(CoreError::Invalid(
                "contract_id and capsule_hash are required".into(),
            ));
        }
        self.budget.validate()?;
        let unique: BTreeSet<_> = self.mandatory_checks.iter().collect();
        if unique.len() != self.mandatory_checks.len() {
            return Err(CoreError::Invalid(
                "mandatory_checks contains duplicates".into(),
            ));
        }
        if self
            .risk_ceiling
            .is_some_and(|v| !v.is_finite() || !(0.0..=1.0).contains(&v))
        {
            return Err(CoreError::Invalid("risk_ceiling must be in [0, 1]".into()));
        }
        Ok(())
    }

    pub fn content_hash(&self) -> Result<String, CoreError> {
        self.validate()?;
        content_hash(self)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_non_finite_budget() {
        let budget = ResourceBudget {
            deadline_ms: 10,
            max_energy_joules: Some(f64::NAN),
            max_memory_bytes: None,
            max_cloud_cost_usd: None,
        };
        assert!(budget.validate().is_err());
    }

    #[test]
    fn example_contract_is_valid() {
        let contract: OutcomeContract =
            serde_json::from_str(include_str!("../../../examples/contracts/exact-json.json"))
                .unwrap();
        contract.validate().unwrap();
    }
}

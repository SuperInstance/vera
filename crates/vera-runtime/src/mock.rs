use async_trait::async_trait;
use serde_json::{Value, json};
use vera_core::{
    AssuranceClaim, CandidateArtifact, CandidateGenerator, CheckResult, DeterministicVerifier,
    EvidenceOrigin, EvidenceRef, OutcomeContract, ProofGrade,
};

pub struct MockGenerator {
    pub id: String,
    pub version_hash: String,
}

#[async_trait]
impl CandidateGenerator for MockGenerator {
    fn id(&self) -> &str {
        &self.id
    }

    fn version_hash(&self) -> &str {
        &self.version_hash
    }

    async fn generate(
        &self,
        _contract: &OutcomeContract,
        working_context: &Value,
        _prior_verifier_errors: &[String],
    ) -> Result<CandidateArtifact, String> {
        let value = if working_context["force_invalid"] == true {
            0
        } else {
            42
        };
        Ok(CandidateArtifact {
            payload: json!({"answer": "verified-demo", "value": value}),
            generator_id: self.id.clone(),
            generator_version_hash: self.version_hash.clone(),
            generator_config_hash: "mock-config-v1".into(),
            telemetry_features: Default::default(),
        })
    }
}

pub struct ExactJsonVerifier {
    pub name: String,
    pub version_hash: String,
    pub expected: Value,
}

impl DeterministicVerifier for ExactJsonVerifier {
    fn name(&self) -> &str {
        &self.name
    }

    fn version_hash(&self) -> &str {
        &self.version_hash
    }

    fn verify(
        &self,
        _contract: &OutcomeContract,
        candidate: &CandidateArtifact,
    ) -> Result<CheckResult, String> {
        let passed = candidate.payload == self.expected;
        let evidence_hash = candidate.content_hash().map_err(|e| e.to_string())?;
        Ok(CheckResult {
            check_name: self.name.clone(),
            passed,
            diagnostics: if passed {
                "candidate exactly matches the expected JSON value".into()
            } else {
                "candidate differs from the expected JSON value".into()
            },
            verifier_version_hash: self.version_hash.clone(),
            claims: vec![AssuranceClaim {
                predicate_id: "artifact.exact_json_match".into(),
                grade: ProofGrade::Proven,
                scope: "JSON equality with the verifier's expected value only".into(),
                evidence: vec![EvidenceRef {
                    evidence_id: "candidate".into(),
                    evidence_hash,
                    origin: EvidenceOrigin::DeterministicRecheck,
                }],
                assumption_ids: vec![],
            }],
            assumptions: vec![],
            actual_latency_ms: 0,
        })
    }
}

#[cfg(test)]
mod tests {
    use vera_core::{
        CloudPolicy, ExecutionPlan, ExecutionStep, FallbackAction, PredictedResources,
        ResourceBudget, RiskClass,
    };

    use super::*;
    use crate::Runtime;

    fn contract() -> OutcomeContract {
        OutcomeContract {
            schema_version: "vera.contract.v1".into(),
            contract_id: "demo".into(),
            goal: "produce exact JSON".into(),
            artifact_type: "json".into(),
            mandatory_checks: vec!["exact_json".into()],
            risk_class: RiskClass::Low,
            cloud_policy: CloudPolicy::Forbidden,
            budget: ResourceBudget {
                deadline_ms: 100,
                max_energy_joules: None,
                max_memory_bytes: None,
                max_cloud_cost_usd: None,
            },
            fallback: FallbackAction::AbstainWithDiagnostics,
            risk_ceiling: None,
            capsule_hash: "mock-capsule".into(),
        }
    }

    #[tokio::test]
    async fn runtime_accepts_and_rejects_based_on_scoped_check() {
        let mut runtime = Runtime::default();
        runtime.register_generator(MockGenerator {
            id: "mock".into(),
            version_hash: "mock-v1".into(),
        });
        runtime.register_verifier(ExactJsonVerifier {
            name: "exact_json".into(),
            version_hash: "exact-v1".into(),
            expected: json!({"answer": "verified-demo", "value": 42}),
        });
        let plan = ExecutionPlan {
            plan_id: "local".into(),
            steps: vec![
                ExecutionStep::Generate {
                    generator_id: "mock".into(),
                    max_output_bytes: 1024,
                },
                ExecutionStep::Verify {
                    check_ids: vec!["exact_json".into()],
                },
            ],
            predicted: PredictedResources {
                latency_ms: 1,
                energy_joules: None,
                memory_bytes: None,
                cloud_cost_usd: Some(0.0),
                expected_loss: 0.0,
            },
            uses_cloud: false,
            risk_certificate: None,
        };
        let (_, accepted) = runtime
            .execute_plan(&contract(), &plan, &json!({}))
            .await
            .unwrap();
        assert!(accepted.accepted());
        let (_, rejected) = runtime
            .execute_plan(&contract(), &plan, &json!({"force_invalid": true}))
            .await
            .unwrap();
        assert!(!rejected.accepted());
    }
}

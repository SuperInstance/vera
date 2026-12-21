use serde_json::json;
use vera_core::{
    CloudPolicy, ExecutionPlan, ExecutionStep, OutcomeContract, PredictedResources, ResourceBudget,
    RiskCertificate, RiskClass,
};
use vera_runtime::{ExactJsonVerifier, MockGenerator, Runtime};

pub fn demo_contract(
    risk_class: RiskClass,
    cloud_policy: CloudPolicy,
    risk_ceiling: Option<f64>,
) -> OutcomeContract {
    OutcomeContract {
        schema_version: "vera.contract.v1".into(),
        contract_id: "demo-exact-json".into(),
        goal: "Produce the exact demonstration artifact".into(),
        artifact_type: "json".into(),
        mandatory_checks: vec!["exact_json".into()],
        risk_class,
        cloud_policy,
        budget: ResourceBudget {
            deadline_ms: 1_000,
            max_energy_joules: Some(10.0),
            max_memory_bytes: Some(1_000_000),
            max_cloud_cost_usd: Some(10.0),
        },
        fallback: vera_core::FallbackAction::AbstainWithDiagnostics,
        risk_ceiling,
        capsule_hash: "mock-capsule-v1".into(),
    }
}

pub fn demo_plan(plan_id: &str) -> ExecutionPlan {
    ExecutionPlan {
        plan_id: plan_id.into(),
        steps: vec![
            ExecutionStep::Generate {
                generator_id: "mock".into(),
                max_output_bytes: 1_024,
            },
            ExecutionStep::Verify {
                check_ids: vec!["exact_json".into()],
            },
        ],
        predicted: PredictedResources {
            latency_ms: 5,
            energy_joules: Some(0.1),
            memory_bytes: Some(1_000),
            cloud_cost_usd: Some(0.0),
            expected_loss: 0.01,
        },
        uses_cloud: false,
        risk_certificate: None,
    }
}

pub fn demo_certificate(upper_mean_loss: f64, risk_class: RiskClass) -> RiskCertificate {
    RiskCertificate {
        certificate_id: "synthetic-demo-certificate".into(),
        method: "documentation_fixture_not_field_evidence".into(),
        loss_definition: "mean_unsafe_acceptance_on_calibration_population".into(),
        upper_mean_loss,
        alpha: 0.1,
        delta: Some(0.05),
        calibration_set_hash: "synthetic-calibration-set".into(),
        capsule_hash: "mock-capsule-v1".into(),
        risk_class,
        sample_size: 1_000,
        issued_at_unix_ms: 0,
    }
}

pub fn demo_runtime() -> Runtime {
    let mut runtime = Runtime::default();
    runtime.register_generator(MockGenerator {
        id: "mock".into(),
        version_hash: "mock-generator-v1".into(),
    });
    runtime.register_verifier(ExactJsonVerifier {
        name: "exact_json".into(),
        version_hash: "exact-json-verifier-v1".into(),
        expected: json!({"answer": "verified-demo", "value": 42}),
    });
    runtime
}

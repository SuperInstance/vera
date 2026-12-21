//! Stage A reference runtime with mock executors and explicit unsupported paths.

mod capsule;
mod mock;
mod residency;

pub use capsule::*;
pub use mock::*;
pub use residency::*;

use std::{collections::BTreeMap, time::Instant};

use thiserror::Error;
use vera_core::{
    AssuranceReport, CandidateArtifact, CandidateGenerator, DeterministicVerifier, ExecutionPlan,
    ExecutionStep, ExecutionTelemetry, OutcomeContract,
};

#[derive(Debug, Error)]
pub enum RuntimeError {
    #[error("unsupported Stage A execution step: {0}")]
    UnsupportedStep(String),
    #[error("executor not found: {0}")]
    MissingExecutor(String),
    #[error("generation failed: {0}")]
    Generation(String),
    #[error("generation exceeded contract deadline")]
    Deadline,
    #[error("candidate exceeds configured output limit")]
    OutputTooLarge,
    #[error("verification failed: {0}")]
    Verification(String),
    #[error("JSON encoding failed: {0}")]
    Json(#[from] serde_json::Error),
    #[error(transparent)]
    Core(#[from] vera_core::CoreError),
}

#[derive(Default)]
pub struct Runtime {
    generators: BTreeMap<String, Box<dyn CandidateGenerator>>,
    verifiers: BTreeMap<String, Box<dyn DeterministicVerifier>>,
}

impl Runtime {
    pub fn register_generator<G>(&mut self, generator: G)
    where
        G: CandidateGenerator + 'static,
    {
        self.generators
            .insert(generator.id().into(), Box::new(generator));
    }

    pub fn register_verifier<V>(&mut self, verifier: V)
    where
        V: DeterministicVerifier + 'static,
    {
        self.verifiers
            .insert(verifier.name().into(), Box::new(verifier));
    }

    /// Executes the Stage A `Generate -> Verify` subset. Other step kinds are
    /// rejected rather than silently ignored.
    pub async fn execute_plan(
        &self,
        contract: &OutcomeContract,
        plan: &ExecutionPlan,
        working_context: &serde_json::Value,
    ) -> Result<(CandidateArtifact, AssuranceReport), RuntimeError> {
        contract.validate()?;
        let started = Instant::now();
        let generator_id = plan
            .steps
            .iter()
            .find_map(|step| match step {
                ExecutionStep::Generate {
                    generator_id,
                    max_output_bytes,
                } => Some((generator_id, *max_output_bytes)),
                _ => None,
            })
            .ok_or_else(|| RuntimeError::UnsupportedStep("missing Generate step".into()))?;

        for step in &plan.steps {
            if !matches!(
                step,
                ExecutionStep::Generate { .. } | ExecutionStep::Verify { .. }
            ) {
                return Err(RuntimeError::UnsupportedStep(format!("{step:?}")));
            }
        }

        let generator = self
            .generators
            .get(generator_id.0)
            .ok_or_else(|| RuntimeError::MissingExecutor(generator_id.0.clone()))?;
        let candidate = tokio::time::timeout(
            std::time::Duration::from_millis(contract.budget.deadline_ms),
            generator.generate(contract, working_context, &[]),
        )
        .await
        .map_err(|_| RuntimeError::Deadline)?
        .map_err(RuntimeError::Generation)?;
        let encoded = serde_json::to_vec(&candidate.payload)?;
        if encoded.len() > generator_id.1 {
            return Err(RuntimeError::OutputTooLarge);
        }

        let candidate_hash = candidate.content_hash()?;
        let mut checks = Vec::new();
        let mut provenance = BTreeMap::from([
            ("generator".into(), candidate.generator_version_hash.clone()),
            (
                "generator_config".into(),
                candidate.generator_config_hash.clone(),
            ),
        ]);
        for check_id in &contract.mandatory_checks {
            let verifier = self
                .verifiers
                .get(check_id)
                .ok_or_else(|| RuntimeError::MissingExecutor(check_id.clone()))?;
            let check_started = Instant::now();
            let mut check = verifier
                .verify(contract, &candidate)
                .map_err(RuntimeError::Verification)?;
            check.actual_latency_ms = check_started.elapsed().as_millis() as u64;
            provenance.insert(
                format!("verifier:{check_id}"),
                verifier.version_hash().into(),
            );
            checks.push(check);
        }
        let telemetry = ExecutionTelemetry {
            latency_ms: started.elapsed().as_millis() as u64,
            energy_joules: None,
            cloud_cost_usd: if plan.uses_cloud { None } else { Some(0.0) },
            memory_bytes: None,
        };
        let report = AssuranceReport::evaluate(
            contract,
            candidate_hash,
            checks,
            provenance,
            plan.risk_certificate.clone(),
            telemetry,
        )?;
        Ok((candidate, report))
    }
}

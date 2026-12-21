use async_trait::async_trait;
use serde_json::Value;

use crate::{CandidateArtifact, CheckResult, OutcomeContract};

#[async_trait]
pub trait CandidateGenerator: Send + Sync {
    fn id(&self) -> &str;
    fn version_hash(&self) -> &str;

    async fn generate(
        &self,
        contract: &OutcomeContract,
        working_context: &Value,
        prior_verifier_errors: &[String],
    ) -> Result<CandidateArtifact, String>;
}

/// Implementations must be pure with respect to their explicit inputs.
///
/// Production adapters should additionally run inside a hermetic sandbox with
/// fixed binaries and resource limits. Implementing this trait alone does not
/// establish determinism.
pub trait DeterministicVerifier: Send + Sync {
    fn name(&self) -> &str;
    fn version_hash(&self) -> &str;

    fn verify(
        &self,
        contract: &OutcomeContract,
        candidate: &CandidateArtifact,
    ) -> Result<CheckResult, String>;
}

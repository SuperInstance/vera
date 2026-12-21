use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};
use thiserror::Error;
use vera_core::{CoreError, EvidenceRef, content_hash};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum CapsuleKind {
    Capability,
    VerifierChangeRequest,
    Evaluation,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum CapsuleState {
    Draft,
    ShadowReplay,
    Canary,
    Active,
    RolledBack,
    Quarantined,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct CapsuleManifest {
    pub schema_version: String,
    pub capsule_id: String,
    pub version: String,
    pub kind: CapsuleKind,
    pub created_by: String,
    pub artifact_hashes: BTreeMap<String, String>,
    pub evaluation_evidence: Vec<EvidenceRef>,
    pub parent_hash: Option<String>,
}

impl CapsuleManifest {
    pub fn validate(&self) -> Result<(), CoreError> {
        if self.schema_version != "vera.capsule.v1"
            || self.capsule_id.is_empty()
            || self.version.is_empty()
            || self.created_by.is_empty()
            || self.artifact_hashes.values().any(|hash| hash.is_empty())
        {
            return Err(CoreError::Invalid("invalid capsule manifest".into()));
        }
        Ok(())
    }

    pub fn content_hash(&self) -> Result<String, CoreError> {
        self.validate()?;
        content_hash(self)
    }
}

#[derive(Debug, Error)]
pub enum CapsuleError {
    #[error(transparent)]
    Core(#[from] CoreError),
    #[error("invalid capsule transition from {from:?} to {to:?}")]
    InvalidTransition {
        from: CapsuleState,
        to: CapsuleState,
    },
    #[error("capsule has no evaluation evidence")]
    MissingEvaluation,
    #[error("verifier changes require independent review")]
    IndependentReviewRequired,
}

#[derive(Debug, Clone)]
pub struct CapsuleController {
    pub manifest: CapsuleManifest,
    pub state: CapsuleState,
    pub reviewers: Vec<String>,
}

impl CapsuleController {
    pub fn new(manifest: CapsuleManifest) -> Result<Self, CapsuleError> {
        manifest.validate()?;
        Ok(Self {
            manifest,
            state: CapsuleState::Draft,
            reviewers: vec![],
        })
    }

    fn transition(&mut self, to: CapsuleState) -> Result<(), CapsuleError> {
        let allowed = matches!(
            (self.state, to),
            (CapsuleState::Draft, CapsuleState::ShadowReplay)
                | (CapsuleState::ShadowReplay, CapsuleState::Canary)
                | (CapsuleState::ShadowReplay, CapsuleState::Quarantined)
                | (CapsuleState::Canary, CapsuleState::Active)
                | (CapsuleState::Canary, CapsuleState::Quarantined)
                | (CapsuleState::Canary, CapsuleState::RolledBack)
                | (CapsuleState::Active, CapsuleState::RolledBack)
                | (CapsuleState::Active, CapsuleState::Quarantined)
        );
        if !allowed {
            return Err(CapsuleError::InvalidTransition {
                from: self.state,
                to,
            });
        }
        self.state = to;
        Ok(())
    }

    pub fn begin_shadow_replay(&mut self) -> Result<(), CapsuleError> {
        self.transition(CapsuleState::ShadowReplay)
    }

    pub fn approve_canary(&mut self, reviewer: &str) -> Result<(), CapsuleError> {
        self.review(reviewer)?;
        if self.manifest.evaluation_evidence.is_empty() {
            return Err(CapsuleError::MissingEvaluation);
        }
        self.transition(CapsuleState::Canary)
    }

    pub fn activate(&mut self, reviewer: &str) -> Result<(), CapsuleError> {
        self.review(reviewer)?;
        self.transition(CapsuleState::Active)
    }

    pub fn rollback(&mut self) -> Result<(), CapsuleError> {
        self.transition(CapsuleState::RolledBack)
    }

    pub fn quarantine(&mut self) -> Result<(), CapsuleError> {
        self.transition(CapsuleState::Quarantined)
    }

    fn review(&mut self, reviewer: &str) -> Result<(), CapsuleError> {
        if self.manifest.kind == CapsuleKind::VerifierChangeRequest
            && (reviewer.is_empty() || reviewer == self.manifest.created_by)
        {
            return Err(CapsuleError::IndependentReviewRequired);
        }
        if !reviewer.is_empty() && !self.reviewers.iter().any(|r| r == reviewer) {
            self.reviewers.push(reviewer.into());
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn capsule(kind: CapsuleKind) -> CapsuleManifest {
        CapsuleManifest {
            schema_version: "vera.capsule.v1".into(),
            capsule_id: "capsule".into(),
            version: "1".into(),
            kind,
            created_by: "author".into(),
            artifact_hashes: BTreeMap::from([("adapter".into(), "hash".into())]),
            evaluation_evidence: vec![],
            parent_hash: None,
        }
    }

    #[test]
    fn example_capsule_is_valid() {
        let manifest: CapsuleManifest = serde_json::from_str(include_str!(
            "../../../examples/capsules/capability-v1.json"
        ))
        .unwrap();
        manifest.validate().unwrap();
    }

    #[test]
    fn verifier_change_requires_independent_review() {
        let mut controller =
            CapsuleController::new(capsule(CapsuleKind::VerifierChangeRequest)).unwrap();
        assert!(matches!(
            controller.approve_canary("author"),
            Err(CapsuleError::IndependentReviewRequired)
        ));
    }
}

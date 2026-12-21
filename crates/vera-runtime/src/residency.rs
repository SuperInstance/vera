use serde::{Deserialize, Serialize};
use thiserror::Error;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ResidencyState {
    ColdOnNvme,
    Loading,
    Resident,
    Evicting,
    Quarantined,
}

#[derive(Debug, Error, PartialEq, Eq)]
pub enum ResidencyError {
    #[error("invalid residency transition from {from:?} to {to:?}")]
    InvalidTransition {
        from: ResidencyState,
        to: ResidencyState,
    },
    #[error("artifact cannot be evicted while leases are outstanding")]
    OutstandingLeases,
    #[error("artifact has no outstanding lease")]
    NoOutstandingLease,
}

/// Residency lifecycle is independent of pinning and accelerator partition.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ArtifactResidency {
    pub artifact_id: String,
    pub state: ResidencyState,
    pub pinned: bool,
    pub partition_id: Option<String>,
    pub generation: u64,
    leases: u32,
}

impl ArtifactResidency {
    pub fn cold(artifact_id: impl Into<String>) -> Self {
        Self {
            artifact_id: artifact_id.into(),
            state: ResidencyState::ColdOnNvme,
            pinned: false,
            partition_id: None,
            generation: 0,
            leases: 0,
        }
    }

    fn transition(&mut self, to: ResidencyState) -> Result<(), ResidencyError> {
        let allowed = matches!(
            (self.state, to),
            (ResidencyState::ColdOnNvme, ResidencyState::Loading)
                | (ResidencyState::Loading, ResidencyState::Resident)
                | (ResidencyState::Loading, ResidencyState::Quarantined)
                | (ResidencyState::Resident, ResidencyState::Evicting)
                | (ResidencyState::Resident, ResidencyState::Quarantined)
                | (ResidencyState::Evicting, ResidencyState::ColdOnNvme)
        );
        if !allowed {
            return Err(ResidencyError::InvalidTransition {
                from: self.state,
                to,
            });
        }
        self.state = to;
        Ok(())
    }

    pub fn begin_load(&mut self) -> Result<u64, ResidencyError> {
        self.transition(ResidencyState::Loading)?;
        self.generation += 1;
        Ok(self.generation)
    }

    pub fn finish_load(&mut self, generation: u64) -> Result<(), ResidencyError> {
        if generation != self.generation {
            return Err(ResidencyError::InvalidTransition {
                from: self.state,
                to: ResidencyState::Resident,
            });
        }
        self.transition(ResidencyState::Resident)
    }

    pub fn quarantine(&mut self) -> Result<(), ResidencyError> {
        self.transition(ResidencyState::Quarantined)
    }

    pub fn acquire_lease(&mut self) -> Result<ArtifactLease, ResidencyError> {
        if self.state != ResidencyState::Resident {
            return Err(ResidencyError::InvalidTransition {
                from: self.state,
                to: ResidencyState::Resident,
            });
        }
        self.leases += 1;
        Ok(ArtifactLease {
            artifact_id: self.artifact_id.clone(),
            generation: self.generation,
        })
    }

    pub fn release_lease(&mut self, lease: ArtifactLease) -> Result<(), ResidencyError> {
        if self.leases == 0
            || lease.artifact_id != self.artifact_id
            || lease.generation != self.generation
        {
            return Err(ResidencyError::NoOutstandingLease);
        }
        self.leases -= 1;
        Ok(())
    }

    pub fn begin_eviction(&mut self) -> Result<(), ResidencyError> {
        if self.leases > 0 {
            return Err(ResidencyError::OutstandingLeases);
        }
        self.transition(ResidencyState::Evicting)
    }

    pub fn finish_eviction(&mut self) -> Result<(), ResidencyError> {
        self.pinned = false;
        self.transition(ResidencyState::ColdOnNvme)
    }

    pub fn leases(&self) -> u32 {
        self.leases
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ArtifactLease {
    pub artifact_id: String,
    pub generation: u64,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn leases_prevent_eviction_and_stale_loads_fail() {
        let mut artifact = ArtifactResidency::cold("model-a");
        let generation = artifact.begin_load().unwrap();
        artifact.finish_load(generation).unwrap();
        let lease = artifact.acquire_lease().unwrap();
        assert_eq!(
            artifact.begin_eviction().unwrap_err(),
            ResidencyError::OutstandingLeases
        );
        artifact.release_lease(lease).unwrap();
        artifact.begin_eviction().unwrap();
        artifact.finish_eviction().unwrap();
        assert_eq!(artifact.state, ResidencyState::ColdOnNvme);
        assert!(artifact.finish_load(generation + 10).is_err());
    }
}

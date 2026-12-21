use std::collections::BTreeSet;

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
    #[error("artifact lease is unknown, already released, or from another generation")]
    NoOutstandingLease,
    #[error("artifact lease ID space is exhausted")]
    LeaseIdExhausted,
}

/// Residency lifecycle is independent of pinning and accelerator partition.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ArtifactResidency {
    pub artifact_id: String,
    pub state: ResidencyState,
    pub pinned: bool,
    pub partition_id: Option<String>,
    pub generation: u64,
    next_lease_id: u64,
    active_leases: BTreeSet<u64>,
}

impl ArtifactResidency {
    pub fn cold(artifact_id: impl Into<String>) -> Self {
        Self {
            artifact_id: artifact_id.into(),
            state: ResidencyState::ColdOnNvme,
            pinned: false,
            partition_id: None,
            generation: 0,
            next_lease_id: 0,
            active_leases: BTreeSet::new(),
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
        let lease_id = self.next_lease_id;
        self.next_lease_id = self
            .next_lease_id
            .checked_add(1)
            .ok_or(ResidencyError::LeaseIdExhausted)?;
        self.active_leases.insert(lease_id);
        Ok(ArtifactLease {
            artifact_id: self.artifact_id.clone(),
            generation: self.generation,
            lease_id,
        })
    }

    pub fn release_lease(&mut self, lease: ArtifactLease) -> Result<(), ResidencyError> {
        if lease.artifact_id != self.artifact_id || lease.generation != self.generation {
            return Err(ResidencyError::NoOutstandingLease);
        }
        if !self.active_leases.remove(&lease.lease_id) {
            return Err(ResidencyError::NoOutstandingLease);
        }
        Ok(())
    }

    pub fn begin_eviction(&mut self) -> Result<(), ResidencyError> {
        if !self.active_leases.is_empty() {
            return Err(ResidencyError::OutstandingLeases);
        }
        self.transition(ResidencyState::Evicting)
    }

    pub fn finish_eviction(&mut self) -> Result<(), ResidencyError> {
        self.pinned = false;
        self.transition(ResidencyState::ColdOnNvme)
    }

    pub fn leases(&self) -> u32 {
        u32::try_from(self.active_leases.len()).unwrap_or(u32::MAX)
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ArtifactLease {
    pub artifact_id: String,
    pub generation: u64,
    pub lease_id: u64,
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

    #[test]
    fn double_release_cannot_hide_another_active_lease() {
        let mut artifact = ArtifactResidency::cold("model-a");
        let generation = artifact.begin_load().unwrap();
        artifact.finish_load(generation).unwrap();
        let first = artifact.acquire_lease().unwrap();
        let second = artifact.acquire_lease().unwrap();
        assert_ne!(first.lease_id, second.lease_id);

        artifact.release_lease(first.clone()).unwrap();
        assert_eq!(
            artifact.release_lease(first).unwrap_err(),
            ResidencyError::NoOutstandingLease
        );
        assert_eq!(artifact.leases(), 1);
        assert_eq!(
            artifact.begin_eviction().unwrap_err(),
            ResidencyError::OutstandingLeases
        );

        artifact.release_lease(second).unwrap();
        artifact.begin_eviction().unwrap();
    }
}

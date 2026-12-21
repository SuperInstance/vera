//! Append-only, hash-chained decision evidence with signed checkpoints.
//!
//! The chain provides tamper evidence for retained entries. It does not prove
//! sensor authenticity, complete capture, or detect truncation unless a
//! checkpoint is independently retained.

use std::{
    fs::File,
    io::{BufRead, BufReader, Write},
    path::Path,
};

use ed25519_dalek::{Signature, Signer, SigningKey, Verifier, VerifyingKey};
use serde::{Deserialize, Serialize};
use thiserror::Error;
use vera_core::{DecisionRecord, canonical_bytes, hash_bytes};

const GENESIS: &str = "0000000000000000000000000000000000000000000000000000000000000000";

#[derive(Debug, Error)]
pub enum LedgerError {
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),
    #[error("JSON error: {0}")]
    Json(#[from] serde_json::Error),
    #[error("core evidence error: {0}")]
    Core(#[from] vera_core::CoreError),
    #[error("invalid ledger: {0}")]
    Invalid(String),
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LedgerEntry {
    pub sequence: u64,
    pub previous_hash: String,
    pub record: DecisionRecord,
    pub entry_hash: String,
}

impl LedgerEntry {
    fn new(sequence: u64, previous_hash: String, record: DecisionRecord) -> Self {
        let entry_hash = compute_entry_hash(sequence, &previous_hash, &record);
        Self {
            sequence,
            previous_hash,
            record,
            entry_hash,
        }
    }

    pub fn verify(&self, expected_sequence: u64, expected_previous: &str) -> bool {
        self.sequence == expected_sequence
            && self.previous_hash == expected_previous
            && self.record.validate().is_ok()
            && self.entry_hash
                == compute_entry_hash(self.sequence, &self.previous_hash, &self.record)
    }
}

#[derive(Serialize)]
struct EntryPayload<'a> {
    schema_version: &'static str,
    sequence: u64,
    previous_hash: &'a str,
    record: &'a DecisionRecord,
}

fn compute_entry_hash(sequence: u64, previous_hash: &str, record: &DecisionRecord) -> String {
    let payload = EntryPayload {
        schema_version: "vera.ledger-entry.v1",
        sequence,
        previous_hash,
        record,
    };
    let bytes = canonical_bytes(&payload).expect("DecisionRecord must be serializable");
    hash_bytes("VERA/LEDGER/ENTRY/V1", &bytes)
}

#[derive(Debug, Clone, Default)]
pub struct Ledger {
    entries: Vec<LedgerEntry>,
}

impl Ledger {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn from_entries(entries: Vec<LedgerEntry>) -> Result<Self, LedgerError> {
        let ledger = Self { entries };
        ledger.verify()?;
        Ok(ledger)
    }

    pub fn entries(&self) -> &[LedgerEntry] {
        &self.entries
    }

    pub fn append(&mut self, record: DecisionRecord) -> Result<&LedgerEntry, LedgerError> {
        record
            .validate()
            .map_err(|e| LedgerError::Invalid(e.to_string()))?;
        let sequence = self.entries.len() as u64;
        let previous_hash = self
            .entries
            .last()
            .map(|entry| entry.entry_hash.clone())
            .unwrap_or_else(|| GENESIS.into());
        self.entries
            .push(LedgerEntry::new(sequence, previous_hash, record));
        Ok(self.entries.last().expect("just appended"))
    }

    pub fn verify(&self) -> Result<(), LedgerError> {
        let mut previous = GENESIS.to_string();
        for (index, entry) in self.entries.iter().enumerate() {
            if !entry.verify(index as u64, &previous) {
                return Err(LedgerError::Invalid(format!(
                    "entry {index} failed sequence, hash, or record validation"
                )));
            }
            previous = entry.entry_hash.clone();
        }
        Ok(())
    }

    pub fn head_hash(&self) -> String {
        self.entries
            .last()
            .map(|entry| entry.entry_hash.clone())
            .unwrap_or_else(|| GENESIS.into())
    }

    pub fn checkpoint(&self, signing_key: &SigningKey) -> LedgerCheckpoint {
        LedgerCheckpoint::sign(self.entries.len() as u64, self.head_hash(), signing_key)
    }
}

pub fn append_jsonl(path: &Path, entry: &LedgerEntry) -> Result<(), LedgerError> {
    let mut file = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)?;
    serde_json::to_writer(&mut file, entry)?;
    file.write_all(b"\n")?;
    file.sync_data()?;
    Ok(())
}

pub fn read_jsonl(path: &Path) -> Result<Ledger, LedgerError> {
    if !path.exists() {
        return Ok(Ledger::new());
    }
    let reader = BufReader::new(File::open(path)?);
    let mut entries = Vec::new();
    for (line_number, line) in reader.lines().enumerate() {
        let line = line?;
        if line.trim().is_empty() {
            continue;
        }
        let entry = serde_json::from_str(&line)
            .map_err(|error| LedgerError::Invalid(format!("line {}: {error}", line_number + 1)))?;
        entries.push(entry);
    }
    Ledger::from_entries(entries)
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LedgerCheckpoint {
    pub schema_version: String,
    pub sequence: u64,
    pub root_hash: String,
    pub public_key_hex: String,
    pub signature_hex: String,
}

#[derive(Serialize)]
struct CheckpointPayload<'a> {
    schema_version: &'static str,
    sequence: u64,
    root_hash: &'a str,
}

impl LedgerCheckpoint {
    pub fn sign(sequence: u64, root_hash: String, key: &SigningKey) -> Self {
        let payload = canonical_bytes(&CheckpointPayload {
            schema_version: "vera.ledger-checkpoint.v1",
            sequence,
            root_hash: &root_hash,
        })
        .expect("checkpoint payload is serializable");
        Self {
            schema_version: "vera.ledger-checkpoint.v1".into(),
            sequence,
            root_hash,
            public_key_hex: hex::encode(key.verifying_key().to_bytes()),
            signature_hex: hex::encode(key.sign(&payload).to_bytes()),
        }
    }

    /// Verifies self-consistency using the embedded public key. This does not
    /// authenticate the signer; use `verify_with_trusted_key` for that purpose.
    pub fn verify(&self) -> Result<(), LedgerError> {
        let public_key: [u8; 32] = hex::decode(&self.public_key_hex)
            .map_err(|e| LedgerError::Invalid(e.to_string()))?
            .try_into()
            .map_err(|_| LedgerError::Invalid("public key must be 32 bytes".into()))?;
        let signature_bytes: [u8; 64] = hex::decode(&self.signature_hex)
            .map_err(|e| LedgerError::Invalid(e.to_string()))?
            .try_into()
            .map_err(|_| LedgerError::Invalid("signature must be 64 bytes".into()))?;
        let payload = canonical_bytes(&CheckpointPayload {
            schema_version: "vera.ledger-checkpoint.v1",
            sequence: self.sequence,
            root_hash: &self.root_hash,
        })?;
        VerifyingKey::from_bytes(&public_key)
            .map_err(|e| LedgerError::Invalid(e.to_string()))?
            .verify(&payload, &Signature::from_bytes(&signature_bytes))
            .map_err(|e| LedgerError::Invalid(format!("checkpoint signature failed: {e}")))
    }

    /// Verifies the checkpoint against an independently trusted public key.
    pub fn verify_with_trusted_key(&self, trusted: &VerifyingKey) -> Result<(), LedgerError> {
        if hex::encode(trusted.to_bytes()) != self.public_key_hex {
            return Err(LedgerError::Invalid(
                "checkpoint signer does not match the trusted public key".into(),
            ));
        }
        self.verify()
    }

    pub fn verify_with_trusted_key_hex(&self, trusted_hex: &str) -> Result<(), LedgerError> {
        let bytes: [u8; 32] = hex::decode(trusted_hex)
            .map_err(|e| LedgerError::Invalid(e.to_string()))?
            .try_into()
            .map_err(|_| LedgerError::Invalid("trusted public key must be 32 bytes".into()))?;
        let trusted =
            VerifyingKey::from_bytes(&bytes).map_err(|e| LedgerError::Invalid(e.to_string()))?;
        self.verify_with_trusted_key(&trusted)
    }
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use tempfile::tempdir;
    use vera_core::{CloudPolicy, FallbackAction, OutcomeContract, ResourceBudget, RiskClass};

    use super::*;

    fn record() -> DecisionRecord {
        DecisionRecord {
            schema_version: "vera.decision.v2".into(),
            record_id: "record-0".into(),
            timestamp_unix_ms: 1,
            contract: OutcomeContract {
                schema_version: "vera.contract.v1".into(),
                contract_id: "contract-0".into(),
                goal: "test".into(),
                artifact_type: "json".into(),
                mandatory_checks: vec![],
                risk_class: RiskClass::Low,
                cloud_policy: CloudPolicy::Forbidden,
                budget: ResourceBudget {
                    deadline_ms: 10,
                    max_energy_joules: None,
                    max_memory_bytes: None,
                    max_cloud_cost_usd: None,
                },
                fallback: FallbackAction::AbstainWithDiagnostics,
                risk_ceiling: None,
                capsule_hash: "capsule".into(),
            },
            state_features: BTreeMap::new(),
            offers: vec![],
            choice: None,
            fallback: Some(FallbackAction::AbstainWithDiagnostics),
            candidate: None,
            assurance: None,
            observations: vec![],
        }
    }

    #[test]
    fn detects_tampering_and_verifies_checkpoint() {
        let mut ledger = Ledger::new();
        ledger.append(record()).unwrap();
        let key = SigningKey::from_bytes(&[7_u8; 32]);
        let checkpoint = ledger.checkpoint(&key);
        checkpoint.verify().unwrap();

        let mut entries = ledger.entries().to_vec();
        entries[0].record.record_id = "tampered".into();
        assert!(Ledger::from_entries(entries).is_err());
    }

    #[test]
    fn trusted_key_rejects_valid_signature_from_substituted_key() {
        let mut ledger = Ledger::new();
        ledger.append(record()).unwrap();
        let original = SigningKey::from_bytes(&[7_u8; 32]);
        let substituted = SigningKey::from_bytes(&[9_u8; 32]);
        let rekeyed = LedgerCheckpoint::sign(1, ledger.head_hash(), &substituted);

        rekeyed.verify().unwrap();
        assert!(
            rekeyed
                .verify_with_trusted_key(&original.verifying_key())
                .is_err()
        );
    }

    #[test]
    fn jsonl_round_trip() {
        let directory = tempdir().unwrap();
        let path = directory.path().join("ledger.jsonl");
        let mut ledger = Ledger::new();
        let entry = ledger.append(record()).unwrap().clone();
        append_jsonl(&path, &entry).unwrap();
        assert_eq!(read_jsonl(&path).unwrap().entries().len(), 1);
    }
}

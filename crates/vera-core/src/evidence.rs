use std::collections::{BTreeMap, BTreeSet};

use serde::{Deserialize, Serialize};

use crate::{CoreError, OutcomeContract, RiskClass, content_hash};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ProofGrade {
    Proven,
    Calibrated,
    Tested,
    Assumed,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum EvidenceOrigin {
    PhysicalObservation,
    DeterministicRecheck,
    RecordedReplay,
    Simulation,
    ModelJudgment,
    Synthetic,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EvidenceRef {
    pub evidence_id: String,
    pub evidence_hash: String,
    pub origin: EvidenceOrigin,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Assumption {
    pub assumption_id: String,
    pub statement: String,
    pub source: String,
    pub valid_until_unix_ms: Option<u64>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct AssuranceClaim {
    pub predicate_id: String,
    pub grade: ProofGrade,
    pub scope: String,
    pub evidence: Vec<EvidenceRef>,
    pub assumption_ids: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct CheckResult {
    pub check_name: String,
    pub passed: bool,
    pub diagnostics: String,
    pub verifier_version_hash: String,
    pub claims: Vec<AssuranceClaim>,
    pub assumptions: Vec<Assumption>,
    pub actual_latency_ms: u64,
}

#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize, Default)]
#[serde(deny_unknown_fields)]
pub struct ExecutionTelemetry {
    pub latency_ms: u64,
    pub energy_joules: Option<f64>,
    pub cloud_cost_usd: Option<f64>,
    pub memory_bytes: Option<u64>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RiskCertificate {
    pub certificate_id: String,
    pub method: String,
    /// Named mean-loss target, not a per-task probability guarantee.
    pub loss_definition: String,
    pub upper_mean_loss: f64,
    pub alpha: f64,
    pub delta: Option<f64>,
    pub calibration_set_hash: String,
    pub capsule_hash: String,
    pub risk_class: RiskClass,
    pub sample_size: u64,
    pub issued_at_unix_ms: u64,
}

impl RiskCertificate {
    pub fn validate(&self) -> Result<(), CoreError> {
        for (name, value) in [
            ("upper_mean_loss", self.upper_mean_loss),
            ("alpha", self.alpha),
        ] {
            if !value.is_finite() || !(0.0..=1.0).contains(&value) {
                return Err(CoreError::Invalid(format!("{name} must be in [0, 1]")));
            }
        }
        if self
            .delta
            .is_some_and(|v| !v.is_finite() || !(0.0..=1.0).contains(&v))
        {
            return Err(CoreError::Invalid("delta must be in [0, 1]".into()));
        }
        if self.sample_size == 0
            || self.calibration_set_hash.is_empty()
            || self.capsule_hash.is_empty()
        {
            return Err(CoreError::Invalid(
                "risk certificate requires a non-empty calibration identity and samples".into(),
            ));
        }
        Ok(())
    }

    pub fn applies_to(&self, capsule_hash: &str, risk_class: RiskClass) -> bool {
        self.capsule_hash == capsule_hash && self.risk_class == risk_class
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct AssuranceReport {
    pub contract_hash: String,
    pub candidate_hash: String,
    accepted: bool,
    pub checks_executed: Vec<CheckResult>,
    pub verified_claims: Vec<AssuranceClaim>,
    pub unverified_assumptions: Vec<Assumption>,
    pub provenance_hashes: BTreeMap<String, String>,
    pub risk_certificate: Option<RiskCertificate>,
    pub telemetry: ExecutionTelemetry,
    pub rejection_reasons: Vec<String>,
}

impl AssuranceReport {
    #[allow(clippy::too_many_arguments)]
    pub fn evaluate(
        contract: &OutcomeContract,
        candidate_hash: String,
        checks_executed: Vec<CheckResult>,
        mut provenance_hashes: BTreeMap<String, String>,
        risk_certificate: Option<RiskCertificate>,
        telemetry: ExecutionTelemetry,
    ) -> Result<Self, CoreError> {
        contract.validate()?;
        let contract_hash = contract.content_hash()?;
        if candidate_hash.is_empty() {
            return Err(CoreError::Invalid("candidate_hash is required".into()));
        }
        if let Some(cert) = &risk_certificate {
            cert.validate()?;
        }

        let unique_checks: BTreeSet<_> = checks_executed
            .iter()
            .map(|check| &check.check_name)
            .collect();
        if unique_checks.len() != checks_executed.len() {
            return Err(CoreError::Invalid("duplicate executed check names".into()));
        }
        for (name, actual, limit) in [
            (
                "energy",
                telemetry.energy_joules,
                contract.budget.max_energy_joules,
            ),
            (
                "cloud cost",
                telemetry.cloud_cost_usd,
                contract.budget.max_cloud_cost_usd,
            ),
            (
                "memory",
                telemetry.memory_bytes.map(|value| value as f64),
                contract.budget.max_memory_bytes.map(|value| value as f64),
            ),
        ] {
            if actual.is_some_and(|value| !value.is_finite() || value < 0.0) {
                return Err(CoreError::Invalid(format!(
                    "actual {name} telemetry is invalid"
                )));
            }
            if matches!((actual, limit), (Some(value), Some(limit)) if value > limit) {
                return Err(CoreError::Invalid(format!(
                    "actual {name} exceeds contract budget"
                )));
            }
        }

        let mut rejection_reasons = Vec::new();
        if telemetry.latency_ms > contract.budget.deadline_ms {
            rejection_reasons.push("actual latency exceeds contract deadline".into());
        }
        for mandatory in &contract.mandatory_checks {
            match checks_executed
                .iter()
                .find(|check| check.check_name == *mandatory)
            {
                None => rejection_reasons.push(format!("missing mandatory check: {mandatory}")),
                Some(check) if !check.passed => {
                    rejection_reasons.push(format!("failed mandatory check: {mandatory}"))
                }
                Some(check) if check.verifier_version_hash.is_empty() => rejection_reasons
                    .push(format!("missing verifier identity for check: {mandatory}")),
                Some(_) => {}
            }
        }

        if let Some(ceiling) = contract.risk_ceiling {
            match &risk_certificate {
                None => rejection_reasons
                    .push("contract requires a risk certificate, but none is valid".into()),
                Some(cert) if !cert.applies_to(&contract.capsule_hash, contract.risk_class) => {
                    rejection_reasons.push(
                        "risk certificate does not match active capsule and risk class".into(),
                    )
                }
                Some(cert) if cert.upper_mean_loss > ceiling => rejection_reasons.push(format!(
                    "certified mean-loss upper bound {} exceeds ceiling {ceiling}",
                    cert.upper_mean_loss
                )),
                Some(_) => {}
            }
        }

        let accepted = rejection_reasons.is_empty();
        let verified_claims = checks_executed
            .iter()
            .filter(|check| check.passed)
            .flat_map(|check| check.claims.clone())
            .collect();
        let unverified_assumptions = checks_executed
            .iter()
            .flat_map(|check| check.assumptions.clone())
            .collect();
        provenance_hashes.insert("contract".into(), contract_hash.clone());
        provenance_hashes.insert("candidate".into(), candidate_hash.clone());
        provenance_hashes.insert("capsule".into(), contract.capsule_hash.clone());

        Ok(Self {
            contract_hash,
            candidate_hash,
            accepted,
            checks_executed,
            verified_claims,
            unverified_assumptions,
            provenance_hashes,
            risk_certificate,
            telemetry,
            rejection_reasons,
        })
    }

    /// Recomputes every derived assurance field against its contract and
    /// candidate. This prevents deserialized reports from asserting arbitrary
    /// acceptance, claims, hashes, or rejection reasons.
    pub fn validate_for(
        &self,
        contract: &OutcomeContract,
        candidate: &crate::CandidateArtifact,
    ) -> Result<(), CoreError> {
        let expected = Self::evaluate(
            contract,
            candidate.content_hash()?,
            self.checks_executed.clone(),
            self.provenance_hashes.clone(),
            self.risk_certificate.clone(),
            self.telemetry,
        )?;
        if expected != *self {
            return Err(CoreError::Invalid(
                "assurance report is inconsistent with its contract, candidate, or evidence".into(),
            ));
        }
        Ok(())
    }

    pub fn accepted(&self) -> bool {
        self.accepted
    }

    pub fn report_hash(&self) -> Result<String, CoreError> {
        content_hash(self)
    }
}

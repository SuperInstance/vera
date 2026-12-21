use thiserror::Error;

#[derive(Debug, Error)]
pub enum CoreError {
    #[error("canonical serialization failed: {0}")]
    Serialization(#[from] serde_json::Error),
    #[error("invalid contract or evidence: {0}")]
    Invalid(String),
}

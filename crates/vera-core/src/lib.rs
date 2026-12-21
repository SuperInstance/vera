//! Core contracts and evidence types for VERA.
//!
//! This crate deliberately distinguishes deterministic proofs, calibrated
//! statistical claims, empirical tests, and assumptions. It does not claim
//! that a verifier pass establishes real-world correctness.

mod contract;
mod error;
mod evidence;
mod execution;
mod hash;
mod traits;

pub use contract::*;
pub use error::*;
pub use evidence::*;
pub use execution::*;
pub use hash::*;
pub use traits::*;

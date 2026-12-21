mod common;
mod scenarios;

use std::{
    collections::BTreeMap,
    path::PathBuf,
    time::{SystemTime, UNIX_EPOCH},
};

use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use ed25519_dalek::SigningKey;
use serde_json::json;
use vera_core::{CloudPolicy, DecisionRecord, ExecutionPlan, RiskClass};
use vera_ledger::{LedgerCheckpoint, append_jsonl, read_jsonl};
use vera_policy::{PolicyWeights, select_plan};

use common::{demo_contract, demo_plan, demo_runtime};

#[derive(Parser)]
#[command(name = "vera", about = "VERA v2.2 reference runtime")]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Run a local demo and emit a signed ledger checkpoint.
    Demo {
        #[arg(long, default_value = "vera-demo.jsonl")]
        ledger: PathBuf,
        #[arg(long, default_value = "vera-demo.checkpoint.json")]
        checkpoint: PathBuf,
        /// Force the mock generator to violate the exact-JSON predicate.
        #[arg(long)]
        force_invalid: bool,
    },
    /// Run eleven executable architecture and failure-mode scenarios.
    Scenarios,
    /// Verify a ledger and its independently retained checkpoint.
    VerifyLedger {
        #[arg(long)]
        ledger: PathBuf,
        #[arg(long)]
        checkpoint: PathBuf,
        /// Independently trusted Ed25519 public key as 64 hex characters.
        /// Without this option, only checkpoint self-consistency is checked.
        #[arg(long)]
        trusted_key: Option<String>,
    },
    /// Reproduce the categorical decision stored at a ledger sequence number.
    Replay {
        #[arg(long)]
        ledger: PathBuf,
        #[arg(long)]
        sequence: u64,
    },
}

#[tokio::main]
async fn main() -> Result<()> {
    match Cli::parse().command {
        Command::Demo {
            ledger,
            checkpoint,
            force_invalid,
        } => demo(ledger, checkpoint, force_invalid).await,
        Command::Scenarios => {
            let results = scenarios::run_all().await?;
            let passed = results
                .iter()
                .filter(|result| result["passed"] == true)
                .count();
            anyhow::ensure!(passed == results.len(), "one or more scenarios failed");
            println!(
                "{}",
                serde_json::to_string_pretty(&json!({
                    "passed": passed,
                    "total": results.len(),
                    "results": results,
                }))?
            );
            Ok(())
        }
        Command::VerifyLedger {
            ledger,
            checkpoint,
            trusted_key,
        } => verify_ledger(ledger, checkpoint, trusted_key),
        Command::Replay { ledger, sequence } => replay(ledger, sequence),
    }
}

async fn demo(ledger_path: PathBuf, checkpoint_path: PathBuf, force_invalid: bool) -> Result<()> {
    let contract = demo_contract(RiskClass::Low, CloudPolicy::Forbidden, None);
    let plan = demo_plan("local-mock");
    let choice = select_plan(
        &contract,
        std::slice::from_ref(&plan),
        PolicyWeights::default(),
        0.0,
        0.25,
    )?;
    let offers = vec![plan];
    let selected = offers_for_choice(&offers, &choice.selected_plan_id)?;
    let (candidate, assurance) = demo_runtime()
        .execute_plan(
            &contract,
            selected,
            &json!({"force_invalid": force_invalid}),
        )
        .await?;
    let timestamp = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis() as u64;
    let record = DecisionRecord {
        schema_version: "vera.decision.v2".into(),
        record_id: format!("demo-{timestamp}"),
        timestamp_unix_ms: timestamp,
        contract,
        state_features: BTreeMap::new(),
        offers,
        choice: Some(choice),
        fallback: None,
        candidate: Some(candidate),
        assurance: Some(assurance),
        observations: vec![],
    };

    let mut ledger = read_jsonl(&ledger_path)?;
    let entry = ledger.append(record)?.clone();
    append_jsonl(&ledger_path, &entry)?;
    // Demo key only. Production deployments must use a protected key adapter.
    let checkpoint = ledger.checkpoint(&SigningKey::from_bytes(&[7_u8; 32]));
    std::fs::write(&checkpoint_path, serde_json::to_vec_pretty(&checkpoint)?)?;

    let decision_replay = entry
        .record
        .choice
        .as_ref()
        .map(|choice| choice.replay_selected_plan())
        .transpose()?;
    println!(
        "{}",
        serde_json::to_string_pretty(&json!({
            "accepted": entry.record.assurance.as_ref().map(|a| a.accepted()),
            "rejection_reasons": entry.record.assurance.as_ref().map(|a| &a.rejection_reasons),
            "entry_hash": entry.entry_hash,
            "decision_replay": decision_replay,
            "ledger": ledger_path,
            "checkpoint": checkpoint_path,
            "demo_public_key": checkpoint.public_key_hex,
            "warning": "Fixed demo key. Pin an independently trusted key for signer authentication."
        }))?
    );
    Ok(())
}

fn offers_for_choice<'a>(
    offers: &'a [ExecutionPlan],
    selected_id: &str,
) -> Result<&'a ExecutionPlan> {
    offers
        .iter()
        .find(|plan| plan.plan_id == selected_id)
        .context("selected plan is absent from offers")
}

fn verify_ledger(
    ledger_path: PathBuf,
    checkpoint_path: PathBuf,
    trusted_key: Option<String>,
) -> Result<()> {
    let ledger = read_jsonl(&ledger_path)?;
    ledger.verify()?;
    let checkpoint: LedgerCheckpoint = serde_json::from_slice(&std::fs::read(checkpoint_path)?)?;
    let signer_authenticated = if let Some(trusted_key) = trusted_key {
        checkpoint.verify_with_trusted_key_hex(&trusted_key)?;
        true
    } else {
        checkpoint.verify()?;
        false
    };
    anyhow::ensure!(
        checkpoint.sequence == ledger.entries().len() as u64
            && checkpoint.root_hash == ledger.head_hash(),
        "checkpoint does not match ledger head; history may be truncated or extended"
    );
    println!(
        "{}",
        serde_json::to_string_pretty(&json!({
            "entries": ledger.entries().len(),
            "sequence": checkpoint.sequence,
            "root_hash": checkpoint.root_hash,
            "signer_authenticated": signer_authenticated,
            "note": if signer_authenticated {
                "Checkpoint signature matches the independently trusted key."
            } else {
                "Self-consistency only; supply --trusted-key to authenticate the signer."
            }
        }))?
    );
    Ok(())
}

fn replay(ledger_path: PathBuf, sequence: u64) -> Result<()> {
    let ledger = read_jsonl(&ledger_path)?;
    let entry = ledger
        .entries()
        .get(sequence as usize)
        .context("sequence is absent from ledger")?;
    let choice = entry
        .record
        .choice
        .as_ref()
        .context("record contains fallback rather than a policy choice")?;
    let replayed = choice.replay_selected_plan()?;
    anyhow::ensure!(
        replayed == choice.selected_plan_id,
        "decision replay mismatch"
    );
    println!(
        "{}",
        serde_json::to_string_pretty(&json!({
            "sequence": sequence,
            "record_id": entry.record.record_id,
            "selected": choice.selected_plan_id,
            "replayed": replayed,
            "propensities": choice.propensities,
        }))?
    );
    Ok(())
}

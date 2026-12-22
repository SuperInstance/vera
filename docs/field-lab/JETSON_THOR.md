# Jetson AGX Thor agent runbook

## Mission

Establish a reproducible aarch64 baseline, then measure the Jetson-specific resource, residency, thermal, storage, and enforcement properties that host tests cannot establish. Start with offline or fake-tool verification. Do not connect actuators or claim hard-real-time or physical safety.

## Agent assignment

Use the copy-paste prompt in the [field-lab guide](README.md) with:

```text
environment label: jetson-thor-01
platform: jetson-thor
runbook: docs/field-lab/JETSON_THOR.md
```

Use a different non-sensitive label for each materially different device or software configuration. Do not use the device serial number, hostname, IP address, or owner name as the label.

## Read-only orientation

Record the actual versions instead of assuming a JetPack release:

```bash
uname -m
cat /etc/os-release
cat /etc/nv_tegra_release
python3 --version
rustc --version
cargo --version
nvpmodel -q
command -v tegrastats
command -v jetson_clocks
```

The official Thor quick start currently describes JetPack 7.2.1 / Jetson Linux r39.2.1, but agents must record the installed BSP and component versions and check NVIDIA's current documentation rather than treating that version as universal.

Install Rust and Python dependencies only through the platform's normal reviewed process. Do not reflash the device, change UEFI, change power limits, run `jetson_clocks`, alter fan policy, or install a new JetPack merely to make a test pass.

## Baseline

```bash
python3 -m pip install -r requirements-dev.txt
python3 field_lab/run.py --environment jetson-thor-01 --platform jetson-thor --all-safe
python3 field_lab/synthesize.py
```

Preserve any aarch64 compiler, dependency, filesystem, memory, or timeout failure. Do not hide it by switching to an x86_64 host or editing the lockfile without recording the reason.

## Experiment sequence

| Order | Experiment | Question and first deliverable |
|---:|---|---|
| 1 | `adapter.pre-action-gate` | Recording fake tool proves denied requests produce zero side effects |
| 2 | `ledger.crash-consistency` | Disposable append/flush/restart fixtures identify storage semantics |
| 3 | `jetson.resource-telemetry` | Timestamped read-only sensor samples aligned with a small workload |
| 4 | `jetson.residency-truth` | Residency transitions compared with actual memory observations |
| 5 | `jetson.thermal-soak` | Owner-approved bounded soak with explicit thermal and time stop conditions |
| 6 | `jetson.power-interruption` | Owner-approved disposable power-loss test only after process-level recovery is understood |

For `jetson.resource-telemetry`, capture a short read-only `tegrastats` sample and identify the relevant hwmon rails. NVIDIA documents Thor power monitors and `tegrastats`; these sampled counters are not whole-wall energy or worst-case timing evidence. Record power mode, cooling, workload, sample interval, and sensor scope.

For thermal work, define maximum duration, temperature/throttling stop conditions, storage budget, and an abort command **before** requesting approval. Never relax hardware overcurrent or thermal protection.

## Recommended first production pilot

Use an offline verified-artifact service or a coding-agent tool gateway with a recording fake write. Required adapter work:

1. pre-action mediation and approval binding;
2. actual resource telemetry and unknown-resource failure;
3. ledger durability and independent checkpoint export;
4. trusted key custody and rotation;
5. real workload evaluation and capsule-specific calibration;
6. rehearsed fallback, restore, and rollback.

Only after those results should a separate physical-AI pilot be designed, with its own independent safety case. VERA host tests are not an actuator safety case.

## Jetson handoff additions

Include:

- JetPack/L4T, kernel, architecture, Rust, and Python versions;
- power mode and whether clocks or cooling changed;
- storage type, filesystem, mount options, and available space;
- workload duration, sample counts, p50/p95/p99 latency, and verified acceptance;
- sensor source, unit, rail/scope, sampling gaps, and thermal/throttling observations;
- whether evidence came from process interruption or actual power loss;
- unresolved timing, memory, thermal, or physical-capture limitations.

## Official references

- [Jetson AGX Thor Developer Kit user guide](https://docs.nvidia.com/jetson/agx-thor-devkit/user-guide/latest/index.html)
- [Thor quick start and BSP installation](https://docs.nvidia.com/jetson/agx-thor-devkit/user-guide/latest/quick_start.html)
- [Jetson Thor power, thermal, `nvpmodel`, and `tegrastats` guidance](https://docs.nvidia.com/jetson/archives/r38.2/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonThor.html)

NVIDIA's power guidance specifically warns against relaxing power-limit protections. Treat any request to bypass throttling or protection as a safety issue, not a performance optimization.

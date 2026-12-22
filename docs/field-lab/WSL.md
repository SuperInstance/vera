# WSL agent runbook

## Mission

Make WSL a first-class development and adapter-test environment while measuring where it differs from bare-metal Linux and native Windows. Focus on VM resource limits, filesystem semantics, suspend/resume timing, networking, and GPU visibility. Do not generalize WSL results to physical hardware.

## Agent assignment

Use the copy-paste prompt in the [field-lab guide](README.md) with:

```text
environment label: wsl-ubuntu-01
platform: wsl
runbook: docs/field-lab/WSL.md
```

## Orientation

From PowerShell:

```powershell
wsl --status
wsl --version
wsl --list --verbose
```

Inside WSL:

```bash
uname -a
cat /etc/os-release
printf '%s\n' "$WSL_DISTRO_NAME"
systemctl is-system-running
python3 --version
rustc --version
cargo --version
```

Do not include the distribution name in public evidence if it contains a username or other sensitive identifier. The inventory probe records only that WSL was detected, not its name.

Use the current Microsoft documentation for `wsl.conf` and `.wslconfig`. Do not change VM memory, processors, networking, firewall, systemd, or automount settings as a first response to a failed test. Record existing settings before proposing an experiment.

## Baseline

Clone into the Linux home filesystem for the primary baseline, then run:

```bash
python3 -m pip install -r requirements-dev.txt
python3 field_lab/run.py --environment wsl-ubuntu-01 --platform wsl --all-safe
python3 field_lab/synthesize.py
```

A second checkout under `/mnt/c` belongs to `wsl.filesystem-semantics`; it is not a drop-in duplicate of the Linux-home baseline. Compare behavior explicitly.

## Experiment sequence

| Order | Experiment | First deliverable |
|---:|---|---|
| 1 | `adapter.pre-action-gate` | Fake tool with denied, timeout, and bypass cases |
| 2 | `ledger.crash-consistency` | Disposable append/flush/restart results on Linux-home storage |
| 3 | `wsl.filesystem-semantics` | Linux-home versus DrvFs flush, lock, case, and latency comparison |
| 4 | `wsl.suspend-clock` | Owner-approved suspend/resume and VM-shutdown timing evidence |
| 5 | `wsl.gpu-telemetry` | Read-only GPU visibility and counter-scope report, if a supported GPU exists |
| 6 | `windows.native-build` | Separate native-Windows checkout to identify WSL-only assumptions |

For systemd experiments, record whether systemd is actually running. Microsoft notes that enabling systemd does not by itself keep a WSL instance alive; a service design must test VM lifetime and restart behavior.

For GPU experiments, use read-only tools first. Installing Windows drivers, CUDA, Docker, or an NVIDIA container toolkit is a separate owner-approved setup task, not a baseline requirement. Record Windows driver, WSL, distribution, framework, and GPU tool versions. State whether counters describe a process, WSL VM, GPU, or host; do not infer total host energy.

## Configuration experiments

Changes to `.wslconfig` can affect every WSL 2 distribution, and `wsl --shutdown` can terminate unrelated work. Request approval and record a restore plan before either action.

Useful controlled comparisons include:

- declared memory versus actual workload high-water mark;
- NAT versus mirrored networking only when required by an adapter;
- systemd enabled versus distribution-default behavior;
- Linux-home versus Windows-mounted evidence storage;
- suspend/resume and wall-clock changes versus monotonic deadline behavior.

Do not disable Windows Firewall, Defender, or other host protections to make an experiment pass.

## WSL handoff additions

Include:

- Windows, WSL, distribution, kernel, and systemd state;
- `.wslconfig`/`wsl.conf` differences relevant to the experiment, without private paths;
- filesystem and mount type for every durability result;
- whether the checkout was Linux-home or DrvFs;
- VM lifetime, suspend/resume, clock, and restart observations;
- GPU driver/tool versions and accounting scope;
- explicit bare-metal, native-Windows, hard-real-time, and energy non-claims.

## Official references

- [Advanced WSL configuration: `.wslconfig` and `wsl.conf`](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)
- [Using systemd with WSL](https://learn.microsoft.com/en-us/windows/wsl/systemd)
- [GPU acceleration for ML in WSL](https://learn.microsoft.com/en-us/windows/wsl/tutorials/gpu-compute)

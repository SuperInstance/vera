# Native Windows agent runbook

## Mission

Establish a native MSVC and PowerShell development path, then identify and fix hidden POSIX, filesystem, path, key-custody, and process-isolation assumptions. WSL results do not count as native-Windows evidence.

## Agent assignment

Use the copy-paste prompt in the [field-lab guide](README.md) with:

```text
environment label: windows-msvc-01
platform: windows
runbook: docs/field-lab/WINDOWS.md
```

Use PowerShell from the repository root. Use `py -3` when the Python launcher is available; otherwise use the reviewed Python executable name. Do not change execution policy, disable Defender, or grant broad privileges to make scripts run.

## Prerequisites and baseline

Install a supported Rust MSVC toolchain and Microsoft C++ build tools through the normal reviewed Windows process, plus Python 3.11 or newer. Then:

```powershell
rustc --version
cargo --version
py -3 --version
py -3 -m pip install -r requirements-dev.txt
py -3 field_lab/run.py --environment windows-msvc-01 --platform windows --all-safe
py -3 field_lab/synthesize.py
```

The catalog intentionally excludes the Bash-based example runner from native-Windows automatic execution. If Bash is unavailable, a directly selected `build.examples` report must be `blocked`. A useful early contribution is a reviewed native example runner with parity tests—not deleting expected-negative checks.

## Experiment sequence

| Order | Experiment | First deliverable |
|---:|---|---|
| 1 | `windows.native-build` | Locked tests, scenarios, schemas, and documentation from PowerShell |
| 2 | `windows.path-semantics` | Case, CRLF, long-path, symlink, and hash-stability fixtures |
| 3 | `ledger.crash-consistency` | Disposable append, flush, interruption, and restart results |
| 4 | `windows.file-locking` | Open readers/writers, replacement, and stale-checkpoint tests |
| 5 | `keys.trusted-signer` | Local substitution, rotation, revocation, and restore tests |
| 6 | `windows.key-custody` | Owner-approved wrong-principal and recovery experiments |
| 7 | `adapter.pre-action-gate` | Recording fake tool with complete denied-side-effect checks |
| 8 | `windows.process-isolation` | Owner-approved fake process-tree and breakaway tests |

## Native Windows known-unknowns

### Paths and checkout behavior

Test case-insensitive aliases, long paths, CRLF conversion, reserved names, symlink privileges, and paths containing spaces. Canonical evidence hashing must remain defined over canonical content, not accidental checkout bytes or path casing. Do not change global Git settings without recording the experiment and restore value.

### File sharing and durability

Windows sharing and replacement behavior can differ from POSIX assumptions. Use disposable NTFS files and test open readers, open writers, flush, replace, stale checkpoint, and restart. Report filesystem and OS version. Do not generalize NTFS results to network shares, ReFS, WSL DrvFs, or power loss.

### Secret protection versus signer trust

DPAPI can protect data for a user or machine context; it does not by itself establish an independently trusted checkpoint signer, remote authorization, or evidence truth. `windows.key-custody` must test wrong-user, wrong-machine, recovery, rotation, and revocation behavior under an approved test principal. Never place private test keys in the repository or reports.

### Process isolation

A Windows adapter may investigate Job Objects or another approved mechanism, but must measure descendant breakaway, timeout, resource limits, filesystem access, and network access. Do not claim a complete sandbox from process association alone, and do not invent unsupported guarantees such as a universal job-wide live-thread cap. Start with a fake tool and explicit unsupported-limit reports.

## First production candidate

A suitable native-Windows candidate is a coding-agent workspace adapter operating on a disposable repository. It must demonstrate:

1. pre-action acceptance and approval binding for a narrow write operation;
2. no writes on denied, malformed, stale, timed-out, or replayed requests;
3. tested file sharing, replacement, and checkpoint recovery;
4. protected signing material and independently trusted verification;
5. process-tree and resource-limit behavior with named unsupported cases;
6. rollback and restoration on a disposable workspace.

General shell execution, unrestricted filesystem access, and production credential access are separate higher-risk scopes.

## Windows handoff additions

Include:

- Windows edition/version, architecture, MSVC/Rust/Python versions;
- PowerShell and Python launcher commands actually used;
- Git path/CRLF/symlink settings relevant to results, without user paths;
- filesystem, sharing, replacement, and flush behavior;
- blocked Bash-specific checks and any native parity runner evidence;
- key-custody principal scope and unauthorized-principal results;
- process-tree, breakaway, resource, and timeout observations;
- explicit WSL, Linux, sandbox, and production non-claims.

## Official references

- [Microsoft Rust for Windows guidance](https://learn.microsoft.com/en-us/windows/dev-environment/rust/rust-for-windows)
- [CNG DPAPI overview](https://learn.microsoft.com/en-us/windows/win32/seccng/cng-dpapi)
- [`CryptProtectData` scope and behavior](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)

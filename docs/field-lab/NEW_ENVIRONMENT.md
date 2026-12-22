# New-environment runbook template

Copy this guide when adding a host, architecture, virtualization layer, or operating system. Keep the shared evidence protocol; replace only environment-specific observations and experiments.

## Identity

```text
Environment label: lowercase-non-sensitive-label
Platform selector: generic until a reviewed catalog platform is added
OS/image/kernel:
Architecture:
Virtualization or container layer:
Owner and reviewer:
```

Do not use hostnames, IP addresses, usernames, cloud identifiers, device serials, or other sensitive values as public labels.

## First questions

1. Does the exact public commit build without local source patches?
2. Which commands and dependencies differ from the generic guide?
3. Which filesystem, clock, network, and process-isolation assumptions apply?
4. Which resource counters exist, and what is their accounting scope?
5. Where can signing material and independent checkpoints live?
6. Which tests could have external, privileged, destructive, or physical effects?

## Baseline

```bash
python3 field_lab/run.py --environment YOUR-LABEL --platform generic --all-safe
python3 field_lab/synthesize.py
```

Record every blocked check. Do not delete platform-specific checks from the success denominator.

## Known-unknown register

| Question | Hypothesis | Disposable experiment | Required evidence | Stop conditions | Status |
|---|---|---|---|---|---|
| Build portability | The locked workspace supports this architecture | Run locked baseline | Inventory, exit codes, output hashes | Timeout and no source patch | Untested |
| Evidence durability | Append and checkpoint behavior is detectable | Disposable filesystem interruption | Filesystem, flush/restart results | No production evidence | Untested |
| Complete mediation | Covered fake side effects cannot bypass acceptance | Recording fake tool | Denial, timeout, bypass traces | No real tools | Untested |
| Resource truth | Available counters measure the declared scope | Small marked workload | Units, samples, sensor scope | Resource/time ceiling | Untested |
| Key custody | Trusted verification survives rotation and attack | Local test keys only | Substitution, revocation, recovery | No production keys | Untested |

## Handoff

Link the environment-specific catalog entries, sanitized reports, exact source diff, failures, limitations, and next dependencies. State which generic assumptions were disproved. A new platform guide is complete only when another agent can reproduce the baseline from it without private context.

# Tutorial 09: Virtual queues, overload, and recovery

## Goal

Use a virtual queue to reason about average resource budgets without confusing backlog control with hard-deadline guarantees.

## Run

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials
```

The worked queue has a service budget of 2 units per slot. It receives 5 units per slot for four overload slots, then zero during recovery.

The update is:

\[
Z_{k+1}=\max(0,Z_k+g_k-b_k).
\]

## Observed trajectory

```text
Overload backlog: 3, 6, 9, 12
Recovery backlog: 10, 8, 6, 4, 2
```

Backlog grows linearly when arrivals exceed service and drains by 2 per recovery slot. The example stops before full recovery to make the state history easy to inspect.

## How a policy could use it

A rising queue can increase the shadow price of optional work:

- defer shadow replay;
- disable speculative prefetch;
- reduce audit frequency while retaining required support;
- reject new specialist loads;
- reduce maximum concurrency;
- shed noncritical retrieval or generation work.

The critical safety plane must remain independently feasible.

## What this does not guarantee

A virtual queue alone does not guarantee:

- bounded worst-case latency;
- zero deadline misses;
- thermal safety;
- memory availability under arbitrary allocation;
- stability when long-run demand exceeds capacity;
- safe physical control.

If demand persistently exceeds service, no pricing rule can make the workload feasible. Admission control and overload shedding are necessary.

## Production sequence

1. Reserve capacity for deterministic reflex and safety work.
2. Establish worst-case or statistically bounded critical workloads.
3. Add admission control before queue-based pricing.
4. Shed optional background work first.
5. Measure actual energy, temperature, memory pressure, and tail latency.
6. Treat Lyapunov/dual prices as soft average-budget governors.
7. Enter a domain-verified safe state when capacity is insufficient.

## Exercise

Extend recovery for one more slot. The backlog should become zero. Then keep arrivals at 5 indefinitely and explain why no finite backlog guarantee exists without reducing admissions.

Next: `10-domain-adapter.md`.

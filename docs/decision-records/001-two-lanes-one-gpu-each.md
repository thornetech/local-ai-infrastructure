# 001 — Independent GPU serving lanes (two lanes, one GPU each)

Status: adopted (historical reference deployment; still the reference
model). Evidence era: 2026 campaign era, single host, engine-specific.

## Context

The reference workstation carries two consumer-class GPUs (32 GiB VRAM
each, no NVLink, PCIe Gen4 x16 platform ceiling) and serves several
distinct consumer classes: interactive sessions, batch-ish work, and
experiment runs. The serving engine supports single-GPU instances,
dual-GPU peer/expert-split modes, and (in an earlier engine era on this
host) tensor-parallel serving of one model across both GPUs.

## Problem statement

How should two GPUs be organized for serving: one shared instance, one
model split across both GPUs, or independent serving lanes with one GPU
each?

## Constraints

- No NVLink; GPU↔GPU traffic crosses PCIe Gen4 x16 (measured peer copy
  24.8–25.1 GB/s vs ~1,580 GB/s VRAM-class bandwidth: a GPU0 probe;
  GPU1 has no systematic characterization (failed probe read in 10 of 12
  runs; working reads 1590/1592 GB/s in spec run-4/5 — C40), a documented
  gap in [`hardware-reference.md`](../hardware-reference.md)).
- VRAM is not poolable across GPUs for a single process unless the engine
  explicitly splits the model (and that split has measured costs; record
  002).
- Consumer classes differ in latency sensitivity, concurrency, and
  upgrade cadence; a shared instance couples them.
- Small-team operations: every extra moving part needs a change domain
  someone can roll back.

## Alternatives considered

1. **Single instance on one GPU; second GPU idle or secondary.** Simplest;
   leaves half the platform's capacity unused for independent work.
2. **Dual-GPU peer / expert-split mode (one model across both GPUs).**
   Measured: prefill gains at long context, decode regressions at
   short/medium context (record 002). Wrong default for mixed workloads.
3. **Tensor parallelism across both GPUs.** Ran once in an earlier engine
   era; **no TP measurements were ever recorded** on this platform.
   Rejected on platform grounds without data (record 002).
4. **Independent lanes, one GPU each (adopted).**

## Evidence available

- measured-historical: two independent instances serving simultaneous
  128K-token retrieval work produced **1691.3 tok/s aggregate = 1.93×** a
  single instance's 878.0 tok/s. Scope: short outputs (118–125 completion
  tokens); **not continuous batching**. Per-instance asymmetry +2.5% /
  −9.8%.
- operational-historical: per-lane concurrency budgets (2 and 4) were set
  and re-set per lane after measuring headroom; lane restarts did not
  disturb the other lane.
- platform-historical: the PCIe tradeoff measurements that disqualify
  model-splitting as a default (record 002).

## Decision

Run **independent serving lanes, one GPU per lane**: separate systemd
units, separate service-user process trees, loopback-only endpoints on
distinct ports, per-lane concurrency budgets, per-lane model packs, and
independent restart/upgrade domains. Capacity for independent work
arrives through isolation, not through parallelism across GPUs.

## Consequences

- Positive: failure containment; independent change domains; measured
  aggregate throughput for concurrent independent work; simple per-lane
  budgeting (each lane plans against one GPU's VRAM).
- Negative: weights, KV allocation, and runtime overhead are duplicated
  per lane; two lanes on one host consume two VRAM budgets and two RAM
  tiering budgets (record 006); more change domains to manage.
- Operational: boot-recovery, monitoring, and backup policies must cover
  every lane explicitly.

## Limitations

- The 1.93× figure is short-output scope on one host, one engine era; it
  is not a continuous-batching or long-output concurrency claim.
- No sustained long-output concurrency data exists for any lane count.
- Single-host evidence; consumer-class platform assumptions.

## Conditions that would justify revisiting

- Sustained long-output concurrency measurements showing different
  scaling behavior across lane counts.
- An engine or platform change that makes pooled-memory serving cheap
  (NVLink-class interconnect): the split-vs-lane math would need
  re-measurement.
- Workload consolidation: if consumers truly merge into one class, a
  single instance with a bigger budget may beat two lanes.
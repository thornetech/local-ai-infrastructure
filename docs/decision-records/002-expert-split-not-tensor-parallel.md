# 002 — Expert placement versus tensor parallelism

Status: adopted (historical reference deployment). Evidence era: 2026
campaign era, single host, engine-specific. **No tensor-parallel
measurements exist on this platform; this record makes no TP performance
claim.**

## Context

Two GPUs, no NVLink, PCIe Gen4 x16 platform ceiling (measured host→device
27.3–28.4 GB/s; peer copy 24.8–25.1 GB/s; peer RTT 22.9 µs). The engine
offers dual-GPU modes that place MoE experts across devices ("peer" /
expert-split), and an earlier engine era on this host ran one model with
tensor parallelism across both GPUs.

## Problem statement

Two different multi-GPU strategies are often conflated. **Expert
placement** splits a model's MoE experts across GPUs inside one engine
instance (each GPU holds a subset of experts; routing decides reads).
**Tensor parallelism** splits every layer's matrices across GPUs with
collective communication (all-reduce) per token step. Which — if either —
should this platform use, and what may be claimed about each?

## Constraints

- PCIe Gen4 x16 ceiling, no NVLink: collectives and cross-device expert
  reads pay per-token latency and bandwidth costs.
- Decode latency sensitivity: interactive consumers notice decode
  regressions more than prefill gains.
- Evidence asymmetry: expert-split was measured; tensor parallelism was
  run once historically and **never measured** — no TP numbers exist in
  any artifact on this platform.

## Alternatives considered

1. **Tensor parallelism (TP).** Ran once in a prior engine generation on
   this host (a retired tensor-parallel serving stack, a different engine
   than the reference one; config snapshot preserved, zero measurements
   recorded).
   Re-evaluated here and rejected on platform grounds: per-token
   collectives over Gen4 without NVLink are the wrong cost structure for
   this workload class. **No TP performance data is claimed anywhere.**
2. **Expert placement / dual-GPU peer mode (measured, not adopted as
   default).** Correctly understood, but the measurements say it is a
   prefill-oriented tradeoff with decode costs (below).
3. **Independent lanes, one GPU each (adopted for capacity — record
   001).** No cross-device model state at all.

## Evidence available

- measured-historical (expert-split, corrected audit ranges): prefill
  **1.5–1.82× at ≥250K context** (1M: 48.33 s vs 87.74 s single-GPU = 1.82×)
  against decode regressions of **2.4–32.8% at 32K–500K**, near parity at
  1M. Mechanism quantified: **12.6–74.7% of decode expert reads crossed
  PCIe**. Short-context dual-GPU int8 was notably worse (464/1001/389 vs
  606/1174/499 tok/s conv/struct/prose).
- disclosed confound: expert placement policy differed between compared
  topologies ("device-planned MoE tail" behavior), so decode comparisons
  across topologies conflate placement policy with GPU count. This is
  recorded, not hidden.
- measured-historical (newer era, different model family): a 0.7.3-era
  dual configuration showed decode +70…+90% and prefill +10…+52% for that
  family — era- and family-specific; not spliceable with the figures
  above.
- documented absence: no 0.7.x-era Qwen4-class dual retest (skipped); no
  TP measurements of any kind (all-reduce overhead, TP scaling).

## Decision

- Do **not** split models across GPUs as a serving default on this
  platform. Use independent lanes (record 001).
- Understand expert-split/peer mode as a **prefill-oriented option with
  measured decode costs**, available for long-context prefill-heavy
  workloads after explicit per-workload measurement — not a general
  acceleration switch.
- Record tensor parallelism as **evaluated and rejected on platform
  grounds, with zero local data**. Any future TP discussion must start by
  stating that no TP measurements exist here.

## Consequences

- Per-GPU budgets stay clean; no collective-communication failure modes
  in serving.
- Long-context prefill-heavy workloads do not get split-model speedups
  unless the tradeoff is explicitly accepted per workload.
- The repository can honestly say "TP evaluated, not used" — which is
  stronger credibility than a fabricated TP comparison would be.

## Limitations

- Expert-split evidence is 0.6.2-era for the current model family; the
  newer-era dual figures belong to a different model family and engine
  build.
- The placement-policy confound limits decode cross-topology claims.
- TP rejection is a platform-reasoning decision, not a measured one.

## Conditions that would justify revisiting

- A platform change: NVLink-class interconnect or Gen5 lanes would change
  the cost structure fundamentally — re-measure, don't re-argue.
- A 0.7.x-era (or newer) dual-GPU retest on the current model family.
- An actual TP overhead measurement under a current engine (this would
  create the first local TP data on this platform).
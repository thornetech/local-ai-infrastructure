# Benchmark research — landing page

This directory is the repository's integrated benchmark research track:
a sanitized, evidence-backed account of real inference experiments run on
the reference workstation (2× RTX 5090, PCIe Gen4 x16, no NVLink,
Threadripper PRO 5955WX, 128 GiB DDR4 — details in
[`hardware-and-software.md`](hardware-and-software.md)), and the engineering
decisions those experiments produced.

Everything here is **historical evidence**, not a live service and not a
promise about your hardware. Every headline number travels with its
limitation counterpart, its evidence ID, and its verification level; the
track's boundary rules live in [`bench/README.md`](../../bench/README.md).

## What was studied, and why

Five campaign generations between 2026-12-01 and 2026-12-13 asked practical
questions about running a ~35B-class MoE model (Qwen4-35B-A3B, NVFP4 expert
quantization) on consumer-class dual-GPU hardware:

1. **Can one million tokens of context actually be served on a single 32 GiB
   card?** (memory accounting, cold-prefill speed, retrieval quality —
   [case study 3](case-studies/one-million-context-single-gpu.md))
2. **Does splitting the model across two GPUs help, and where does it hurt?**
   (expert placement over PCIe Gen4 x16 —
   [case study 1](case-studies/dual-gpu-pcie-tradeoff.md))
3. **Which speculative-decoding configuration is worth running, and what
   fails?** (DFlash2 vs MTP vs plain; the width-2 collapse —
   [case study 4](case-studies/quantization-and-efficiency.md),
   [negative results](negative-results.md))
4. **Which engine version and model pack should production run — the fastest
   one, or the most reliable one?** (the production gate that rejected the
   fastest candidate —
   [case study 2](case-studies/production-gate-case-study.md))
5. **What does all of this cost in watts and energy?**
   ([power-and-efficiency.md](power-and-efficiency.md))

## The most important results

With scopes intact (full statements in
[`findings.md`](findings.md); every number cites an evidence ID resolvable
in [`data/evidence-index.csv`](data/evidence-index.csv)):

- **1M-token context fits one 32 GiB card.** Cold prefill ~11.5k tok/s
  (87.3 s client wall for a 10⁶-token prompt, `cached_tokens: 0` verified);
  int8 KV at 12,189 B/token on a hybrid-attention model; peak VRAM
  31,358–31,418 MiB of 32,607. Quality at 1M is **retrieval-only** — no
  million-token reasoning evaluation exists. (RC1-R21, RC1-R23, RC1-R24)
- **Dual-GPU expert splitting: prefill wins, decode usually doesn't.** Up to
  ~1.8× prefill at ≥250K context against 2.4–32.8% decode regressions at
  32K–500K; mechanism measured (12.6–74.7% of decode expert reads cross
  PCIe). Placement-policy confound disclosed; this is not a clean
  GPU-count experiment. (RC1-R10, RC1-R17/R18; case study 1)
- **Two independent instances beat one big model for the measured
  workload:** 1.93× aggregate decode (1,691.3 vs 878.0 tok/s) on a
  short-output 128K retrieval task — not continuous batching, not
  sustained long-form generation. (RC1-R20; decision record 001)
- **The fastest configuration was rejected for production.** A candidate
  scored ~+10% useful tasks/hour but failed the tool-reliability gate
  (0.833 against a 0.95 threshold); production kept the conservative
  configuration and re-verified acceptance 14/14 twice. (case study 2;
  decision record 005)
- **Speculative decoding is workload-conditional:** up to 3.42× on
  highly-draftable structured prompts at 95.4% acceptance — and a −40%
  collapse at speculative width 2 from an engine auto-tuner trap.
  (RC1-R13/R15, RC1-R32; case study 4)
- **Energy, scoped and defined:** the DEC7 pack chain 126.58 → 102.36 →
  79.59 J/token (−37.1%) is GPU-scope and **prefill-dominated** — the
  recovered metric definition ("window-avg GPU0 power × wall /
  completion_tokens, 1M cells") means it must NOT be read as decode
  energy efficiency; the DEC8 Wh-per-task records carry their own defined
  metric. No whole-system wall power was measured for the campaign era.
  Full treatment: [power-and-efficiency.md](power-and-efficiency.md).

## How to inspect the evidence

| Artifact | Contents |
|---|---|
| [`data/evidence-index.csv`](data/evidence-index.csv) | One row per source evidence record (stable `evidence_id`; campaign, hardware, engine, workload, sample count, verification class, limitations). |
| [`data/measurements.csv`](data/measurements.csv) | One row per measurement value (metric, value, unit, baseline, derivation, verification level). |
| [`data/schema.md`](data/schema.md) | Dataset schema, units conventions, the seven verification classifications, derivation rules. |
| [`data/chart-data/`](data/chart-data/) | Per-chart series; every plotted value carries its source reference. |
| [`charts/`](charts/) | Regenerated SVG charts (no private identifiers in titles, footers, or metadata) + `generate.py`. |

The private audit record holds the full source-path mapping; it never
enters this repository. Sanitized source references point at campaign
directories and files by their recorded (non-private) names.

## How to reproduce the calculations

- The dataset is plain CSV; every derived value carries its arithmetic in
  the `derivation` column. Recompute any percentage or ratio directly.
- Charts regenerate deterministically:
  `python3 docs/performance/charts/generate.py` rewrites
  `docs/performance/charts/*.svg` from `data/chart-data/` (Python 3
  standard library only; two runs are byte-identical — the quality gate
  enforces this).
- The CPU-only [fixture runner](../../bench/harness/) demonstrates the
  result-processing pipeline (parsing, throughput, percentage changes,
  efficiency metrics, reliability gate) on **synthetic** data. It is new
  repository functionality, not the historical harness, and it contains no
  measured results.

## Which experiments require specialized hardware

Re-running any historical measurement requires the reference-era stack:
the recorded engine builds (public repo commits in
[`hardware-and-software.md`](hardware-and-software.md)), 2× 32 GiB consumer
GPUs on PCIe Gen4 x16 without NVLink, an AVX-2-class CPU, ~128 GiB system
RAM, the reference packs rebuilt via the engine's converter, and the
recorded power-limit/ulimit conditions. The verbatim environment
requirements and the study's honesty statement ("full reproduction is NOT
claimable for most experiments") are carried in
[`../reproducing.md`](../reproducing.md). Most campaign directories did not
record launch arguments; those runs are reconstructable from engine-log
lines only, labeled accordingly.

## What cannot be claimed from this research

- No million-token **reasoning** evaluation exists (retrieval only, n=9).
- No tensor-parallel measurements exist on this platform; TP is discussed
  as evaluated-and-rejected design reasoning only
  ([decision record 002](../decision-records/002-expert-split-not-tensor-parallel.md)).
- No cross-engine head-to-head rankings (no identical-workload data on this
  platform).
- No wall-power measurements exist for the campaign era; power figures are
  GPU telemetry with explicit scope labels
  ([power-and-efficiency.md](power-and-efficiency.md)).
- One historical platform fault (a 7× throughput collapse) remains
  **undiagnosed** and is never presented as resolved
  ([negative-results.md](negative-results.md)).
- Accuracy results are supplemental-exploratory (n=1 per cell; one column
  triple-confounded); grader corrections are published both ways
  ([findings.md](findings.md) F7).

The complete list is [`limitations.md`](limitations.md) — it is the
disclosure backbone for every claim in this track.

## Directory map

| File | Purpose |
|---|---|
| [`findings.md`](findings.md) | Headline findings F1–F10 with verification levels and evidence IDs. |
| [`methodology.md`](methodology.md) | Measurement classes, harness discipline, ABBA ordering, cache-artifact rule, statistics limits. |
| [`hardware-and-software.md`](hardware-and-software.md) | Campaign-era provenance: engines, models, packs, drivers, launch configurations, era boundaries. |
| [`power-and-efficiency.md`](power-and-efficiency.md) | Power in watts (GPU-telemetry scope), energy figures with metric definitions, illustrative operating costs. |
| [`limitations.md`](limitations.md) | Scope, measurement, comparability, attribution, and statistical limits. |
| [`negative-results.md`](negative-results.md) | Preserved failures, nulls, and the undiagnosed platform fault. |
| [`corrections.md`](corrections.md) | The study's self-correction history (C1–C21) and this integration's reconciliation notes (C22–C32). |
| [`case-studies/`](case-studies/) | Four engineering case studies (decision-making focus). |
| [`data/`](data/) | Machine-readable sanitized dataset. |
| [`charts/`](charts/) | Regenerated visualizations + generator. |
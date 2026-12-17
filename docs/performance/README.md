# Benchmark research — landing page

This directory is the repository's integrated benchmark research track: a
sanitized, evidence-backed account of real inference experiments run on the
reference workstation, and the engineering decisions those experiments
produced. It is the primary public entry point to the research — everything
here stands on its own without reading the repository root first.

Everything is **historical evidence**, not a live service and not a promise
about your hardware. Every headline number travels with its limitation
counterpart, its evidence ID, and its verification level; the boundary rules
live in [`../../bench/README.md`](../../bench/README.md).


**Interactive dashboard:** [thornetech.github.io/local-ai-infrastructure](https://thornetech.github.io/local-ai-infrastructure/) —
the chart-first view of this research (28 interactive charts + 7 table
cards over the same dataset; offline copy in
[`dashboard/`](dashboard/README.md)).

**Interactive explorer:** [thornetech.github.io/local-ai-infrastructure/explorer](https://thornetech.github.io/local-ai-infrastructure/explorer/) —
the filterable, comparable, downloadable view of this dataset (2,584
measurements · 126 evidence records); a single static page, also usable
offline from [`explorer/`](explorer/README.md).

## Research summary

Five campaign generations between 2026-12-01 and 2026-12-13 (plus the
pre-basalt NInfer era — six eras carry retained measurements in total;
inventory.md §2) asked practical
questions about running ~35B-class mixture-of-experts models on consumer-class
dual-GPU hardware (2× RTX 5090, PCIe Gen4 x16, no NVLink). The work was
audited into a machine-readable dataset: **126 evidence records carrying
2584 measurements**, **15 deterministic charts**, **4 case studies**, and **6
decision records**. Two campaigns carry independent re-derivation of their
computed fields (DEC7 CMP7-010 — "no inflated or fabricated figures found";
DEC8 NGC-012 — 80/80 per-config checks matched). Negative results, rejected
configs, one undiagnosed fault, and the full correction history are preserved.

Dataset: **2584 measurements** · **126 evidence records** · **19 charts** · **24 chart datasets** · **14 telemetry windows** · **1220 repetition records** · **442 historical-reference records** · **16 research categories**

*(Recomputed from the canonical CSVs by the `research-counts` validator; the
research extent — ~100 experiment directories, ~350+ cells, ≥14,300
token-accounted requests, ~44,460 telemetry samples, 561 inventoried candidate
groups — is on the [research inventory](inventory.md). The 16 result-category
tables are linked from the repository README.)*

**The headline posture:** measured tradeoffs with their scopes attached —
not a sales pitch, and not a claim that any configuration is universally
optimal.

## Research questions this track answers

Each answer cites its evidence. Where a popular question has **no** supporting
measurement, the gap is stated and the additional testing required is named —
answers are never manufactured.

1. **Is a second RTX 5090 worthwhile for local inference?** It depends on the
   workload shape. For *independent* concurrent requests, one server per GPU
   scaled **1.93×** aggregate decode (1,691.3 vs 878.0 tok/s) on a short-output
   128K retrieval task (RC1-R20). For *one shared model*, splitting experts
   across the two GPUs bought prefill but cost decode (below). So: worthwhile
   for parallel independent workloads or long-context prefill; not a free
   decode speedup for a single shared model.
2. **When does a second GPU increase performance?** Dual-GPU expert placement
   improved prefill up to ~1.8× at ≥250K context (RC1-R18), and independent
   instances improved aggregate throughput (RC1-R20). Both are scoped, not
   universal.
3. **When does splitting a model across GPUs slow decoding?** At matched
   depths below 1M, dual-GPU decode regressed **10.8–32.8%** on the shipped
   peer ladder across conv/struct/prose fixtures (case study 1; RC1-R01…R12);
   the study-recorded corrected range extends to a 2.4% conv-only floor whose
   configuration is not itemized in the shipped dataset (findings.md F3).
   Mechanism measured:
   **12.6–74.7%** of decode-time expert reads cross PCIe for the remote share
   (case study 1; [pcie-expert-reads.svg](charts/pcie-expert-reads.svg)).
4. **What happens on PCIe Gen4 x16 without NVLink?** Expert reads and layer
   activations cross PCIe instead of a high-speed NVLink bridge; the measured
   decode cost above is the consequence. GPU-to-GPU peer staged-copy bandwidth
   was microbenchmarked (RC1-S05); a pitched P2P head-transport path showed
   ~2× at the microbenchmark but **zero** end-to-end gain (RC1-R36). *This is
   a Gen4 x16 platform; no PCIe Gen5 measurement exists here.*
5. **Can a single 32 GiB GPU handle one million tokens?** Yes — with int8 KV
   cache. Cold prefill ~11.5k tok/s (87.3 s client wall for a ~10⁶-token (996,223-token) prompt,
   `cached_tokens: 0` verified), int8 KV at 12,189 B/token on a hybrid-attention
   model, peak VRAM 31,358–31,418 MiB of 32,607 (3.6–3.8% headroom — measured,
   not guaranteed). Quality at 1M is **retrieval only** (RC1-R21/R23/R24; case
   study 3). *No million-token reasoning evaluation exists.*
6. **How much GPU power does inference consume?** Measured GPU telemetry
   (watts): single-GPU 1M decode runs sampled **535–572 W**; DEC8 campaign
   averages span **364–647 W** across configuration families (FlashNext single
   364 W, dual 473.7 + 173.3 ≈ 647 W; FC1 567.6 / 471.4 W; q4opt 529.4 /
   554.2 W). Scope is GPU telemetry — **never whole-system wall power**, and
   the 600 W per-card figure is a configured limit, not consumption. See
   [Power consumption](#power-consumption--efficiency-watts-first).
7. **How does context length affect throughput?** Decode throughput generally
   falls as context depth grows, while prefill/TTFT rise with prompt length;
   the ladders are quantified in [decode-context.svg](charts/decode-context.svg),
   [workload-context.svg](charts/workload-context.svg), and
   [cold-warm-ttft.svg](charts/cold-warm-ttft.svg), with the cold-vs-warm cache
   artifact called out in [methodology.md](methodology.md).
8. **How effective is speculative decoding?** Workload-conditional. Up to
   **3.42×** on highly-draftable structured prompts at 95.4% acceptance;
   1.4–1.6× on conversational/prose fixtures; a speculative-width-2
   configuration **collapsed −31…−53%** per workload into an engine auto-tuner
   trap (study headline −40%) (RC1-R15/R32; case study 4;
   [negative-results.md](negative-results.md)).
9. **Which quantization choices performed best?** Calibrated NVFP4 expert
   scales (RadixArk) beat the standard pack (+12.2% conv; struct +0.9%, prose +2.5% — workload-conditional; RC1-R25); int8
   KV stayed the production choice for the 1M budget — fp16 KV costs ~8–10%
   decode / 5.4–5.9% prefill vs int8; DQ8 and MXFP8 arms were rejected with
   recorded mechanism (case study 4; RC1-R26/R27; NGC-006).
10. **Does a faster engine produce more useful work?** Not necessarily.
    Candidate C measured **+10% useful tasks/hour** (3,089.2 vs 2,810.0) yet
    was **rejected** at the production gate for tool-class reliability 0.833
    (190/228) against a 0.95 threshold (NGC-008/009; case study 2). Faster is
    not "better" for a tool-using workload if it refuses tools.
11. **When should independent GPU instances be preferred?** When requests are
    independent rather than one shared model: one full server per GPU gave
    1.93× aggregate on the measured short-output workload (RC1-R20; decision
    record 001). This is *not* continuous batching and *not* sustained
    long-form generation.
12. **How much system memory is required?** The 128 GiB coexistence budget is
    a measured planning input, not a guess: some coexistence configurations
    were infeasible at 128 GiB, and FlashNext `ple-io ram` was **not viable**
    at 128 GiB (swap storm; NGC-017). The planning method and its limits are in
    [decision record 006](../decision-records/006-128gb-coexistence-budget.md)
    and [`../hardware-reference.md`](../hardware-reference.md). The E-phase
    coexistence verdict rests on partial-load measurement (defer-not-abandon).

**Questions this track deliberately does not answer** (no supporting
measurement; named so readers do not assume coverage):

- *PCIe Gen5 scaling* — the platform is Gen4 x16; a Gen5 comparison would
  require different hardware.
- *Tensor-parallel performance* — evaluated and rejected as a design option
  with **zero local data** ([decision record 002](../decision-records/002-expert-split-not-tensor-parallel.md));
  expert/layer splitting is not tensor parallelism. A TP study would require
  engine support and a new campaign.
- *Multi-day / multi-night replication* — no sustained multi-day runs exist;
  that would require a new long-duration campaign.
- *Whole-system wall-power correlation* — whole-system AC wall telemetry was
  recorded continuously from 2026-10-27 through 2026-12-17 (99.878% of the
  record span supported); benchmark harnesses did not natively log wall
  telemetry, so correlation is retrospective. Published findings live in the
  [Whole-system AC wall-power](categories/16-whole-system-ac-wall-power.md)
  category; this track's energy figures remain GPU-scoped.
- *1M-token general reasoning* — retrieval-only evidence exists (n=9); a
  long-context reasoning/QA evaluation would require a new campaign.
- *Cross-engine head-to-head rankings* — no identical-workload data on this
  platform; that would require a cross-engine campaign.

## Hardware and software

**Reference platform** (worked example, not a recommendation):

| Component | Detail | Verification |
|---|---|---|
| CPU | AMD Threadripper PRO 5955WX (16 cores / 32 threads, Zen 3, single NUMA node, logical CPUs 0–31, no AVX-512) | measured-historical + current system inspection |
| Board / BIOS | Supermicro M12SWA-TF; American Megatrends Inc. BIOS 2.4a (2025-07-17) | measured-historical + current system inspection |
| Memory | 128 GB DDR4 ECC RDIMM, quad-channel (4 × 32 GB) — Kingston Server Premier KSM32RD8/32MFR (CL22, dual-rank 2Rx8, 1.2 V; slots DIMMC1/DIMMD1/DIMG1/DIMMH1; SMBIOS part 9965754-053.C00G). All four configured at **3200 MT/s** (current system inspection); owner confirms no hardware changes between benchmark configurations; campaign artifacts do not log memory speed | current system inspection (configured speed) + owner-confirmed (retail SKU; continuity) |
| GPUs | 2× NVIDIA RTX 5090, 32,607 MiB recorded capacity each (GPU0 = MSI board, VBIOS 98.02.2E.40.A0; GPU1 = PNY board, VBIOS 98.02.2E.40.0D); **non-stock LACT tuning** (owner-configured VRAM overclock + custom fan curves; current 14501 MHz memory clock / 14701 max are inspection spot readings, NOT sustained benchmark clocks; exact offsets not inferable; historical applicability under separate investigation — no stock-performance claim) | measured-historical (capacity) + current system inspection (boards/VBIOS/tuning) + owner-confirmed |
| Interconnect | PCIe Gen4 x16 negotiated per GPU; **no NVLink** (shared NUMA node `NODE` via PCIe host bridges); patched/enabled PCIe P2P (non-stock). Campaign-era driver 620.70.06 is the upstream **QuixiAI/open-gpu-kernel-modules** fork (Eric Hartford, derived from tinygrad P2P work), commit `40b9ec2a177433fa9c22c9c96295ef177661caed` (2026-11-28, clean tree); retained compiled `nvidia.ko` == installed `nvidia.ko` (SHA-256-identical; full module hash in private provenance record) → installed-module provenance **strongly established**. Current bidirectional P2P read/write confirmed (`topo -p2p r`/`w` OK); owner confirms P2P enabled throughout benchmarking. Historical 615.71.09 (DEC1/Nov-30 era) used a separate EKI-INDRADI/open-gpu-kernel-module-ai-patch checkout with local CXL changes — do not attribute QuixiAI 620.70.06 to pre-installation campaigns; **no stock-vs-patched comparison claimed**; upstream benchmarks not incorporated | measured-historical (topology/no NVLink; DEC4 microbenchmarks) + current system inspection (P2P r/w, module hash) + owner-confirmed (historical enablement) |
| Storage | dedicated NVMe model storage (ext4, `noatime`) | measured-historical |
| OS / kernel | Ubuntu 26.04.1, kernel 7.0.0-44-generic | measured-historical |
| NVIDIA driver | 620.70.06 open kernel module (QuixiAI/open-gpu-kernel-modules fork, commit `40b9ec2a177433fa9c22c9c96295ef177661caed`, locally compiled 2026-12-04); all recorded campaign benchmark runs (DEC4/5/7/8) post-date the 615.71.09 → 620.70.06 migration; DEC1 historical driver state unrecorded | measured-historical + current system inspection |
| CUDA | runtime 13.4 / driver API 13.5 (engine-reported) | measured-historical |

**Software evaluated** (historical campaign eras vs later production pin are
distinct — do not assume current versions applied to historical runs):

- **Inference engine:** basalt (third-party), across v0.6.0 (DEC4), v0.6.2
  (DEC5), 0.6.2-dev / v0.7.0 / v0.7.1 (DEC7), and v0.7.1 / v0.7.2 / v0.7.3
  (DEC8). Production pin: **basalt v0.7.1**.
- **Models / packs:** Qwen4-35B-A3B NVFP4 (calibrated RadixArk `d8766aa8`,
  standard `40f7b2c0` — provenance gap, DQ8 `48994d84`); FlashNext
  `Qwen3.8-FN-NVFP4-DQ6_K`; official engine-author packs (DEC7 `82d6bdee`,
  DEC8 NVFP4 `09bc931b`, MXFP8 `70435cde`).
- **KV-cache configurations:** int8 (production) and fp16 (comparison); KV
  precision was never explicitly logged — identity rests on directory names +
  kv-slot byte signatures.
- **Speculative-decoding configurations:** DFlash2 (external 395M draft),
  built-in MTP (control arms), plain; speculative-width and MTP-depth/window
  sweeps.

Full campaign-to-environment map, era boundaries (do-not-splice rules), launch
configurations, and pack provenance:
[`hardware-and-software.md`](hardware-and-software.md).

## Campaign timeline

| Campaign | Date | Focus | Evidence IDs |
|---|---|---|---|
| DEC1-HISTORICAL | 2026-12-01 | historical serving record (engine + model attribution **UNRESOLVED**; logs have no headers; C34) | RC1-R39 |
| DEC4-FLASHNEXT | 2026-12-04 | FlashNext engine micro-sweeps: spec-width, MTP depth/window, suffix drafts; negative results | RC1-R32…R38, R40 |
| DEC5-QWEN4 | 2026-12-05 | Qwen4 context ladder, single vs dual GPU, independent instances, 1M context, speculative decoding, quantization, calibration | RC1-R01…R31, R41…R43 |
| DEC7-ENGINE-PACK | 2026-12-07 | engine-version comparison (0.6.2-dev / v0.7.0 / v0.7.1), energy-per-token, D8 concurrency, upgrade acceptance | CMP7-001…016 |
| DEC8-NEXTGEN | 2026-12-08→13 | next-generation comparison: FC1 (NVFP4 vs MXFP8), FC2 (FlashNext single/dual), q4opt streams, production gate | NGC-001…026 |

The five campaigns are distinct software/model/topology eras; cross-campaign
throughput comparisons are invalid and never made. FC1/FC2 and q4opt are DEC8
sub-streams, not separate generations.

## Key findings

With scopes intact (full statements in [`findings.md`](findings.md); every
number cites an evidence ID resolvable in [`data/evidence-index.csv`](data/evidence-index.csv)):

- **1M-token context fits one 32 GiB card** (int8 KV; cold prefill ~11.5k
  tok/s; 87.3 s client wall; peak VRAM 31,358–31,418 MiB of 32,607). Quality
  at 1M is **retrieval only**. (RC1-R21/R23/R24; case study 3)
- **Dual-GPU expert splitting: prefill wins, decode usually doesn't.** Up to
  ~1.8× prefill at ≥250K against 10.8–32.8% decode regressions at 32K–500K on the shipped ladder (study range extends to a 2.4% floor not itemized in the dataset, findings F3);
  12.6–74.7% of decode expert reads cross PCIe. Placement-policy confound
  disclosed; not a clean GPU-count experiment; not tensor parallelism.
  (RC1-R10/R17/R18; case study 1)
- **Two independent instances beat one big model for the measured workload:**
  1.93× aggregate decode (1,691.3 vs 878.0 tok/s), short-output 128K retrieval
  scope — not continuous batching, not sustained long-form. (RC1-R20; DR 001)
- **The fastest configuration was rejected for production.** +10% useful
  tasks/hour but tool-reliability 0.833 against a 0.95 gate; production kept
  the conservative configuration and re-verified acceptance 14/14 twice.
  (case study 2; DR 005)
- **Speculative decoding is workload-conditional:** up to 3.42× on structured
  prompts at 95.4% acceptance — and a −40% width-2 collapse from an engine
  auto-tuner trap. (RC1-R13/R15/R32; case study 4)
- **Engine-version behavior is measurable and version-bounded:** a confirmed
  v0.7.0 decode regression, a preserved v0.7.0 long-prompt tail-loss defect
  with forensics, and a v0.7.1 post-1M-context TTFT tail (+5.55 s, accepted
  and monitored, no fix claim). (CMP7-004/005/006; findings)
- **Energy, scoped and defined:** the DEC7 configuration chain (A→C→D) 126.58 → 102.36 → 79.59
  J/token (−37.1%) is GPU-scope and **prefill-dominated** — it must NOT be read
  as decode energy efficiency. The DEC8 Wh-per-task records carry their own
  defined metric. (case study 2 context; [power-and-efficiency.md](power-and-efficiency.md))

## Best-supported comparisons

| Comparison | Result | Scope / caveat | Source |
|---|---|---|---|
| Single vs dual GPU, decode (matched depth) | dual regresses 10.8–32.8% (shipped ladder) below 1M; near parity at 1M except struct, where dual is ~10.7% faster (601 vs 543 tok/s) | placement-policy confound; expert-split ≠ TP | case study 1; [decode-context.svg](charts/decode-context.svg) |
| Single vs dual GPU, prefill (≥250K) | dual up to ~1.8× | long-context prefill only | RC1-R18; case study 1 |
| One shared model vs two independent instances | 1.93× aggregate (1,691.3 vs 878.0 tok/s) | short-output 128K retrieval; not batching | RC1-R20; [instance-scaling.svg](charts/instance-scaling.svg) |
| Speculative width / decoder | DEC5: up to 3.42× struct @ 95.4% acc; DEC4: width-2 −40% | DEC5 2-pass means; DEC4 cold 400-token probe | case study 4; RC1-R15 (DEC5) / RC1-R32 (DEC4) |
| KV int8 vs fp16 | int8 wins decode/prefill budget for 1M | fp16 KV costs ~8–10% decode / 5.4–5.9% prefill | RC1-R27; DR 003 |
| Calibrated NVFP4 vs standard pack | calibrated +12.2% conv (struct +0.9%, prose +2.5%) | ABBA ×2; workload-conditional; standard-pack provenance gap | RC1-R25 |
| Official vs RadixArk pack, both on v0.7.1 (DEC7 D vs C) | decode +4–17%, struct/32K +39.3% | pack delta at fixed engine; campaign-local letters; never splice across campaigns | CMP7-011 |

## Power consumption — efficiency (watts first)

Lead figure: **measured GPU power in watts**, GPU-telemetry scope on every
row. Power and energy figures are never interchanged; GPU telemetry is never
equated with whole-system wall power.

| Workload / configuration | GPU count | Avg GPU watts | Peak (where measured) | Throughput (comparable) | Window | Evidence |
|---|---|---|---|---|---|---|
| Single-GPU 1M decode (DEC5 band) | 1 | 535–572 W (sampled) | below 600 W cap; peak temp 62 °C (dual 1M) | — | ~1 s sampling | RC1-S07 |
| FC2 FlashNext single (C) | 1 (GPU1) | **364 W** (record-quoted) | — | 938.9 useful/h | 1004.6 s | NGC-007 (throughput) / NGC-015 (power) |
| FC2 FlashNext dual (D) | 2 (GPU0+1) | **473.7 + 173.3 ≈ 647 W** | — | 1707.7 useful/h (≈1.82×) | 923.3 s | NGC-007 (throughput) / NGC-015 (power) |
| FC1 A-stream (NVFP4) | 1 (GPU1) | **567.6 W** | max 603.9 W | — | 45.7 min | NGC-014; arms differ in slots (4 vs 2) + expert placement (§2.22) |
| FC1 B-stream (MXFP8) | 1 (GPU1) | **471.4 W** | max 605.6 W | — | 15.6 min | NGC-014 |
| q4opt C (v0.7.3 + official NVFP4) | 1 (GPU1) | **554.2 W** | — | 3089.2 useful/h | 904.3 s | NGC-026 |
| q4opt A (production baseline) | 1 (GPU1) | **529.4 W** | — | 2810.0 useful/h | 958.3 s | NGC-026 |
| Configured GPU power limit | per card | 600 W | — | — | configuration | RC1-S07 |

The FlashNext dual-vs-single relationship is the one within-family comparison
carried as a ratio: the dual arm draws **≈1.78×** the single-arm power
(647.0 / 364.0 = 1.7775) for **≈1.82×** the throughput (1707.7 / 938.9 =
1.8188) — ≈energy-neutral per task (0.359 vs 0.370 Wh/task). The campaign
record quotes "1.77× power for 1.82× throughput"; the 1.77× figure is
consistent with truncation of 1.7775 (correctly rounded: 1.78×). The dual-arm
averages were independently re-verified from shipped 1-Hz telemetry
(473.70 + 173.26 = 646.96 W); the single-arm 364 W is a campaign-record
figure (its telemetry was lost to a resumed-session overwrite).

**Scope rules (stated, not estimated):** energy figures in this track are
**GPU-scoped** — GPU telemetry (NVIDIA monitoring tools, per card), never
equated with whole-system wall power. Wall power is a separate measurement
boundary: AC input at the wall outlet, inclusive of both GPUs, CPU,
platform, cooling, and PSU conversion losses. Whole-system AC wall telemetry
was recorded continuously from 2026-10-27 through 2026-12-17 (99.878%
supported); benchmark harnesses did not natively log wall telemetry, so wall
correlation is retrospective and published findings live in the
Whole-system AC wall-power category, where gross consumption is
distinguished from incremental consumption above idle. The 600 W figure is a
configured limit, never consumption; **do not** use these figures for PSU
sizing, circuit loading, or UPS capacity. Net-energy residuals the GPU
telemetry cannot reconcile are labelled unresolved, not attributed to a
mechanism. Energy figures
(Wh/task, J/token) and their metric definitions, plus illustrative operating
costs at configurable rates, are in
[power-and-efficiency.md](power-and-efficiency.md). Charts:
[power-comparisons.svg](charts/power-comparisons.svg),
[gpu-power.svg](charts/gpu-power.svg).

## Negative results

Preserved failures and nulls are first-class evidence, not cleanup items:

- CPU worker scaling 8→31: **zero** effect (RC1-R28).
- CCD-aware worker pinning: verified active, **zero** throughput effect (RC1-R37).
- P2P head transport: ~2× at the microbenchmark, **zero** end-to-end gain (RC1-R36).
- Speculative width 2: **−40%** collapse into an engine auto-tuner trap (RC1-R32).
- A 7× throughput collapse (DEC4 run-6) remains **undiagnosed** — diagnostics
  contain no fault evidence; never presented as resolved (RC1-R40;
  [negative-results.md](negative-results.md)).
- FC2 strict batch-identity **FAILED** on both FlashNext arms — preserved as a
  negative result, explicitly not a correctness pass (NGC-016).

Full catalog: [negative-results.md](negative-results.md).

## Reliability decision

The production gate is the track's defining decision: the fastest candidate to
reach the gate (C) was **rejected** for failing the tool-reliability
requirement (0.833 vs 0.95), and production kept the conservative
configuration, re-verified 14/14 twice. A small acceptance suite is a
production gate, not proof of general reliability. Full analysis:
[case study 2](case-studies/production-gate-case-study.md) ·
[decision record 005](../decision-records/005-production-gate-beats-peak-throughput.md).

## Methodology

Harness discipline, ABBA ordering, the cache-artifact rule (warm "tokens/s over
total prompt" figures are cache artifacts, not throughput), sampling frequency,
comparison baselines, repetition counts, verification levels, and the statistics
limits ship with the numbers: [methodology.md](methodology.md). The seven
verification classifications are defined in
[data/schema.md](data/schema.md).

## Dataset navigation

| Artifact | Contents |
|---|---|
| [`data/evidence-index.csv`](data/evidence-index.csv) | One row per source evidence record (stable `evidence_id`; campaign, hardware, engine, workload, sample count, verification class, limitations). |
| [`data/measurements.csv`](data/measurements.csv) | One row per measurement value (metric, value, unit, baseline, derivation, verification level). |
| [`data/schema.md`](data/schema.md) | Dataset schema, units conventions, the seven verification classifications, derivation rules. |
| [`data/chart-data/`](data/chart-data/) | Per-chart series; every plotted value carries its source reference. |
| [`charts/`](charts/) | Deterministically regenerated SVG charts + `generate.py`. |
| [`explorer/`](explorer/README.md) | Self-contained interactive benchmark explorer — filter, inspect, guarded-compare, and download the measured dataset (no backend, no tracking). |

The private audit record holds the full source-path mapping; it never enters
this repository. Sanitized source references point at campaign directories and
files by their recorded (non-private) names.

### Research categories

The 15 evidence-supported research categories — each carries the question
investigated, hardware/software configuration, methodology, generated result
tables, charts, practical interpretation, limitations/confounders, evidence
references, and downloadable-dataset links:

1. [Model and engine comparisons](categories/01-model-engine-comparisons.md)
2. [Decode throughput](categories/02-decode-throughput.md)
3. [Prefill throughput](categories/03-prefill-throughput.md)
4. [Single vs dual GPU](categories/04-single-vs-dual-gpu.md)
5. [Context-length scaling](categories/05-context-length-scaling.md)
6. [Quantization](categories/06-quantization.md)
7. [Speculative decoding](categories/07-speculative-decoding.md)
8. [Concurrent serving](categories/08-concurrent-serving.md)
9. [GPU power consumption](categories/09-gpu-power-consumption.md)
10. [VRAM and system memory](categories/10-vram-and-system-memory.md)
11. [Quality and reliability](categories/11-quality-and-reliability.md)
12. [Engine upgrade regressions](categories/12-engine-upgrade-regressions.md)
13. [CPU and system tuning](categories/13-cpu-and-system-tuning.md)
14. [P2P and PCIe experiments](categories/14-p2p-and-pcie.md)
15. [Negative and inconclusive results](categories/15-negative-inconclusive.md)
16. [Whole-system AC wall power](categories/16-whole-system-ac-wall-power.md)

## Reproduction boundaries

- The dataset is plain CSV; every derived value carries its arithmetic in the
  `derivation` column. Recompute any percentage or ratio directly.
- Charts regenerate deterministically: `python3 docs/performance/charts/generate.py`
  rewrites `docs/performance/charts/*.svg` from `data/chart-data/` (Python 3
  standard library only; two runs are byte-identical — the quality gate
  enforces this).
- The CPU-only [fixture runner](../../bench/harness/) demonstrates the
  result-processing pipeline on **synthetic** data. It is new repository
  functionality, not the historical harness, and contains no measured results.
- Re-running any historical measurement requires the reference-era stack (the
  recorded engine builds, 2× 32 GiB consumer GPUs on PCIe Gen4 x16 without
  NVLink, an AVX-2-class CPU, ~128 GiB system RAM, the reference packs rebuilt
  via the engine's converter, and the recorded power-limit/ulimit conditions).
  The study's own honesty statement — "full reproduction is NOT claimable for
  most experiments" — is carried verbatim in
  [`../reproducing.md`](../reproducing.md).

## What cannot be claimed from this research

- No million-token **reasoning** evaluation exists (retrieval only, n=9).
- No tensor-parallel measurements exist on this platform; TP is discussed as
  evaluated-and-rejected design reasoning only ([DR 002](../decision-records/002-expert-split-not-tensor-parallel.md)).
- No PCIe Gen5 comparison exists (the platform is Gen4 x16).
- No cross-engine head-to-head rankings (no identical-workload data).
- Whole-system wall-power findings are published in the
  [Whole-system AC wall-power](categories/16-whole-system-ac-wall-power.md)
  category (recorded continuously 2026-10-27 → 2026-12-17; correlation
  retrospective). GPU-scoped figures in this track keep their scope labels.
- No multi-day replication exists.
- One historical platform fault (a 7× throughput collapse) remains
  **undiagnosed** and is never presented as resolved.
- Accuracy results are supplemental-exploratory (n=1 per cell; one column
  triple-confounded); grader corrections are published both ways
  ([findings.md](findings.md) F7).

The complete list is [limitations.md](limitations.md) — the disclosure backbone
for every claim in this track.

## Corrections and research transparency

The source study's self-corrections (C1–C21) and this integration's
reconciliation notes (C22–C34, incl. the Phase 6J recovery corrections
C33–C34) ship in full, including corrections that changed
published numbers and discrepancies that were flagged rather than force-
reconciled: [corrections.md](corrections.md).

## Case studies and directory map

Four decision-focused case studies:

1. [Dual-GPU PCIe tradeoff](case-studies/dual-gpu-pcie-tradeoff.md) — expert
   placement over PCIe Gen4 x16 (decision records 001/002).
2. [One-million-token context on a single GPU](case-studies/one-million-context-single-gpu.md) —
   memory accounting, cold-prefill speed, retrieval quality (DR 003).
3. [Production gate](case-studies/production-gate-case-study.md) — the
   reliability decision that rejected the fastest candidate (DR 005).
4. [Quantization and efficiency](case-studies/quantization-and-efficiency.md) —
   speculative decoding, KV precision, pack calibration (DR 004).

| File | Purpose |
|---|---|
| [findings.md](findings.md) | Headline findings F1–F10 with verification levels and evidence IDs. |
| [methodology.md](methodology.md) | Measurement classes, harness discipline, ABBA ordering, cache-artifact rule, statistics limits. |
| [hardware-and-software.md](hardware-and-software.md) | Campaign-era provenance: engines, models, packs, drivers, launch configurations, era boundaries. |
| [power-and-efficiency.md](power-and-efficiency.md) | Power in watts (GPU-telemetry scope), energy figures with metric definitions, illustrative operating costs. |
| [limitations.md](limitations.md) | Scope, measurement, comparability, attribution, and statistical limits. |
| [negative-results.md](negative-results.md) | Preserved failures, nulls, and the undiagnosed platform fault. |
| [corrections.md](corrections.md) | The study's self-correction history (C1–C21) and integration reconciliation (C22–C34, incl. Phase 6J recovery corrections C33–C34). |
| [case-studies/](case-studies/) | Four engineering case studies. |
| [data/](data/) | Machine-readable sanitized dataset. |
| [charts/](charts/) | Regenerated visualizations + generator. |
# Benchmark research: landing page

This directory is the repository's integrated benchmark research track: a
sanitized, evidence-backed account of real inference experiments run on the
reference workstation, and the engineering decisions those experiments
produced. It is the primary public entry point to the research; everything
here stands on its own without reading the repository root first.

Everything is **historical evidence**, not a live service and not a promise
about your hardware. Every headline number carries its evidence ID, its
verification level, and its limitations; the boundary rules live in
[`../../bench/README.md`](../../bench/README.md).


**Interactive dashboard:** [thornetech.github.io/local-ai-infrastructure](https://thornetech.github.io/local-ai-infrastructure/):
the chart-first view of this research (38 interactive charts + 8 table
cards over the same dataset; offline copy in
[`dashboard/`](dashboard/README.md)).

**Interactive explorer:** [thornetech.github.io/local-ai-infrastructure/explorer](https://thornetech.github.io/local-ai-infrastructure/explorer/):
the filterable, comparable, downloadable view of this dataset (3,212
measurements · 147 evidence records); a single static page, also usable
offline from [`explorer/`](explorer/README.md).

## Research summary

Five campaign generations between 2026-12-01 and 2026-12-13 plus three
v0.8.0-era campaigns on 2026-12-18→20 (plus the pre-basalt NInfer era;
nine eras carry retained measurements in total, inventory.md §2) asked practical
questions about running ~35B-class mixture-of-experts models on consumer-class
dual-GPU hardware (2× RTX 5090, PCIe Gen4 x16, no NVLink). The work was
audited into a machine-readable dataset: **147 evidence records carrying
3212 measurements**, **19 deterministic charts**, **6 case studies**, and **6
decision records**. Two campaigns carry independent re-derivation of their
computed fields (DEC7 CMP7-010: "no inflated or fabricated figures found";
DEC8 NGC-012: 80/80 per-config checks matched). Negative results, rejected
configs, one undiagnosed fault, and the full correction history are preserved.

Dataset: **4488 measurements** · **177 evidence records** · **19 charts** · **24 chart datasets** · **17 telemetry windows** · **1220 repetition records** · **442 historical-reference records** · **16 research categories**

*(Recomputed from the canonical CSVs by the `research-counts` validator; the
research extent (~100 experiment directories, ~350+ cells, ≥14,300
token-accounted requests, ~44,460 telemetry samples, 561 inventoried candidate
groups) is on the [research inventory](inventory.md). The 16 result-category
tables are linked from the repository README.)*

**Scope:** every figure is a measured tradeoff with its scope attached; no
configuration is claimed to be universally optimal.

## Research questions this track answers

Each answer cites its evidence. Where a question has no supporting
measurement, the gap is stated and the additional testing required is named.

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
5. **Can a single 32 GiB GPU handle one million tokens?** Yes, with int8 KV
   cache. Cold prefill ~11.5k tok/s (87.3 s client wall for a ~10⁶-token (996,223-token) prompt,
   `cached_tokens: 0` verified), int8 KV at 12,189 B/token on a hybrid-attention
   model, peak VRAM 31,358–31,418 MiB of 32,607 (3.6–3.8% headroom; measured,
   not guaranteed). Quality at 1M is **retrieval only** (RC1-R21/R23/R24; case
   study 3). *No million-token reasoning evaluation exists.*
6. **How much GPU power does inference consume?** Measured GPU telemetry
   (watts): single-GPU 1M decode runs sampled **535–572 W**; DEC8 campaign
   averages span **364–647 W** across configuration families (FlashNext single
   364 W, dual 473.7 + 173.3 ≈ 647 W; FC1 567.6 / 471.4 W; q4opt 529.4 /
   554.2 W). Scope is GPU telemetry, never whole-system wall power; the
   600 W per-card figure is a configured limit, not consumption. See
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
   scales (RadixArk) beat the standard pack (+12.2% conv; struct +0.9%, prose +2.5%; workload-conditional; RC1-R25); int8
   KV stayed the production choice for the 1M budget: fp16 KV costs ~8–10%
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
    coexistence verdict rests on partial-load measurement; the full-load test
    was deferred at a guard warning.

Questions with no supporting measurement are consolidated under
[What cannot be claimed from this research](#what-cannot-be-claimed-from-this-research).

## Hardware and software

**Reference platform** (worked example, not a recommendation). Full
campaign-to-environment map, era boundaries, launch configurations, pack
provenance, LACT tuning, and P2P/driver provenance:
[`hardware-and-software.md`](hardware-and-software.md).

| Component | Detail |
|---|---|
| CPU | AMD Threadripper PRO 5955WX (16 cores / 32 threads, Zen 3, single NUMA node, logical CPUs 0–31, no AVX-512) |
| Board / BIOS | Supermicro M12SWA-TF; American Megatrends Inc. BIOS 2.4a (2025-07-17) |
| Memory | 128 GB DDR4 ECC RDIMM, quad-channel (4 × 32 GB); all four DIMMs configured at 3200 MT/s (current system inspection) |
| GPUs | 2× NVIDIA RTX 5090, 32,607 MiB recorded capacity each (one MSI board, one PNY board); non-stock LACT tuning (owner-configured VRAM overclock + custom fan curves; details and verification classes in hardware-and-software.md) |
| Interconnect | PCIe Gen4 x16 negotiated per GPU; **no NVLink** (both cards on the same NUMA node via PCIe host bridges); patched/enabled PCIe P2P, non-stock (provenance and verification in hardware-and-software.md) |
| Storage | dedicated NVMe model storage (ext4, `noatime`) |
| OS / kernel | Ubuntu 26.04.1, kernel 7.0.0-44-generic |
| NVIDIA driver | 620.70.06 open kernel module (QuixiAI/open-gpu-kernel-modules fork, locally compiled 2026-12-04; provenance in hardware-and-software.md); all recorded campaign benchmark runs (DEC4/5/7/8) post-date the 615.71.09 → 620.70.06 migration; DEC1 historical driver state unrecorded |
| CUDA | runtime 13.4 / driver API 13.5 (engine-reported) |

**Software evaluated** (historical campaign eras vs later production pin are
distinct; do not assume current versions applied to historical runs):

- **Inference engine:** basalt (third-party), across v0.6.0 (DEC4), v0.6.2
  (DEC5), 0.6.2-dev / v0.7.0 / v0.7.1 (DEC7), and v0.7.1 / v0.7.2 / v0.7.3
  (DEC8). Production pin: **basalt v0.7.1**.
- **Models / packs:** Qwen4-35B-A3B NVFP4 (calibrated RadixArk `d8766aa8`,
  standard `40f7b2c0` (provenance gap), DQ8 `48994d84`); FlashNext
  `Qwen3.8-FN-NVFP4-DQ6_K`; official engine-author packs (DEC7 `82d6bdee`,
  DEC8 NVFP4 `09bc931b`, MXFP8 `70435cde`).
- **KV-cache configurations:** int8 (production) and fp16 (comparison); KV
  precision was never explicitly logged; identity rests on directory names +
  kv-slot byte signatures.
- **Speculative-decoding configurations:** DFlash2 (external 395M draft),
  built-in MTP (control arms), plain; speculative-width and MTP-depth/window
  sweeps.

## Campaign timeline

| Campaign | Date | Focus | Evidence IDs |
|---|---|---|---|
| DEC1-HISTORICAL | 2026-12-01 | historical serving record (engine + model attribution **UNRESOLVED**; logs have no headers; C34) | RC1-R39 |
| DEC4-FLASHNEXT | 2026-12-04 | FlashNext engine micro-sweeps: spec-width, MTP depth/window, suffix drafts; negative results | RC1-R32…R38, R40 |
| DEC5-QWEN4 | 2026-12-05 | Qwen4 context ladder, single vs dual GPU, independent instances, 1M context, speculative decoding, quantization, calibration | RC1-R01…R31, R41…R43 |
| DEC7-ENGINE-PACK | 2026-12-07 | engine-version comparison (0.6.2-dev / v0.7.0 / v0.7.1), energy-per-token, D8 concurrency, upgrade acceptance | CMP7-001…016 |
| DEC8-NEXTGEN | 2026-12-08→13 | next-generation comparison: FC1 (NVFP4 vs MXFP8), FC2 (FlashNext single/dual), q4opt streams, production gate | NGC-001…026 |
| V080-SINGLE-GPU | 2026-12-18 | Basalt v0.8.0 single-GPU evaluation: engine-only delta vs v0.7.1 controls, 4-pack × 2-drafter matrix, lossless tuning, production gates, RadixArk re-conversion, 7-of-7 section-transplant isolation | V80-001…007 |
| DF2-DOMAIN-ADAPT | 2026-12-18→19 | DFlash2 domain adaptation: Phase-2 negative, low-LR sweep, model soup, v0.10.0 verification, soup_a050 promotion | DF2-001…005 |
| MGG-VS-QWEN4 | 2026-12-20 | Muse Glimmer 1.5 30B vs Qwen4-35B-A3B on v0.10.0: single-user speed, deep eval, concurrency, NIAH, tool probes | MGG-001…009 |

The eight campaigns are distinct software/model/topology eras;
cross-campaign throughput comparisons are invalid and never made. FC1/FC2
and q4opt are DEC8 sub-streams, not separate generations. The three
v0.8.0-era campaigns (V080, DF2, MGG, 2026-12-18→20) are single-GPU
integration-era records; they are never spliced with the DEC5 dual-GPU
ladder or the DEC7/DEC8 campaign letter schemes.

### Recent campaign eras (v0.8.0 → v0.10.0)

The three 2026-12-18→20 campaigns extend the track beyond the December
study eras; each keeps its own scope:

- **V080 — Basalt `v0.8.0` single-GPU evaluation (2026-12-18):**
  engine-only delta **+5–9% decode** at fixed pack/drafter vs the `v0.7.1`
  controls (RadixArk NVFP4); the 4-pack × 2-drafter matrix (`official-nvfp4`
  fastest prefill: 39,517 tok/s pp16K; struct decode 1,354 tok/s);
  lossless-tuning nulls; production gates (`radixark-nvfp4` 7/7 + 14/14
  functional; `official-nvfp4` 6/7 — P3 fail; decision record 005:
  throughput alone does not promote); the re-conversion hypothesis (speed
  CONFIRMED layout-driven — prefill within ±0.5% of the official pack with
  byte-identical expert codes; reliability REFUTED under the gate
  protocol); and the 7-of-7 section-transplant isolation **no-winner
  negative** (V80-001…007). Report:
  [basalt-v0.8.0-single-gpu.md](basalt-v0.8.0-single-gpu.md).
- **DF2 — DFlash2 domain adaptation + model soup (2026-12-18→19):**
  Phase-2 full training a negative result (warm-start forgetting; not
  promoted); low-LR sweep (`5e-5` best); `soup_a050` promoted on `v0.10.0`
  (engine speedup +6.3–+8.2% decode at unchanged acceptance; 5/5
  byte-identical lossless). The end-to-end gains (+71.3% prefill,
  +31.7/+25.0/+22.2% decode) are **stacked** across engine + layout +
  drafter changes — not a controlled comparison (DF2-001…005). Case
  study: [dflash2-domain-adaptation.md](case-studies/dflash2-domain-adaptation.md).
- **MGG — Muse Glimmer 1.5 30B vs Qwen4-35B-A3B on `v0.10.0`
  (2026-12-20):** matched-concurrency scope only — comparisons exist at
  c=1 and c=4 with Qwen4 ahead (674.0 vs 284.7; 1,476.4 vs 559.1 agg
  tok/s); Muse demonstrated 1,810.9 agg tok/s at c=64 (configured
  `--max-running 64`) with Qwen4 untested above its configured
  `--max-running 4` — **no comparative high-concurrency winner is
  declared** (MGG-006); 16/16 deterministic eval both models (small suite,
  not a reliability gate); NIAH retrieval only (MGG-001…009). Case
  study: [muse-glimmer-vs-qwen4.md](case-studies/muse-glimmer-vs-qwen4.md).

The interactive surfaces cover all eras from the same canonical dataset:
the [explorer](explorer/README.md) (filter, compare, download) and the
[dashboard](dashboard/README.md) (chart-first view).

## Key findings

Full statements with scopes intact in [`findings.md`](findings.md); every
number cites an evidence ID resolvable in [`data/evidence-index.csv`](data/evidence-index.csv).

| Comparison | Result | Scope / caveat | Source |
|---|---|---|---|
| Single vs dual GPU, decode (matched depth) | dual regresses 10.8–32.8% (shipped ladder) below 1M; near parity at 1M except struct, where dual is ~10.7% faster (601 vs 543 tok/s) | placement-policy confound (not a clean GPU-count experiment); expert-split is not tensor parallelism | case study 1; [decode-context.svg](charts/decode-context.svg) |
| Single vs dual GPU, prefill (≥250K) | dual up to ~1.8× | long-context prefill only | RC1-R18; case study 1 |
| One shared model vs two independent instances | 1.93× aggregate (1,691.3 vs 878.0 tok/s) | short-output 128K retrieval; not batching | RC1-R20; [instance-scaling.svg](charts/instance-scaling.svg) |
| Speculative width / decoder | DEC5: up to 3.42× struct @ 95.4% acc; DEC4: width-2 −40% | DEC5 2-pass means; DEC4 cold 400-token probe | case study 4; RC1-R15 (DEC5) / RC1-R32 (DEC4) |
| KV int8 vs fp16 | int8 wins decode/prefill budget for 1M | fp16 KV costs ~8–10% decode / 5.4–5.9% prefill | RC1-R27; DR 003 |
| Calibrated NVFP4 vs standard pack | calibrated +12.2% conv (struct +0.9%, prose +2.5%) | ABBA ×2; workload-conditional; standard-pack provenance gap | RC1-R25 |
| Official vs RadixArk pack, both on v0.7.1 (DEC7 D vs C) | decode +4–17%, struct/32K +39.3% | pack delta at fixed engine; campaign-local letters; never splice across campaigns | CMP7-011 |

Two further results:

- **Engine-version behavior is measurable and version-bounded:** a confirmed
  v0.7.0 decode regression, a preserved v0.7.0 long-prompt tail-loss defect
  with forensics, and a v0.7.1 post-1M-context TTFT tail (+5.55 s, accepted
  and monitored, no fix claim). (CMP7-004/005/006; findings)
- **Energy, scoped and defined:** the DEC7 configuration chain (A→C→D)
  126.58 → 102.36 → 79.59 J/token (−37.1%) is GPU-scope and
  **prefill-dominated**; it must not be read as decode energy efficiency.
  The DEC8 Wh-per-task records carry their own defined metric.
  (case study 2 context; [power-and-efficiency.md](power-and-efficiency.md))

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
1.8188): ≈energy-neutral per task (0.359 vs 0.370 Wh/task). The campaign
record quotes "1.77× power for 1.82× throughput"; the 1.77× figure is
consistent with truncation of 1.7775 (correctly rounded: 1.78×). The dual-arm
averages were independently re-verified from shipped 1-Hz telemetry
(473.70 + 173.26 = 646.96 W); the single-arm 364 W is a campaign-record
figure (its telemetry was lost to a resumed-session overwrite).

**Scope:** every figure here is GPU telemetry (NVIDIA monitoring tools, per
card); GPU telemetry is not whole-system wall power. Whole-system AC wall
telemetry was recorded continuously from 2026-10-27 through 2026-12-17
(99.878% of the record span supported); the benchmark harnesses did not
natively log wall telemetry, so wall correlation is retrospective, and its
published findings live in the
[Whole-system AC wall-power](categories/16-whole-system-ac-wall-power.md)
category. The 600 W figure is a configured limit, not consumption; do not
use these figures for PSU sizing, circuit loading, or UPS capacity. Energy
figures (Wh/task, J/token) with their metric definitions, plus illustrative
operating costs at configurable rates:
[power-and-efficiency.md](power-and-efficiency.md). Charts:
[power-comparisons.svg](charts/power-comparisons.svg),
[gpu-power.svg](charts/gpu-power.svg).

## Negative results

Preserved failures and nulls from the campaigns:

- CPU worker scaling 8→31: **zero** effect (RC1-R28).
- CCD-aware worker pinning: verified active, **zero** throughput effect (RC1-R37).
- P2P head transport: ~2× at the microbenchmark, **zero** end-to-end gain (RC1-R36).
- Speculative width 2: **−40%** collapse into an engine auto-tuner trap (RC1-R32).
- A 7× throughput collapse (DEC4 run-6) remains **undiagnosed**; diagnostics
  contain no fault evidence, and it is not presented as resolved (RC1-R40;
  [negative-results.md](negative-results.md)).
- FC2 strict batch-identity failed on both FlashNext arms; preserved as a
  negative result, not a correctness pass (NGC-016).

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
| [`data/measurements.csv`](data/measurements.csv) | One row per measurement value (metric, value, unit, baseline, derivation, verification level). Produced/extended deterministically by [`data/integrate_recent_campaigns.py`](data/integrate_recent_campaigns.py) from the campaign JSON records under the documented reconstruction rules in schema.md. |
| [`data/schema.md`](data/schema.md) | Dataset schema, units conventions, the seven verification classifications, derivation rules, and the 2026-12-20 research-integrity metadata extension (column vocabularies + reconstruction sources/method/confidence). |
| [`data/chart-data/`](data/chart-data/) | Per-chart series; every plotted value carries its source reference. |
| [`charts/`](charts/) | Deterministically regenerated SVG charts + `generate.py`. |
| [`explorer/`](explorer/README.md) | Self-contained interactive benchmark explorer: multi-select filters over model/quantization/engine/hardware/workload dimensions, research paths, guarded 2–4-way comparison, detail views, and CSV/JSON download (no backend, no tracking; URL-shareable filter state). |
| [`proposed-research-plan.md`](proposed-research-plan.md) | Proposed matched benchmark campaigns (P1–P9): planning only — not executed; no GPU campaign runs without separate owner authorization. |

The private audit record holds the full source-path mapping; it never enters
this repository. Sanitized source references point at campaign directories and
files by their recorded (non-private) names.

### Research categories

The 16 research categories, each carrying the question investigated,
hardware/software configuration, methodology, generated result tables,
charts, practical interpretation, limitations/confounders, evidence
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
  standard library only; two runs are byte-identical; the quality gate
  enforces this).
- The CPU-only [fixture runner](../../bench/harness/) demonstrates the
  result-processing pipeline on **synthetic** data. It is new repository
  functionality, not the historical harness, and contains no measured results.
- Re-running any historical measurement requires the reference-era stack (the
  recorded engine builds, 2× 32 GiB consumer GPUs on PCIe Gen4 x16 without
  NVLink, an AVX-2-class CPU, ~128 GiB system RAM, the reference packs rebuilt
  via the engine's converter, and the recorded power-limit/ulimit conditions).
  The study's reproduction statement (full reproduction is not claimable
  for most experiments) is carried in
  [`../reproducing.md`](../reproducing.md).

## What cannot be claimed from this research

No supporting measurement exists for the following; each entry names the
additional testing that would be required:

- No million-token **reasoning** evaluation (retrieval-only evidence exists,
  n=9); a long-context reasoning/QA evaluation would require a new campaign.
  Accuracy results elsewhere in this track are supplemental-exploratory
  (n=1 per cell; one column triple-confounded), and grader corrections are
  published both ways ([findings.md](findings.md) F7).
- No tensor-parallel measurements exist on this platform; TP is discussed as
  evaluated-and-rejected design reasoning only
  ([DR 002](../decision-records/002-expert-split-not-tensor-parallel.md)).
  Expert/layer splitting is not tensor parallelism. A TP study would require
  engine support and a new campaign.
- No PCIe Gen5 comparison exists: the platform is Gen4 x16; a Gen5
  comparison would require different hardware.
- No cross-engine head-to-head rankings: no identical-workload data exists on
  this platform; that would require a cross-engine campaign.
- No multi-day / multi-night replication: no sustained multi-day runs exist;
  that would require a new long-duration campaign.
- Whole-system wall-power findings are published in the
  [Whole-system AC wall-power](categories/16-whole-system-ac-wall-power.md)
  category: AC wall telemetry was recorded continuously from 2026-10-27
  through 2026-12-17 (99.878% of the record span supported), and correlation
  with benchmark runs is retrospective because the harnesses did not natively
  log wall telemetry. GPU-scoped figures in this track keep their scope
  labels.
- One historical platform fault (a 7× throughput collapse) remains
  **undiagnosed**; diagnostics contain no fault evidence, and it is not
  presented as resolved.

The complete list is [limitations.md](limitations.md).

## Corrections

The source study's self-corrections (C1–C21), this integration's
reconciliation notes (C22–C34, including the 2026-12-15 recovery-pass
corrections C33–C34), and the 2026-12-20 research-integrity corrections
C35–C38) ship in full, including corrections that changed
published numbers and discrepancies left flagged where the records do not
support a resolution: [corrections.md](corrections.md).

## Case studies and directory map

Six case studies — four decision-focused, plus the two 2026-12-18→20 campaign studies:

1. [Dual-GPU PCIe tradeoff](case-studies/dual-gpu-pcie-tradeoff.md): expert
   placement over PCIe Gen4 x16 (decision records 001/002).
2. [One-million-token context on a single GPU](case-studies/one-million-context-single-gpu.md):
   memory accounting, cold-prefill speed, retrieval quality (DR 003).
3. [Production gate](case-studies/production-gate-case-study.md): the
   reliability decision that rejected the fastest candidate (DR 005).
4. [Quantization and efficiency](case-studies/quantization-and-efficiency.md):
   speculative decoding, KV precision, pack calibration (DR 004).
5. [DFlash2 domain adaptation & model soup](case-studies/dflash2-domain-adaptation.md):
   lossless drafter fine-tuning, the soup Pareto frontier, and the `v0.10.0`
   verification/promotion (DF2-001…005; corrections C36–C37).
6. [Muse Glimmer 1.5 30B vs Qwen4-35B-A3B](case-studies/muse-glimmer-vs-qwen4.md):
   the `v0.10.0` head-to-head with matched-concurrency scope (MGG-001…009;
   corrections C35/C38).

| File | Purpose |
|---|---|
| [findings.md](findings.md) | Headline findings F1–F13 with verification levels and evidence IDs. |
| [methodology.md](methodology.md) | Measurement classes, harness discipline, ABBA ordering, cache-artifact rule, statistics limits. |
| [hardware-and-software.md](hardware-and-software.md) | Campaign-era provenance: engines, models, packs, drivers, launch configurations, era boundaries. |
| [power-and-efficiency.md](power-and-efficiency.md) | Power in watts (GPU-telemetry scope), energy figures with metric definitions, illustrative operating costs. |
| [limitations.md](limitations.md) | Scope, measurement, comparability, attribution, and statistical limits. |
| [negative-results.md](negative-results.md) | Preserved failures, nulls, and the undiagnosed platform fault. |
| [corrections.md](corrections.md) | The study's self-correction history (C1–C21), integration reconciliation (C22–C34, incl. recovery-pass corrections C33–C34), and research-integrity corrections (C35–C38). |
| [case-studies/](case-studies/) | Six case studies (four decision-focused + two campaign-era). |
| [data/](data/) | Machine-readable sanitized dataset. |
| [charts/](charts/) | Regenerated visualizations + generator. |
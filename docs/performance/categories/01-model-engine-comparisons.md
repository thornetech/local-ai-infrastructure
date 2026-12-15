# 01. Model and engine comparisons

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

Which engine versions, model packs, and quantization configurations were
measured on this platform, and how do they compare — within era boundaries
and recorded confounders?

## Configuration

- **Platform:** AMD Threadripper PRO 5955WX (16C/32T, Zen 3, single NUMA
  node, no AVX-512); Supermicro M12SWA-TF; AMI BIOS 2.4a (2025-07-17); 128 GB
  DDR4 ECC RDIMM quad-channel (4 × 32 GB — Kingston KSM32RD8/32MFR, all four
  configured at **3200 MT/s** per current system inspection; campaign
  artifacts do not log memory speed); 2× NVIDIA RTX 5090 (32 GiB each, two
  independent budgets — GPU0 MSI / GPU1 PNY); PCIe Gen4 x16 per GPU, **no
  NVLink**. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Non-stock configuration (disclosed):** both RTX 5090 cards run
  owner-configured LACT VRAM overclocking + custom fan curves (current
  memory-clock readings are inspection spot readings, not sustained benchmark
  clocks; exact offsets/historical applicability under separate investigation
  — no stock-performance claim).
- **PCIe P2P provenance (non-stock; upstream credited):** the campaign-era
  driver (620.70.06 — DEC4/DEC5/DEC7/DEC8, all post-date the 2026-12-04
  migration) is the upstream **QuixiAI/open-gpu-kernel-modules** fork — Eric
  Hartford's fork of the NVIDIA open GPU kernel modules, derived from the
  tinygrad P2P work (source commit
  `40b9ec2a177433fa9c22c9c96295ef177661caed`); the retained compiled module
  and the installed module are SHA-256-identical, so installed-module
  provenance is strongly established. The earlier 615.71.09 driver (DEC1/
  Nov-30 era) used a separate EKI-INDRADI patch checkout — the QuixiAI
  620.70.06 driver must NOT be attributed to campaigns that predate its
  installation. Third-party work is credited upstream; **no stock-versus-
  patched comparison is claimed** and **upstream benchmark results are not
  incorporated**. Current bidirectional P2P read/write is system-verified;
  the owner confirms P2P was enabled throughout benchmarking.
- **Configuration provenance discipline:** current system inspection,
  owner-confirmed historical configuration, and campaign-retained
  configuration are three distinct evidence classes and are NOT collapsed.
- **Engines (basalt family, third-party):** 0.6.0 (DEC4) → 0.6.2/0.6.2-dev
  (DEC5, DEC7-A) → v0.7.0 (DEC7-B) → v0.7.1 (DEC7-C/D, DEC8 production pin)
  → v0.7.2 (DEC8 FC1) → v0.7.3 (DEC8 FC2/q4opt candidate era).
- **Model packs:** Qwen4-35B-A3B NVFP4 (RadixArk calibrated `d8766aa8`,
  standard `40f7b2c0`, DQ8 `48994d84`, updated `f4730222`), Qwen3.8 Flash
  Next (DEC4/DEC8 FC2 era), official engine-author packs (DEC7-D FP8-HC/
  IQ4_NL `82d6bdee`; DEC8 NVFP4 `09bc931b`, MXFP8 `70435cde`).
- **Era boundaries:** campaigns are disjoint eras (model, engine, pack,
  topology, and driver state differ). Cross-era splicing is forbidden;
  every comparison below is within-era unless explicitly labeled a
  historical reference.

## Methodology

Grid and ladder measurements are single-request cells with recorded
repetition counts and per-cell variability where the source retained it
(DEC7: 3 reps/cell with median + sd; DEC8: 2 reps/cell medians, n=1 probes
variance-flagged; DEC5: ABBA ×2 families, single-pass elsewhere, prefill
best-of-3). Concurrency and stream semantics differ per campaign and are
labeled per row (`concurrency_semantics`). Acceptance figures are
engine-reported, not externally validated (standing caveat). Verification:
recovered rows carry `verification_level=script-verified` — a deterministic
parser extracted them from the retained source artifacts with an
independent-transcription crosscheck (private recovery ledger).

## Results

### DEC7 engine × pack chain (within-era, 2026-12-07)

**DEC7 engine × pack chain (A→C→D, 1M and 32K, within-era)**
| experiment | workload | context | value | sd | unit | accept % | draft len |
|---|---:|---:|---:|---:|---:|---:|---:|
| DEC7-TPM-GRID | conv | 32768 | 723.5 | 34.013 | tok/s | 77 | 4.0 |
| DEC7-TPM-GRID | conv | 32768 | 509.6 | 39.907 | tok/s | 77 | 4.0 |
| DEC7-TPM-GRID | conv | 32768 | 712.8 | 26.202 | tok/s | 77 | 4.0 |
| DEC7-TPM-GRID | conv | 32768 | 747.5 | 30.042 | tok/s | 77 | 4.0 |
| DEC7-TPM-GRID | conv | 250000 | 538.8 | 39.76 | tok/s | 77 | 3.4 |
| DEC7-TPM-GRID | conv | 250000 | 445.4 | 19.903 | tok/s | 77 | 3.4 |
| DEC7-TPM-GRID | conv | 250000 | 574.8 | 31.383 | tok/s | 77 | 3.4 |
| DEC7-TPM-GRID | conv | 250000 | 591.5 | 11.6 | tok/s | 77 | 3.4 |
| DEC7-TPM-GRID | conv | 500000 | 447.4 | 24.484 | tok/s | 73 | 3.5 |
| DEC7-TPM-GRID | conv | 500000 | 439.2 | 31.662 | tok/s | 73 | 3.5 |
| DEC7-TPM-GRID | conv | 500000 | 495.1 | 17.251 | tok/s | 73 | 3.5 |
| DEC7-TPM-GRID | conv | 1000000 | 284.6 | 35.229 | tok/s | 73 | 3.4 |
| DEC7-TPM-GRID | conv | 1000000 | 271.0 | 27.317 | tok/s | 73 | 3.4 |
| DEC7-TPM-GRID | conv | 1000000 | 309.5 | 44.789 | tok/s | 73 | 3.4 |
| DEC7-TPM-GRID | conv | short | 608.0 | 113.925 | tok/s | 70 | 3.1 |
| DEC7-TPM-GRID | conv | short | 546.9 | 2.05 | tok/s | 70 | 3.1 |
| DEC7-TPM-GRID | conv | short | 588.9 | 0.557 | tok/s | 70 | 3.1 |
| DEC7-TPM-GRID | conv | short | 689.5 | 2.234 | tok/s | 70 | 3.1 |
| DEC7-TPM-P2 | conv | 32768 | 688.9 | 0.0 | tok/s | 77 | 4.0 |
| DEC7-TPM-P2 | conv | 32768 | 628.9 | 0.0 | tok/s | 77 | 4.0 |
| DEC7-TPM-P2 | conv | 32768 | 765.3 | 0.0 | tok/s | 77 | 4.0 |
| DEC7-TPM-P2 | conv | 32768 | 749.3 | 0.0 | tok/s | 77 | 4.0 |
| DEC7-TPM-P2 | conv | 250000 | 535.4 | 0.0 | tok/s | 72 | 3.4 |
| DEC7-TPM-P2 | conv | 250000 | 436.2 | 0.0 | tok/s | 72 | 3.4 |
| DEC7-TPM-P2 | conv | 250000 | 501.8 | 0.0 | tok/s | 72 | 3.4 |
| DEC7-TPM-P2 | conv | 250000 | 582.8 | 0.0 | tok/s | 72 | 3.4 |
| DEC7-TPM-P2 | conv | short | 606.9 | 0.0 | tok/s | 69 | 3.1 |
| DEC7-TPM-P2 | conv | short | 546.9 | 0.0 | tok/s | 69 | 3.1 |
| DEC7-TPM-P2 | conv | short | 591.6 | 0.0 | tok/s | 69 | 3.1 |
| DEC7-TPM-P2 | conv | short | 685.2 | 0.0 | tok/s | 69 | 3.1 |

Baseline-conditional: DEC7-A is a 0.6.2-DEV build (+618 commits over tagged v0.6.2 — CMP7-013). DEC7-B omitted 500K/1M by design and carried the v0.7.0 tail-loss defect. Official-pack revisions are byte-size-equal across eras with different hashes — never merged (C26).

### DEC8 configuration matrix (within-era, 2026-12-08→13)

**DEC8 configuration matrix (stream + short/250K decode, within-era)**
| experiment | workload | context | value | sd | unit |
|---|---:|---:|---:|---:|---:|
| DEC8-1M-PROBES | conv | 1000000 | 134.0 |  | tok/s |
| DEC8-1M-PROBES | conv | 1000000 | 277.3 |  | tok/s |
| DEC8-FC1-LADDER | conv | short | 692.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | short | 565.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 32768 | 690.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 32768 | 540.25 |  | tok/s |
| DEC8-FC1-LADDER | conv | 250000 | 646.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | 250000 | 322.2 |  | tok/s |
| DEC8-FC1-LADDER | conv | 1000000 | 429.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 1000000 | 275.0 |  | tok/s |
| DEC8-FC1-LADDER | conv | 8192 | 692.2 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 641.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 637.6 |  | tok/s |
| DEC8-FC1-LADDER | conv | 8192 | 522.75 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 449.75 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 464.4 |  | tok/s |
| DEC8-FC2-LADDER | conv | short | 186.65 |  | tok/s |
| DEC8-FC2-LADDER | conv | short | 354.7 |  | tok/s |
| DEC8-FC2-LADDER | conv | 32768 | 232.0 |  | tok/s |
| DEC8-FC2-LADDER | conv | 32768 | 383.25 |  | tok/s |
| DEC8-FC2-LADDER | conv | 250000 | 215.15 |  | tok/s |
| DEC8-FC2-LADDER | conv | 250000 | 366.1 |  | tok/s |
| DEC8-FC2-LADDER | conv | 8192 | 226.3 |  | tok/s |
| DEC8-FC2-LADDER | conv | 65536 | 217.25 |  | tok/s |
| DEC8-FC2-LADDER | conv | 131072 | 206.05 |  | tok/s |
| DEC8-FC2-LADDER | conv | 8192 | 415.3 |  | tok/s |
| DEC8-FC2-LADDER | conv | 65536 | 376.85 |  | tok/s |
| DEC8-FC2-LADDER | conv | 131072 | 426.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 622.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 632.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 713.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 529.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 549.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 541.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 677.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 540.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 463.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 473.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 578.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 164.3 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 250.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 511.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 291.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 8192 | 561.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 65536 | 587.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 451.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 8192 | 601.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 65536 | 660.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 579.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 8192 | 714.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 65536 | 662.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 656.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 8192 | 559.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 65536 | 515.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 445.05 |  | tok/s |

FC1 A-vs-B arms differ in slot count, expert placement, and window length (limitations §2.22) — not a clean single-variable comparison. FC2 FlashNext arms failed strict batch identity (NGC-016; exploratory). n=1 probes are variance-flagged.

### DEC5 pack comparisons (ABBA-designed, within-era, 2026-12-05)

**DEC5 pack comparisons (ABBA-designed, within-era)**
_No rows matched this query in the canonical dataset._

ABBA ×2 passes interleaved across the recorded model-file boundary. The flash-next accuracy cell is triple-confounded (engine build + topology + drafter) — invalid for quantization claims. n=1 accuracy cells are exploratory.

Chart: [engine-version.svg](../charts/engine-version.svg) (published
baseline chain).

## Interpretation

- The DEC7 chain (A → C → D: engine version, then pack) is the platform's
  most complete controlled engine×pack matrix: 54 single-request cells ×
  3 workloads × 5 contexts with per-cell sd. TTFT improved monotonically
  down the chain at 1M; the pack change (C → D) carries the official-pack
  revision-trap caveat (same byte size as the DEC8 NVFP4 pack, different
  revision; hashes never merged — C26).
- DEC8 compares production-era configurations on identical stream
  workloads; the fastest candidate was rejected at the production gate
  (see [category 11](11-quality-and-reliability.md)) — raw throughput did
  not decide the production choice.
- DEC5 ABBA families isolate pack/quantization effects by interleaving
  passes across the recorded model-file boundary; n=1 accuracy cells are
  exploratory and never combined with throughput claims.

## Limitations

- Baseline-conditional: DEC7-A ran a 0.6.2-DEV build (+618 commits over
  tagged v0.6.2 — CMP7-013); its "baseline" status is era-internal.
- DEC7-B omitted 500K/1M cells by design and carried the v0.7.0
  tail-loss defect; B >2K results are unsuitable for useful-work
  comparisons (CMP7-005).
- FC1 A-vs-B arms differ in slot count (4 vs 2), expert placement, and
  window length (45.7 vs 15.6 min, owner-shortened) — not a clean
  single-variable comparison (limitations §2.22).
- FC2 FlashNext arms failed strict batch identity (owner-approved
  exploratory amendment; NGC-016) — never presented as a correctness pass.
- Official-pack revisions are byte-size-equal across eras with different
  hashes; never merge them (C26).
- The standard Qwen4 pack has a provenance gap (no conversion record at
  conversion time; audit recomputation only — RC1-R25).

## Evidence

- Evidence records: CMP7-001…016 (DEC7), NGC-001…026 (DEC8),
  RC1-Rnn/RC1-Snn (DEC5 study rows), plus Phase 6J recovery records
  (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/telemetry-summaries.csv`](../data/telemetry-summaries.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).
- Historical references (pre-basalt eras, separate table):
  [`../data/historical-references.csv`](../data/historical-references.csv)
  — NInfer-era rows are attributed references, NOT controlled comparisons.
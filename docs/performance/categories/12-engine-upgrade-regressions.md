# 12. Engine upgrade regressions

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

What did each engine upgrade change on this platform — which regressions
and defects were caught, which were fixed, and which anomalies remain
open? Every item below carries its status: FIXED, OPEN, or
SCOPE-FLAGGED.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (two independent 32 GiB budgets);
  AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Engine chain under test (basalt family, third-party; one build per
  campaign):** 0.6.2-dev (DEC7-A baseline) → v0.7.0 (DEC7-B) → v0.7.1
  (DEC7-C/D, DEC8 production pin) → v0.7.2 (DEC8 FC1) → v0.7.3 (DEC8
  FC2/q4opt candidate era). Basalt is used as a fixed tool: engine-version
  comparisons measure *this workload on these builds*, not engine quality
  in general (limitations §1.3).
- **Letter-scheme discipline (C26):** DEC7 and DEC8 use A/B/C/D labels
  with DIFFERENT meanings (DEC7 C = v0.7.1 + RadixArk; DEC8 C = v0.7.3 +
  official NVFP4; DEC7 D = v0.7.1 + official pack; DEC8 D = v0.7.3 +
  MXFP8, rejected). Letters are campaign-local and the two schemes are
  never spliced. Related trap: both campaigns use the engine-author's
  public Qwen4 pack at different upstream revisions (sha256 `82d6bdee`
  vs `09bc931b`; same byte size) — hashes are never merged.
- **Platform disclosure (three provenance classes, not collapsed):**
  (1) current system inspection (2026-12-15); (2) owner-confirmed
  historical configuration; (3) campaign-retained configuration. Memory:
  all four DIMMs configured at **3200 MT/s** per current inspection
  (Kingston KSM32RD8/32MFR, 4 × 32 GB, quad-channel ECC RDIMM); campaign
  artifacts do not log memory operating speed. GPU tuning: GPU0 MSI /
  GPU1 PNY boards both run non-stock owner-configured LACT VRAM
  overclocking + custom fan curves (current memory-clock readings are
  inspection spot readings, NOT sustained benchmark clocks; exact offsets
  and historical per-campaign applicability under separate investigation —
  no stock-performance claim). No physical hardware changes occurred
  between benchmark configurations (owner-confirmed). Platform-level PCIe
  P2P was enabled consistently throughout benchmarking (owner-confirmed).
  All Qwen4/FlashNext campaigns used basalt (owner-confirmed; build
  stamps retained); the December 1 historical record attribution remains
  UNRESOLVED (C34).

## Methodology

Comparisons are within-era and workload-scoped: the DEC7 grid is 3 reps/cell
with median + recorded sd; DEC8 ladders are 2 reps/cell medians with n=1
probes variance-flagged. **Scopes stay attached to small-sample figures**
(D-6I-3): the DEC8 1M ladder probes are n=1 in-campaign (variance
flagged), while the production 1M-struct confirmation used 3 reps — both
are correct in their scopes and neither is quotable without its scope.
Range figures follow the correction history: where C28 tightened a
documented range, the repository cites the exact CSV-derived values and
keeps the historical phrasing attributed.

## Results

### v0.7.0 decode regressions (DEC7, caught pre-adoption)

**v0.7.0 decode regressions by context/workload**
| metric | value | unit | context | workload |
|---|---:|---:|---:|---:|
| decode_delta_p2p_ab | 1 | % | 262144 | P2P head transport engine A/B |
| mxfp8_decode_delta_vs_nvfp4_pct | -24.1 | % | short..250000 | FC1 ladder means (18 cells): NVFP4 arm 632.7 vs MXFP8 arm 480.0 tok/s |
| mxfp8_worst_cell_delta_pct | -50.1 | % | 250000 | FC1 worst cell: 250k/conv |
| mxfp8_250k_conv_delta_pct | -71.6 | % | 250000 | q4opt W2 250k conv: C 578.0 vs D 164.3 tok/s |
| mxfp8_prefill_mean_delta_pct | -35.5 | % |  | MXFP8 rejection bundle: prefill mean delta vs NVFP4 |
| mxfp8_q4opt_short_delta_pct | -25.7 | % | short | q4opt W2 MXFP8 (D) vs NVFP4 (C) short conv decode |
| mxfp8_q4opt_128k_delta_pct | -32.2 | % | 131072 | q4opt W2 MXFP8 (D) vs NVFP4 (C) 128k conv decode |
| w1_energy_per_useful_task_delta_pct | -29.2 | % | mixed ladder | q4opt W1 (v0.7.1 window) energy per useful task, B vs A |
| w1_energy_per_1m_req_delta_pct | -21.0 | % | 1000000 | q4opt W1 (v0.7.1 window) energy per 1M-req, B vs A |
| energy_chain_delta_pct | -37.1 | % | 1000000 | A->D energy-per-token chain delta (DEC7) |
| decode_delta_v070_conv_32k_pct | -29.6 | % | 32768 | v0.7.0 (B) conv/32K decode vs A baseline |

conv/short −10.1%, conv/32K −29.6%, conv/250K −17.3%; prose FASTER +24.7%/+33.0% at 32K/250K (conv-specific — C28). One build per campaign; baseline-conditional A.

The regression is **conv-specific** (C28): conv/short −10.1%, conv/32K
−29.6%, conv/250K −17.3% vs the 0.6.2-dev baseline, while B's prose was
FASTER at 32K (+24.7%) and 250K (+33.0%) and B prefill 32K was +33%
faster. The study's "conversation/prose −10%…−30%" supplement overstates
for prose; this repository cites the conv-specific regression. v0.7.1
recovers it (±5%).

### Tail-loss defect record (v0.7.0, FIXED)

**v0.7.0 tail-loss defect record**
| experiment | metric | value | unit | limitations |
|---|---:|---:|---:|---:|
|  | ttft_tail_after_1m_s | 5.55 | s | 1M-context-specific post-request admission/cleanup latency; throughput unaffected (latency tail, not rate regression); accepted, monitored cost; NO fix claim exists |

The tail-loss DEFECT was FIXED (intro 8d0062afc / fix 97c10413); B >2K results are unsuitable for useful-work comparisons. This is a closed defect, distinct from the OPEN post-1M TTFT tail.

The v0.7.0 long-prompt tail-loss defect FAILED at 2K–32K prompts
(PASS at 512/1024); forensics are preserved: bug-intro commit
`8d0062afc`, fix commit `97c10413`. B results above 2K are marked
unsuitable for useful-work comparisons (CMP7-005) — the defect was
caught before production adoption.

### Post-1M TTFT tail probes (v0.7.1, OPEN)

**v0.7.1 post-1M TTFT tail probe rounds**
| experiment | metric | value | unit | limitations |
|---|---:|---:|---:|---:|
|  | ttft_seconds | 0.226 | s | 99.919% reuse; warm 't/s over total prompt' is a cache artifact (4.9k-5.5k on the DEC5 ladder; the DEC1 historical family 100k-560k is a different campaign and metric family per findings) - never publish as throughput |
|  | ttft_ratio_cold_warm | 388 | x | FINDINGS quotes ≈388× (87.744/0.226 = 388.2; early-draft ~390× corrected per C6); warm path is engine processing of ~813 fresh tokens after prefix hit |
|  | ram_bandwidth_read_probe |  | GB/s | methodology 1 of 3; never compare across methodologies |
|  | q4opt_ttft_128k_c_s | 3.914 | s | campaign-local letters |
|  | q4opt_ttft_250k_c_s | 7.778 | s | campaign-local letters |
|  | q4opt_1m_ttft_c_s | 42.6 | s | campaign-local letters |
|  | q4opt_short_ttft_tradeoff_s | 1.23 | s | recorded tradeoff: C regresses short-prompt TTFT |
|  | flashnext_dual_ttft_250k_s | 16.77 | s | campaign-local letters; exploratory scope |
|  | ttft_1m_a_s | 88.237 | s | baseline-conditional (A is 0.6.2-DEV, +618 commits over v0.6.2) |
|  | ttft_1m_c_s | 69.22 | s | engine-era delta (0.6.2-dev -> v0.7.1, same pack) |
|  | ttft_1m_d_s | 53.468 | s | pack delta (RadixArk -> official, same engine); A->C->D chain = -39% combined |
|  | ttft_tail_after_1m_s | 5.55 | s | 1M-context-specific post-request admission/cleanup latency; throughput unaffected (latency tail, not rate regression); accepted, monitored cost; NO fix claim exists |
| DEC7-CACHE | cold_ttft_s | 2.5037 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | warm_ttft_s | 0.1229 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_reduction_pct | 95.1 | % | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_s | 13.4753 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | cold_ttft_s | 1.5373 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | warm_ttft_s | 0.1626 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_reduction_pct | 89.4 | % | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_s | 9.795 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | cold_ttft_s | 7.8269 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | warm_ttft_s | 0.1154 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_reduction_pct | 98.5 | % | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_s | 8.0031 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | cold_ttft_s | 6.919 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | warm_ttft_s | 0.1247 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_reduction_pct | 98.2 | % | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CACHE | ttft_s | 4.406 | s | cache-semantics matrix; sparse cells skipped (never filled); concurrent-session thrash = cache contention under concurrency (key unpublished finding). |
| DEC7-CONC | ttft_s | 2.05 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 4.07 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 13.39 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 25.51 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 3.76 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 7.43 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 23.83 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 46.92 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.3 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.5 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 1.3 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 2.81 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 1.71 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 3.32 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 10.38 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 20.47 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 3.21 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 6.28 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 20.73 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 38.91 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.3 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.38 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 1.32 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 2.77 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 1.55 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 3.11 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 9.83 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 19.19 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 3.04 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 6.03 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 19.13 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 37.96 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.49 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.43 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 1.09 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 2.62 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 1.62 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 3.12 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 6.15 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 12.77 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 3.05 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 6.03 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 12.64 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 25.93 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 0.51 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 0.46 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 0.7 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 1.3 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 1.07 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 2.03 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 6.41 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 12.79 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 2.04 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 3.95 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 12.53 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 24.4 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.42 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.28 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 0.92 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 2.16 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 2-slot variant. |
| DEC7-CONC | ttft_s | 1.08 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 2.02 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 3.92 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 8.28 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 2.03 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 3.96 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 8.64 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 18.11 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 0.4 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 0.28 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 0.54 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-CONC | ttft_s | 0.84 | s | offered-vs-ACTIVE semantics distinct (CMP7-008); median-of-2 reps; 8-slot variant. |
| DEC7-TPM-GRID | ttft_s | 14.698 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 1.923 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 33.419 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 0.91 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 88.347 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 14.837 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 2.183 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 36.987 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 2.384 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 94.697 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 15.072 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 2.191 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 36.812 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 0.373 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 12.568 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 2.107 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 0.709 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 13.859 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 2.932 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 2.701 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 13.611 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 1.74 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 0.413 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-GRID | ttft_s | 11.531 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 1.44 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 27.557 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 6.991 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 73.754 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 13.832 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 1.702 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 28.039 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 2.503 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 74.269 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 13.227 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 1.686 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 28.38 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 0.373 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. |
| DEC7-TPM-GRID | ttft_s | 7.663 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 0.961 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 18.863 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 6.623 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 55.448 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 9.589 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 1.138 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 20.335 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 1.213 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 55.969 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 8.239 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 0.999 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 20.725 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-GRID | ttft_s | 0.329 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 14.669 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 2.019 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 1.16 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 14.853 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 2.199 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 2.377 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 15.08 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 2.02 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 0.368 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 12.69 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 1.711 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 1.179 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 14.899 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 2.88 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 2.697 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 13.546 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 1.778 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 0.41 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). |
| DEC7-TPM-P2 | ttft_s | 11.517 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 1.425 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 1.138 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 12.976 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 1.634 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 2.505 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 13.188 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 1.708 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 0.42 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. |
| DEC7-TPM-P2 | ttft_s | 7.641 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 0.939 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 1.077 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 9.437 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 1.036 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 1.21 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 9.223 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 0.944 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TPM-P2 | ttft_s | 0.374 | s | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | -0.01 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | -0.05 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | 5.5 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | 5.6 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |
| DEC8-1M-PROBES | ttft_s | 71.988 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-1M-PROBES | ttft_s | 74.247 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-1M-PROBES | ttft_s | 75.382 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-1M-PROBES | ttft_s | 54.37 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-1M-PROBES | ttft_s | 58.921 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-1M-PROBES | ttft_s | 59.607 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-CACHE | cold_ttft_s | 1.4637 | s | 32K-prefix continuation cache (config q4opt-q1/a); cold vs warm reuse contrast. |
| DEC8-CACHE | warm_ttft_s | 1.5218 | s | 32K-prefix continuation cache (config q4opt-q1/a); cold vs warm reuse contrast. |
| DEC8-CACHE | cold_ttft_s | 1.4149 | s | 32K-prefix continuation cache (config q4opt-q1/b); cold vs warm reuse contrast. |
| DEC8-CACHE | warm_ttft_s | 0.123 | s | 32K-prefix continuation cache (config q4opt-q1/b); cold vs warm reuse contrast. |
| DEC8-CACHE | cold_ttft_s | 0.8765 | s | 32K-prefix continuation cache (config q4opt-q2/c); cold vs warm reuse contrast. |
| DEC8-CACHE | warm_ttft_s | 0.1323 | s | 32K-prefix continuation cache (config q4opt-q2/c); cold vs warm reuse contrast. |
| DEC8-CACHE | cold_ttft_s | 1.9195 | s | 32K-prefix continuation cache (config w1/a); cold vs warm reuse contrast. |
| DEC8-CACHE | warm_ttft_s | 1.558 | s | 32K-prefix continuation cache (config w1/a); cold vs warm reuse contrast. |
| DEC8-CACHE | cold_ttft_s | 1.4412 | s | 32K-prefix continuation cache (config w1/b); cold vs warm reuse contrast. |
| DEC8-CACHE | warm_ttft_s | 0.1181 | s | 32K-prefix continuation cache (config w1/b); cold vs warm reuse contrast. |
| DEC8-CONC-GRIDS | ttft_s | 0.1807 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.2608 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4364 | s | offered-slots concurrency n=3; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.495 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.461 | s | offered-slots concurrency n=8; 2 reps; n=8 DIP (749.95 vs 985.3 at n=4) — retained-only finding. |
| DEC8-CONC-GRIDS | ttft_s | 0.9984 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.9934 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 2.9427 | s | offered-slots concurrency n=3; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.5962 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 5.8056 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4157 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.5814 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.082 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.7944 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.5806 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 11.9035 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.0101 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.2429 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.9003 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.1561 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.5427 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 8.058 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 16.6841 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 43.0124 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4273 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.7157 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.1414 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 2.3144 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.1277 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 6.1542 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 12.2143 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 38.8662 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.2769 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4252 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.6886 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.649 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.1945 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 6.2049 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.63 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4155 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.628 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.5831 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.101 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 5.6152 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.8598 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.2877 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4804 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.0397 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.9826 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.9543 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.3342 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.5622 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.8456 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.726 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.5577 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 7.1881 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.5023 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4454 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.5554 | s | offered-slots concurrency n=3; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.6796 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 2.1284 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.6468 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 3.2194 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 4.7207 | s | offered-slots concurrency n=3; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 6.271 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 19.4954 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.4046 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.2805 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.7537 | s | offered-slots concurrency n=3; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 0.9483 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 2.1921 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 1.1323 | s | offered-slots concurrency n=1; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 2.0889 | s | offered-slots concurrency n=2; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 4.973 | s | offered-slots concurrency n=3; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 6.23 | s | offered-slots concurrency n=4; 2 reps; |
| DEC8-CONC-GRIDS | ttft_s | 12.6121 | s | offered-slots concurrency n=8; 2 reps; |
| DEC8-FC1-LADDER | ttft_s | 0.5275 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.2365 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.3795 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.473 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.347 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.4645 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.048 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.999 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.066 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.9185 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.896 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.9605 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 3.794 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 3.789 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 3.8345 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 7.6965 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 9.1025 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 8.772 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.048 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.665 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.5895 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.694 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.5665 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 0.7195 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.816 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.7525 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 1.8235 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 3.062 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 3.091 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 3.1245 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 5.886 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 5.9025 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 5.9815 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 11.0775 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 11.311 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 11.2935 | s | 2 reps/cell median; FC1 arm-asymmetry caveat (§2.22). |
| DEC8-FC1-LADDER | ttft_s | 41.848 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC1-LADDER | ttft_s | 57.719 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC1-LADDER | ttft_s | 58.147 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC1-LADDER | ttft_s | 55.075 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC1-LADDER | ttft_s | 108.214 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC1-LADDER | ttft_s | 109.592 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC2-LADDER | ttft_s | 2.5575 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.351 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.35 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.457 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.406 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.2605 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 3.4245 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 3.4405 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 3.3705 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 7.0115 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 7.3525 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 7.8045 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 13.458 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 13.166 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 13.7975 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 24.9475 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 24.56 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 24.5635 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 1.722 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 1.5975 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 1.5715 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.2755 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.11 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 2.151 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 3.095 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 3.099 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 3.1565 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 5.785 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 6.08 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 6.189 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 10.617 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 9.62 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 10.279 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 16.77 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 14.5965 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-FC2-LADDER | ttft_s | 18.457 | s | 2 reps/cell median; FlashNext native 262,144 (no 1M by design). |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.6735 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.3885 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.4775 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.6165 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.5325 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.6245 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.671 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.6435 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.707 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.1495 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.0555 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.2035 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 6.173 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 6.1625 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 6.4 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 12.7305 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 13.549 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 13.0165 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.325 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.3585 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.4815 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.601 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.5215 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.598 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.6645 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.5995 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.676 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.0455 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 2.951 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.0795 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 6.062 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 5.9625 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 6.0775 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 11.7585 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 12.411 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 12.41 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.2275 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.2705 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.3635 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.4445 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.3525 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.4245 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.093 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.0075 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.0925 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 2.0315 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.9215 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.997 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.9135 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.8145 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.904 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 7.7775 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 7.7455 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 8.541 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.9845 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.681 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.727 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.861 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.635 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 0.707 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.758 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.6515 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 1.8225 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.051 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.084 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 3.0905 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 5.8315 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 5.8805 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 5.985 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 11.3395 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 12.429 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 11.4785 | s | 2 reps/cell median; |
| DEC8-Q4OPT-LADDERS | ttft_s | 70.242 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 74.691 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 74.883 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 42.627 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 52.534 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 59.04 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 55.919 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 106.651 | s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | ttft_s | 109.238 | s | n=1 VARIANCE-FLAGGED probe; |

OPEN and reproducible: +5.5 s on the NEXT short request after a 1M context; −0.01/−0.05 s at 250K; baseline 0.2598 s median. No fix claim. Probe rounds are replicate-level detail (CMP7-006).

A 1M-context request leaves a **+5.5 s TTFT tail on the NEXT short
request** — reproducible; 250K triggers nothing; it is a latency tail,
not a rate regression; **no fix claim exists** (CMP7-006, status OPEN).
Recovered probe rounds: +5.5/+5.6 s at 1M; −0.01/−0.05 s at 250K;
baseline 0.2598 s median. DEC8 mechanism probing (e-mix ladders) is
retained unpublished; the anomaly stays labeled open.

### 1M-struct collapse and acceptance ranges (v0.7.3 era)

**1M-struct collapse and acceptance ranges**
| experiment | metric | value | unit | limitations |
|---|---:|---:|---:|---:|
|  | decode_tps_struct | 1174 | tok/s | short-context fixture decode (workload-conditional) |
|  | decode_tps_struct | 1001 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual); short-context fixture decode (workload-conditional) |
|  | decode_tps_struct | 941 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual); short-context fixture decode (workload-conditional) |
|  | decode_tps_struct | 1111 | tok/s |  |
|  | decode_tps_struct | 943 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual); dual 32K-cold lacked calibration warm-up (first-request effects) |
|  | decode_tps_struct | 898 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual) |
|  | decode_tps_struct | 970 | tok/s |  |
|  | decode_tps_struct | 846 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual) |
|  | decode_tps_struct | 791 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual) |
|  | decode_tps_struct | 841 | tok/s |  |
|  | decode_tps_struct | 735 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual) |
|  | decode_tps_struct | 707 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual) |
|  | decode_tps_struct | 543 | tok/s |  |
|  | decode_tps_struct | 601 | tok/s | placement-policy confound: expert placement differs between topologies (device-planned MoE tail off on dual) |
|  | decode_tps_struct | 578 | tok/s | re-run values; earlier dir recorded 152/188/158 with expert-cache hit collapse 47.7-68.5% |
|  | decode_tps_struct | 543 | tok/s | independent dir recorded 545 (0.4% reproduction); acceptance 94.5-94.6% |
|  | decode_tps_struct | 1155 | tok/s | acceptance 95.4%, draft len 6.44; struct fixtures highly draftable - workload-conditional ceiling, not general decode rate |
|  | decode_tps_struct | 338 | tok/s | plain baseline for the 3.42x ratio |
|  | spec_speedup_struct_vs_plain | 3.42 | x | workload-conditional range across pairings 1.41x (prose/plain) to 3.42x (struct/plain); conv/prose gains 1.4-1.6x |
|  | decode_tps_struct | 315 | tok/s | DFlash2 vs MTP struct gap at 1M: 545 vs 315 = +73% |
|  | prefill_tps_collapse | 811.6 | tok/s | UNRESOLVED: vs ~10,400 tok/s in runs 1-5; decode 49.4 ms/window vs ~7; weights load 74 s vs 33 s; acceptance identical to run-1; no engine error; 451 KB post-reboot diagnostics contain no fault evidence; NO causal claim exists |
|  | struct_1m_decode_tps | 24.1 | tok/s | second Phase-1 disqualifier alongside the tool gate |
| DEC4-AFFINITY-ADV | decode_tps_struct | 507.2 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-AFFINITY-ADV | decode_tps_struct | 507.7 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-AFFINITY-ADV | decode_tps_struct | 492.2 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-AFFINITY-ADV | decode_tps_struct | 495.2 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-AFFINITY-ADV | decode_tps_struct | 509.4 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-AFFINITY-ADV | decode_tps_struct | 512.9 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-AFFINITY-ADV | decode_tps_struct | 505.9 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-AFFINITY-ADV | decode_tps_struct | 511.3 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); masks A=0-31 B=0-7,16-23 C=8-15,24-31 D=interleaved-16; pool-workers 8; kv int8; ctx 262144; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-SPEC-SWEEPS | decode_tps_struct | 509.6 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); MTP depth comparison (mtp-8); cold probes; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-SPEC-SWEEPS | decode_tps_struct | 462.0 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); MTP depth comparison (mtp-8); cold probes; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-SPEC-SWEEPS | decode_tps_struct | 479.7 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); MTP depth comparison (mtp-8); cold probes; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-SPEC-SWEEPS | decode_tps_struct | 479.9 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); MTP depth comparison (mtp-8); cold probes; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-SPEC-SWEEPS | decode_tps_struct | 459.6 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); MTP depth comparison (mtp-8); cold probes; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-SPEC-SWEEPS | decode_tps_struct | 509.9 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); MTP depth comparison (mtp-8); cold probes; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 508.8 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); worker-count comparison (duplicate dirs = ONE experiment, D-6I-4); spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 509.8 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); worker-count comparison (duplicate dirs = ONE experiment, D-6I-4); spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 490.9 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); worker-count comparison (duplicate dirs = ONE experiment, D-6I-4); spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 503.0 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); worker-count comparison (duplicate dirs = ONE experiment, D-6I-4); spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 495.8 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 495.7 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 472.7 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 473.0 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 471.7 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 468.4 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 507.7 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC4-WORKER-GOV | decode_tps_struct | 506.3 | tok/s | cold 400-token probe (prefill+decode mixed, not steady-state); affinity mask comparison; spec_config carries the per-arm/run identifier (MTP depth or affinity mask); flags for window/suffix sweeps recorded as directory names only. |
| DEC5-FINAL-SCALING | accept_pct_conv | 75.2 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 1174 | tok/s | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 96.0 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.45 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 67.3 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 75.3 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 1001 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 95.5 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.49 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 67.4 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 72.0 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 941 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 95.4 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.51 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 64.9 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 74.7 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 1111 | tok/s | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 94.0 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.47 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 63.1 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 65.4 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 943 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 94.2 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.46 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 63.4 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 68.8 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 898 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 95.2 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.44 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 65.9 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 71.3 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 970 | tok/s | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 95.2 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.53 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 57.8 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 73.1 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 846 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 96.1 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.55 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 61.3 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 73.3 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 791 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 95.7 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.48 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 61.8 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 75.2 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 841 | tok/s | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 94.4 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.56 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 62.2 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 73.2 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 735 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 94.1 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.52 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 63.3 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 74.0 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 707 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 95.1 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.54 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 58.7 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 69.1 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 543 | tok/s | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 94.5 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.62 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 65.2 | % | synthetic opaque fixture; acceptance engine-reported; do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 71.3 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 601 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 94.6 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.54 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 65.1 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | accept_pct_conv | 70.1 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | decode_tps_struct | 578 | tok/s | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_struct | 94.9 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC5-FINAL-SCALING | draft_len_struct | 6.53 | tokens/draft | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. |
| DEC5-FINAL-SCALING | accept_pct_prose | 67.4 | % | synthetic opaque fixture; acceptance engine-reported; placement-policy confound (dual arm). do-not-splice ladders. acceptance engine-reported. |
| DEC7-TPM-GRID | accept_pct | 82 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 80 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 81 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 79 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 77 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 73 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 71 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 70 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 69 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 85 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 99 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 99 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 99 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 69 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 67 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 62 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 65 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 72 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 61 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 67 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 64 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 72 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 78 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 84 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 66 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 65 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 64 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 66 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 61 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 75 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 99 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 100 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 99 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 78 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 73 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 77 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 77 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 73 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 70 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 65 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 64 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 65 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 62 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 75 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 98 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 100 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 99 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-GRID | accept_pct | 58 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; 3 reps/cell median. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 77 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 75 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 77 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 71 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 71 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 97 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 100 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 70 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 67 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 80 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 65 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 74 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 61 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 61 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 63 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 69 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 64 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. B carried the v0.7.0 tail-loss defect (>2K unsuitable for useful-work). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 72 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 89 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 63 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 64 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 60 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 98 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 100 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 78 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 72 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 77 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 69 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 67 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 68 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 62 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 99 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 100 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |
| DEC7-TPM-P2 | accept_pct | 58 | % | GPU0 bench (GPU1 controller-idle); acceptance engine-reported not externally validated; pass-2 bias check (n=1, sd 0.0) — measurement-discipline check, not steady-state. official-pack revision trap (C26). acceptance engine-reported, not externally validated. |

v0.7.3-era 1M-struct decode collapse 24.1 vs 137.6 tok/s (production confirmation 24.1 median n=3; ladder probes n=1 variance-flagged — keep scopes attached, D-6I-3). Acceptance ranges 61–72% vs 68–82% (C28 exact).

1M-context structured decode collapsed on every v0.7.3 config in the
q4opt ladder (B 23.2 / C 21.7 / D 21.7 tok/s vs A 137.6 — ladder probes
n=1, variance-flagged); the production confirmation recorded a 24.1 tok/s
median over 3 reps. This was the second Phase-1 disqualifier for candidate
C (after the tool-reliability gate — see
[category 11](11-quality-and-reliability.md)). Documented acceptance
ranges: B 61–68% vs A 69–82% as recorded; C28-tightened CSV medians span
B 61–72% and A 68–82% — both are cited with their provenance, never
merged.

Chart: [engine-version.svg](../charts/engine-version.svg) (the published
baseline chain the regressions attach to).

## Interpretation

- Engine-version behavior on this platform is measurable and
  version-bounded: a confirmed v0.7.0 decode regression (conv-specific),
  a preserved v0.7.0 long-prompt tail-loss defect with forensics (fixed),
  a v0.7.1 post-1M TTFT tail (accepted and monitored, no fix claim), and
  a v0.7.3-era 1M-struct collapse that helped disqualify the fastest
  candidate at the production gate.
- The regression record is a detection story, not an engine-quality
  story: basalt is used as a fixed tool (one build per campaign), the
  comparisons measure this workload on these builds, and every figure is
  conditional on the recorded baseline. DEC7-A is a 0.6.2-DEV build
  (+618 commits over tagged v0.6.2 — CMP7-013), so its "baseline" status
  is era-internal and all DEC7 deltas are baseline-conditional.
- The tail-loss and TTFT-tail items are distinct and must not be
  conflated: one is a fixed generation-truncation defect; the other is an
  open, reproducible latency anomaly with a probed mechanism and no fix.
- Raw throughput did not decide the production choice — the gate result
  in [category 11](11-quality-and-reliability.md) is where the 1M-struct
  collapse carries production weight.

## Limitations

- One build per campaign; no multi-build engine study exists.
- Baseline-conditional: DEC7-A ran a 0.6.2-DEV build; deltas are
  conditional on that baseline (CMP7-013).
- DEC7-B omitted 500K/1M cells by design; B >2K results carried the
  tail-loss defect and are unsuitable for useful-work comparisons.
- Workload-scoped: fixture workloads are synthetic and opaque; per-test
  comparisons are per-token-rate comparisons over different output sets.
- Letters are campaign-local (C26); DEC7/DEC8 chains are never spliced,
  and the two "official pack" revisions are never merged.
- DEC8 1M ladder probes are n=1 (variance-flagged); the production
  confirmation is n=3 — keep the scopes attached when either is quoted
  (D-6I-3).
- The post-1M TTFT tail remains OPEN: reproducible, mechanism probed,
  no fix claim; it must not be presented as resolved or as affecting
  throughput.

## Evidence

- Evidence records: CMP7-004 (decode regression), CMP7-005 (tail-loss),
  CMP7-006 (TTFT tail), CMP7-013 (baseline-conditional), NGC-010 (1M-
  struct collapse), plus Phase 6J recovery records (recovered probe
  rounds and per-config probe detail) in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv).
- Correction history (C26/C28): [corrections.md](../corrections.md);
  defect catalog: [negative-results.md](../negative-results.md) §10;
  gate context: [findings.md](../findings.md) (later-campaign findings);
  comparability limits: [limitations.md](../limitations.md) §3.
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, context, workload).
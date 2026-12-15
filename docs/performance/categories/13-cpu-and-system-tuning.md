# 13. CPU and system tuning

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

Do CPU-side knobs — CCD pinning, CPU governors, expert-pool worker
counts, affinity masks — move inference throughput on this platform, and
what do the null results establish about where the bottleneck actually
is? Null results are first-class evidence here, not cleanup items.

## Configuration

- **Platform:** AMD Threadripper PRO 5955WX (16 cores / 32 threads, Zen
  3, single NUMA node, logical CPUs 0–31, **no AVX-512** — the engine
  warned "expert kernels run on AVX-2" in every run); Supermicro
  M12SWA-TF; American Megatrends Inc. BIOS 2.4a (2025-07-17); 128 GB
  DDR4 ECC RDIMM quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Tuning artifacts:** an env-gated CCD scheduler patch (pinning +
  grouped scheduling — **never merged upstream**; activation verified
  from engine-log lines); CPU masks A=0-31 (full), B=0-7,16-23,
  C=8-15,24-31 (single-CCD), D=interleaved 16; governor files recorded
  both ways ("32 performance" / "32 powersave"); expert-pool worker
  counts 8→15→23→31; the affinity-advanced 8-arm repeat (E-01) and the
  experimental-engine 4-arm probe (E-02, build `de2c27d1`, **no build
  stamp**); per-core FMA benchmark (48 retained rows); RAM/VRAM/PCIe
  bandwidth probes.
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
  P2P support is non-stock: the campaign-era 620.70.06 module derives from
  the upstream QuixiAI/open-gpu-kernel-modules fork (Eric Hartford's fork
  of the NVIDIA open GPU kernel modules, derived from the tinygrad P2P
  work); the earlier 615.71.09 driver used a separate EKI-INDRADI patch
  checkout. Third-party work is credited upstream; no stock-versus-patched
  comparison is claimed and upstream benchmark results are not incorporated.
  Full detail: [hardware-and-software.md](../hardware-and-software.md).
  All Qwen4/FlashNext campaigns used basalt (owner-confirmed; build
  stamps retained); the December 1 historical record attribution remains
  UNRESOLVED (C34).

## Methodology

Every null result here carries **activation evidence**: the CCD patch was
verified ACTIVE from engine logs ("CCD_PIN: verified 12 workers";
"CCD_GROUPS: enabled 2 L3 groups"; "synchronous grouped path reached")
before its ~0% effect was recorded — a null without activation evidence
would be meaningless. Results are scoped to the **workload class**: these
are GPU/prefill-bound inference workloads, and the nulls establish that
CPU-side heroics do not move throughput *on this class* — whether any of
these matter on CPU-bound stages or other model classes is untested. The
three coexisting RAM-bandwidth methodologies are never compared across
methodologies. Two DEC4 sweeps (suffix, mtp-window) recorded per-run
flags only as directory names — exact flag values are inference from
naming and are labeled as such. The duplicate DEC4 worker-comparison
directories (7 minutes apart, no difference between themselves) are
counted as **ONE experiment** (D-6I-4 — do not double-count arms); the
cause of the repeat is unexplained.

## Results

### Null results (verified active, zero measurable effect)

**Null-optimization results (CCD / governor / workers)**
| campaign | metric | value | unit | limitations |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 | prefill_tps | 17127.1–17154.0 | tok/s | NULL RESULT: zero scaling 8->31 (spread 0.16%); decode 224.3-224.4 tok/s all configs; pipeline is GPU/prefill-bound |

Null results are first-class evidence. The recorded CPU expert-pool workers null (row above): zero scaling 8→31 (spread 0.16%), decode 224.3–224.4 tok/s across configs — the pipeline is GPU/prefill-bound. The CCD pinning/grouping null (~0%, ±1%; activation verified in engine logs) and the DEC4 governor comparison null are published negative-results narrative (negative-results.md; findings.md; limitations.md). The DEC4 worker duplicate dirs are ONE experiment (D-6I-4); their configuration-comparison decode rows render in the category 02/07 DEC4 probe tables.

The worker-count sweep is the cleanest scaling null: 8→15→23→31 workers
at 1M dual produced zero scaling (prefill spread 17,127.1–17,154.0 tok/s
= 0.16%; decode 224.3–224.4 tok/s; identical acceptance/draft-length
everywhere) — the pipeline is GPU/prefill-bound and CPU workers are not
the bottleneck (the "Threads: 4" lines in those dirs are the RAM-probe
harness, not engine workers). The 15-vs-8 pool-worker comparison is a
second null (two dirs 7 min apart, no difference between themselves —
the unexplained repeat, D-6I-4).

### Affinity masks and the advanced 8-arm sweep

**CPU affinity masks and the advanced 8-arm sweep**
| experiment | workload | metric | config | value | unit |
|---|---:|---:|---:|---:|---:|
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | A1 | 397.3 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | A2 | 392.2 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | B1 | 385.4 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | B2 | 383.4 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | C1 | 395.3 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | C2 | 394.3 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | D1 | 391.2 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | D2 | 394.2 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | A1 | 327.5 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | A2 | 326.6 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | B1 | 325.7 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | B2 | 315.3 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | C1 | 328.8 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | C2 | 332.8 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | D1 | 326.5 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | D2 | 327.0 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | A1 | 507.2 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | A2 | 507.7 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | B1 | 492.2 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | B2 | 495.2 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | C1 | 509.4 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | C2 | 512.9 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | D1 | 505.9 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | D2 | 511.3 | tok/s |

Masks A=0-31 / B=0-7,16-23 / C=8-15,24-31 / D=interleaved-16 (config column = arm labels, two passes each); the published aggregate conclusion: single-CCD −2…−5% struct, interleaved ≈ full machine — the E-01 repeat's arm-to-arm variance is wider (C-arm struct ≈ flat vs A). The per-arm RAM bandwidth detail (67–74 GB/s) for the affinity-advanced 8-arm repeat is retained campaign detail, not part of the published measurement set.

Published conclusion: single-CCD masks cost −2…−5% on struct; the
interleaved 16-CPU mask ≈ the full machine. The affinity-advanced 8-arm
repeat (E-01) is retained-unpublished in the source record: A1
397.3/507.2/327.5, B1 385.4/492.2/325.7, C1 395.3/509.4/328.8, D1
391.2/505.9/326.5 tok/s (conv/struct/prose), completing the
CPU-tuning record beyond the published aggregate. The experimental-
engine 4-arm probe (E-02, unstamped build `de2c27d1`) is retained
alongside it (A1 395.5/510.3/331.0 …).

### RAM bandwidth per arm and probes

**Per-arm RAM bandwidth and host memory probes**
| metric | value | unit | workload |
|---|---:|---:|---:|
| pcie_h2d_bandwidth | 27.3–28.4 | GB/s | PCIe host-to-device (engine probe, pcie_frac 0.55) |
| peer_copy_bandwidth | 24.8–25.1 | GB/s | GPU-to-GPU staged copy (2.76 MB blobs) |
| ram_bandwidth_nt_triad | 81.9–85.9 | GB/s | membench-nt 4-thread non-temporal triad |
| ram_bandwidth_read_probe | 74.7–74.8 | GB/s | engine all-core read probe (best-of-8) |
| ram_bandwidth_under_load | 66–70 | GB/s | engine probe under load |
| vram_bandwidth_gpu0 | 1579–1585 | GB/s | GPU0 VRAM bandwidth probe |

Host non-temporal bandwidth 81.9–85.9 GB/s across 93 guard files (checksum 11.00); under-load 66–70 GB/s. Three RAM methodologies coexist — never compare across them. GPU1 VRAM bandwidth never measured.

Per-arm RAM bandwidth lines from the advanced sweep (C1 67 GB/s, D1
74 GB/s; band 67–74 GB/s) sit alongside the platform probes: non-
temporal 81.9–85.9 GB/s across 93 guard files (checksum 11.00), under-load
66–70 GB/s
(M096), GPU VRAM 1,579–1,585 GB/s (M099), peer staged-copy 24.8–25.1
GB/s (M098). See
[category 10](10-vram-and-system-memory.md) for the full bandwidth
inventory.

### Per-core FMA detail

**Per-core FMA sanity (500M-iteration AVX2 loop)**
| metric | value | unit | sample_count |
|---|---:|---:|---:|
| fma_500m_ms | 442.0–445.0 | ms | cores 0-15 uniform |

The summary row records 442.0–445.0 ms across cores 0–15 (uniform; published summary figure 442.0, RC1-S10). The 48 per-core rows (3 rounds × cores 0–15, 442.0–443.1 ms) are retained campaign detail, not part of the published measurement set. No AVX-512 (the engine warned AVX-2 every run).

The published summary is M101/RC1-S10 (fma_500m_ms = 442.0); the 48
per-core rows (3 rounds × cores 0–15, ~442.0–443.1 ms per 500M-iteration
AVX2 FMA loop) are recovered here — the full per-core detail behind
the published summary.

## Interpretation

- On this workload class, **GPU/prefill bounds dominate**: CPU-side
  heroics (workers, pinning, governors) do not move throughput. This is
  a scoped conclusion about this platform's inference pipeline, not a
  universal claim about CPU tuning.
- The P2P head-transport result (see
  [category 14](14-p2p-and-pcie.md)) is the track's cleanest statement
  of the same principle at the interconnect layer: microbenchmark wins
  do not automatically become end-to-end wins.
- The affinity record is complete but narrow: single-CCD masks cost a
  measurable few percent on struct; interleaved ≈ full; the advanced
  8-arm and E-02 sweeps add per-arm detail without changing the
  conclusion.
- Storage I/O was **not benchmarked as a performance dimension** — only
  incidental weight-load times were recorded (19.4 GiB loads; 33 s vs
  74 s in the fault run). No storage-throughput claim exists.
- NUMA policy: same-node topology recorded; no NUMA-interleaving
  experiments exist.

## Limitations

- Workload-class scoped ("GPU/prefill-bound"); untested on CPU-bound
  stages or other model classes.
- The CCD scheduler patch is an env-gated local patch, never merged
  upstream; results describe that build only.
- Two DEC4 sweeps recorded flags only as directory names (suffix,
  mtp-window) — flag values are inference from naming.
- The duplicate worker-comparison dirs are one experiment (D-6I-4); the
  cause of the repeat is unexplained.
- The E-02 experimental-engine build (`de2c27d1`) has no build stamp —
  identical-checkout attribution is inference.
- Three RAM-bandwidth methodologies are not interchangeable; the
  hardware baseline was recorded in only 2 of ~28 DEC5 dirs; the
  membench-nt guard harness script was not found on disk.
- No governor/thread-pin record exists for any DEC5 run (DEC4 recorded
  powersave+EPP-performance; one governor comparison — null).
- The platform runs non-stock GPU tuning (see Configuration); CPU-side
  conclusions are unaffected by that disclosure, but the platform is not
  stock.

## Evidence

- Evidence records: RC1-R37 (CCD pinning/grouping), RC1-R38 (governor,
  affinity masks), RC1-R28 (worker scaling), M101/RC1-S10 (core FMA
  summary), M096/M098/M099 (bandwidth probes), plus Phase 6J recovery
  records (E-01/E-02 sweeps, per-core FMA rows, per-arm bandwidth) in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/chart-data/`](../data/chart-data/) (chart10b_null_results
  series).
- Null-result catalog: [negative-results.md](../negative-results.md) §2;
  measurement-class definitions: [methodology.md](../methodology.md);
  provenance gaps: [limitations.md](../limitations.md) §2.5/§4.8.
- Interactive view: [benchmark explorer](../explorer/index.html).
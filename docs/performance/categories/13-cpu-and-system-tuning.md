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

Do CPU-side knobs (CCD pinning, CPU governors, expert-pool worker
counts, affinity masks) move inference throughput on this platform?
The null results below carry activation evidence and scope where the
bottleneck is on this workload class.

## Configuration

- **Platform:** AMD Threadripper PRO 5955WX (16 cores / 32 threads, Zen
  3, single NUMA node, logical CPUs 0–31, **no AVX-512**: the engine
  warned "expert kernels run on AVX-2" in every run); Supermicro
  M12SWA-TF; American Megatrends Inc. BIOS 2.4a (2025-07-17); 128 GB
  DDR4 ECC RDIMM quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Tuning artifacts:** an env-gated CCD scheduler patch (pinning +
  grouped scheduling, **never merged upstream**; activation verified
  from engine-log lines); CPU masks A=0-31 (full), B=0-7,16-23,
  C=8-15,24-31 (single-CCD), D=interleaved 16; governor files recorded
  both ways ("32 performance" / "32 powersave"); expert-pool worker
  counts 8→15→23→31; the affinity-advanced 8-arm repeat (E-01) and the
  experimental-engine 4-arm probe (E-02, build `de2c27d1`, **no build
  stamp**); per-core FMA benchmark (48 retained rows); RAM/VRAM/PCIe
  bandwidth probes.
- **Platform disclosures:** GPU0 MSI / GPU1 PNY boards both run
  non-stock owner-configured GPU tuning (LACT VRAM overclock + custom
  fan curves; current memory-clock readings are inspection spot
  readings, not sustained benchmark clocks; exact offsets and historical
  per-campaign applicability under separate investigation; no
  stock-performance claim). Platform-level PCIe P2P is non-stock
  (patched campaign-era driver, credited upstream) and was enabled
  throughout benchmarking (owner-confirmed). Full detail, including the
  three provenance classes and the December 1 historical record
  (attribution unresolved, C34):
  [hardware-and-software.md](../hardware-and-software.md).

## Methodology

Every null result here carries **activation evidence**: the CCD patch was
verified active from engine logs ("CCD_PIN: verified 12 workers";
"CCD_GROUPS: enabled 2 L3 groups"; "synchronous grouped path reached")
before its ~0% effect was recorded: a null without activation evidence
would be meaningless. Results are scoped to the **workload class**: these
are GPU/prefill-bound inference workloads, and the nulls establish that
CPU-side tuning (workers, pinning, governors) does not move throughput
*on this class*; whether any of these matter on CPU-bound stages or
other model classes is untested. The
three coexisting RAM-bandwidth methodologies are never compared across
methodologies. Two DEC4 sweeps (suffix, mtp-window) recorded per-run
flags only as directory names; exact flag values are inference from
naming and are labeled as such. The duplicate DEC4 worker-comparison
directories (7 minutes apart, no difference between themselves) are
counted as **one experiment** (D-6I-4; do not double-count arms); the
cause of the repeat is unexplained.

## Results

### Null results (verified active, zero measurable effect)

**Null-optimization results (CCD / governor / workers)**
| campaign | metric | value | unit | limitations |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 | prefill_tps | 17127.1–17154.0 | tok/s | NULL RESULT: zero scaling 8->31 (spread 0.16%); decode 224.3-224.4 tok/s all configs; pipeline is GPU/prefill-bound; KV dtype attribution removed (C42): no retained launch record supports 'KV int8' for this family; slot-byte signature 185,724,416 B @ 1,048,576 tokens matches the fp16 elastic layout as inferred supporting evidence only; conflict unresolved |

The recorded CPU expert-pool workers null (row above): zero scaling 8→31 (spread 0.16%), decode 224.3–224.4 tok/s across configs: the pipeline is GPU/prefill-bound. The CCD pinning/grouping null (~0%, ±1%; activation verified in engine logs) and the DEC4 governor comparison null are published negative-results narrative (negative-results.md; findings.md; limitations.md). The DEC4 worker duplicate dirs are one experiment (D-6I-4); their configuration-comparison decode rows render in the category 02/07 DEC4 probe tables.

The worker-count sweep is a scaling null: 8→15→23→31 workers at 1M dual
produced zero scaling (prefill spread 17,127.1–17,154.0 tok/s = 0.16%;
identical acceptance/draft-length everywhere): the pipeline is
GPU/prefill-bound and CPU workers are not the bottleneck (the "Threads:
4" lines in those dirs are the RAM-probe harness, not engine workers).
The 15-vs-8 pool-worker comparison is a second null (two dirs 7 min
apart, no difference between themselves: the unexplained repeat,
D-6I-4).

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

Masks A=0-31 / B=0-7,16-23 / C=8-15,24-31 / D=interleaved-16 (config column = arm labels, two passes each); the published aggregate conclusion: single-CCD −2…−5% struct, interleaved ≈ full machine; the E-01 repeat's arm-to-arm variance is wider (C-arm struct ≈ flat vs A). The per-arm RAM bandwidth detail (67–74 GB/s) for the affinity-advanced 8-arm repeat is retained campaign detail, not part of the published measurement set.

The affinity-advanced 8-arm repeat (E-01) renders above; the
experimental-engine 4-arm probe (E-02, unstamped build `de2c27d1`) is
retained alongside it (identical-checkout attribution is inference).

### RAM bandwidth per arm and probes

**Per-arm RAM bandwidth and host memory probes**
| metric | value | unit | workload |
|---|---:|---:|---:|
| kernel_copy_gbps | 27.6 | GB/s | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 1 copy, whole |
| kernel_copy_gbps | 20.5 | GB/s | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 16 chunks back to back |
| kernel_copy_gbps | 5.5 | GB/s | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 16 chunks, host callback between |
| kernel_copy_gbps | 14.5 | GB/s | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 4 chunks, host callback between |
| kernel_copy_gbps | 9.5 | GB/s | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 8 chunks, host callback between |
| kernel_copy_gbps | 25.7 | GB/s | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: burst of 10 whole copies |
| kernel_copy_gbps | 0.0 | GB/s | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: no copy |
| kernel_group_transfer_gbps | 1380 | GB/s | T=1 group transfer bandwidth, first recorded value (7 groups, 19.4 MB) |
| kernel_group_transfer_gbps | 1512 | GB/s | T=1 group transfer bandwidth, second recorded value (7 groups, 19.4 MB) |
| kernel_group_transfer_gbps | 2174 | GB/s | T=3 group transfer bandwidth, first recorded value (21 groups, 58.1 MB) |
| kernel_group_transfer_gbps | 2190 | GB/s | T=3 group transfer bandwidth, second recorded value (21 groups, 58.1 MB) |
| kernel_group_transfer_gbps | 2222 | GB/s | T=8 group transfer bandwidth, first recorded value (34 groups, 94.0 MB) |
| kernel_group_transfer_gbps | 2231 | GB/s | T=8 group transfer bandwidth, second recorded value (34 groups, 94.0 MB) |
| kernel_grouped_phase_gbps | 1820 | GB/s | T=3 grouped phase down |
| kernel_grouped_phase_gbps | 1660 | GB/s | T=3 grouped phase gate/up+SwiGLU |
| kernel_staged_copy_gbps | 24.8 | GB/s | T=1 staged copy (1 blobs, 2.8 MB, 16 blocks) |
| kernel_staged_copy_gbps | 24.8 | GB/s | T=1 staged copy (1 blobs, 2.8 MB, 32 blocks) |
| kernel_staged_copy_gbps | 24.8 | GB/s | T=1 staged copy (1 blobs, 2.8 MB, 64 blocks) |
| kernel_staged_copy_gbps | 24.8 | GB/s | T=1 staged copy (1 blobs, 2.8 MB, 8 blocks) |
| kernel_staged_copy_gbps | 24.9 | GB/s | T=3 staged copy (2 blobs, 5.5 MB, 16 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | T=3 staged copy (2 blobs, 5.5 MB, 32 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | T=3 staged copy (2 blobs, 5.5 MB, 64 blocks) |
| kernel_staged_copy_gbps | 24.9 | GB/s | T=3 staged copy (2 blobs, 5.5 MB, 8 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | T=8 staged copy (4 blobs, 11.1 MB, 16 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | T=8 staged copy (4 blobs, 11.1 MB, 32 blocks) |
| kernel_staged_copy_gbps | 25.1 | GB/s | T=8 staged copy (4 blobs, 11.1 MB, 64 blocks) |
| kernel_staged_copy_gbps | 25.1 | GB/s | T=8 staged copy (4 blobs, 11.1 MB, 8 blocks) |
| kernel_vram_share_gbps | 1371 | GB/s | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) PF1 |
| kernel_vram_share_gbps | 1297 | GB/s | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) PF2 |
| kernel_vram_share_gbps | 1270 | GB/s | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) TMA |
| kernel_vram_share_gbps | 1487 | GB/s | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) fused |
| kernel_vram_share_gbps | 1687 | GB/s | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) grouped |
| pcie_h2d_bandwidth | 27.3–28.4 | GB/s | PCIe host-to-device (engine probe, pcie_frac 0.55) |
| peer_copy_bandwidth | 24.8–25.1 | GB/s | GPU-to-GPU staged copy (2.76 MB blobs) |
| ram_bandwidth_nt_triad | 81.9–85.9 | GB/s | membench-nt 4-thread non-temporal triad |
| ram_bandwidth_read_probe | 74.7–74.8 | GB/s | engine all-core read probe (best-of-8) |
| ram_bandwidth_under_load | 66–70 | GB/s | engine probe under load |
| vram_bandwidth_gpu0 | 1579–1585 | GB/s | GPU0 VRAM bandwidth probe |

Host non-temporal bandwidth 81.9–85.9 GB/s across 93 guard files (checksum 11.00); under-load 66–70 GB/s. Three RAM methodologies coexist; never compare across them. GPU1 VRAM bandwidth: failed probe read in 10 of 12 runs; working reads 1590/1592 GB/s in spec run-4/5 (C40).

The per-arm bandwidth lines from the advanced sweep (67–74 GB/s) sit
alongside the platform probes; see
[category 10](10-vram-and-system-memory.md) for the full bandwidth
inventory.

### Per-core FMA detail

**Per-core FMA sanity (500M-iteration AVX2 loop)**
| metric | value | unit | sample_count |
|---|---:|---:|---:|
| fma_500m_ms | 442.0–445.0 | ms | cores 0-15 uniform |
| fma_500m_ms | 442.174–444.955 | ms | 3 rounds |
| fma_500m_ms | 442.288–442.423 | ms | 3 rounds |
| fma_500m_ms | 442.808–442.998 | ms | 3 rounds |
| fma_500m_ms | 442.724–442.898 | ms | 3 rounds |
| fma_500m_ms | 442.584–442.786 | ms | 3 rounds |
| fma_500m_ms | 442.710–442.802 | ms | 3 rounds |
| fma_500m_ms | 442.815–442.934 | ms | 3 rounds |
| fma_500m_ms | 442.669–443.017 | ms | 3 rounds |
| fma_500m_ms | 442.196–442.370 | ms | 3 rounds |
| fma_500m_ms | 442.023–442.352 | ms | 3 rounds |
| fma_500m_ms | 442.246–442.300 | ms | 3 rounds |
| fma_500m_ms | 442.192–442.363 | ms | 3 rounds |
| fma_500m_ms | 442.268–442.338 | ms | 3 rounds |
| fma_500m_ms | 442.332–442.547 | ms | 3 rounds |
| fma_500m_ms | 442.469–443.081 | ms | 3 rounds |
| fma_500m_ms | 442.733–443.306 | ms | 3 rounds |

The summary row records 442.0–445.0 ms across cores 0–15 (uniform; published summary figure 442.0, RC1-S10). The 48 per-core rows (3 rounds × cores 0–15, 442.0–443.1 ms) are retained campaign detail, not part of the published measurement set. No AVX-512 (the engine warned AVX-2 every run).

## Interpretation

- On this workload class, **GPU/prefill bounds dominate**: CPU-side
  tuning (workers, pinning, governors) does not move throughput. This is
  a scoped conclusion about this platform's inference pipeline, not a
  universal claim about CPU tuning.
- The P2P head-transport result (see
  [category 14](14-p2p-and-pcie.md)) states the same principle at the
  interconnect layer: microbenchmark wins do not automatically become
  end-to-end wins.
- The affinity record is complete but narrow: single-CCD masks cost a
  measurable few percent on struct; interleaved ≈ full; the advanced
  8-arm and E-02 sweeps add per-arm detail without changing the
  conclusion.
- Storage I/O was **not benchmarked as a performance dimension**: only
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
  mtp-window); flag values are inference from naming.
- The duplicate worker-comparison dirs are one experiment (D-6I-4); the
  cause of the repeat is unexplained.
- The E-02 experimental-engine build (`de2c27d1`) has no build stamp:
  identical-checkout attribution is inference.
- Three RAM-bandwidth methodologies are not interchangeable; the
  hardware baseline was recorded in only 2 of ~28 DEC5 dirs; the
  membench-nt guard harness script was not found on disk.
- No governor/thread-pin record exists for any DEC5 run (DEC4 recorded
  powersave+EPP-performance; one governor comparison: null).
- The platform runs non-stock GPU tuning (see Configuration); CPU-side
  conclusions are unaffected by that disclosure, but the platform is not
  stock.

## Evidence

- Evidence records: RC1-R37 (CCD pinning/grouping), RC1-R38 (governor,
  affinity masks), RC1-R28 (worker scaling), M101/RC1-S10 (core FMA
  summary), M096/M098/M099 (bandwidth probes), plus recovery records
  (E-01/E-02 sweeps, per-core FMA rows, per-arm bandwidth) in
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
# 10. VRAM and system memory

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

How much VRAM and system RAM do these configurations need at each
context depth? What fits, what does not, and what was never measured?
Allocation, residency, and peak are distinct numbers throughout.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 with **32,607 MiB recorded capacity
  each: two independent 32 GiB budgets, not a unified 64 GiB pool**;
  128 GB DDR4 ECC RDIMM quad-channel (4 × 32 GB); AMD Threadripper PRO
  5955WX. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Memory-relevant configuration:** KV precision int8 (production) vs
  fp16 (comparison): KV precision was never explicitly logged in any
  run; identity rests on directory names + kv-slot byte signatures.
  Model load sizes recorded: RadixArk pack 19.4 GiB; +MTP 19.7 GiB; DQ8
  19.7 GiB (no MTP); layer-split dual 27.6 GiB; DEC7-D official pack
  34.38 GB file; DEC8 MXFP8 61.87 GB file.
- **Platform disclosures (relevant to VRAM/temperature figures):** GPU0
  MSI / GPU1 PNY boards both run non-stock owner-configured GPU tuning
  (LACT VRAM overclock + custom fan curves); current memory-clock
  readings are inspection spot readings, not sustained benchmark clocks,
  and historical per-campaign applicability is under separate
  investigation. No stock-performance claim: every VRAM/temperature
  figure reflects the platform as configured at measurement time.
  Platform-level PCIe P2P is non-stock (patched campaign-era driver,
  credited upstream) and was enabled throughout benchmarking
  (owner-confirmed). Full detail, including the three provenance classes
  and the December 1 historical record (attribution unresolved, C34):
  [hardware-and-software.md](../hardware-and-software.md).

## Methodology

Peak VRAM comes from the per-run `peak-gpu.txt` records (44 files, 95
lines retained; only the 1M range was published as a headline: the
per-run values are recovered here). All VRAM figures are MiB as recorded
(binary); do not convert loosely (32,607 MiB = 31.8 GiB = 34.2 GB
decimal). **Allocated, resident, and peak are three distinct numbers**
(limitations §6.3): the engine's kv-slot totals are session allocation at
the configured context; resident cells are elastic-backed; peak is the
observed VRAM ceiling including weights and caches. RAM demand comes
from the recorded guard fields (MemAvailable, SwapFree, PSI) and swap
activity, not from estimates. The three coexisting RAM-bandwidth
methodologies (all-core read probe; 4-thread non-temporal triad;
under-load probe) measure different access patterns and thread counts:
they are never compared across methodologies.

## Results

### Peak VRAM ladder across campaigns

**Peak VRAM by context (the 1M headroom card)**
| experiment | context | metric | value | unit | gpu_scope |
|---|---:|---:|---:|---:|---:|
| DEC5-PEAKS |  | vram_peak_mib | 31402 | MiB | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 24558 | MiB | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 22058 | MiB | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 27470 | MiB | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 31376 | MiB | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 24490 | MiB | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 27446 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 31358 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 19464 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 29002 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 14592 | MiB | gpu1 |
|  | 1048576 | peak_vram_mib | 31358–31418 | MiB |  |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 24582 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 10808 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 13250 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 22082 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 8308 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 8694 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 27482 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 13708 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 18516 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 21728 | MiB | gpu0 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 7950 | MiB | gpu0 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 8014 | MiB | gpu0 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC7-ACCEPTANCE | unrecorded | acceptance_gpu1_concurrency_peak_vram_mib | 28114 | MiB | gpu1 |

1M peak VRAM 31,358–31,418 MiB of 32,607 (3.6–3.8% headroom; measured, not guaranteed). Allocation ≠ resident ≠ peak. GPU1 VRAM bandwidth: failed probe read in 10 of 12 DEC4 runs; working reads 1590/1592 GB/s in spec run-4/5 (C40); no systematic GPU1 characterization.

Chart: [vram-peak.svg](../charts/vram-peak.svg) (peak-VRAM-by-context
plot; pp-only points tagged per C17).

### 8-slot peaks and FC1 saturation

**8-slot peaks and FC1 saturation**
| experiment | metric | value | unit | gpu_scope |
|---|---:|---:|---:|---:|
|  | peak_vram_mib | 31358–31418 | MiB |  |
|  | mxfp8_vram_utilization_pct | 98.1 | % |  |
|  | mxfp8_coexistence_peak_demand_gib | 147 | GiB |  |
| DEC5-FINAL-SCALING | vram_peak_mib | 21728 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 7950 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 8014 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 22082 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 8308 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 8694 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 24582 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 10808 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 13250 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 27482 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 13708 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 18516 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 31358 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 19464 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 29002 | MiB | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-PEAKS | vram_peak_mib | 31402 | MiB | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 24558 | MiB | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 22058 | MiB | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 27470 | MiB | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 31376 | MiB | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 24490 | MiB | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 27446 | MiB | gpu0 |
| DEC7-ACCEPTANCE | acceptance_gpu1_concurrency_peak_vram_mib | 28114 | MiB | gpu1 |

DEC7 8-slot peaks 28,894/30,554/30,432 MiB (C27 exact values) and the DEC7-D GPU0 peak 31,704 MiB live in the recovered telemetry windows (category 09, t09_windows), not in this table; the DEC8 FC1 VRAM 98.1% utilization (MXFP8 saturation) row renders below.

The DEC7 8-slot documented "28.5–30.6 GiB" peak is kept as recorded;
the telemetry CSV exact peaks (28,894 / 30,554 / 30,432 MiB = 28.2–29.8
GiB, C27) live in the recovered telemetry windows (category 09,
t09_windows).

### System RAM demand, swap, and load sizes

**System RAM demand, swap, and MemAvailable floors**
| metric | value | unit | campaign | limitations |
|---|---:|---:|---:|---:|
| acceptance_mem_available_post_gib | 29.6–30.1 | GiB | DEC7-ENGINE-PACK | production research service basalt-qwen4-research.service (owner-managed research lane, GPU 1, port 8083, 4 slots), Basalt v0.7.1 + RadixArk pack (config C), post-upgrade acceptance; MemAvailable across all post-upgrade test windows (restart freed the old engine: 57.8 GiB RSS + 2.5 GiB swap); pre-upgrade 13-14.8 GiB (below the 15 GiB warning threshold — structural, investigated: PSI 0, si/so ~0, no OOM) |
| acceptance_swap_free_gib | 6.8 | GiB | DEC7-ENGINE-PACK | production research service basalt-qwen4-research.service (owner-managed research lane, GPU 1, port 8083, 4 slots), Basalt v0.7.1 + RadixArk pack (config C), post-upgrade acceptance; swap free post-upgrade (was 4.0/8.0 pre; old engine 2.5 GiB freed at exit); si/so deltas ~0 (max blip 28 KiB); PSI some/full avg10 <=0.09 |
| e_soak_swap_free_min_gib | 5.6 | GiB | DEC8-NEXTGEN | E-phase coexistence soak window (partial-load operation; soak/conc cells guard-deferred at WARN — 19 section 11); Q4 GPU0 2 slots + FN GPU1 4 slots |
| fc1_swap_activity_mib | 0 | MiB | DEC8-NEXTGEN | 19-final-comparison.md section 8 RAM/VRAM table (curated [M] record; raw sampler cross-check in metrics-fc1*.jsonl did not reproduce these values under naive window attribution — see reconciliation; window 2026-12-11); no swap activity recorded in window |
| fc1_swap_transient_mib | 179 | MiB | DEC8-NEXTGEN | 19-final-comparison.md section 8 RAM/VRAM table (curated [M] record; raw sampler cross-check in metrics-fc1*.jsonl did not reproduce these values under naive window attribution — see reconciliation; window 2026-12-11); transient swap activity in window |
| mxfp8_coexistence_peak_demand_gib | 147 | GiB | DEC8-NEXTGEN | E-phase full-load coexistence UNMEASURED (deferred at guard WARN); verdict rests on partial-load operation (conservative lower bound) |
| upgrade_swap_used_gib | 7.9 | GiB | DEC7-ENGINE-PACK | production service basalt-qwen4-personal.service (owner, GPU 0, port 8082, 2 slots), Basalt v0.7.1 + official pack 82d6bdee, post-upgrade live probe; swap 7.9/8.0 GiB used — DORMANT (si/so=0, pre-existing; headroom nearly exhausted; engines oom_score_adj=1000 by design) |

ple-io-ram swap storm at 128 GiB (not viable; ple-io direct viable) is published negative-results narrative; the ple-io family rows are not part of the published measurement set. MXFP8 114.6 GiB peak demand (campaign record) vs the 13.4 GiB MemAvailable floor → coexistence infeasible; the shipped coexistence row carries a separate estimated figure; decision record 006 reconciles the two. Two cards are two independent 32 GiB budgets.

The DEC8 ple-io-ram swap storm is the decisive RAM verdict: FlashNext
with `--ple-io ram` on the 128 GiB host produced si/so 1.6 GB/s, SwapFree
falling to 1.76/7 GiB, MemAvailable to 8.0 GiB: not viable; ple-io
direct was viable (C arm: 0 swap, min 27.7 GiB). The E-phase full-load
coexistence test was deferred at a guard WARN, so the MXFP8 coexistence
verdict is a conservative partial-load lower bound.

### Bandwidth probes (RAM / VRAM / PCIe / peer)

**Memory / VRAM / PCIe / peer bandwidth probes**
| metric | value | unit | campaign | workload |
|---|---:|---:|---:|---:|
| kernel_copy_gbps | 27.6 | GB/s | DEC4-FLASHNEXT | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 1 copy, whole |
| kernel_copy_gbps | 20.5 | GB/s | DEC4-FLASHNEXT | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 16 chunks back to back |
| kernel_copy_gbps | 5.5 | GB/s | DEC4-FLASHNEXT | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 16 chunks, host callback between |
| kernel_copy_gbps | 14.5 | GB/s | DEC4-FLASHNEXT | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 4 chunks, host callback between |
| kernel_copy_gbps | 9.5 | GB/s | DEC4-FLASHNEXT | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: 8 chunks, host callback between |
| kernel_copy_gbps | 25.7 | GB/s | DEC4-FLASHNEXT | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: burst of 10 whole copies |
| kernel_copy_gbps | 0.0 | GB/s | DEC4-FLASHNEXT | peer rings beside 2.76 MB copy into the peer (pinned host  source, other stream), scenario: no copy |
| kernel_group_transfer_gbps | 1380 | GB/s | DEC4-FLASHNEXT | T=1 group transfer bandwidth, first recorded value (7 groups, 19.4 MB) |
| kernel_group_transfer_gbps | 1512 | GB/s | DEC4-FLASHNEXT | T=1 group transfer bandwidth, second recorded value (7 groups, 19.4 MB) |
| kernel_group_transfer_gbps | 2174 | GB/s | DEC4-FLASHNEXT | T=3 group transfer bandwidth, first recorded value (21 groups, 58.1 MB) |
| kernel_group_transfer_gbps | 2190 | GB/s | DEC4-FLASHNEXT | T=3 group transfer bandwidth, second recorded value (21 groups, 58.1 MB) |
| kernel_group_transfer_gbps | 2222 | GB/s | DEC4-FLASHNEXT | T=8 group transfer bandwidth, first recorded value (34 groups, 94.0 MB) |
| kernel_group_transfer_gbps | 2231 | GB/s | DEC4-FLASHNEXT | T=8 group transfer bandwidth, second recorded value (34 groups, 94.0 MB) |
| kernel_grouped_phase_gbps | 1820 | GB/s | DEC4-FLASHNEXT | T=3 grouped phase down |
| kernel_grouped_phase_gbps | 1660 | GB/s | DEC4-FLASHNEXT | T=3 grouped phase gate/up+SwiGLU |
| kernel_staged_copy_gbps | 24.8 | GB/s | DEC4-FLASHNEXT | T=1 staged copy (1 blobs, 2.8 MB, 16 blocks) |
| kernel_staged_copy_gbps | 24.8 | GB/s | DEC4-FLASHNEXT | T=1 staged copy (1 blobs, 2.8 MB, 32 blocks) |
| kernel_staged_copy_gbps | 24.8 | GB/s | DEC4-FLASHNEXT | T=1 staged copy (1 blobs, 2.8 MB, 64 blocks) |
| kernel_staged_copy_gbps | 24.8 | GB/s | DEC4-FLASHNEXT | T=1 staged copy (1 blobs, 2.8 MB, 8 blocks) |
| kernel_staged_copy_gbps | 24.9 | GB/s | DEC4-FLASHNEXT | T=3 staged copy (2 blobs, 5.5 MB, 16 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | DEC4-FLASHNEXT | T=3 staged copy (2 blobs, 5.5 MB, 32 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | DEC4-FLASHNEXT | T=3 staged copy (2 blobs, 5.5 MB, 64 blocks) |
| kernel_staged_copy_gbps | 24.9 | GB/s | DEC4-FLASHNEXT | T=3 staged copy (2 blobs, 5.5 MB, 8 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | DEC4-FLASHNEXT | T=8 staged copy (4 blobs, 11.1 MB, 16 blocks) |
| kernel_staged_copy_gbps | 25.0 | GB/s | DEC4-FLASHNEXT | T=8 staged copy (4 blobs, 11.1 MB, 32 blocks) |
| kernel_staged_copy_gbps | 25.1 | GB/s | DEC4-FLASHNEXT | T=8 staged copy (4 blobs, 11.1 MB, 64 blocks) |
| kernel_staged_copy_gbps | 25.1 | GB/s | DEC4-FLASHNEXT | T=8 staged copy (4 blobs, 11.1 MB, 8 blocks) |
| kernel_vram_share_gbps | 1371 | GB/s | DEC4-FLASHNEXT | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) PF1 |
| kernel_vram_share_gbps | 1297 | GB/s | DEC4-FLASHNEXT | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) PF2 |
| kernel_vram_share_gbps | 1270 | GB/s | DEC4-FLASHNEXT | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) TMA |
| kernel_vram_share_gbps | 1487 | GB/s | DEC4-FLASHNEXT | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) fused |
| kernel_vram_share_gbps | 1687 | GB/s | DEC4-FLASHNEXT | T=3 VRAM share (21 groups, 24 entries, 58.1 MB, past the L2) grouped |
| pcie_h2d_bandwidth | 27.3–28.4 | GB/s | DEC4-FLASHNEXT | PCIe host-to-device (engine probe, pcie_frac 0.55) |
| peer_copy_bandwidth | 24.8–25.1 | GB/s | DEC4-FLASHNEXT | GPU-to-GPU staged copy (2.76 MB blobs) |
| ram_bandwidth_nt_triad | 81.9–85.9 | GB/s | DEC4-FLASHNEXT | membench-nt 4-thread non-temporal triad |
| ram_bandwidth_read_probe | 74.7–74.8 | GB/s | DEC4-FLASHNEXT | engine all-core read probe (best-of-8) |
| ram_bandwidth_under_load | 66–70 | GB/s | DEC4-FLASHNEXT | engine probe under load |
| vram_bandwidth_gpu0 | 1579–1585 | GB/s | DEC4-FLASHNEXT | GPU0 VRAM bandwidth probe |

RAM non-temporal 81.9–85.9 GB/s across 93 guard files (checksum 11.00); under-load 66–70 GB/s; VRAM 1,579–1,585 GB/s; PCIe 27.3–28.4 GB/s; peer staged 24.8–25.1 GB/s. Band rows render as the recorded min–max range. Three RAM methodologies measure different access patterns; never compare across them.

## Interpretation

- 1M context fits a single 32 GiB card with int8 KV, with thin headroom
  (3.6–3.8%); the decomposition is structured by the hybrid architecture
  (10 full-attention layers, 2 KV heads × 256 head_dim, plus 30 GDN
  linear-attention layers), but the recorded byte totals are authoritative:
  naive constant arithmetic gives 10,240 B/token against the measured
  9,920 (−3.1%); the engine's KV layout detail is not recorded.
- Allocation ≠ usage: the DEC5 batch engine allocates full 1M KV slots
  in every batch run regardless of test context (identical kv-slot lines
  in all engine logs): configured context, tested depth, and KV usage
  are distinct numbers and are never merged.
- The KV int8/fp16 accounting closes exactly at the per-token level
  (22,109 / 12,189 = 1.814 = (2×9,920 + 2,269)/(9,920 + 2,269): the
  quantized K/V portion doubles, the invariant state is constant); the
  per-slot ratio (1.289 = +28.9%, the historical "+128.9%" notation is
  percent-of-baseline; C22) differs from the per-token ratio because
  per-slot allocation carries fixed overhead, and the engine's allocation
  policy is not documented in the artifacts.
- The ~1.1% elastic-backing residual (recorded 11,496 MiB backing at 1M
  vs 11,624 MiB allocated×tokens) is **disclosed, not explained**: the
  engine's per-cell accounting does not close exactly from recorded lines.
- The RAM verdict chain is coherent across eras: the DEC5 ple-io ram-vs-
  direct ABBA family (recovered; zero published evidence at the time) has
  no DEC5-era baseline in the public record, and the DEC8 swap-storm
  verdict (not viable at 128 GiB) is the production-relevant end of it.
- Two cards at 32 GiB are two independent budgets; using both for one
  model requires explicit engine-side splitting with the measured PCIe
  costs in case study 1 (see
  [category 14](14-p2p-and-pcie.md)).

## Limitations

- **GPU1 VRAM bandwidth has no systematic characterization** (failed
  probe read in 10 of 12 DEC4 runs; working reads 1590/1592 GB/s in spec
  run-4/5 — C40); a documented gap, not an oversight.
- KV precision was never explicitly logged in any run; int8/fp16
  identity rests on directory names + kv-slot byte signatures.
- The three RAM-bandwidth methodologies are not interchangeable; the
  hardware baseline was recorded in only 2 of ~28 DEC5 dirs; the
  membench-nt guard harness script was not found on disk.
- The DEC8 coexistence verdict rests on partial-load measurement (E-phase
  deferred at guard WARN).
- DEC7 `srv_rss` mis-tracked the setsid-detached server PID (0.4 GiB =
  wrapper); RSS-based memory claims from DEC7 telemetry are suspect
  (D-6I-5); GPU/card memory fields are unaffected.
- Depth-resolved peaks outside the published 1M range come from the
  retained per-run files; single-night, single-boot scope applies to all
  DEC5 figures.
- All figures reflect the non-stock tuned platform (see Configuration);
  tuning applicability per campaign is unverified.

## Evidence

- Evidence records: RC1-R23/RC1-R24 (KV accounting, headroom), RC1-R21
  (retrieval/validation), NGC-017 (swap storm), NGC-018 (E-phase
  deferral), RC1-S05 (peer staged copy), M096/M098/M099 (bandwidth
  probes), plus recovery records in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/telemetry-summaries.csv`](../data/telemetry-summaries.csv) ·
  [`../data/chart-data/`](../data/chart-data/) (chart08_kv_accounting,
  chart08_vram_peak series).
- Memory-accounting conventions and the allocated/resident/peak
  distinction: [limitations.md](../limitations.md) §6; KV-accounting
  treatment: [findings.md](../findings.md) F1 and case study 3; C22/C27:
  [corrections.md](../corrections.md).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, context, configuration).
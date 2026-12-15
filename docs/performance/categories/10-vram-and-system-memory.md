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

How much VRAM and system RAM do these configurations actually need at
each context depth — what fits, what does not, what was never measured —
and how do allocation, residency, and peak differ?

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 with **32,607 MiB recorded capacity
  each — two independent 32 GiB budgets, not a unified 64 GiB pool**;
  128 GB DDR4 ECC RDIMM quad-channel (4 × 32 GB); AMD Threadripper PRO
  5955WX. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Memory-relevant configuration:** KV precision int8 (production) vs
  fp16 (comparison) — KV precision was never explicitly logged in any
  run; identity rests on directory names + kv-slot byte signatures.
  Model load sizes recorded: RadixArk pack 19.4 GiB; +MTP 19.7 GiB; DQ8
  19.7 GiB (no MTP); layer-split dual 27.6 GiB; DEC7-D official pack
  34.38 GB file; DEC8 MXFP8 61.87 GB file.
- **Platform disclosure (three provenance classes, not collapsed):**
  (1) current system inspection (2026-12-15); (2) owner-confirmed
  historical configuration; (3) campaign-retained configuration. Memory:
  all four DIMMs configured at **3200 MT/s** per current inspection
  (Kingston KSM32RD8/32MFR, 4 × 32 GB, quad-channel ECC RDIMM; slots
  DIMMC1/DIMMD1/DIMG1/DIMMH1); campaign-era artifacts do not log memory
  operating speed. GPU tuning — relevant here because VRAM behavior and
  temperatures were measured on a tuned, non-stock platform: GPU0 MSI /
  GPU1 PNY boards both run owner-configured LACT VRAM overclocking +
  custom fan curves; current memory-clock readings are inspection spot
  readings, NOT sustained benchmark clocks; exact offsets and historical
  per-campaign applicability are under separate investigation. No
  stock-performance claim: every VRAM/temperature figure reflects the
  platform as configured at measurement time. No physical hardware
  changes occurred between benchmark configurations (owner-confirmed).
  Platform-level PCIe P2P was enabled consistently throughout
  benchmarking (owner-confirmed; current bidirectional P2P
  system-verified). All Qwen4/FlashNext campaigns used basalt
  (owner-confirmed; build stamps retained); the December 1 historical
  record attribution remains UNRESOLVED (C34).

## Methodology

Peak VRAM comes from the per-run `peak-gpu.txt` records (44 files, 95
lines retained; only the 1M range was published as a headline — the
per-run values are recovered here). All VRAM figures are MiB as recorded
(binary); do not convert loosely (32,607 MiB = 31.8 GiB = 34.2 GB
decimal). **Allocated, resident, and peak are three distinct numbers**
(limitations §6.3): the engine's kv-slot totals are session allocation at
the configured context; resident cells are elastic-backed; peak is the
observed VRAM ceiling including weights and caches. RAM demand comes
from the recorded guard fields (MemAvailable, SwapFree, PSI) and swap
activity, not from estimates. The three coexisting RAM-bandwidth
methodologies (all-core read probe; 4-thread non-temporal triad;
under-load probe) measure different access patterns and thread counts —
they are never compared across methodologies.

## Results

### Peak VRAM ladder across campaigns

**Peak VRAM by context (the 1M headroom card)**
| experiment | context | metric | value | unit | gpu_scope |
|---|---:|---:|---:|---:|---:|
|  |  | vram_bandwidth_gpu0 |  | GB/s |  |
|  |  | mxfp8_vram_utilization_pct | 98.1 | % |  |
|  |  | mxfp8_coexistence_peak_demand_gib | 147 | GiB |  |
| DEC5-PEAKS |  | vram_peak_mib | 31402 | MiB | gpu0 |
| DEC5-PEAKS |  | temp_peak_c | 55 | C | gpu0 |
| DEC5-PEAKS |  | power_peak_w | 570.8 | W | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 24558 | MiB | gpu0 |
| DEC5-PEAKS |  | temp_peak_c | 50 | C | gpu0 |
| DEC5-PEAKS |  | power_peak_w | 563.2 | W | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 22058 | MiB | gpu0 |
| DEC5-PEAKS |  | temp_peak_c | 40 | C | gpu0 |
| DEC5-PEAKS |  | power_peak_w | 564.8 | W | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 27470 | MiB | gpu0 |
| DEC5-PEAKS |  | temp_peak_c | 54 | C | gpu0 |
| DEC5-PEAKS |  | power_peak_w | 570.5 | W | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 31376 | MiB | gpu0 |
| DEC5-PEAKS |  | temp_peak_c | 52 | C | gpu0 |
| DEC5-PEAKS |  | power_peak_w | 560.1 | W | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 24490 | MiB | gpu0 |
| DEC5-PEAKS |  | temp_peak_c | 42 | C | gpu0 |
| DEC5-PEAKS |  | power_peak_w | 553.2 | W | gpu0 |
| DEC5-PEAKS |  | vram_peak_mib | 27446 | MiB | gpu0 |
| DEC5-PEAKS |  | temp_peak_c | 49 | C | gpu0 |
| DEC5-PEAKS |  | power_peak_w | 558.8 | W | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 31358 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | temp_peak_c | 55 | C | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | power_peak_w | 572.2 | W | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | temp_peak_c | 34 | C | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | power_peak_w | 25.9 | W | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 19464 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | temp_peak_c | 53 | C | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | power_peak_w | 535.1 | W | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | temp_peak_c | 60 | C | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | power_peak_w | 480.2 | W | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 29002 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | temp_peak_c | 54 | C | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | power_peak_w | 547.9 | W | gpu0 |
| DEC5-FINAL-SCALING | 1000000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | temp_peak_c | 55 | C | gpu1 |
| DEC5-FINAL-SCALING | 1000000 | power_peak_w | 397.4 | W | gpu1 |
|  | 1048576 | peak_vram_mib |  | MiB |  |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 24582 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 250000 | temp_peak_c | 51 | C | gpu0 |
| DEC5-FINAL-SCALING | 250000 | power_peak_w | 568.0 | W | gpu0 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 250000 | temp_peak_c | 26 | C | gpu1 |
| DEC5-FINAL-SCALING | 250000 | power_peak_w | 23.1 | W | gpu1 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 10808 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 250000 | temp_peak_c | 49 | C | gpu0 |
| DEC5-FINAL-SCALING | 250000 | power_peak_w | 526.6 | W | gpu0 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 250000 | temp_peak_c | 48 | C | gpu1 |
| DEC5-FINAL-SCALING | 250000 | power_peak_w | 432.7 | W | gpu1 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 13250 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 250000 | temp_peak_c | 48 | C | gpu0 |
| DEC5-FINAL-SCALING | 250000 | power_peak_w | 526.6 | W | gpu0 |
| DEC5-FINAL-SCALING | 250000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 250000 | temp_peak_c | 48 | C | gpu1 |
| DEC5-FINAL-SCALING | 250000 | power_peak_w | 352.9 | W | gpu1 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 22082 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 32768 | temp_peak_c | 41 | C | gpu0 |
| DEC5-FINAL-SCALING | 32768 | power_peak_w | 567.0 | W | gpu0 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 32768 | temp_peak_c | 21 | C | gpu1 |
| DEC5-FINAL-SCALING | 32768 | power_peak_w | 21.2 | W | gpu1 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 8308 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 32768 | temp_peak_c | 39 | C | gpu0 |
| DEC5-FINAL-SCALING | 32768 | power_peak_w | 458.4 | W | gpu0 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 32768 | temp_peak_c | 37 | C | gpu1 |
| DEC5-FINAL-SCALING | 32768 | power_peak_w | 254.4 | W | gpu1 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 8694 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 32768 | temp_peak_c | 41 | C | gpu0 |
| DEC5-FINAL-SCALING | 32768 | power_peak_w | 457.2 | W | gpu0 |
| DEC5-FINAL-SCALING | 32768 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 32768 | temp_peak_c | 37 | C | gpu1 |
| DEC5-FINAL-SCALING | 32768 | power_peak_w | 226.9 | W | gpu1 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 27482 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 500000 | temp_peak_c | 53 | C | gpu0 |
| DEC5-FINAL-SCALING | 500000 | power_peak_w | 569.2 | W | gpu0 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 500000 | temp_peak_c | 32 | C | gpu1 |
| DEC5-FINAL-SCALING | 500000 | power_peak_w | 25.1 | W | gpu1 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 13708 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 500000 | temp_peak_c | 50 | C | gpu0 |
| DEC5-FINAL-SCALING | 500000 | power_peak_w | 532.1 | W | gpu0 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 500000 | temp_peak_c | 55 | C | gpu1 |
| DEC5-FINAL-SCALING | 500000 | power_peak_w | 468.4 | W | gpu1 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 18516 | MiB | gpu0 |
| DEC5-FINAL-SCALING | 500000 | temp_peak_c | 52 | C | gpu0 |
| DEC5-FINAL-SCALING | 500000 | power_peak_w | 530.6 | W | gpu0 |
| DEC5-FINAL-SCALING | 500000 | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | 500000 | temp_peak_c | 52 | C | gpu1 |
| DEC5-FINAL-SCALING | 500000 | power_peak_w | 374.6 | W | gpu1 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 21728 | MiB | gpu0 |
| DEC5-FINAL-SCALING | short | temp_peak_c | 37 | C | gpu0 |
| DEC5-FINAL-SCALING | short | power_peak_w | 470.2 | W | gpu0 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | short | temp_peak_c | 20 | C | gpu1 |
| DEC5-FINAL-SCALING | short | power_peak_w | 20.2 | W | gpu1 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 7950 | MiB | gpu0 |
| DEC5-FINAL-SCALING | short | temp_peak_c | 36 | C | gpu0 |
| DEC5-FINAL-SCALING | short | power_peak_w | 396.5 | W | gpu0 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC5-FINAL-SCALING | short | temp_peak_c | 27 | C | gpu1 |
| DEC5-FINAL-SCALING | short | power_peak_w | 115.7 | W | gpu1 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 8014 | MiB | gpu0 |
| DEC5-FINAL-SCALING | short | temp_peak_c | 35 | C | gpu0 |
| DEC5-FINAL-SCALING | short | power_peak_w | 377.9 | W | gpu0 |
| DEC5-FINAL-SCALING | short | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC5-FINAL-SCALING | short | temp_peak_c | 27 | C | gpu1 |
| DEC5-FINAL-SCALING | short | power_peak_w | 113.1 | W | gpu1 |

1M peak VRAM 31,358–31,418 MiB of 32,607 (3.6–3.8% headroom — measured, not guaranteed). Allocation ≠ resident ≠ peak. GPU1 VRAM bandwidth was never measured (documented gap).

Chart: [vram-peak.svg](../charts/vram-peak.svg) (peak-VRAM-by-context
plot; pp-only points tagged per C17). The 1M headline range
(31,358–31,418 MiB of 32,607 MiB) leaves 1,189–1,249 MiB (3.6–3.8%)
headroom — "fits" is measured, not guaranteed: any additional resident
allocation could overflow.

### 8-slot peaks and FC1 saturation

**8-slot peaks and FC1 saturation**
| experiment | metric | value | unit | gpu_scope |
|---|---:|---:|---:|---:|
|  | peak_vram_mib |  | MiB |  |
|  | vram_bandwidth_gpu0 |  | GB/s |  |
|  | mxfp8_vram_utilization_pct | 98.1 | % |  |
|  | mxfp8_coexistence_peak_demand_gib | 147 | GiB |  |
| DEC5-FINAL-SCALING | vram_peak_mib | 21728 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 37 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 470.2 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 20 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 20.2 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 7950 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 36 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 396.5 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 27 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 115.7 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 8014 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 35 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 377.9 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14616 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 27 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 113.1 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 22082 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 41 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 567.0 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 21 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 21.2 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 8308 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 39 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 458.4 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 37 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 254.4 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 8694 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 41 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 457.2 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 37 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 226.9 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 24582 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 51 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 568.0 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 26 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 23.1 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 10808 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 49 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 526.6 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 48 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 432.7 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 13250 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 48 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 526.6 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 48 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 352.9 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 27482 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 53 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 569.2 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 32 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 25.1 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 13708 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 50 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 532.1 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 55 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 468.4 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 18516 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 52 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 530.6 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 52 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 374.6 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 31358 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 55 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 572.2 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 2 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 34 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 25.9 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 19464 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 53 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 535.1 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 60 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 480.2 | W | gpu1 |
| DEC5-FINAL-SCALING | vram_peak_mib | 29002 | MiB | gpu0 |
| DEC5-FINAL-SCALING | temp_peak_c | 54 | C | gpu0 |
| DEC5-FINAL-SCALING | power_peak_w | 547.9 | W | gpu0 |
| DEC5-FINAL-SCALING | vram_peak_mib | 14592 | MiB | gpu1 |
| DEC5-FINAL-SCALING | temp_peak_c | 55 | C | gpu1 |
| DEC5-FINAL-SCALING | power_peak_w | 397.4 | W | gpu1 |
| DEC5-PEAKS | vram_peak_mib | 31402 | MiB | gpu0 |
| DEC5-PEAKS | temp_peak_c | 55 | C | gpu0 |
| DEC5-PEAKS | power_peak_w | 570.8 | W | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 24558 | MiB | gpu0 |
| DEC5-PEAKS | temp_peak_c | 50 | C | gpu0 |
| DEC5-PEAKS | power_peak_w | 563.2 | W | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 22058 | MiB | gpu0 |
| DEC5-PEAKS | temp_peak_c | 40 | C | gpu0 |
| DEC5-PEAKS | power_peak_w | 564.8 | W | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 27470 | MiB | gpu0 |
| DEC5-PEAKS | temp_peak_c | 54 | C | gpu0 |
| DEC5-PEAKS | power_peak_w | 570.5 | W | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 31376 | MiB | gpu0 |
| DEC5-PEAKS | temp_peak_c | 52 | C | gpu0 |
| DEC5-PEAKS | power_peak_w | 560.1 | W | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 24490 | MiB | gpu0 |
| DEC5-PEAKS | temp_peak_c | 42 | C | gpu0 |
| DEC5-PEAKS | power_peak_w | 553.2 | W | gpu0 |
| DEC5-PEAKS | vram_peak_mib | 27446 | MiB | gpu0 |
| DEC5-PEAKS | temp_peak_c | 49 | C | gpu0 |
| DEC5-PEAKS | power_peak_w | 558.8 | W | gpu0 |

DEC7 8-slot peaks 28,894/30,554/30,432 MiB (C27 exact values); DEC8 FC1 VRAM 98.1% utilization (MXFP8 saturation). DEC7-D GPU0 peak 31,704 MiB.

The DEC7 8-slot documented "28.5–30.6 GiB" peak carries MiB-value decimal
looseness; the telemetry CSV exact peaks are 28,894 / 30,554 / 30,432
MiB = 28.2–29.8 GiB (C27 — the documented claim is kept as recorded; the
CSV is cited for exact values). DEC8 FC1 recorded 98.1% VRAM
utilization (MXFP8 saturation). The DEC7-D GPU0 peak of 31,704 MiB is a
telemetry-summary record.

### System RAM demand, swap, and load sizes

**System RAM demand, swap, and MemAvailable floors**
| metric | value | unit | campaign | limitations |
|---|---:|---:|---:|---:|
| mxfp8_vram_utilization_pct | 98.1 | % | DEC8-NEXTGEN | 33.2 GB experts vs 32 GiB card forces PCIe/RAM streaming; near-saturated |
| peak_vram_mib |  | MiB | DEC5-QWEN4 | recorded capacity 32,607 MiB (31.8 GiB); headroom 1,189-1,249 MiB (3.6-3.8% against recorded capacity) - fit is measured, not guaranteed |
| ram_bandwidth_nt_triad |  | GB/s | DEC4-FLASHNEXT | methodology 2 of 3; guard harness script not found on disk |
| ram_bandwidth_read_probe |  | GB/s | DEC4-FLASHNEXT | methodology 1 of 3; never compare across methodologies |
| ram_bandwidth_under_load |  | GB/s | DEC4-FLASHNEXT | methodology 3 of 3 |
| vram_bandwidth_gpu0 |  | GB/s | DEC4-FLASHNEXT | GPU1 VRAM bandwidth NEVER measured (peer probe reports 0) |
| vram_peak_mib | 21728 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 2 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 7950 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14616 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 8014 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14616 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 22082 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 2 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 8308 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 8694 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 24582 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 2 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 10808 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 13250 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 27482 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 2 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 13708 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 18516 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 31358 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 2 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 19464 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 29002 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 14592 | MiB | DEC5-QWEN4 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. |
| vram_peak_mib | 31402 | MiB | DEC5-QWEN4 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. |
| vram_peak_mib | 24558 | MiB | DEC5-QWEN4 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. |
| vram_peak_mib | 22058 | MiB | DEC5-QWEN4 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. |
| vram_peak_mib | 27470 | MiB | DEC5-QWEN4 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. |
| vram_peak_mib | 31376 | MiB | DEC5-QWEN4 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. |
| vram_peak_mib | 24490 | MiB | DEC5-QWEN4 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. |
| vram_peak_mib | 27446 | MiB | DEC5-QWEN4 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. |

ple-io-ram swap storm at 128 GiB (NOT viable; ple-io direct viable); MXFP8 114.6 GiB peak demand vs 13.4 GiB MemAvailable floor → coexistence infeasible. Two cards are two independent 32 GiB budgets.

The DEC8 ple-io-ram swap storm is the decisive RAM verdict: FlashNext
with `--ple-io ram` on the 128 GiB host produced si/so 1.6 GB/s, SwapFree
falling to 1.76/7 GiB, MemAvailable to 8.0 GiB — **NOT viable**; ple-io
direct was viable (C arm: 0 swap, min 27.7 GiB). MXFP8 peak RAM demand
(114.6 GiB) against the separately measured under-load MemAvailable floor
(13.4 GiB) exceeds every guard reading by ~8–9× — coexistence infeasible
at 128 GiB. The E-phase full-load coexistence test was deferred at a
guard WARN (defer-not-abandon), so the insufficiency verdict is a
conservative **partial-load** lower bound.

### Bandwidth probes (RAM / VRAM / PCIe / peer)

**Memory / VRAM / PCIe / peer bandwidth probes**
| metric | value | unit | campaign | workload |
|---|---:|---:|---:|---:|
| pcie_h2d_bandwidth |  | GB/s | DEC4-FLASHNEXT | PCIe host-to-device (engine probe, pcie_frac 0.55) |
| peer_copy_bandwidth |  | GB/s | DEC4-FLASHNEXT | GPU-to-GPU staged copy (2.76 MB blobs) |
| ram_bandwidth_nt_triad |  | GB/s | DEC4-FLASHNEXT | membench-nt 4-thread non-temporal triad |
| ram_bandwidth_read_probe |  | GB/s | DEC4-FLASHNEXT | engine all-core read probe (best-of-8) |
| ram_bandwidth_under_load |  | GB/s | DEC4-FLASHNEXT | engine probe under load |
| vram_bandwidth_gpu0 |  | GB/s | DEC4-FLASHNEXT | GPU0 VRAM bandwidth probe |

RAM non-temporal 81.91–83.13 GB/s (checksum 11.00); under-load 66–70 GB/s; VRAM 1,579–1,585 GB/s; PCIe 27.3–28.4 GB/s; peer staged 24.8–25.1 GB/s. Three RAM methodologies measure different access patterns — never compare across them.

RAM non-temporal probes 81.91–83.13 GB/s (95 probe blocks retained,
checksum 11.00); the under-load RAM band is 66–70 GB/s (M096); GPU VRAM
bandwidth 1,579–1,585 GB/s (M099, engine probe); PCIe probe 27.3–28.4
GB/s; peer staged-copy 24.8–25.1 GB/s (M098).

## Interpretation

- 1M context fits a single 32 GiB card with int8 KV, with thin headroom
  (3.6–3.8%); the decomposition is structured by the hybrid architecture
  (10 full-attention layers, 2 KV heads × 256 head_dim, plus 30 GDN
  linear-attention layers), but the recorded byte totals are authoritative
  — naive constant arithmetic gives 10,240 B/token against the measured
  9,920 (−3.1%); the engine's KV layout detail is not recorded.
- Allocation ≠ usage: the DEC5 batch engine allocates FULL 1M KV slots
  in every batch run regardless of test context (identical kv-slot lines
  in all engine logs) — configured context, tested depth, and KV usage
  are distinct numbers and are never merged.
- The KV int8/fp16 accounting closes exactly at the per-token level
  (22,109 / 12,189 = 1.814 = (2×9,920 + 2,269)/(9,920 + 2,269): the
  quantized K/V portion doubles, the invariant state is constant); the
  per-slot ratio (1.289 = +28.9%, the historical "+128.9%" notation is
  percent-of-baseline — C22) differs from the per-token ratio because
  per-slot allocation carries fixed overhead, and the engine's allocation
  policy is not documented in the artifacts.
- The ~1.1% elastic-backing residual (recorded 11,496 MiB backing at 1M
  vs 11,624 MiB allocated×tokens) is **disclosed, not explained** — the
  engine's per-cell accounting does not close exactly from recorded lines.
- The RAM verdict chain is coherent across eras: the DEC5 ple-io ram-vs-
  direct ABBA family (recovered; zero published evidence at the time) has
  no DEC5-era baseline in the public record, and the DEC8 swap-storm
  verdict (NOT viable at 128 GiB) is the production-relevant end of it.
- Two cards at 32 GiB are two independent budgets; using both for one
  model requires explicit engine-side splitting with the measured PCIe
  costs in case study 1 (see
  [category 14](14-p2p-and-pcie.md)).

## Limitations

- **GPU1 VRAM bandwidth was never measured** (probe reports 0 for the
  peer card) — a documented gap, not an oversight.
- KV precision was never explicitly logged in any run; int8/fp16
  identity rests on directory names + kv-slot byte signatures.
- The three RAM-bandwidth methodologies are not interchangeable; the
  hardware baseline was recorded in only 2 of ~28 DEC5 dirs; the
  membench-nt guard harness script was not found on disk.
- The DEC8 coexistence verdict rests on partial-load measurement (E-phase
  deferred at guard WARN; defer-not-abandon).
- DEC7 `srv_rss` mis-tracked the setsid-detached server PID (0.4 GiB =
  wrapper) — RSS-based memory claims from DEC7 telemetry are suspect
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
  probes), plus Phase 6J recovery records in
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
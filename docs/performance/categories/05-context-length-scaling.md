# 05. Context-length scaling

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

How do prefill, decode, memory, and cache behavior scale with context depth
on this platform — and what discipline separates configured context from
measured context?

## Configuration

- **Platform:** AMD Threadripper PRO 5955WX (16C/32T, Zen 3, single NUMA
  node, no AVX-512); Supermicro M12SWA-TF; AMI BIOS 2.4a (2025-07-17); 128 GB
  DDR4 ECC RDIMM quad-channel (4 × 32 GB — Kingston KSM32RD8/32MFR, all four
  configured at **3200 MT/s** per current system inspection; campaign
  artifacts do not log memory speed); 2× NVIDIA RTX 5090 (32 GiB each, two
  independent budgets — GPU0 MSI, GPU1 PNY); PCIe Gen4 x16 per GPU, **no
  NVLink**. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Non-stock GPU tuning (disclosed):** both RTX 5090 cards run
  owner-configured LACT VRAM overclocking + custom fan curves for reduced
  operating temperatures. Current memory-clock readings are inspection spot
  readings, NOT sustained benchmark clocks; exact overclock offsets must not
  be inferred from them, and historical per-campaign tuning applicability is
  under separate investigation and not retained in artifacts. No
  stock-performance claim is made: every temperature/power/VRAM figure
  reflects the platform **as configured at measurement time**.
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
  No physical hardware changes occurred between benchmark configurations
  (owner-confirmed). All Qwen4 and FlashNext campaigns used the basalt
  engine (owner-confirmed; build stamps retained); the separate December 1
  historical record remains unresolved (C34).
- **Configured vs measured (the discipline of this category):** maximum
  configured context is 1,048,576 (2²⁰); maximum demonstrated context is
  1,000,000 tokens (decimal 10⁶) — these are distinct and never merged.
  Tested depths per campaign: DEC4 — 400-token cold probes and 131,072-
  context bench tables (fixtures were prepared at 8,192 / 32,768 / 131,072 /
  204,800; **the 204,800 set was never used by any experiment**); DEC5 —
  short through 1,000,000, including the 996,223-token reproduction prompt
  (distinct from the exact 10⁶ fixture) and a 262,144 KV-accounting context;
  DEC7 — short≈4K (actual prompt tokens recorded per cell, e.g. 249,839
  @250K, 999,862 @1M), 32,768 / 250,000 / 500,000 / 1,000,000 (B omits
  500K/1M by design) plus a 65,536 concurrency grid; DEC8 — ladders
  short..250K with n=1 1M probes (variance-flagged); FlashNext native
  context is 262,144, so there are **no 1M cells for that family by design**.

## Methodology

The DEC5 batch engine allocated FULL 1M KV slots in **every** batch run
regardless of tested depth — the kv-slot allocation line is identical in all
engine logs. Allocation ≠ usage: this is the reason configured-vs-measured
must stay distinct, and it supports the "RESIDENT backing is elastic"
record (RC1-R24). Cold status is proven per row (serve lines log `0
reused`; validation logs `cached_tokens: 0`); warm rows log reuse % per
request. KV accounting distinguishes **allocated** (session KV at full
context, engine kv-slot totals), **resident** (elastic-backed cells), and
**peak** (observed VRAM ceiling incl. weights/caches) — distinct numbers
that are never interchanged ([limitations.md](../limitations.md) §6.3).
Throughput classes (peak / sustained / per-request / aggregate) are defined
in [methodology.md](../methodology.md) §1.

## Results

### Depth matrix across campaigns

**Context depth → prefill / decode / VRAM (across campaigns)**
| experiment | workload | context | value | sd | unit |
|---|---:|---:|---:|---:|---:|
|  | 1M cold prefill (serve lines) | 1000000 | 11556.6 |  | tok/s |
|  | 1M cold prefill dual peer int8 | 1000000 | 20937.8 |  | tok/s |
|  | 1M peer prompt-split int8 expert-cache 5120+5120 (FAILED split) | 1000000 |  |  | tok/s |
|  | 1M-token retrieval prefill (cold) | 1000000 | 11483.7 |  | tok/s |
|  | CPU expert-pool workers 8/15/23/31 (1M prompt, dual) | 1000000 |  |  | tok/s |
|  | 131K prefill layer-split dual + MTP | 262144 | 27437 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | short | 700.7 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | short | 761.9 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | short | 650.5 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 32768 | 17949.1 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 32768 | 21805.3 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 32768 | 19379.8 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 250000 | 17238.7 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 250000 | 29208.6 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 250000 | 24077.0 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 500000 | 15112.1 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 500000 | 26351.9 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 500000 | 21670.5 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 1000000 | 11556.6 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 1000000 | 20937.8 |  | tok/s |
| DEC5-FINAL-SCALING | prefill (best-of-3 serve lines) | 1000000 | 17171.1 |  | tok/s |
| DEC7-TPM-GRID | conv | short | 608.0 | 113.925 | tok/s |
| DEC7-TPM-GRID | conv | short | 546.9 | 2.05 | tok/s |
| DEC7-TPM-GRID | conv | short | 588.9 | 0.557 | tok/s |
| DEC7-TPM-GRID | conv | short | 689.5 | 2.234 | tok/s |
| DEC7-TPM-GRID | prose | short | 449.1 | 0.839 | tok/s |
| DEC7-TPM-GRID | prose | short | 388.1 | 0.551 | tok/s |
| DEC7-TPM-GRID | prose | short | 423.5 | 0.451 | tok/s |
| DEC7-TPM-GRID | prose | short | 472.8 | 1.05 | tok/s |
| DEC7-TPM-GRID | struct | short | 570.1 | 2.639 | tok/s |
| DEC7-TPM-GRID | struct | short | 509.1 | 0.651 | tok/s |
| DEC7-TPM-GRID | struct | short | 581.9 | 1.735 | tok/s |
| DEC7-TPM-GRID | struct | short | 608.1 | 7.044 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 723.5 | 34.013 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 17860.0 | 7.572 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 509.6 | 39.907 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 23710.0 | 128.877 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 712.8 | 26.202 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 24259.0 | 64.081 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 747.5 | 30.042 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 38114.0 | 90.666 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 480.9 | 9.147 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 17854.0 | 11.24 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 599.8 | 49.416 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 23638.0 | 65.256 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 474.4 | 7.257 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 24179.0 | 79.008 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 504.2 | 12.371 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 38306.0 | 133.095 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 767.8 | 131.713 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 17858.0 | 8.718 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 541.4 | 26.108 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 23754.0 | 72.597 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 779.4 | 40.258 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 24196.0 | 51.176 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 1085.4 | 95.784 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 38248.0 | 77.022 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 538.8 | 39.76 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 17247.0 | 5.859 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 445.4 | 19.903 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 21509.0 | 72.597 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 574.8 | 31.383 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 22078.0 | 57.274 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 591.5 | 11.6 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 33335.0 | 98.504 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 399.0 | 6.772 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 17240.0 | 5.508 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 530.8 | 57.027 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 20983.0 | 1039.585 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 402.3 | 2.8 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 18651.0 | 685.551 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 444.6 | 16.042 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 27117.0 | 732.373 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 648.0 | 37.63 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 17239.0 | 8.083 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 405.4 | 30.87 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 19260.0 | 1060.729 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 655.4 | 18.293 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 19723.0 | 48.336 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 685.8 | 1.9 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 32545.0 | 2399.224 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 447.4 | 24.484 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 15066.0 | 13.892 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 439.2 | 31.662 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 18310.0 | 560.171 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 495.1 | 17.251 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 26813.0 | 947.26 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 334.1 | 6.86 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 15066.0 | 13.229 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 342.5 | 3.503 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 19217.0 | 33.975 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 368.4 | 6.56 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 27157.0 | 125.742 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 527.4 | 14.839 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 15071.0 | 13.229 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 545.1 | 12.162 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 19228.0 | 37.041 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 555.1 | 62.125 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 27186.0 | 138.699 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 284.6 | 35.229 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 11469.0 | 50.846 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 271.0 | 27.317 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 14923.0 | 22.279 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 309.5 | 44.789 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 19412.0 | 23.516 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 222.4 | 4.202 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 11485.0 | 77.371 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 214.3 | 6.159 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 14945.0 | 19.604 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 231.1 | 8.711 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 19439.0 | 27.062 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 263.8 | 10.155 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 11444.0 | 58.412 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 247.9 | 42.074 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 14929.0 | 32.254 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 261.3 | 5.164 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 19449.0 | 21.008 | tok/s |
| DEC7-TPM-P2 | conv | short | 606.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | short | 546.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | short | 591.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | short | 685.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | short | 450.7 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | short | 389.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | short | 424.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | short | 473.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | short | 571.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | short | 510.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | short | 582.5 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | short | 596.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 688.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 17168.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 628.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 23764.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 765.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 24326.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 749.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 38234.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 486.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 17884.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 541.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 23730.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 473.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 24228.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 537.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 38419.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 927.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 17900.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 510.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 23761.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 774.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 24236.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 1218.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 38333.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 535.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 17290.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 436.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 21541.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 501.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 22155.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 582.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 33525.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 399.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 17256.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 581.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 19276.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 395.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 19790.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 437.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 28298.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 597.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 17261.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 433.7 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 19254.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 616.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 19813.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 690.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 28364.0 | 0.0 | tok/s |
| DEC8-1M-PROBES | conv | 1000000 | 134.0 |  | tok/s |
| DEC8-1M-PROBES | conv | 1000000 | 277.3 |  | tok/s |
| DEC8-1M-PROBES | prose | 1000000 | 223.5 |  | tok/s |
| DEC8-1M-PROBES | prose | 1000000 | 230.3 |  | tok/s |
| DEC8-1M-PROBES | struct | 1000000 | 144.6 |  | tok/s |
| DEC8-1M-PROBES | struct | 1000000 | 146.6 |  | tok/s |
| DEC8-FC1-LADDER | conv | short | 692.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | short | 565.9 |  | tok/s |
| DEC8-FC1-LADDER | prose | short | 623.0 |  | tok/s |
| DEC8-FC1-LADDER | prose | short | 483.6 |  | tok/s |
| DEC8-FC1-LADDER | struct | short | 748.8 |  | tok/s |
| DEC8-FC1-LADDER | struct | short | 517.7 |  | tok/s |
| DEC8-FC1-LADDER | conv | 32768 | 690.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 32768 | 540.25 |  | tok/s |
| DEC8-FC1-LADDER | prose | 32768 | 559.45 |  | tok/s |
| DEC8-FC1-LADDER | prose | 32768 | 511.4 |  | tok/s |
| DEC8-FC1-LADDER | struct | 32768 | 606.5 |  | tok/s |
| DEC8-FC1-LADDER | struct | 32768 | 503.2 |  | tok/s |
| DEC8-FC1-LADDER | conv | 250000 | 646.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | 250000 | 322.2 |  | tok/s |
| DEC8-FC1-LADDER | prose | 250000 | 575.6 |  | tok/s |
| DEC8-FC1-LADDER | prose | 250000 | 428.6 |  | tok/s |
| DEC8-FC1-LADDER | struct | 250000 | 584.15 |  | tok/s |
| DEC8-FC1-LADDER | struct | 250000 | 429.1 |  | tok/s |
| DEC8-FC1-LADDER | conv | 1000000 | 429.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 1000000 | 275.0 |  | tok/s |
| DEC8-FC1-LADDER | prose | 1000000 | 477.7 |  | tok/s |
| DEC8-FC1-LADDER | prose | 1000000 | 323.0 |  | tok/s |
| DEC8-FC1-LADDER | struct | 1000000 | 191.7 |  | tok/s |
| DEC8-FC1-LADDER | struct | 1000000 | 151.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 8192 | 692.2 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 641.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 637.6 |  | tok/s |
| DEC8-FC1-LADDER | conv | 8192 | 522.75 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 449.75 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 464.4 |  | tok/s |
| DEC8-FC1-LADDER | prose | 8192 | 611.15 |  | tok/s |
| DEC8-FC1-LADDER | prose | 65536 | 615.2 |  | tok/s |
| DEC8-FC1-LADDER | prose | 131072 | 517.05 |  | tok/s |
| DEC8-FC1-LADDER | prose | 8192 | 462.35 |  | tok/s |
| DEC8-FC1-LADDER | prose | 65536 | 441.5 |  | tok/s |
| DEC8-FC1-LADDER | prose | 131072 | 463.35 |  | tok/s |
| DEC8-FC1-LADDER | struct | 8192 | 714.7 |  | tok/s |
| DEC8-FC1-LADDER | struct | 65536 | 641.85 |  | tok/s |
| DEC8-FC1-LADDER | struct | 131072 | 591.15 |  | tok/s |
| DEC8-FC1-LADDER | struct | 8192 | 529.3 |  | tok/s |
| DEC8-FC1-LADDER | struct | 65536 | 485.55 |  | tok/s |
| DEC8-FC1-LADDER | struct | 131072 | 519.35 |  | tok/s |
| DEC8-FC2-LADDER | conv | short | 186.65 |  | tok/s |
| DEC8-FC2-LADDER | conv | short | 354.7 |  | tok/s |
| DEC8-FC2-LADDER | prose | short | 196.2 |  | tok/s |
| DEC8-FC2-LADDER | prose | short | 314.85 |  | tok/s |
| DEC8-FC2-LADDER | struct | short | 135.7 |  | tok/s |
| DEC8-FC2-LADDER | struct | short | 384.7 |  | tok/s |
| DEC8-FC2-LADDER | conv | 32768 | 232.0 |  | tok/s |
| DEC8-FC2-LADDER | conv | 32768 | 383.25 |  | tok/s |
| DEC8-FC2-LADDER | prose | 32768 | 211.0 |  | tok/s |
| DEC8-FC2-LADDER | prose | 32768 | 284.2 |  | tok/s |
| DEC8-FC2-LADDER | struct | 32768 | 157.6 |  | tok/s |
| DEC8-FC2-LADDER | struct | 32768 | 431.9 |  | tok/s |
| DEC8-FC2-LADDER | conv | 250000 | 215.15 |  | tok/s |
| DEC8-FC2-LADDER | conv | 250000 | 366.1 |  | tok/s |
| DEC8-FC2-LADDER | prose | 250000 | 187.0 |  | tok/s |
| DEC8-FC2-LADDER | prose | 250000 | 300.35 |  | tok/s |
| DEC8-FC2-LADDER | struct | 250000 | 172.6 |  | tok/s |
| DEC8-FC2-LADDER | struct | 250000 | 434.2 |  | tok/s |
| DEC8-FC2-LADDER | conv | 8192 | 226.3 |  | tok/s |
| DEC8-FC2-LADDER | conv | 65536 | 217.25 |  | tok/s |
| DEC8-FC2-LADDER | conv | 131072 | 206.05 |  | tok/s |
| DEC8-FC2-LADDER | conv | 8192 | 415.3 |  | tok/s |
| DEC8-FC2-LADDER | conv | 65536 | 376.85 |  | tok/s |
| DEC8-FC2-LADDER | conv | 131072 | 426.15 |  | tok/s |
| DEC8-FC2-LADDER | prose | 8192 | 203.2 |  | tok/s |
| DEC8-FC2-LADDER | prose | 65536 | 212.6 |  | tok/s |
| DEC8-FC2-LADDER | prose | 131072 | 185.6 |  | tok/s |
| DEC8-FC2-LADDER | prose | 8192 | 312.4 |  | tok/s |
| DEC8-FC2-LADDER | prose | 65536 | 357.95 |  | tok/s |
| DEC8-FC2-LADDER | prose | 131072 | 320.8 |  | tok/s |
| DEC8-FC2-LADDER | struct | 8192 | 192.9 |  | tok/s |
| DEC8-FC2-LADDER | struct | 65536 | 175.95 |  | tok/s |
| DEC8-FC2-LADDER | struct | 131072 | 151.7 |  | tok/s |
| DEC8-FC2-LADDER | struct | 8192 | 441.75 |  | tok/s |
| DEC8-FC2-LADDER | struct | 65536 | 373.3 |  | tok/s |
| DEC8-FC2-LADDER | struct | 131072 | 454.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 622.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 632.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 713.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | short | 529.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | short | 529.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | short | 546.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | short | 582.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | short | 470.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | short | 661.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | short | 635.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | short | 671.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | short | 310.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 549.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 541.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 677.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 32768 | 540.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 32768 | 525.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 32768 | 524.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 32768 | 540.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 32768 | 472.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 32768 | 522.45 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 32768 | 597.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 32768 | 553.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 32768 | 457.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 463.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 473.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 578.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 250000 | 164.3 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 250000 | 387.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 250000 | 417.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 250000 | 486.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 250000 | 116.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 250000 | 426.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 250000 | 599.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 250000 | 715.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 250000 | 473.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 250.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 511.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 291.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 1000000 | 212.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 1000000 | 379.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 1000000 | 311.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 1000000 | 137.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 1000000 | 21.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 1000000 | 21.7 |  | tok/s |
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
| DEC8-Q4OPT-LADDERS | prose | 8192 | 501.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 443.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 386.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 8192 | 521.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 486.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 493.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 8192 | 590.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 555.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 548.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 8192 | 490.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 450.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 410.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 613.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 513.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 559.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 618.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 496.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 519.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 709.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 608.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 591.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 527.45 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 489.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 491.85 |  | tok/s |

Configured ≠ measured: DEC5 allocates full 1M KV slots in every batch run regardless of tested depth; FlashNext native context is 262,144 (no 1M cells); the 204,800 fixture set was never used.

Charts: [decode-context.svg](../charts/decode-context.svg) (decode tok/s by
context depth × GPU config, three workload panels);
[cold-prefill.svg](../charts/cold-prefill.svg) (cold-prefill seconds by
depth × config); [vram-peak.svg](../charts/vram-peak.svg) (peak VRAM vs the
recorded 32,607 MiB capacity line; headroom at 1M).

### KV accounting, allocation, and prefix plans

**KV accounting, allocation, and prefix plans**
| metric | value | unit | context | source |
|---|---:|---:|---:|---:|
| kv_bytes_per_token | 12189 | B/token | 1048576 | DEC5/qwen4-peer-million-20261205-034820/int8-2048/logs/engine.log |
| kv_bytes_per_token | 22109 | B/token | 1048576 | DEC5/qwen4-peer-million-20261205-034820/fp16-2048/logs/engine.log |
| kv_slot_bytes_per_slot | 138014208 | B | 262144 | DEC5/qwen4-kv-20261205-022858/run-1-int8/logs/engine.log |
| kv_slot_bytes_per_slot | 177860096 | B | 262144 | DEC5/qwen4-kv-20261205-022858/run-2-fp16/logs/engine.log |

int8 12,189 B/token (12.19 KB); engine allocation at configured 1,048,576 = 12,781,219,328 B; fp16 22,109 B/token; per-token ratio 1.814. Allocation ≠ usage ≠ resident (elastic backing ~1.1% residual disclosed, not explained).

### Cache ladder — cold vs warm, reuse

**Cache ladder — cold vs warm (TTFT + reuse)**
| experiment | workload | metric | value | unit |
|---|---:|---:|---:|---:|
|  | warm prefix-cache hit at 1M | ttft_seconds | 0.226 | s |
|  | cold vs warm TTFT at 1M | ttft_ratio_cold_warm | 388 | x |
|  | q4opt W2 TTFT 128k conv, config C | q4opt_ttft_128k_c_s | 3.914 | s |
|  | q4opt W2 TTFT 250k conv, config C | q4opt_ttft_250k_c_s | 7.778 | s |
|  | q4opt 1M TTFT, config C (best of set) | q4opt_1m_ttft_c_s | 42.6 | s |
|  | q4opt short-prompt TTFT regression, config C | q4opt_short_ttft_tradeoff_s | 1.23 | s |
|  | FC2 FlashNext dual TTFT 250k conv | flashnext_dual_ttft_250k_s | 16.77 | s |
|  | 1M TTFT, config A (0.6.2-dev + RadixArk NVFP4) | ttft_1m_a_s | 88.237 | s |
|  | 1M TTFT, config C (v0.7.1 + RadixArk NVFP4) | ttft_1m_c_s | 69.22 | s |
|  | 1M TTFT, config D (v0.7.1 + official pack) | ttft_1m_d_s | 53.468 | s |
|  | post-1M-context TTFT tail on the NEXT request (v0.7.1, C/D) | ttft_tail_after_1m_s | 5.55 | s |
| DEC7-TPM-GRID | conv | ttft_s | 14.698 | s |
| DEC7-TPM-GRID | conv | ttft_s | 1.923 | s |
| DEC7-TPM-GRID | conv | ttft_s | 33.419 | s |
| DEC7-TPM-GRID | conv | ttft_s | 0.91 | s |
| DEC7-TPM-GRID | prose | ttft_s | 88.347 | s |
| DEC7-TPM-GRID | prose | ttft_s | 14.837 | s |
| DEC7-TPM-GRID | prose | ttft_s | 2.183 | s |
| DEC7-TPM-GRID | prose | ttft_s | 36.987 | s |
| DEC7-TPM-GRID | prose | ttft_s | 2.384 | s |
| DEC7-TPM-GRID | struct | ttft_s | 94.697 | s |
| DEC7-TPM-GRID | struct | ttft_s | 15.072 | s |
| DEC7-TPM-GRID | struct | ttft_s | 2.191 | s |
| DEC7-TPM-GRID | struct | ttft_s | 36.812 | s |
| DEC7-TPM-GRID | struct | ttft_s | 0.373 | s |
| DEC7-TPM-P2 | conv | ttft_s | 14.669 | s |
| DEC7-TPM-P2 | conv | ttft_s | 2.019 | s |
| DEC7-TPM-P2 | conv | ttft_s | 1.16 | s |
| DEC7-TPM-P2 | prose | ttft_s | 14.853 | s |
| DEC7-TPM-P2 | prose | ttft_s | 2.199 | s |
| DEC7-TPM-P2 | prose | ttft_s | 2.377 | s |
| DEC7-TPM-P2 | struct | ttft_s | 15.08 | s |
| DEC7-TPM-P2 | struct | ttft_s | 2.02 | s |
| DEC7-TPM-P2 | struct | ttft_s | 0.368 | s |
| DEC7-TPM-GRID | conv | ttft_s | 12.568 | s |
| DEC7-TPM-GRID | conv | ttft_s | 2.107 | s |
| DEC7-TPM-GRID | conv | ttft_s | 0.709 | s |
| DEC7-TPM-GRID | prose | ttft_s | 13.859 | s |
| DEC7-TPM-GRID | prose | ttft_s | 2.932 | s |
| DEC7-TPM-GRID | prose | ttft_s | 2.701 | s |
| DEC7-TPM-GRID | struct | ttft_s | 13.611 | s |
| DEC7-TPM-GRID | struct | ttft_s | 1.74 | s |
| DEC7-TPM-GRID | struct | ttft_s | 0.413 | s |
| DEC7-TPM-P2 | conv | ttft_s | 12.69 | s |
| DEC7-TPM-P2 | conv | ttft_s | 1.711 | s |
| DEC7-TPM-P2 | conv | ttft_s | 1.179 | s |
| DEC7-TPM-P2 | prose | ttft_s | 14.899 | s |
| DEC7-TPM-P2 | prose | ttft_s | 2.88 | s |
| DEC7-TPM-P2 | prose | ttft_s | 2.697 | s |
| DEC7-TPM-P2 | struct | ttft_s | 13.546 | s |
| DEC7-TPM-P2 | struct | ttft_s | 1.778 | s |
| DEC7-TPM-P2 | struct | ttft_s | 0.41 | s |
| DEC7-TPM-GRID | conv | ttft_s | 11.531 | s |
| DEC7-TPM-GRID | conv | ttft_s | 1.44 | s |
| DEC7-TPM-GRID | conv | ttft_s | 27.557 | s |
| DEC7-TPM-GRID | conv | ttft_s | 6.991 | s |
| DEC7-TPM-GRID | prose | ttft_s | 73.754 | s |
| DEC7-TPM-GRID | prose | ttft_s | 13.832 | s |
| DEC7-TPM-GRID | prose | ttft_s | 1.702 | s |
| DEC7-TPM-GRID | prose | ttft_s | 28.039 | s |
| DEC7-TPM-GRID | prose | ttft_s | 2.503 | s |
| DEC7-TPM-GRID | struct | ttft_s | 74.269 | s |
| DEC7-TPM-GRID | struct | ttft_s | 13.227 | s |
| DEC7-TPM-GRID | struct | ttft_s | 1.686 | s |
| DEC7-TPM-GRID | struct | ttft_s | 28.38 | s |
| DEC7-TPM-GRID | struct | ttft_s | 0.373 | s |
| DEC7-TPM-P2 | conv | ttft_s | 11.517 | s |
| DEC7-TPM-P2 | conv | ttft_s | 1.425 | s |
| DEC7-TPM-P2 | conv | ttft_s | 1.138 | s |
| DEC7-TPM-P2 | prose | ttft_s | 12.976 | s |
| DEC7-TPM-P2 | prose | ttft_s | 1.634 | s |
| DEC7-TPM-P2 | prose | ttft_s | 2.505 | s |
| DEC7-TPM-P2 | struct | ttft_s | 13.188 | s |
| DEC7-TPM-P2 | struct | ttft_s | 1.708 | s |
| DEC7-TPM-P2 | struct | ttft_s | 0.42 | s |
| DEC7-TPM-GRID | conv | ttft_s | 7.663 | s |
| DEC7-TPM-GRID | conv | ttft_s | 0.961 | s |
| DEC7-TPM-GRID | conv | ttft_s | 18.863 | s |
| DEC7-TPM-GRID | conv | ttft_s | 6.623 | s |
| DEC7-TPM-GRID | prose | ttft_s | 55.448 | s |
| DEC7-TPM-GRID | prose | ttft_s | 9.589 | s |
| DEC7-TPM-GRID | prose | ttft_s | 1.138 | s |
| DEC7-TPM-GRID | prose | ttft_s | 20.335 | s |
| DEC7-TPM-GRID | prose | ttft_s | 1.213 | s |
| DEC7-TPM-GRID | struct | ttft_s | 55.969 | s |
| DEC7-TPM-GRID | struct | ttft_s | 8.239 | s |
| DEC7-TPM-GRID | struct | ttft_s | 0.999 | s |
| DEC7-TPM-GRID | struct | ttft_s | 20.725 | s |
| DEC7-TPM-GRID | struct | ttft_s | 0.329 | s |
| DEC7-TPM-P2 | conv | ttft_s | 7.641 | s |
| DEC7-TPM-P2 | conv | ttft_s | 0.939 | s |
| DEC7-TPM-P2 | conv | ttft_s | 1.077 | s |
| DEC7-TPM-P2 | prose | ttft_s | 9.437 | s |
| DEC7-TPM-P2 | prose | ttft_s | 1.036 | s |
| DEC7-TPM-P2 | prose | ttft_s | 1.21 | s |
| DEC7-TPM-P2 | struct | ttft_s | 9.223 | s |
| DEC7-TPM-P2 | struct | ttft_s | 0.944 | s |
| DEC7-TPM-P2 | struct | ttft_s | 0.374 | s |
| DEC7-CONC | 32k | ttft_s | 2.05 | s |
| DEC7-CONC | 32k | ttft_s | 4.07 | s |
| DEC7-CONC | 32k | ttft_s | 13.39 | s |
| DEC7-CONC | 32k | ttft_s | 25.51 | s |
| DEC7-CONC | 64k | ttft_s | 3.76 | s |
| DEC7-CONC | 64k | ttft_s | 7.43 | s |
| DEC7-CONC | 64k | ttft_s | 23.83 | s |
| DEC7-CONC | 64k | ttft_s | 46.92 | s |
| DEC7-CONC | short | ttft_s | 0.3 | s |
| DEC7-CONC | short | ttft_s | 0.5 | s |
| DEC7-CONC | short | ttft_s | 1.3 | s |
| DEC7-CONC | short | ttft_s | 2.81 | s |
| DEC7-CONC | 32k | ttft_s | 1.71 | s |
| DEC7-CONC | 32k | ttft_s | 3.32 | s |
| DEC7-CONC | 32k | ttft_s | 10.38 | s |
| DEC7-CONC | 32k | ttft_s | 20.47 | s |
| DEC7-CONC | 64k | ttft_s | 3.21 | s |
| DEC7-CONC | 64k | ttft_s | 6.28 | s |
| DEC7-CONC | 64k | ttft_s | 20.73 | s |
| DEC7-CONC | 64k | ttft_s | 38.91 | s |
| DEC7-CONC | short | ttft_s | 0.3 | s |
| DEC7-CONC | short | ttft_s | 0.38 | s |
| DEC7-CONC | short | ttft_s | 1.32 | s |
| DEC7-CONC | short | ttft_s | 2.77 | s |
| DEC7-CONC | 32k | ttft_s | 1.55 | s |
| DEC7-CONC | 32k | ttft_s | 3.11 | s |
| DEC7-CONC | 32k | ttft_s | 9.83 | s |
| DEC7-CONC | 32k | ttft_s | 19.19 | s |
| DEC7-CONC | 64k | ttft_s | 3.04 | s |
| DEC7-CONC | 64k | ttft_s | 6.03 | s |
| DEC7-CONC | 64k | ttft_s | 19.13 | s |
| DEC7-CONC | 64k | ttft_s | 37.96 | s |
| DEC7-CONC | short | ttft_s | 0.49 | s |
| DEC7-CONC | short | ttft_s | 0.43 | s |
| DEC7-CONC | short | ttft_s | 1.09 | s |
| DEC7-CONC | short | ttft_s | 2.62 | s |
| DEC7-CONC | 32k | ttft_s | 1.62 | s |
| DEC7-CONC | 32k | ttft_s | 3.12 | s |
| DEC7-CONC | 32k | ttft_s | 6.15 | s |
| DEC7-CONC | 32k | ttft_s | 12.77 | s |
| DEC7-CONC | 64k | ttft_s | 3.05 | s |
| DEC7-CONC | 64k | ttft_s | 6.03 | s |
| DEC7-CONC | 64k | ttft_s | 12.64 | s |
| DEC7-CONC | 64k | ttft_s | 25.93 | s |
| DEC7-CONC | short | ttft_s | 0.51 | s |
| DEC7-CONC | short | ttft_s | 0.46 | s |
| DEC7-CONC | short | ttft_s | 0.7 | s |
| DEC7-CONC | short | ttft_s | 1.3 | s |
| DEC7-CONC | 32k | ttft_s | 1.07 | s |
| DEC7-CONC | 32k | ttft_s | 2.03 | s |
| DEC7-CONC | 32k | ttft_s | 6.41 | s |
| DEC7-CONC | 32k | ttft_s | 12.79 | s |
| DEC7-CONC | 64k | ttft_s | 2.04 | s |
| DEC7-CONC | 64k | ttft_s | 3.95 | s |
| DEC7-CONC | 64k | ttft_s | 12.53 | s |
| DEC7-CONC | 64k | ttft_s | 24.4 | s |
| DEC7-CONC | short | ttft_s | 0.42 | s |
| DEC7-CONC | short | ttft_s | 0.28 | s |
| DEC7-CONC | short | ttft_s | 0.92 | s |
| DEC7-CONC | short | ttft_s | 2.16 | s |
| DEC7-CONC | 32k | ttft_s | 1.08 | s |
| DEC7-CONC | 32k | ttft_s | 2.02 | s |
| DEC7-CONC | 32k | ttft_s | 3.92 | s |
| DEC7-CONC | 32k | ttft_s | 8.28 | s |
| DEC7-CONC | 64k | ttft_s | 2.03 | s |
| DEC7-CONC | 64k | ttft_s | 3.96 | s |
| DEC7-CONC | 64k | ttft_s | 8.64 | s |
| DEC7-CONC | 64k | ttft_s | 18.11 | s |
| DEC7-CONC | short | ttft_s | 0.4 | s |
| DEC7-CONC | short | ttft_s | 0.28 | s |
| DEC7-CONC | short | ttft_s | 0.54 | s |
| DEC7-CONC | short | ttft_s | 0.84 | s |
| DEC7-CACHE | session | cold_ttft_s | 2.5037 | s |
| DEC7-CACHE | session | warm_ttft_s | 0.1229 | s |
| DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-CACHE | session | ttft_reduction_pct | 95.1 | % |
| DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-CACHE | concurrent_cached | ttft_s | 13.4753 | s |
| DEC7-CACHE | concurrent_cached | reuse_pct | 0.0 | % |
| DEC7-CACHE | session | cold_ttft_s | 1.5373 | s |
| DEC7-CACHE | session | warm_ttft_s | 0.1626 | s |
| DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-CACHE | session | ttft_reduction_pct | 89.4 | % |
| DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-CACHE | concurrent_cached | ttft_s | 9.795 | s |
| DEC7-CACHE | concurrent_cached | reuse_pct | 0.0 | % |
| DEC7-CACHE | session | cold_ttft_s | 7.8269 | s |
| DEC7-CACHE | session | warm_ttft_s | 0.1154 | s |
| DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-CACHE | session | ttft_reduction_pct | 98.5 | % |
| DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-CACHE | concurrent_cached | ttft_s | 8.0031 | s |
| DEC7-CACHE | concurrent_cached | reuse_pct | 0.0 | % |
| DEC7-CACHE | session | cold_ttft_s | 6.919 | s |
| DEC7-CACHE | session | warm_ttft_s | 0.1247 | s |
| DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-CACHE | session | ttft_reduction_pct | 98.2 | % |
| DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-CACHE | concurrent_cached | ttft_s | 4.406 | s |
| DEC7-CACHE | concurrent_cached | reuse_pct | 49.955 | % |
| DEC7-TTFT-PROBE | post-1M TTFT tail probe | ttft_probe_delay_s | -0.01 | s |
| DEC7-TTFT-PROBE | post-1M TTFT tail probe | ttft_probe_delay_s | -0.05 | s |
| DEC7-TTFT-PROBE | post-1M TTFT tail probe | ttft_probe_delay_s | 5.5 | s |
| DEC7-TTFT-PROBE | post-1M TTFT tail probe | ttft_probe_delay_s | 5.6 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 0.5275 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 0.2365 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 0.3795 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 0.473 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 0.347 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 0.4645 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 1.048 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 0.999 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 1.066 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 1.9185 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 1.896 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 1.9605 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 3.794 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 3.789 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 3.8345 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 7.6965 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 9.1025 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 8.772 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 1.048 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 0.665 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 0.5895 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 0.694 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 0.5665 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 0.7195 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 1.816 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 1.7525 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 1.8235 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 3.062 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 3.091 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 3.1245 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 5.886 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 5.9025 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 5.9815 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 11.0775 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 11.311 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 11.2935 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 2.5575 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 2.351 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 2.35 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 2.457 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 2.406 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 2.2605 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 3.4245 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 3.4405 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 3.3705 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 7.0115 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 7.3525 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 7.8045 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 13.458 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 13.166 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 13.7975 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 24.9475 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 24.56 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 24.5635 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 1.722 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 1.5975 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 1.5715 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 2.2755 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 2.11 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 2.151 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 3.095 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 3.099 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 3.1565 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 5.785 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 6.08 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 6.189 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 10.617 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 9.62 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 10.279 | s |
| DEC8-FC2-LADDER | conv | ttft_s | 16.77 | s |
| DEC8-FC2-LADDER | struct | ttft_s | 14.5965 | s |
| DEC8-FC2-LADDER | prose | ttft_s | 18.457 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 0.6735 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.3885 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.4775 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 0.6165 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.5325 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.6245 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 1.671 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 1.6435 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 1.707 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 3.1495 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 3.0555 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 3.2035 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 6.173 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 6.1625 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 6.4 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 12.7305 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 13.549 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 13.0165 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 1.325 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.3585 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.4815 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 0.601 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.5215 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.598 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 1.6645 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 1.5995 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 1.676 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 3.0455 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 2.951 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 3.0795 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 6.062 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 5.9625 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 6.0775 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 11.7585 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 12.411 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 12.41 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 1.2275 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.2705 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.3635 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 0.4445 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.3525 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.4245 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 1.093 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 1.0075 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 1.0925 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 2.0315 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 1.9215 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 1.997 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 3.9135 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 3.8145 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 3.904 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 7.7775 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 7.7455 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 8.541 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 0.9845 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.681 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.727 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 0.861 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 0.635 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 0.707 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 1.758 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 1.6515 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 1.8225 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 3.051 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 3.084 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 3.0905 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 5.8315 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 5.8805 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 5.985 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 11.3395 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 12.429 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 11.4785 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 41.848 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 57.719 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 58.147 | s |
| DEC8-FC1-LADDER | conv | ttft_s | 55.075 | s |
| DEC8-FC1-LADDER | struct | ttft_s | 108.214 | s |
| DEC8-FC1-LADDER | prose | ttft_s | 109.592 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 70.242 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 74.691 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 74.883 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 42.627 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 52.534 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 59.04 | s |
| DEC8-Q4OPT-LADDERS | conv | ttft_s | 55.919 | s |
| DEC8-Q4OPT-LADDERS | struct | ttft_s | 106.651 | s |
| DEC8-Q4OPT-LADDERS | prose | ttft_s | 109.238 | s |
| DEC8-1M-PROBES | conv | ttft_s | 71.988 | s |
| DEC8-1M-PROBES | struct | ttft_s | 74.247 | s |
| DEC8-1M-PROBES | prose | ttft_s | 75.382 | s |
| DEC8-1M-PROBES | conv | ttft_s | 54.37 | s |
| DEC8-1M-PROBES | struct | ttft_s | 58.921 | s |
| DEC8-1M-PROBES | prose | ttft_s | 59.607 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.1807 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.2608 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4364 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.495 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 1.461 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 0.9984 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.9934 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 2.9427 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.5962 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 5.8056 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4157 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.5814 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 1.082 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.7944 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.5806 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 11.9035 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 1.0101 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 1.2429 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 1.9003 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 3.1561 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.5427 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 8.058 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 16.6841 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 43.0124 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4273 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.7157 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 1.1414 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 2.3144 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.1277 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 6.1542 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 12.2143 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 38.8662 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.2769 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4252 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.6886 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.649 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.1945 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 6.2049 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.63 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4155 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.628 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.5831 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.101 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 5.6152 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.8598 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.2877 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4804 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.0397 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.9826 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.9543 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.3342 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.5622 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.8456 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.726 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.5577 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 7.1881 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.5023 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4454 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.5554 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.6796 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 2.1284 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.6468 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 3.2194 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 4.7207 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 6.271 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 19.4954 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.4046 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.2805 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.7537 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 0.9483 | s |
| DEC8-CONC-GRIDS | short | ttft_s | 2.1921 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 1.1323 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 2.0889 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 4.973 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 6.23 | s |
| DEC8-CONC-GRIDS | 32k | ttft_s | 12.6121 | s |
| DEC8-CACHE | cache cold q4opt-q1/a | cold_reuse_pct | 0.0 | % |
| DEC8-CACHE | cache cold q4opt-q1/a | cold_ttft_s | 1.4637 | s |
| DEC8-CACHE | cache warm q4opt-q1/a | warm_reuse_pct | 0.0 | % |
| DEC8-CACHE | cache warm q4opt-q1/a | warm_ttft_s | 1.5218 | s |
| DEC8-CACHE | cache cold q4opt-q1/b | cold_reuse_pct | 0.0 | % |
| DEC8-CACHE | cache cold q4opt-q1/b | cold_ttft_s | 1.4149 | s |
| DEC8-CACHE | cache warm q4opt-q1/b | warm_reuse_pct | 99.92 | % |
| DEC8-CACHE | cache warm q4opt-q1/b | warm_ttft_s | 0.123 | s |
| DEC8-CACHE | cache cold q4opt-q2/c | cold_reuse_pct | 0.0 | % |
| DEC8-CACHE | cache cold q4opt-q2/c | cold_ttft_s | 0.8765 | s |
| DEC8-CACHE | cache warm q4opt-q2/c | warm_reuse_pct | 99.92 | % |
| DEC8-CACHE | cache warm q4opt-q2/c | warm_ttft_s | 0.1323 | s |
| DEC8-CACHE | cache cold w1/a | cold_reuse_pct | 0.0 | % |
| DEC8-CACHE | cache cold w1/a | cold_ttft_s | 1.9195 | s |
| DEC8-CACHE | cache warm w1/a | warm_reuse_pct | 0.0 | % |
| DEC8-CACHE | cache warm w1/a | warm_ttft_s | 1.558 | s |
| DEC8-CACHE | cache cold w1/b | cold_reuse_pct | 0.0 | % |
| DEC8-CACHE | cache cold w1/b | cold_ttft_s | 1.4412 | s |
| DEC8-CACHE | cache warm w1/b | warm_reuse_pct | 99.92 | % |
| DEC8-CACHE | cache warm w1/b | warm_ttft_s | 0.1181 | s |

Cold 1M 87.744 s (0.000% reuse) vs warm 0.226 s (99.919%) ≈ 388× TTFT reduction (C6 corrected from ≈390×; C11: warm 0.226 s is ~813 fresh tokens, NOT a 1M prefill). Warm-path t/s is a cache artifact.

Chart: [cold-warm-ttft.svg](../charts/cold-warm-ttft.svg) (cold vs warm
prefill seconds on a labeled log scale, reuse % annotations, and the
cache-artifact rule on the chart face).

## Interpretation

- Prefill rate decays with depth (DEC5 single-int8 serve lines): ≈16.8–17.9k
  tok/s at 32,768 down to ≈11.54–11.56k at 1,000,000; dual 1M prefill
  20,860–20,938 tok/s (1.81–1.82× single). Decode behaves differently by
  workload class: struct decode does NOT degrade with depth on this
  hybrid-attention architecture (GDN linear-attention layers) — the DFlash2
  struct series runs 338 (short) → 545 (1M); conv 241 / prose 215 at 1M.
- Peak VRAM at 1M: **31,358–31,418 MiB of 32,607 MiB** recorded capacity;
  headroom 1,189–1,249 MiB (3.6–3.8%) — "fits" is measured, not guaranteed;
  any additional resident allocation could overflow (C1; RC1-R23/R24).
- KV accounting (published figures): int8 KV **12,189 B/token** (12.19 KB) =
  12.19 GB (11.35 GiB) per 10⁶ tokens; engine allocation at the configured
  1,048,576 context = **12,781,219,328 B** (11.90 GiB). The per-token
  fp16:int8 ratio is exactly **1.814** = (2×9,920 + 2,269)/(9,920 + 2,269) —
  the quantized K/V portion doubles, the invariant state is constant.
  Per-slot at 262,144: int8 138,014,208 B vs fp16 177,860,096 B — fp16 is
  **128.9% of** the int8 per-slot figure, a **+28.9% per-slot increase**
  (the historical "+128.9%" notation is percent-of-baseline; C22). The
  naive constant arithmetic (10,240 B/token) misses the measured 9,920 by
  −3.1% — the engine's KV layout is not recorded, so the recorded byte
  totals are authoritative.
- Cache behavior at 1M (DEC5): cold 87.744 s (0.000% reuse) vs warm 0.226 s
  (99.919% reuse) = ≈388× TTFT reduction (C6 corrected the study's early
  ≈390×); the warm 0.226 s is engine processing of the ~813 fresh tokens
  after the prefix hit — NOT a prefill of 1M tokens (C11). Recovered
  DEC7/DEC8 cache rows add the contention edge: DEC7 concurrent-session
  thrash (config A 21.4 t/s at 0% reuse vs D 61.1 t/s at 49.955% reuse) and
  DEC8 W1 continuation reuse (A 0% vs B 99.9%) — cache behavior under
  concurrency is workload- and config-dependent, and cache contention under
  concurrency is a real production concern.
- Quality at depth is **retrieval only**: 3 embedded codes recovered at
  128K/500K/1M (temperature 0, `cached_tokens: 0`, n=9 deterministic
  samples). **No million-token reasoning evaluation exists** — this is the
  publication's named biggest credibility gap (limitations §1.1). Do not
  read depth results as reasoning claims.

## Limitations

- **Configured ≠ measured:** the DEC5 batch engine allocated 1M KV slots in
  every batch run regardless of tested depth; FlashNext native context is
  262,144 — no 1M cells exist for that family by design; the 204,800-token
  fixture set was prepared but never used.
- 1M-context inputs are synthetic fixtures (opaque token-ID fixtures;
  generated filler records). Natural-text 1M behavior (KV locality,
  attention-sparsity effects on real corpora) is untested (limitations
  §2.15).
- Backed-KV residual: the recorded elastic backing at 1M runs ~1.1% below
  allocated×tokens; disclosed, not explained (limitations §2.16; C3).
- Cross-ladder divergence travels with any depth claim: the final-scaling
  int8 and long-decode DFlash2 series disagree 10–23% at 250K/500K
  (cause not recorded); do not splice ladders (findings F2; limitations
  §3.16).
- DEC7-B omitted 500K/1M cells by design; DEC8 1M probes are n=1
  (variance-flagged) — keep the n=1-probe and 3-rep-confirmation scopes
  attached (D-6I-3).
- KV precision was never explicitly logged in any run; int8/fp16 identity
  rests on directory names + kv-slot byte signatures (limitations §2.2).
- Retrieval at depth is needle retrieval (n=3 codes × 3 depths × 1 run, no
  absent-needle controls, no variance) — it does not measure million-token
  reasoning ([methodology.md](../methodology.md) §7).
- The 996,223-vs-exact-10⁶ prompt distinction must travel with 1M figures
  (RC1-R21 used the 996,223-token prompt; RC1-R05 the exact 10⁶ fixture).
- Campaign-era tuning applicability is unverified (owner-reported LACT VRAM
  overclock + fan curves; exact settings under separate investigation) —
  thermal/VRAM/power figures reflect the platform as configured, not stock
  behavior.

## Evidence

- Evidence records: RC1-R21/R23/R24 (1M context, KV accounting, VRAM),
  RC1-R17 (cache ladder), RC1-R03/R04 + RC1-R05…R12 (ladders),
  CMP7-001…016 (DEC7), NGC-001…026 (DEC8), plus Phase 6J recovery records
  (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Case study: [one-million-token context on a single GPU](../case-studies/one-million-context-single-gpu.md)
  (memory accounting, cold-prefill speed, retrieval quality; decision
  record 003). Related categories:
  [02 decode](02-decode-throughput.md) ·
  [03 prefill](03-prefill-throughput.md) ·
  [10 VRAM and system memory](10-vram-and-system-memory.md).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/telemetry-summaries.csv`](../data/telemetry-summaries.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).
- Historical references (pre-basalt eras, separate table):
  [`../data/historical-references.csv`](../data/historical-references.csv)
  — NInfer-era context depths (7,680; 260,096-prompt tables) are attributed
  references from doc tables (raw report dirs absent), NOT controlled
  comparisons; the December 1 record's engine/model attribution is
  unresolved (C34).

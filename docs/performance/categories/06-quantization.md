# 06. Quantization

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

How do expert-format, dense-projection, KV-precision, and pack-calibration
choices affect throughput, draft acceptance, and memory footprint on this
platform — and which alternatives were rejected, with what recorded
mechanism?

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
- **Packs compared:** Qwen4-35B-A3B NVFP4 family — RadixArk calibrated
  `d8766aa8` (ModelOpt-calibrated expert scales), standard `40f7b2c0`
  (provenance gap), DQ8 `48994d84` (dense Q8_0), updated `f4730222`;
  official engine-author packs (DEC7-D FP8-HC / int8-dense / IQ4_NL
  `82d6bdee`; DEC8 NVFP4 `09bc931b`; DEC8 MXFP8 `70435cde`, single-GPU-only
  by design). KV: `--kv int8|fp16` (the engine quantizes at runtime; the
  source checkpoint KV is unquantized) plus the DEC8 `--kv nvfp4` subtest.
- **Terminology (used consistently):** NVFP4 = expert-weight format;
  DQ6/DQ8 = dense-projection precision (experts stay NVFP4 in both);
  "calibrated" = ModelOpt-calibrated expert scales; "standard" = the
  unrecorded-provenance pack. Full definitions and pack provenance:
  [hardware-and-software.md](../hardware-and-software.md).

## Methodology

Three ABBA ×2 comparisons anchor the DEC5 track: the calibration study
deliberately spans the recorded 02:04 model-file boundary (that IS the
comparison); DQ6-vs-DQ8 and KV int8-vs-fp16 are interleaved ABBA families
([methodology.md](../methodology.md) §2). DEC7-D-vs-C isolates the pack
delta at fixed engine (v0.7.1). DEC8 MXFP8 figures come from **distinct
comparison contexts** (the FC1 mean-decode comparison and the q4opt
250K-conversational comparison); they are labeled per figure and NEVER
combined into one delta (limitations §3.11). Acceptance shifts are
distribution-change signals, not quality scores; accuracy separation
between quantization variants is not established at n=1/cell (findings F7;
limitations §1.2). The flash-next accuracy column is triple-confounded
(engine build + topology + drafter all differ) and invalid for
quantization claims.

## Results

### Three ABBA comparisons (DEC5)

**Three ABBA quantization/KV comparisons**
_No rows matched this query in the canonical dataset._

Calibration (calibrated NVFP4 expert scales), DQ8, and KV int8-vs-fp16 — ABBA ×2. Acceptance shifts are distribution-change signals, not quality scores (this is not a quantization accuracy study).

### MXFP8 rejection bundle (DEC8)

**MXFP8 rejection bundle**
| metric | value | unit | workload | source |
|---|---:|---:|---:|---:|
| fc1_mxfp8_avg_gpu_power_w | 471.4 | W | FC1 B-stream (MXFP8) average GPU power (GPU1) | 18 section 7 |
| mxfp8_250k_conv_delta_pct | -71.6 | % | q4opt W2 250k conv: C 578.0 vs D 164.3 tok/s | 21 section 1; validation note |
| mxfp8_250k_conv_tps | 164.3 | tok/s | q4opt W2 250k conversational decode, MXFP8 arm (D) | 21-q4opt-final-report.md section 1 |
| mxfp8_coexistence_peak_demand_gib | 147 | GiB | B-alone (MXFP8, RSS 57.7 GiB) + FlashNext (~89 GiB estimate) peak demand vs ~117 GiB available on 128 GiB host | 18 sections 8/11; owner decision register |
| mxfp8_decode_delta_vs_nvfp4_pct | -24.1 | % | FC1 ladder means (18 cells): NVFP4 arm 632.7 vs MXFP8 arm 480.0 tok/s | 18-fc1-results-comparison.md section 2 |
| mxfp8_energy_per_useful_task_wh | 0.1576 | Wh | MXFP8 arm net Wh per useful task (its only measured win: -10.4% vs NVFP4 arm 0.1759) | 18 sections 7/11 |
| mxfp8_identity_sizes_failed | 3 | sizes | q4opt W1/W2 identity checks (v0.7.3, GPU1): MXFP8 failed at ALL tested sizes (2/4/8); NVFP4 arms pass | 21 section 1; validation note |
| mxfp8_prefill_mean_delta_pct | -35.5 | % | MXFP8 rejection bundle: prefill mean delta vs NVFP4 | 18 section 11 |
| mxfp8_q4opt_128k_delta_pct | -32.2 | % | q4opt W2 MXFP8 (D) vs NVFP4 (C) 128k conv decode | 21-q4opt-final-report.md section 1 |
| mxfp8_q4opt_short_delta_pct | -25.7 | % | q4opt W2 MXFP8 (D) vs NVFP4 (C) short conv decode | 21-q4opt-final-report.md section 1 |
| mxfp8_vram_utilization_pct | 98.1 | % | FC1 B-stream (MXFP8) GPU1 VRAM: 31.35 avg / 31.39 max GiB | 18 section 8 |
| mxfp8_worst_cell_delta_pct | -50.1 | % | FC1 worst cell: 250k/conv | 18-fc1-results-comparison.md section 2 |
| peak_vram_mib |  | MiB | peak VRAM across 1M runs | DEC5/qwen4-million-context-20261205-023656/*/peak-gpu.txt + qwen4-long-decode-20261205-024753/decode-1000000/peak-gpu.txt |
| vram_bandwidth_gpu0 |  | GB/s | GPU0 VRAM bandwidth probe | DEC4/p2p-baseline + p2p-head-performance results.txt |
| vram_peak_mib | 21728 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 2 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 7950 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14616 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 8014 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14616 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 22082 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 2 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 8308 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 8694 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 24582 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 2 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 10808 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 13250 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 27482 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 2 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 13708 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 18516 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 31358 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 2 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 19464 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 29002 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 14592 | MiB | peak (summary.txt) | DEC5/qwen4-final-scaling-20261205-063051/summary.txt |
| vram_peak_mib | 31402 | MiB | peak-gpu.txt | DEC5/qwen4-long-decode-20261205-024753/decode-1000000/peak-gpu.txt |
| vram_peak_mib | 24558 | MiB | peak-gpu.txt | DEC5/qwen4-long-decode-20261205-024753/decode-250000/peak-gpu.txt |
| vram_peak_mib | 22058 | MiB | peak-gpu.txt | DEC5/qwen4-long-decode-20261205-024753/decode-32768/peak-gpu.txt |
| vram_peak_mib | 27470 | MiB | peak-gpu.txt | DEC5/qwen4-long-decode-20261205-024753/decode-500000/peak-gpu.txt |
| vram_peak_mib | 31376 | MiB | peak-gpu.txt | DEC5/qwen4-million-context-20261205-023656/context-1048576/peak-gpu.txt |
| vram_peak_mib | 24490 | MiB | peak-gpu.txt | DEC5/qwen4-million-context-20261205-023656/context-262144/peak-gpu.txt |
| vram_peak_mib | 27446 | MiB | peak-gpu.txt | DEC5/qwen4-million-context-20261205-023656/context-524288/peak-gpu.txt |

Mean-decode −24.1% (FC1 context) AND −71.6% (q4opt context) are DIFFERENT comparisons — NEVER combined. Identity failures at sizes 2/4/8; VRAM 98.1%; coexistence-infeasible at 128 GiB (114.6 GiB demand vs 13.4 GiB floor).

### Official-pack deltas and pack revisions

**Official engine-author packs (DEC7-D; DEC8 C/D)**
| experiment | workload | context | value | sd | unit |
|---|---:|---:|---:|---:|---:|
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

DEC7-D official pack (FP8 HC / IQ4_NL) vs RadixArk; DEC8 official NVFP4 (09bc931b) / MXFP8 (70435cde). Revision trap: same byte size, different rev across eras (C26).

### KV precision comparisons

**KV precision (int8 / fp16 / nvfp4 subtest)**
| metric | value | unit | baseline | source |
|---|---:|---:|---:|---:|
| kv_bytes_per_token | 12189 | B/token |  | DEC5/qwen4-peer-million-20261205-034820/int8-2048/logs/engine.log |
| kv_bytes_per_token | 22109 | B/token |  | DEC5/qwen4-peer-million-20261205-034820/fp16-2048/logs/engine.log |
| kv_slot_bytes_per_slot | 138014208 | B |  | DEC5/qwen4-kv-20261205-022858/run-1-int8/logs/engine.log |
| kv_slot_bytes_per_slot | 177860096 | B |  | DEC5/qwen4-kv-20261205-022858/run-2-fp16/logs/engine.log |
| mxfp8_decode_delta_vs_nvfp4_pct | -24.1 | % | official NVFP4 arm (4 slots); MXFP8 arm 2 slots experts-to-RAM | 18-fc1-results-comparison.md section 2 |

fp16 KV costs 8–10% decode / 5.4–5.9% prefill vs int8. The KV-nvfp4 subtest is single-rep (variance caveat attached); its workload mix is not comparable to the main ladder (NGC-021).

Chart: [quantization.svg](../charts/quantization.svg) (calibration ABBA
arms with acceptance annotations; signed % deltas for DQ6→DQ8 and KV
int8→fp16 with the arithmetic shown on the chart face).

## Interpretation

- **Calibrated vs standard NVFP4 packs:** decode conv 542→608 tok/s
  (**+12.2%**), struct +0.9%, prose +2.5%; prefill unchanged. Mechanism:
  draft acceptance conv 69.9→75.6%, draft length 1.96→2.28; the
  expected-accepted-tokens/step consistency check (+14.8% predicted vs
  +12.2% measured) is a **post-hoc derived** check, not pre-registered
  (RC1-R25). Caveat: the "standard" pack's conversion provenance is
  unrecorded — the hash pins file identity, not route.
- **DQ8 rejected for production:** decode −15.8% conv / −3.7% struct /
  −15.2% prose vs DQ6; prefill unchanged; load 19.4→19.7 GiB (+324 MiB);
  acceptance drop (conv 75.6→68.8 — distribution-change signal); conv
  generated-length instability between passes (1084/1005) disclosed
  (RC1-R26).
- **KV fp16 costs budget:** 5.4–5.9% prefill and 8–10% decode vs int8;
  acceptance drops (75.6→72.7); the fp16 runs' engine auto-sizing also
  shifted the RAM complement/lending policy (confound disclosed). int8 KV
  stayed the production choice for the 1M-context configuration (RC1-R27;
  decision record 003). The per-token byte ratio is exactly 1.814 (not 2.0):
  quantized K/V portion 9,920 B/token doubles; invariant state 2,269
  B/token is constant. The DEC8 `--kv nvfp4` subtest recorded short/conv
  decode −22.3% (**SINGLE REP** — variance caveat recorded) and 128k −3.1%;
  its workload mix differs from the main comparison and is not comparable
  across subtests (NGC-021).
- **MXFP8 rejected for production** on performance + capacity (decision
  record 006): mean-decode **−24.1%** vs NVFP4 (FC1 comparison document)
  AND a 250K-conversational **−71.6%** RAM-expert collapse (q4opt decision
  register) — the two figures come from **different comparisons and are
  never combined**; identity failures at all tested sizes (2/4/8) in q4opt
  W1/W2 (the NVFP4 arms passed); VRAM 98.1% utilization; coexistence-
  infeasible at 128 GiB system RAM (peak demand 114.6 GiB against a
  13.4 GiB MemAvailable floor — 8–9× over every guard reading).
- **Official-pack delta at fixed engine (DEC7 D vs C, both v0.7.1):**
  decode +4–17% vs C, struct/32K +39.3% (acceptance 100%, draft length
  5.9); prefill +30–57% (CMP7-011). **Revision trap:** DEC7-D and DEC8-C
  use the engine-author's public Qwen4 pack at different upstream revisions
  (sha256 `82d6bdee` vs `09bc931b`, same byte size) — same repository,
  different snapshot; hashes are never merged (C26; CMP7-014).

## Limitations

- This is **NOT a quality/accuracy study of quantization**: the
  DQ6/DQ8/KV/calibration comparisons measured throughput and draft
  acceptance only; acceptance shifts are distribution-change signals, not
  quality scores (limitations §1.2).
- Accuracy separation between quantization variants is not established at
  n=1/cell; the flash-next accuracy column is triple-confounded (different
  engine tree/build, dual-GPU peer vs single-GPU, no external drafter vs
  DFlash2 spec-8) — exploratory context only, invalid for quantization
  claims (limitations §3.1; findings F7).
- MXFP8 figures are never combined across comparison contexts (limitations
  §3.11); every MXFP8 delta in the dataset carries its comparison context.
- The standard pack has a provenance gap: no conversion record or hash
  existed at conversion time; audit recomputation pinned the hash only
  (limitations §4.2).
- The vendor KLD table in the engine docs is an engine-author measurement
  (other context, teacher-forced, `--kv fp16`) — cited separately,
  attributed, never mixed with study measurements.
- KV precision was never explicitly logged in any run; int8/fp16 identity
  rests on directory names + kv-slot byte signatures (limitations §2.2).
- The KV-nvfp4 subtest is single-rep; its workload mix is not comparable
  to the main comparison (NGC-021).
- The DFlash2 draft checkpoint has no recorded sha256; acceptance deltas
  involving drafters carry that provenance gap (limitations §4.3).
- The calibration "+12.2% via acceptance" consistency check was post-hoc,
  not pre-registered (limitations §5.4).
- Generated-token counts vary across configs and runs; per-test t/s
  comparisons are not identical-output comparisons (limitations §2.6).

## Evidence

- Evidence records: RC1-R25/R26/R27/R24 (DEC5 ABBA families),
  RC1-R42/R43 (accuracy context), NGC-001…006 + NGC-021 (DEC8 MXFP8/KV),
  CMP7-011/014 (DEC7 pack deltas + revision trap), plus Phase 6J recovery
  records (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Case study: [quantization and efficiency](../case-studies/quantization-and-efficiency.md)
  (speculative decoding, KV precision, pack calibration; decision record
  004). Related categories:
  [07 speculative decoding](07-speculative-decoding.md) ·
  [11 quality and reliability](11-quality-and-reliability.md) ·
  [15 negative and inconclusive results](15-negative-inconclusive.md).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).

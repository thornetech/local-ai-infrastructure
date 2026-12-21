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

How do expert-format, dense-projection, KV-precision, and pack-
calibration choices affect throughput, draft acceptance, and memory
footprint on this platform? Which alternatives were rejected, and with
what recorded mechanism?

## Configuration

Platform: reference workstation: 2× NVIDIA RTX 5090 (two independent
32 GiB budgets, GPU0 MSI / GPU1 PNY), PCIe Gen4 x16 per GPU, no NVLink;
AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel. The platform
runs non-stock GPU tuning (owner-configured LACT VRAM overclock + custom
fan curves) and non-stock PCIe P2P (patched campaign-era driver,
credited upstream, enabled throughout benchmarking); figures reflect the
platform as configured at measurement time, not stock. Full platform
detail, the tuning/P2P disclosures, and the three provenance classes
(current inspection / owner-confirmed history / campaign-retained):
[hardware-and-software.md](../hardware-and-software.md).
- **Packs compared:** Qwen4-35B-A3B NVFP4 family: RadixArk calibrated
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
deliberately spans the recorded 02:04 model-file boundary (that is the
comparison); DQ6-vs-DQ8 and KV int8-vs-fp16 are interleaved ABBA families
([methodology.md](../methodology.md) §2). DEC7-D-vs-C isolates the pack
delta at fixed engine (v0.7.1). DEC8 MXFP8 figures come from distinct
comparison contexts (the FC1 mean-decode comparison and the q4opt
250K-conversational comparison); they are labeled per figure and never
combined into one delta (limitations §3.11). Acceptance shifts are
distribution-change signals, not quality scores; accuracy separation
between quantization variants is not established at n=1/cell (findings F7;
limitations §1.2). The flash-next accuracy column is triple-confounded
(engine build + topology + drafter all differ) and invalid for
quantization claims.

## Results

### Three ABBA comparisons (DEC5)

**Three ABBA quantization/KV comparisons**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| — | decode_tps_conv | conv decode, DQ8 (Q8_0 dense) | 262144 | — | NVFP4 experts + Q8_0 dense; KV int8 (signature) | basalt 0.6.2 @ 0b31983148 | — | 512.5 |  | tok/s |
| — | decode_tps_conv | conv decode, KV fp16 | 262144 | — | NVFP4 experts + Q6_K dense; KV fp16 | basalt 0.6.2 @ 0b31983148 | — | 551 |  | tok/s |
| — | decode_tps_conv | conv decode, calibrated NVFP4 pack | 262144 | — | NVFP4 experts + Q6_K dense; KV int8 (signature) | basalt 0.6.2 @ 0b31983148 | — | 608 |  | tok/s |

Calibration (calibrated NVFP4 expert scales), DQ8, and KV int8-vs-fp16: ABBA ×2. Acceptance shifts are distribution-change signals, not quality scores (this is not a quantization accuracy study). Rows are the curated comparison averages; per-pass ABBA detail remains in the published case-study narrative.

### MXFP8 rejection bundle (DEC8)

**MXFP8 rejection bundle**
| metric | value | unit | workload | source |
|---|---:|---:|---:|---:|
| acceptance_coexistence_all_complete | True | unit tests / solved | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| acceptance_coexistence_gpu0_vram_mib | 22222–24376 | MiB | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| acceptance_coexistence_gpu1_vram_mib | 22616–25646 | MiB | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| acceptance_coexistence_ttft_median_port8082 | 0.232 | s | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| acceptance_coexistence_ttft_median_port8083 | 0.43 | s | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| acceptance_coexistence_wall_max_port8082 | 0.285 | s | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| acceptance_coexistence_wall_max_port8083 | 0.536 | s | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| acceptance_coexistence_window_s | 0.55 | s | acceptance-coexistence | DEC7/basalt-v0.7.1-comparison/10-research-c-acceptance/concurrency/RESEARCH_C-coexistence.json |
| correctness_identity | False | unit tests / solved | correctness | DEC7/basalt-v0.7.1-comparison/04-results/A-correctness.json |
| correctness_identity | False | unit tests / solved | correctness | DEC7/basalt-v0.7.1-comparison/04-results/C-correctness.json |
| correctness_identity | False | unit tests / solved | correctness | DEC7/basalt-v0.7.1-comparison/04-results/D-correctness.json |
| fc1_mxfp8_avg_gpu_power_w | 471.4 | W | FC1 B-stream (MXFP8) average GPU power (GPU1) | 18 section 7 |
| fc1_mxfp8_vs_nvfp4_energy_per_useful_task_delta_pct | -10.4 | % | FC1 MXFP8 vs NVFP4 net Wh per useful task delta | 18-fc1-results-comparison.md section 7 |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/A-batch-identity.json + A-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/A-batch-identity.json + A-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/A-batch-identity.json + A-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/B-batch-identity.json + B-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/B-batch-identity.json + B-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/B-batch-identity.json + B-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/C-batch-identity.json + C-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/C-batch-identity.json + C-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/C-batch-identity.json + C-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/D-batch-identity.json + D-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/D-batch-identity.json + D-engine-level.log |
| identity_all_slots_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/D-batch-identity.json + D-engine-level.log |
| identity_batch_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/A-batch-identity.json + A-engine-level.log |
| identity_batch_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/B-batch-identity.json + B-engine-level.log |
| identity_batch_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/C-batch-identity.json + C-engine-level.log |
| identity_batch_identical | True | unit tests / solved | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/D-batch-identity.json + D-engine-level.log |
| identity_together_tps | 597.0739 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/A-batch-identity.json + A-engine-level.log |
| identity_together_tps | 637.2398 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/A-batch-identity.json + A-engine-level.log |
| identity_together_tps | 921.8938 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/A-batch-identity.json + A-engine-level.log |
| identity_together_tps | 676.4243 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/B-batch-identity.json + B-engine-level.log |
| identity_together_tps | 743.8761 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/B-batch-identity.json + B-engine-level.log |
| identity_together_tps | 945.4262 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/B-batch-identity.json + B-engine-level.log |
| identity_together_tps | 634.6923 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/C-batch-identity.json + C-engine-level.log |
| identity_together_tps | 725.7235 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/C-batch-identity.json + C-engine-level.log |
| identity_together_tps | 934.3558 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/C-batch-identity.json + C-engine-level.log |
| identity_together_tps | 839.6401 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/D-batch-identity.json + D-engine-level.log |
| identity_together_tps | 1025.8908 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/D-batch-identity.json + D-engine-level.log |
| identity_together_tps | 1468.3268 | tok/s | identity-batch | DEC7/basalt-v0.7.1-comparison/06-correctness/identity/D-batch-identity.json + D-engine-level.log |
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

Mean-decode −24.1% (FC1 context) and −71.6% (q4opt context) are different comparisons, never combined. Identity failures at sizes 2/4/8; VRAM 98.1%; coexistence-infeasible at 128 GiB (114.6 GiB campaign-record demand vs the 13.4 GiB floor; the shipped coexistence row carries a separate estimated figure; decision record 006 reconciles the two).

### Official-pack deltas and pack revisions

**DEC7-D official engine-author pack (FP8 HC / IQ4_NL): decode + prefill**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC7-TPM-GRID | decode_tps | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 689.5 | 2.234 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 472.8 | 1.05 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 608.1 | 7.044 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 747.5 | 30.042 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38114.0 | 90.666 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 504.2 | 12.371 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38306.0 | 133.095 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1085.4 | 95.784 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38248.0 | 77.022 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 591.5 | 11.6 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 33335.0 | 98.504 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 444.6 | 16.042 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27117.0 | 732.373 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 685.8 | 1.9 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 32545.0 | 2399.224 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 495.1 | 17.251 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 26813.0 | 947.26 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 368.4 | 6.56 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27157.0 | 125.742 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 555.1 | 62.125 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27186.0 | 138.699 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 309.5 | 44.789 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19412.0 | 23.516 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 231.1 | 8.711 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19439.0 | 27.062 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 261.3 | 5.164 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19449.0 | 21.008 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 685.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 473.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 596.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 749.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38234.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 537.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38419.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1218.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38333.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 582.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 33525.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 437.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28298.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 690.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28364.0 | 0.0 | tok/s |

Official-pack rows are identified by the recorded pack composition (FP8 HC experts / int8 dense / IQ4_NL n-gram), GPU0 bench arm. Revision trap (C26): DEC7 config D (rev 8d5b2768, sha256 82d6bdee) vs DEC8 q4opt config C (rev 4fb875b2, sha256 09bc931b): same byte size, different snapshots, never merged (hardware-and-software.md). DEC8 official-pack evaluation: the MXFP8 rejection bundle is t06_mxfp8; DEC8 pack rows are not separable by a data field here.

### KV precision comparisons

**KV precision (int8 / fp16 / nvfp4 subtest)**
| metric | value | unit | baseline | source |
|---|---:|---:|---:|---:|
| fc1_mxfp8_vs_nvfp4_energy_per_useful_task_delta_pct | -10.4 | % | NVFP4 arm 0.1759 Wh/task | 18-fc1-results-comparison.md section 7 |
| fc1_nvfp4_net_wh_per_useful_task | 0.1759 | Wh | B MXFP8 arm 0.1576 Wh/task | 18-fc1-results-comparison.md section 7 |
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
  unrecorded: the hash pins file identity, not route.
- **DQ8 rejected for production:** decode −15.8% conv / −3.7% struct /
  −15.2% prose vs DQ6; prefill unchanged; load 19.4→19.7 GiB (+324 MiB);
  acceptance drop (conv 75.6→68.8, distribution-change signal); conv
  generated-length instability between passes (1084/1005) disclosed
  (RC1-R26).
- **KV fp16 costs budget:** 5.4–5.9% prefill and 8–10% decode vs int8;
  acceptance drops (75.6→72.7); the fp16 runs' engine auto-sizing also
  shifted the RAM complement/lending policy (confound disclosed). int8 KV
  stayed the production choice for the 1M-context configuration (RC1-R27;
  decision record 003). The per-token byte ratio is exactly 1.814 (not 2.0):
  quantized K/V portion 9,920 B/token doubles; invariant state 2,269
  B/token is constant. The DEC8 `--kv nvfp4` subtest recorded short/conv
  decode −22.3% (**single-rep**; variance caveat recorded) and 128k −3.1%;
  its workload mix differs from the main comparison and is not comparable
  across subtests (NGC-021).
- **MXFP8 rejected for production** on performance + capacity (decision
  record 006): mean-decode **−24.1%** vs NVFP4 (FC1 comparison document)
  AND a 250K-conversational **−71.6%** RAM-expert collapse (q4opt decision
  register); the two figures come from different comparisons and are
  never combined; identity failures at all tested sizes (2/4/8) in q4opt
  W1/W2 (the NVFP4 arms passed); VRAM 98.1% utilization; coexistence-
  infeasible at 128 GiB system RAM (peak demand 114.6 GiB against a
  13.4 GiB MemAvailable floor, 8–9× over every guard reading).
- **Official-pack delta at fixed engine (DEC7 D vs C, both v0.7.1):**
  decode +4–17% vs C, struct/32K +39.3% (acceptance 100%, draft length
  5.9); prefill +30–57% (CMP7-011). **Revision trap:** DEC7-D and DEC8-C
  use the engine-author's public Qwen4 pack at different upstream revisions
  (sha256 `82d6bdee` vs `09bc931b`, same byte size): same repository,
  different snapshot; hashes are never merged (C26; CMP7-014).

## Limitations

- This is not a quality/accuracy study of quantization: the
  DQ6/DQ8/KV/calibration comparisons measured throughput and draft
  acceptance only; acceptance shifts are distribution-change signals, not
  quality scores (limitations §1.2).
- Accuracy separation between quantization variants is not established at
  n=1/cell; the flash-next accuracy column is triple-confounded (different
  engine tree/build, dual-GPU peer vs single-GPU, no external drafter vs
  DFlash2 spec-8); exploratory context only, invalid for quantization
  claims (limitations §3.1; findings F7).
- MXFP8 figures are never combined across comparison contexts (limitations
  §3.11); every MXFP8 delta in the dataset carries its comparison context.
- The standard pack has a provenance gap: no conversion record or hash
  existed at conversion time; audit recomputation pinned the hash only
  (limitations §4.2).
- The vendor KLD table in the engine docs is an engine-author measurement
  (other context, teacher-forced, `--kv fp16`); cited separately,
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
  CMP7-011/014 (DEC7 pack deltas + revision trap), plus recovery records
  (REC5/REC7/REC8 schemes in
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

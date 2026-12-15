# 02. Decode throughput

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

How does single-request decode throughput (tok/s) behave across context
depth, GPU topology, workload class, engine/pack era, and speculative
configuration — and what are the recorded boundaries of each comparison?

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
- **Campaigns in this category:** DEC4 (FlashNext model, basalt 0.6.0,
  400-token cold probe sweeps), DEC5 (Qwen4-35B-A3B, basalt 0.6.2, context
  ladders), DEC7 (engine×pack grid, 3 reps/cell), DEC8 (ladders short..250K,
  1M probes n=1 variance-flagged). The campaigns are disjoint eras;
  cross-campaign throughput comparison is invalid and never made.
- **Workloads:** conv / struct / prose synthetic opaque token-ID fixtures —
  NOT natural text; their token distributions are not published artifacts.
  Throughput is workload-conditional throughout.
- **Drafter boundary:** plain/MTP (early DEC5) vs DFlash2 (all RadixArk-era
  serving configs); the final-scaling ladder's drafter launch args are not
  recorded.

## Methodology

Decode rates are engine-reported sustained rates over full requests (serve
lines), single-request cells unless the row's `concurrency_semantics` says
otherwise ([methodology.md](../methodology.md) §1). Repetition structure
differs by campaign: DEC5 mostly single-pass (ABBA ×2 in the calibration
family); DEC7 3 reps/cell with median + recorded sd; DEC8 2 reps/cell
medians with n=1 probes variance-flagged; DEC4 2 runs/arm
([methodology.md](../methodology.md) §12.5). Rep-level detail rows are published for DEC7 only (repetitions.csv); the other eras' rep counts are recorded in row-level fields (limitations / sample_count) — per-rep rows are not part of the published set. DEC4 sweep values are *cold*
400-token generations (prefill+decode mixed) — not steady-state decode
throughput. Acceptance and draft-length instrumentation is engine-reported,
not externally validated (standing caveat). Generated-token counts vary
run-to-run (922–7230), so cross-config per-test comparisons are per-token-
rate comparisons over different output sets.

## Results

### DEC5 final-scaling ladder — decode (45 cells: context × topology × workload)

**DEC5 final-scaling ladder — decode by context × topology × workload**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC5-FINAL-SCALING | decode_tps_conv | conv | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 606 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 464 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 425 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 499 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 389 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 357 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1174 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1001 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 941 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 522 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 351 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 367 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 426 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 334 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 337 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1111 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 943 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 898 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 420 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 362 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 347 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 323 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 288 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 271 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 970 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 846 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 791 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 372 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 299 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 297 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 295 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 257 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 232 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 841 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 735 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 707 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 241 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 242 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 224 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 215 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 212 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 203 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 543 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 601 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 578 |  | tok/s |

Fixture workloads are synthetic and opaque (workload-conditional labels); the gpu/quant columns carry the recorded topology × KV-precision variants. Do not splice ladders: the final-scaling int8 and long-decode DFlash2 series diverge 10–23% at 250K/500K (cause not recorded). Acceptance is engine-reported, not externally validated; acceptance ladders are in t07_accept.

Chart: [decode-context.svg](../charts/decode-context.svg) (decode tok/s by
context depth × GPU config across three workload panels — the published
chart01 basis; annotates the 32K dual first-request warm-up artifact and the
1M dual-fp16 re-run).

### DEC7 grid decode medians — single-request vs pass-2

**DEC7 throughput grid — decode medians (single-request cells)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC7-TPM-GRID | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 608.0 | 113.925 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 546.9 | 2.05 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 588.9 | 0.557 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 689.5 | 2.234 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 449.1 | 0.839 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 388.1 | 0.551 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 423.5 | 0.451 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 472.8 | 1.05 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 570.1 | 2.639 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 509.1 | 0.651 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 581.9 | 1.735 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 608.1 | 7.044 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 723.5 | 34.013 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 509.6 | 39.907 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 712.8 | 26.202 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 747.5 | 30.042 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 480.9 | 9.147 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 599.8 | 49.416 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 474.4 | 7.257 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 504.2 | 12.371 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 767.8 | 131.713 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 541.4 | 26.108 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 779.4 | 40.258 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1085.4 | 95.784 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 538.8 | 39.76 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 445.4 | 19.903 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 574.8 | 31.383 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 591.5 | 11.6 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 399.0 | 6.772 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 530.8 | 57.027 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 402.3 | 2.8 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 444.6 | 16.042 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 648.0 | 37.63 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 405.4 | 30.87 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 655.4 | 18.293 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 685.8 | 1.9 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 447.4 | 24.484 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 439.2 | 31.662 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 495.1 | 17.251 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 334.1 | 6.86 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 342.5 | 3.503 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 368.4 | 6.56 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 527.4 | 14.839 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 545.1 | 12.162 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 555.1 | 62.125 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 284.6 | 35.229 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 271.0 | 27.317 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 309.5 | 44.789 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 222.4 | 4.202 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 214.3 | 6.159 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 231.1 | 8.711 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 263.8 | 10.155 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 247.9 | 42.074 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 261.3 | 5.164 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 606.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 546.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 591.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 685.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 450.7 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 389.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 424.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 473.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 571.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 510.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 582.5 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 596.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 688.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 628.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 765.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 749.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 486.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 541.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 473.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 537.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 927.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 510.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 774.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1218.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 535.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 436.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 501.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 582.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 399.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 581.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 395.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 437.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 597.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 433.7 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 616.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 690.0 | 0.0 | tok/s |

3 reps/cell, median + recorded sd. B omitted 500K/1M by design. Pass-2 bias cells are n=1 (sd 0.0) and are a measurement-discipline check, not steady-state throughput.

### DEC8 per-config ladders — decode medians, short..250K per config (1M probes variance-flagged)

**DEC8 ladder decode medians (short..250K per config; 1M probes variance-flagged)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 134.0 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | as recorded | basalt v0.7.1 | — | 277.3 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 223.5 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | prose | 1000000 | single | as recorded | basalt v0.7.1 | — | 230.3 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 144.6 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | struct | 1000000 | single | as recorded | basalt v0.7.1 | — | 146.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 692.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 565.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 623.0 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 483.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 748.8 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 517.7 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 692.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 522.75 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 611.15 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 462.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 714.7 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 529.3 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 690.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 32768 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 540.25 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 559.45 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 32768 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 511.4 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 606.5 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 32768 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 503.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 641.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 65536 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 449.75 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 65536 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 615.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 65536 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 441.5 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 65536 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 641.85 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 65536 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 485.55 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 637.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 131072 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 464.4 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 131072 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 517.05 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 131072 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 463.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 131072 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 591.15 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 131072 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 519.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 646.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 250000 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 322.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 575.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 250000 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 428.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 584.15 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 250000 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 429.1 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | — | 429.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 1000000 | single | MXFP8 experts | basalt 0.7.2 | — | 275.0 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | — | 477.7 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 1000000 | single | MXFP8 experts | basalt 0.7.2 | — | 323.0 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | — | 191.7 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 1000000 | single | MXFP8 experts | basalt 0.7.2 | — | 151.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 186.65 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 354.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 196.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 314.85 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 135.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 384.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 226.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 415.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 203.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 312.4 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 192.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 441.75 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 32768 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 232.0 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 32768 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 383.25 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 32768 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 211.0 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 32768 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 284.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 32768 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 157.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 32768 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 431.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 65536 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 217.25 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 65536 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 376.85 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 65536 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 212.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 65536 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 357.95 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 65536 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 175.95 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 65536 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 373.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 131072 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 206.05 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 426.15 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 131072 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 185.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 320.8 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 131072 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 151.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 454.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 250000 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 215.15 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 250000 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 366.1 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 250000 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 187.0 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 250000 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 300.35 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 250000 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 172.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 250000 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 434.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 622.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 632.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 713.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 529.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 529.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 546.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 582.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 470.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 661.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 635.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 671.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 310.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 561.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 601.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 714.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 559.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 501.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 521.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 590.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 490.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 613.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 618.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 709.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 527.45 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 549.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 541.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 677.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 540.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 525.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 524.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 540.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 472.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 522.45 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 597.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 553.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 457.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 587.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 660.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 662.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 515.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 443.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 486.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 555.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 450.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 513.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 496.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 608.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 489.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 451.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 579.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 656.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 445.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 386.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 493.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 548.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 410.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 559.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 519.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 591.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 491.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 463.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 473.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 578.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 164.3 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 387.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 417.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 486.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 116.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 426.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 599.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 715.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 473.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 250.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | NVFP4 | basalt v0.7.3 | — | 511.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | MXFP8 experts | basalt v0.7.3 | — | 291.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 212.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 1000000 | single | NVFP4 | basalt v0.7.3 | — | 379.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 1000000 | single | MXFP8 experts | basalt v0.7.3 | — | 311.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 137.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 1000000 | single | NVFP4 | basalt v0.7.3 | — | 21.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 1000000 | single | MXFP8 experts | basalt v0.7.3 | — | 21.7 |  | tok/s |

2 reps/cell (medians); the FlashNext family's native context is 262,144 — no 1M cells for it by design; the rendered 1M rows are Qwen4-era FC1/Q4OPT ladder cells and 1M probes (n=1, variance-flagged). Q4OPT arms A (v0.7.1) / B–D (v0.7.3) share recorded quantization/config strings — the engine column (engine_version) + dataset provenance distinguish arms.

### DEC4 sweep probes — 400-token cold decode

**DEC4 probe decode (400-token cold, conv/struct/prose)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 397.3 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 392.2 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 385.4 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 383.4 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C1 | 395.3 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C2 | 394.3 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D1 | 391.2 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D2 | 394.2 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 327.5 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 326.6 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 325.7 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 315.3 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C1 | 328.8 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C2 | 332.8 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D1 | 326.5 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D2 | 327.0 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 507.2 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 507.7 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 492.2 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 495.2 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C1 | 509.4 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C2 | 512.9 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D1 | 505.9 |  | tok/s |
| DEC4-AFFINITY-ADV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D2 | 511.3 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-1-mtp-8 | 393.5 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-2-mtp-4 | 406.8 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-3-mtp-6 | 388.4 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-4-mtp-6 | 392.7 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-5-mtp-4 | 407.5 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-6-mtp-8 | 393.3 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-1-mtp-8 | 328.0 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-2-mtp-4 | 328.0 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-3-mtp-6 | 336.6 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-4-mtp-6 | 336.6 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-5-mtp-4 | 329.2 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-6-mtp-8 | 326.8 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-1-mtp-8 | 509.6 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-2-mtp-4 | 462.0 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-3-mtp-6 | 479.7 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-4-mtp-6 | 479.9 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-5-mtp-4 | 459.6 |  | tok/s |
| DEC4-SPEC-SWEEPS | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | run-6-mtp-8 | 509.9 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 397.3 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 393.6 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 395.5 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 386.5 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 392.5 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 388.2 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 383.5 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 385.4 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C1 | 382.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C2 | 382.0 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D1 | 391.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D2 | 391.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 328.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 330.3 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 324.0 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 326.1 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 318.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 319.1 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 307.2 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 306.9 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C1 | 306.9 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C2 | 306.8 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D1 | 324.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D2 | 323.8 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 508.8 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 509.8 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 490.9 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 503.0 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A1 | 495.8 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | A2 | 495.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B1 | 472.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | B2 | 473.0 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C1 | 471.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | C2 | 468.4 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D1 | 507.7 |  | tok/s |
| DEC4-WORKER-GOV | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | D2 | 506.3 |  | tok/s |
| — | decode_tps_conv | cold 400-token probe decode, spec width 2 | 262144 | — | NVFP4 + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | — | 245.7 |  | tok/s |
| — | decode_tps_conv | cold probe decode, spec width 8 (comparison anchor) | 262144 | — | NVFP4 + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | — | 398 |  | tok/s |

DEC4 cold 400-token probes are prefill+decode mixed, not steady-state; era-bounded (FlashNext model, basalt 0.6.0). Flags for two sweeps were recorded as directory names only. Rows span the recovered worker/governor/affinity and MTP-configuration probe campaigns plus the recorded spec-width probes; the config column carries per-run labels (A1…D2, run-N-mtp-X). DEC4-WORKER-GOV spans two comparison directories (worker-count and affinity-mask; the duplicate-dir fact is ONE experiment, D-6I-4) — arm labels repeat once per directory; the rows are distinct measurements distinguished by value + dataset provenance (source_ref).

## Interpretation

- At 1M on a single GPU (DEC5, DFlash2 spec-8): **241 / 543–545 / 215 tok/s**
  (conv / struct / prose), struct draft acceptance 94.5–94.6% (RC1-R05/R06;
  [findings.md](../findings.md) F1/F2). Struct decode degrades with depth
  like every published workload (final-scaling single-int8 struct: 1174
  short → 543–545 1M tok/s), but it holds the widest absolute decode
  margin at every depth and the DFlash2-vs-MTP struct gap widens with
  depth (+73% at 1M, 545 vs 315 — plotted long-decode series, derived;
  findings.md F2). The short-context DFlash2 struct cell is 1155 (3.42×
  plain 338); ladders are never spliced (findings.md F2 scope note).
- Dual vs single decode is topology-conditional, not a free speedup: single
  ≥ dual at every matched depth except 1M on the shipped ladder; dual loses
  up to 32.8% at 32K–500K (10.8–32.8% across the plotted configs; the
  study's corrected range is 2.4–32.8% config-dependent, and the 2.4% floor's
  underlying configuration is not itemized in the shipped dataset — C4;
  findings F3). Full treatment:
  [category 04](04-single-vs-dual-gpu.md).
- The DEC7 grid is the only campaign whose full decode grid carries per-cell
  sd (DEC5 retains ±sd in the 2-pass ABBA families) — e.g. config A conv/1M:
  284.6 tok/s, sd 35.229. The grid values, not just the TTFT chain, are the
  evidence.
- DEC8 ladders expose the v0.7.3-era 1M-struct regression surface: A 137.6
  tok/s baseline vs B 23.2 / C 21.7 / D 21.7 (n=1 probes, variance-flagged;
  A/C/D render from the dataset — B's 1M figure is a retained
  campaign-record citation (q4opt-q1 b-ladder-1m, n=1), not a published
  measurement row); the production confirmation recorded a 24.1 tok/s
  median over 3 reps. Keep the n=1-probe and n=3-confirmation scopes
  attached when quoting either (D-6I-3;
  [negative-results.md](../negative-results.md) §10.1).
- DEC4 probe deltas in the depth/window/suffix families are small (±5%) and
  are not steady-state throughput; the width-2 arm is the recorded exception
  (engine auto-tuner collapse —
  [category 07](07-speculative-decoding.md)).

## Limitations

- Fixture workloads are synthetic opaque token-ID fixtures (conv/struct/
  prose), not natural text; "struct" is highly draftable and workload labels
  are conditional, not descriptive of real corpora.
- **Do not splice ladders:** the final-scaling single-int8 series (chart01
  data; drafter launch args not recorded) and the long-decode DFlash2 series
  (chart04 data) diverge 10–23% at 250K/500K single-GPU decode (dual
  configurations diverge further where recorded; agreement ≤1.7% at 32K,
  ≤0.4% at 1M — recomputed from the shipped chart01/chart04 rows); the
  spread's cause is not recorded in the artifacts (findings F2;
  [limitations.md](../limitations.md) §3.16).
- DEC4 values are 400-token cold probes (prefill+decode mixed), not
  steady-state decode rates.
- DEC8 1M probes are n=1 in-campaign (variance flagged); the production
  1M-struct confirmation used 3 reps — the two scopes are distinct and both
  correct in scope (limitations §2.21; D-6I-3).
- Acceptance/draft-length instrumentation is engine-reported, not externally
  validated (limitations §5.3).
- DEC7-B carried the v0.7.0 tail-loss defect; B results above 2K prompts are
  unsuitable for useful-work comparisons (CMP7-005).
- DEC7-A is baseline-conditional (0.6.2-DEV, +618 commits over tagged
  v0.6.2 — CMP7-013).
- No cross-campaign decode comparison: DEC4 vs DEC5 differ in model, engine
  build, drafter, and topology; DEC7/DEC8 letters are campaign-local and
  never spliced (C26).

## Evidence

- Evidence records: RC1-R01…R15 (DEC5 ladders and drafter arms),
  RC1-R32…R38 (DEC4 sweeps), CMP7-001…016 (DEC7), NGC-001…026 (DEC8), plus
  Phase 6J recovery records (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).
- Historical references (pre-basalt eras, separate table):
  [`../data/historical-references.csv`](../data/historical-references.csv)
  — NInfer-era decode rows are attributed references, NOT controlled
  comparisons; the December 1 record's engine/model attribution is
  unresolved (C34).

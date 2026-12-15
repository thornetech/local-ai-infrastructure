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
([methodology.md](../methodology.md) §12.5). DEC4 sweep values are *cold*
400-token generations (prefill+decode mixed) — not steady-state decode
throughput. Acceptance and draft-length instrumentation is engine-reported,
not externally validated (standing caveat). Generated-token counts vary
run-to-run (922–7230), so cross-config per-test comparisons are per-token-
rate comparisons over different output sets.

## Results

### DEC5 final-scaling ladder — decode, acceptance, draft length (45 cells: context × topology × workload)

**DEC5 final-scaling ladder — decode by context × topology × workload**
_No rows matched this query in the canonical dataset._

Fixture workloads are synthetic and opaque (workload-conditional labels). Do not splice ladders: the final-scaling int8 and long-decode DFlash2 series diverge 10–23% at 250K/500K (cause not recorded). Acceptance is engine-reported, not externally validated.

Chart: [decode-context.svg](../charts/decode-context.svg) (decode tok/s by
context depth × GPU config across three workload panels — the published
chart01 basis; annotates the 32K dual first-request warm-up artifact and the
1M dual-fp16 re-run).

### DEC7 grid decode medians — single-request vs pass-2

**DEC7 throughput grid — decode medians (single-request cells)**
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
| DEC7-TPM-GRID | conv | 32768 | 509.6 | 39.907 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 712.8 | 26.202 | tok/s |
| DEC7-TPM-GRID | conv | 32768 | 747.5 | 30.042 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 480.9 | 9.147 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 599.8 | 49.416 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 474.4 | 7.257 | tok/s |
| DEC7-TPM-GRID | prose | 32768 | 504.2 | 12.371 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 767.8 | 131.713 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 541.4 | 26.108 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 779.4 | 40.258 | tok/s |
| DEC7-TPM-GRID | struct | 32768 | 1085.4 | 95.784 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 538.8 | 39.76 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 445.4 | 19.903 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 574.8 | 31.383 | tok/s |
| DEC7-TPM-GRID | conv | 250000 | 591.5 | 11.6 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 399.0 | 6.772 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 530.8 | 57.027 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 402.3 | 2.8 | tok/s |
| DEC7-TPM-GRID | prose | 250000 | 444.6 | 16.042 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 648.0 | 37.63 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 405.4 | 30.87 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 655.4 | 18.293 | tok/s |
| DEC7-TPM-GRID | struct | 250000 | 685.8 | 1.9 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 447.4 | 24.484 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 439.2 | 31.662 | tok/s |
| DEC7-TPM-GRID | conv | 500000 | 495.1 | 17.251 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 334.1 | 6.86 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 342.5 | 3.503 | tok/s |
| DEC7-TPM-GRID | prose | 500000 | 368.4 | 6.56 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 527.4 | 14.839 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 545.1 | 12.162 | tok/s |
| DEC7-TPM-GRID | struct | 500000 | 555.1 | 62.125 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 284.6 | 35.229 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 271.0 | 27.317 | tok/s |
| DEC7-TPM-GRID | conv | 1000000 | 309.5 | 44.789 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 222.4 | 4.202 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 214.3 | 6.159 | tok/s |
| DEC7-TPM-GRID | prose | 1000000 | 231.1 | 8.711 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 263.8 | 10.155 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 247.9 | 42.074 | tok/s |
| DEC7-TPM-GRID | struct | 1000000 | 261.3 | 5.164 | tok/s |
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
| DEC7-TPM-P2 | conv | 32768 | 628.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 765.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 32768 | 749.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 486.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 541.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 473.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 32768 | 537.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 927.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 510.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 774.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 32768 | 1218.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 535.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 436.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 501.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | conv | 250000 | 582.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 399.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 581.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 395.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | prose | 250000 | 437.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 597.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 433.7 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 616.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | struct | 250000 | 690.0 | 0.0 | tok/s |

3 reps/cell, median + recorded sd. B omitted 500K/1M by design. Pass-2 bias cells are n=1 (sd 0.0) and are a measurement-discipline check, not steady-state throughput.

### DEC8 per-config ladders — decode medians, short..250K

**DEC8 ladder decode medians (short..250K, per config)**
| experiment | workload | context | value | sd | unit |
|---|---:|---:|---:|---:|---:|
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
| DEC8-FC1-LADDER | conv | 8192 | 692.2 |  | tok/s |
| DEC8-FC1-LADDER | conv | 8192 | 522.75 |  | tok/s |
| DEC8-FC1-LADDER | prose | 8192 | 611.15 |  | tok/s |
| DEC8-FC1-LADDER | prose | 8192 | 462.35 |  | tok/s |
| DEC8-FC1-LADDER | struct | 8192 | 714.7 |  | tok/s |
| DEC8-FC1-LADDER | struct | 8192 | 529.3 |  | tok/s |
| DEC8-FC1-LADDER | conv | 32768 | 690.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 32768 | 540.25 |  | tok/s |
| DEC8-FC1-LADDER | prose | 32768 | 559.45 |  | tok/s |
| DEC8-FC1-LADDER | prose | 32768 | 511.4 |  | tok/s |
| DEC8-FC1-LADDER | struct | 32768 | 606.5 |  | tok/s |
| DEC8-FC1-LADDER | struct | 32768 | 503.2 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 641.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 449.75 |  | tok/s |
| DEC8-FC1-LADDER | prose | 65536 | 615.2 |  | tok/s |
| DEC8-FC1-LADDER | prose | 65536 | 441.5 |  | tok/s |
| DEC8-FC1-LADDER | struct | 65536 | 641.85 |  | tok/s |
| DEC8-FC1-LADDER | struct | 65536 | 485.55 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 637.6 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 464.4 |  | tok/s |
| DEC8-FC1-LADDER | prose | 131072 | 517.05 |  | tok/s |
| DEC8-FC1-LADDER | prose | 131072 | 463.35 |  | tok/s |
| DEC8-FC1-LADDER | struct | 131072 | 591.15 |  | tok/s |
| DEC8-FC1-LADDER | struct | 131072 | 519.35 |  | tok/s |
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
| DEC8-FC2-LADDER | conv | short | 186.65 |  | tok/s |
| DEC8-FC2-LADDER | conv | short | 354.7 |  | tok/s |
| DEC8-FC2-LADDER | prose | short | 196.2 |  | tok/s |
| DEC8-FC2-LADDER | prose | short | 314.85 |  | tok/s |
| DEC8-FC2-LADDER | struct | short | 135.7 |  | tok/s |
| DEC8-FC2-LADDER | struct | short | 384.7 |  | tok/s |
| DEC8-FC2-LADDER | conv | 8192 | 226.3 |  | tok/s |
| DEC8-FC2-LADDER | conv | 8192 | 415.3 |  | tok/s |
| DEC8-FC2-LADDER | prose | 8192 | 203.2 |  | tok/s |
| DEC8-FC2-LADDER | prose | 8192 | 312.4 |  | tok/s |
| DEC8-FC2-LADDER | struct | 8192 | 192.9 |  | tok/s |
| DEC8-FC2-LADDER | struct | 8192 | 441.75 |  | tok/s |
| DEC8-FC2-LADDER | conv | 32768 | 232.0 |  | tok/s |
| DEC8-FC2-LADDER | conv | 32768 | 383.25 |  | tok/s |
| DEC8-FC2-LADDER | prose | 32768 | 211.0 |  | tok/s |
| DEC8-FC2-LADDER | prose | 32768 | 284.2 |  | tok/s |
| DEC8-FC2-LADDER | struct | 32768 | 157.6 |  | tok/s |
| DEC8-FC2-LADDER | struct | 32768 | 431.9 |  | tok/s |
| DEC8-FC2-LADDER | conv | 65536 | 217.25 |  | tok/s |
| DEC8-FC2-LADDER | conv | 65536 | 376.85 |  | tok/s |
| DEC8-FC2-LADDER | prose | 65536 | 212.6 |  | tok/s |
| DEC8-FC2-LADDER | prose | 65536 | 357.95 |  | tok/s |
| DEC8-FC2-LADDER | struct | 65536 | 175.95 |  | tok/s |
| DEC8-FC2-LADDER | struct | 65536 | 373.3 |  | tok/s |
| DEC8-FC2-LADDER | conv | 131072 | 206.05 |  | tok/s |
| DEC8-FC2-LADDER | conv | 131072 | 426.15 |  | tok/s |
| DEC8-FC2-LADDER | prose | 131072 | 185.6 |  | tok/s |
| DEC8-FC2-LADDER | prose | 131072 | 320.8 |  | tok/s |
| DEC8-FC2-LADDER | struct | 131072 | 151.7 |  | tok/s |
| DEC8-FC2-LADDER | struct | 131072 | 454.9 |  | tok/s |
| DEC8-FC2-LADDER | conv | 250000 | 215.15 |  | tok/s |
| DEC8-FC2-LADDER | conv | 250000 | 366.1 |  | tok/s |
| DEC8-FC2-LADDER | prose | 250000 | 187.0 |  | tok/s |
| DEC8-FC2-LADDER | prose | 250000 | 300.35 |  | tok/s |
| DEC8-FC2-LADDER | struct | 250000 | 172.6 |  | tok/s |
| DEC8-FC2-LADDER | struct | 250000 | 434.2 |  | tok/s |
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
| DEC8-Q4OPT-LADDERS | conv | 8192 | 561.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 8192 | 601.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 8192 | 714.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 8192 | 559.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 8192 | 501.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 8192 | 521.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 8192 | 590.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 8192 | 490.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 613.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 618.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 709.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 8192 | 527.45 |  | tok/s |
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
| DEC8-Q4OPT-LADDERS | conv | 65536 | 587.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 65536 | 660.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 65536 | 662.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 65536 | 515.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 443.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 486.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 555.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 65536 | 450.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 513.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 496.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 608.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 65536 | 489.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 451.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 579.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 656.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 131072 | 445.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 386.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 493.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 548.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 131072 | 410.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 559.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 519.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 591.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 131072 | 491.85 |  | tok/s |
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

2 reps/cell (medians); FlashNext native context is 262,144 — no 1M cells by design. n=1 1M-probe cells are variance-flagged separately.

### DEC4 sweep probes — 400-token cold decode

**DEC4 probe decode (400-token cold, conv/struct/prose)**
_No rows matched this query in the canonical dataset._

DEC4 cold 400-token probes are prefill+decode mixed, not steady-state; era-bounded (FlashNext model, basalt 0.6.0). Flags for two sweeps were recorded as directory names only.

## Interpretation

- At 1M on a single GPU (DEC5, DFlash2 spec-8): **241 / 543–545 / 215 tok/s**
  (conv / struct / prose), struct draft acceptance 94.5–94.6% (RC1-R05/R06;
  [findings.md](../findings.md) F1/F2). Struct decode does NOT degrade with
  depth on this hybrid-attention architecture (GDN linear-attention layers):
  the DFlash2 struct series runs 338 (short) → 545 (1M).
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
  tok/s baseline vs B 23.2 / C 21.7 / D 21.7 (n=1 probes, variance-flagged);
  the production confirmation recorded a 24.1 tok/s median over 3 reps. Keep
  the n=1-probe and n=3-confirmation scopes attached when quoting either
  (D-6I-3; [negative-results.md](../negative-results.md) §10.1).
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

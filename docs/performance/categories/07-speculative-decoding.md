# 07. Speculative decoding

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

What does speculative decoding buy on this platform, by drafter, width,
depth, window, and workload class? Where does the configuration space
turn pathological?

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
- **Drafters:** plain (no speculation); built-in MTP (1-layer drafter from
  the pack: "draft layer loaded, 571 MiB of VRAM"); external DFlash2
  (395M-parameter draft model; 5 layers, block_size 8; **no sha256 recorded
  for the checkpoint**). DMTP is **structurally unsupported**: no pack
  carries a `dmtp` section (official 20 sections; RadixArk/CAND 18) and
  `--drafter dmtp` is an engine fatal; DMTP was never measured; affected
  cells were deferred with skip records (NGC-020).
- **DEC4 sweeps (FlashNext campaign, basalt 0.6.0):** spec width 2/4/6/8;
  MTP depth 4/6/8; MTP window 8192/32768/65536 at 131,072 context; suffix
  drafting 0/3/5 at 131K. The window and suffix sweeps recorded per-run
  flags **only as directory names**; exact flag values are inference from
  naming, labeled as such wherever used.
- **DEC5 arms:** plain / built-in MTP / DFlash2 spec-8 on identical
  fixtures within each directory. Peer-share layouts recorded: 1;1 and
  0.60/0.40 (published) plus 0.50/0.50 (recovered, a third peer-share
  layout, previously zero published evidence). MTP-on-peer was never
  measured (the engine refused the launch configuration; later peer runs
  used DFlash2).

## Methodology

The DEC4 probe harness measures **cold 400-token generations**
(prefill+decode mixed); deltas in the depth/window/suffix sweeps are
small (±5%) and are not steady-state throughput; the width-2 arm is the
recorded exception (engine auto-tuner collapse;
[negative-results.md](../negative-results.md) §1), not a probe artifact.
DEC5 short-context arms are 2-pass means ± recorded sd on identical
fixtures/harness within a directory; draft telemetry logs alternate temp
0.6/0 per test. Acceptance and draft-length instrumentation is
**engine-reported, not externally validated** (standing caveat;
[limitations.md](../limitations.md) §5.3). Depth-resolved decode figures
are directory-specific; the do-not-splice rule accompanies them (findings
F2).

## Results

### Speculative width sweep (DEC4 probes)

**DEC4 spec-width sweep (2 / 4 / 6 / 8)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| — | decode_tps_conv | cold 400-token probe decode, spec width 2 | 262144 | — | NVFP4 + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | — | 245.7 |  | tok/s |
| — | decode_tps_conv | cold probe decode, spec width 8 (comparison anchor) | 262144 | — | NVFP4 + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | — | 398 |  | tok/s |

Width is not monotonic: width-2 collapsed (conv −38.1 / struct −53.4 / prose −31.4, mean −41.0; C32 exact deficits, corrections.md) into an engine auto-tuner trap (mechanism recorded verbatim). Recorded rows: the width-2 collapse probe and the width-8 comparison anchor (conv); the per-workload deficits are the C32 correction record.

Chart: [spec-width.svg](../charts/spec-width.svg) (width 2/4/6/8 × workload,
2-run means; the width-2 group carries the collapse annotation with the
GDN-split trap).

### MTP depth, window, and suffix sweeps (DEC4)

**DEC4 MTP depth / window / suffix sweeps**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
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

MTP depth 4/6/8; window 8192/32768/65536; suffix 0/3/5 at 131K. Per-run flags for the last two sweeps were recorded as directory names only (exact values are inference from naming).

### Drafter arms and depth-resolved comparison (DEC5)

**DEC5 drafter arms (plain / MTP / DFlash2 / peer-dflash2 0.50-0.50)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| — | decode_tps_struct | struct fixture short-context decode, DFlash2 spec-8 | 262144 | — | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | — | 1155 |  | tok/s |
| — | decode_tps_struct | struct fixture short-context decode, plain (no spec) | 262144 | — | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | — | 338 |  | tok/s |
| — | decode_tps_struct | struct decode at 1M, single MTP | 1000000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt 0.6.2 @ 0b31983148 | — | 315 |  | tok/s |

DFlash2 spec-8 struct 3.42× plain at 95.4% acceptance (engine-reported, not externally validated). Struct fixtures are highly draftable: a workload-conditional ceiling, not a general decode rate. The peer-dflash2 0.50/0.50 third peer-share layout is identified in the campaign records but its sweep is not part of the published measurement set. DMTP is structurally unsupported (never measured).

Chart: [spec-decode-short.svg](../charts/spec-decode-short.svg) (short-
context decode by drafter with ±sd whiskers; acceptance % and draft length
above the spec bars; struct 3.42× derived).

### Acceptance ladders and production acceptance

**Acceptance ladders and production spec-8 acceptance**
| experiment | workload | context | accept % | spec |
|---|---:|---:|---:|---:|
| DEC4-MTP-WINDOW | conv | 131072 | 70.3 | window=32768 |
| DEC4-MTP-WINDOW | conv | 131072 |  | window=8192 |
| DEC4-MTP-WINDOW | conv | 131072 |  | window=65536 |
| DEC4-MTP-WINDOW | prose | 131072 | 65.0 | window=32768 |
| DEC4-MTP-WINDOW | prose | 131072 |  | window=8192 |
| DEC4-MTP-WINDOW | prose | 131072 |  | window=65536 |
| DEC4-MTP-WINDOW | struct | 131072 | 98.0 | window=32768 |
| DEC4-MTP-WINDOW | struct | 131072 |  | window=8192 |
| DEC4-MTP-WINDOW | struct | 131072 |  | window=65536 |
| DEC4-SUFFIX | conv | 131072 |  | suffix=3 |
| DEC4-SUFFIX | conv | 131072 |  | suffix=0 |
| DEC4-SUFFIX | conv | 131072 |  | suffix=5 |
| DEC4-SUFFIX | prose | 131072 |  | suffix=3 |
| DEC4-SUFFIX | prose | 131072 |  | suffix=0 |
| DEC4-SUFFIX | prose | 131072 |  | suffix=5 |
| DEC4-SUFFIX | struct | 131072 |  | suffix=3 |
| DEC4-SUFFIX | struct | 131072 |  | suffix=0 |
| DEC4-SUFFIX | struct | 131072 |  | suffix=5 |
| DEC5-ABBA-CALIB | conv | 262144 | 69.9 | drafter=dflash2;spec=8 |
| DEC5-ABBA-CALIB | conv | 262144 | 75.6 | drafter=dflash2;spec=8 |
| DEC5-ABBA-CALIB | prose | 262144 | 64.6 | drafter=dflash2;spec=8 |
| DEC5-ABBA-CALIB | prose | 262144 | 67.3 | drafter=dflash2;spec=8 |
| DEC5-ABBA-CALIB | struct | 262144 | 95.2 | drafter=dflash2;spec=8 |
| DEC5-ABBA-CALIB | struct | 262144 | 96.0 | drafter=dflash2;spec=8 |
| DEC5-ABBA-DQ8 | conv | 262144 | 75.6 | drafter=dflash2;spec=8 |
| DEC5-ABBA-DQ8 | conv | 262144 | 68.8 | drafter=dflash2;spec=8 |
| DEC5-ABBA-DQ8 | prose | 262144 | 67.3 | drafter=dflash2;spec=8 |
| DEC5-ABBA-DQ8 | prose | 262144 | 60.6 | drafter=dflash2;spec=8 |
| DEC5-ABBA-DQ8 | struct | 262144 | 96.0 | drafter=dflash2;spec=8 |
| DEC5-ABBA-DQ8 | struct | 262144 | 95.8 | drafter=dflash2;spec=8 |
| DEC5-ABBA-KV | conv | 262144 | 75.6 | drafter=dflash2;spec=8 |
| DEC5-ABBA-KV | conv | 262144 | 72.7 | drafter=dflash2;spec=8 |
| DEC5-ABBA-KV | conv | 262144 | 72.6 | drafter=dflash2;spec=8 |
| DEC5-ABBA-KV | prose | 262144 | 67.3 | drafter=dflash2;spec=8 |
| DEC5-ABBA-KV | prose | 262144 | 64.8 | drafter=dflash2;spec=8 |
| DEC5-ABBA-KV | struct | 262144 | 96.0 | drafter=dflash2;spec=8 |
| DEC5-ABBA-KV | struct | 262144 | 94.3 | drafter=dflash2;spec=8 |
| DEC5-CPU-WORKERS | conv | 1000000 | 70.2 | drafter=dflash2;spec=8 |
| DEC5-CPU-WORKERS | conv | 1000000 | 70.2 | drafter=dflash2;spec=8 |
| DEC5-CPU-WORKERS | conv | 1000000 | 70.2 | drafter=dflash2;spec=8 |
| DEC5-CPU-WORKERS | conv | 1000000 | 70.2 | drafter=dflash2;spec=8 |
| DEC5-DUAL-FP16 | conv | 1000000 | 74.0 | drafter=mtp |
| DEC5-DUAL-FP16 | conv | 500000 | 65.2 | drafter=mtp |
| DEC5-DUAL-FP16 | prose | 1000000 | 59.0 | drafter=mtp |
| DEC5-DUAL-FP16 | prose | 500000 | 60.4 | drafter=mtp |
| DEC5-DUAL-FP16 | struct | 1000000 | 79.9 | drafter=mtp |
| DEC5-DUAL-FP16 | struct | 500000 | 78.4 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 1000000 | 67.1 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 1000000 | 69.0 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 250000 | 67.5 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 250000 | 65.5 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 32768 | 67.6 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 32768 | 70.3 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 500000 | 69.1 | drafter=mtp |
| DEC5-DUAL-LONG | conv | 500000 | 63.1 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 1000000 | 60.9 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 1000000 | 55.3 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 250000 | 57.5 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 250000 | 56.6 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 32768 | 64.6 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 32768 | 58.1 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 500000 | 59.1 | drafter=mtp |
| DEC5-DUAL-LONG | prose | 500000 | 57.9 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 1000000 | 77.1 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 1000000 | 78.1 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 250000 | 85.0 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 250000 | 78.1 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 32768 | 76.1 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 32768 | 70.9 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 500000 | 79.2 | drafter=mtp |
| DEC5-DUAL-LONG | struct | 500000 | 75.5 | drafter=mtp |
| DEC5-FINAL-SCALING | conv | short | 75.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | short | 75.3 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | short | 72.0 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 32768 | 74.7 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 32768 | 65.4 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 32768 | 68.8 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 250000 | 71.3 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 250000 | 73.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 250000 | 73.3 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 500000 | 75.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 500000 | 73.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 500000 | 74.0 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 1000000 | 69.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 1000000 | 71.3 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | conv | 1000000 | 70.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | short | 67.3 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | short | 67.4 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | short | 64.9 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 32768 | 63.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 32768 | 63.4 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 32768 | 65.9 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 250000 | 57.8 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 250000 | 61.3 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 250000 | 61.8 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 500000 | 62.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 500000 | 63.3 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 500000 | 58.7 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 1000000 | 65.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 1000000 | 65.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | prose | 1000000 | 67.4 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | short | 96.0 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | short | 95.5 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | short | 95.4 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 32768 | 94.0 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 32768 | 94.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 32768 | 95.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 250000 | 95.2 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 250000 | 96.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 250000 | 95.7 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 500000 | 94.4 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 500000 | 94.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 500000 | 95.1 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 1000000 | 94.5 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 1000000 | 94.6 | drafter=dflash2;spec=8 |
| DEC5-FINAL-SCALING | struct | 1000000 | 94.9 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 64.7 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 73.4 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 70.2 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 74.4 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 74.9 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 73.5 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 74.9 | drafter=dflash2;spec=8 |
| DEC5-FP16-TUNING | conv | 1000000 | 73.4 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | conv | 1000000 | 67.2 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | conv | 250000 | 71.3 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | conv | 32768 | 74.7 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | conv | 500000 | 75.2 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | prose | 1000000 | 65.2 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | prose | 250000 | 57.8 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | prose | 32768 | 63.1 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | prose | 500000 | 62.4 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | struct | 1000000 | 94.6 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | struct | 250000 | 95.2 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | struct | 32768 | 94.0 | drafter=dflash2;spec=8 |
| DEC5-LONG-DECODE | struct | 500000 | 94.4 | drafter=dflash2;spec=8 |
| DEC5-PEER-DFLASH2 | conv | 32768 | 74.9 | drafter=dflash2;spec=8 |
| DEC5-PEER-DFLASH2 | conv | 500000 | 71.2 | drafter=dflash2;spec=8 |
| DEC5-PEER-DFLASH2 | prose | 32768 | 63.1 | drafter=dflash2;spec=8 |
| DEC5-PEER-DFLASH2 | prose | 500000 | 55.7 | drafter=dflash2;spec=8 |
| DEC5-PEER-DFLASH2 | struct | 32768 | 93.9 | drafter=dflash2;spec=8 |
| DEC5-PEER-DFLASH2 | struct | 500000 | 94.4 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | conv | 1000000 | 74.2 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | conv | 1000000 | 71.3 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | conv | 1000000 | 74.4 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | prose | 1000000 | 73.4 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | prose | 1000000 | 65.1 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | prose | 1000000 | 64.9 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | struct | 1000000 | 94.6 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | struct | 1000000 | 94.6 | drafter=dflash2;spec=8 |
| DEC5-PEER-MILLION | struct | 1000000 | 94.3 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | conv | 262144 | 69.7 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | conv | 262144 | 69.9 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | conv | 262144 | 69.8 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | prose | 262144 | 64.6 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | prose | 262144 | 64.6 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | struct | 262144 | 95.3 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | struct | 262144 | 95.2 | drafter=dflash2;spec=8 |
| DEC5-PLE-IO | struct | 262144 | 95.2 | drafter=dflash2;spec=8 |
| DEC5-SINGLE-SPEC | conv | 262144 | 69.3 | drafter=dflash2;spec=8 |
| DEC5-SINGLE-SPEC | conv | 262144 | 68.2 | drafter=mtp |
| DEC5-SINGLE-SPEC | prose | 262144 | 64.6 | drafter=dflash2;spec=8 |
| DEC5-SINGLE-SPEC | prose | 262144 | 63.4 | drafter=mtp |
| DEC5-SINGLE-SPEC | struct | 262144 | 95.4 | drafter=dflash2;spec=8 |
| DEC5-SINGLE-SPEC | struct | 262144 | 75.3 | drafter=mtp |
| DEC5-SPLIT | conv | 262144 | 70.3 | drafter=mtp |
| DEC5-SPLIT | prose | 262144 | 61.1 | drafter=mtp |
| DEC5-SPLIT | struct | 262144 | 85.1 | drafter=mtp |
| DEC7-TPM-GRID | conv | 1000000 | 82 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 250000 | 80 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 32768 | 81 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 500000 | 79 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | short | 77 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 250000 | 67 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 32768 | 62 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | short | 65 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 1000000 | 72 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 250000 | 78 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 32768 | 84 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 500000 | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | short | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 1000000 | 73 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 250000 | 77 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 32768 | 77 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | 500000 | 73 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | conv | short | 70 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 1000000 | 73 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 250000 | 71 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 32768 | 70 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 500000 | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | short | 69 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 250000 | 72 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 32768 | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | short | 61 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 1000000 | 66 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 250000 | 65 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 32768 | 64 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 500000 | 66 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | short | 61 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 1000000 | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 250000 | 65 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 32768 | 64 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | 500000 | 65 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | prose | short | 62 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 1000000 | 85 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 250000 | 99 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 32768 | 99 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 500000 | 99 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | short | 69 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 250000 | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 32768 | 67 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | short | 64 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 1000000 | 75 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 250000 | 99 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 32768 | 100 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 500000 | 99 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | short | 78 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 1000000 | 75 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 250000 | 98 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 32768 | 100 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | 500000 | 99 | drafter=dflash2;spec=8 |
| DEC7-TPM-GRID | struct | short | 58 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 250000 | 77 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 32768 | 75 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | short | 77 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 250000 | 67 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 32768 | 80 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | short | 65 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 250000 | 72 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 32768 | 89 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | short | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 250000 | 72 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | 32768 | 77 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | conv | short | 69 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 250000 | 71 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 32768 | 71 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | short | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 250000 | 74 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 32768 | 61 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | short | 61 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 250000 | 63 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 32768 | 64 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | short | 60 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 250000 | 67 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | 32768 | 68 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | prose | short | 62 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 250000 | 97 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 32768 | 100 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | short | 70 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 250000 | 63 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 32768 | 69 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | short | 64 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 250000 | 98 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 32768 | 100 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | short | 78 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 250000 | 99 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | 32768 | 100 | drafter=dflash2;spec=8 |
| DEC7-TPM-P2 | struct | short | 58 | drafter=dflash2;spec=8 |
| DEC7-UPGRADE | upgrade-phase-B-probe | short | 69 |  |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (a post) |  | 75.1 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (b baseline) |  | 66.8 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (b post) |  | 75.2 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (c post) |  | 75.3 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (d baseline) |  | 63.0 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (d post) |  | 73.7 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (e-cand-dflash2 post) |  | 69.5 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance capture (kv baseline) |  | 69.5 | drafter=dflash2;spec=8 |
| DEC8-SPEC-ACCEPT | spec-acceptance stream-phase (CAND e-cand stream window) |  | 75.0 | drafter=dflash2;spec=8 |

Acceptance is engine-reported, not externally validated (standing caveat). Rendered DEC5 struct cells span 94.0–96.1% across ladder scopes; findings.md F2 quotes 94.0–95.2% for the long-decode single series vs MTP 70.9–78.1% (evidence RC1-R05..R09/R12/R14; MTP acceptance rows are not retained in the published set). CAND supersession 69.5%→75.0% stream-phase (C24 correction recorded; campaign-record narrative).

## Interpretation

- **Width is not monotonic.** Width 2 collapsed: 245.7/235.9/225.9 tok/s
  (conv/struct/prose) vs ~398/507/329 at width 8. Exact 2-run-mean deficits
  vs width 8: conv −38.1%, struct −53.4%, prose −31.4% (mean −41.0%; the
  study's −40% headline is a rounded characterization; C32). Mechanism
  recorded verbatim in the run's engine log: the auto-tuner chose a GDN-
  mixer split at T=2 windows ("saves 0.33 ms per 2.0-token window, costs
  0.26 (1.00 GB of experts off the peer, read as decode misses) -> split"),
  shrinking the expert cache 9512→9206 slots and staging 168 MiB of GDN
  state to the peer per request (~12.5 ms/window). Width 4 was best for
  conv/prose (406–410); width 8 best for struct (506–508); production
  avoided width 2 (RC1-R32; decision record 004).
- **DFlash2 spec-8 on short-context struct: 3.42× plain at 95.4%
  acceptance** (draft length 6.44): a **workload-conditional ceiling** on
  highly-draftable structured prompts, not a general decode rate; conv/prose
  gains are 1.4–1.6×; the workload-conditional range across pairings runs
  1.41× (prose/plain) to 3.42× (struct/plain) (RC1-R13/R14/R15; findings
  F2).
- **Depth-resolved (DEC5):** DFlash2 ≥ MTP on conv and struct at every
  depth and on prose at 500K/1M (MTP prose is equal-to-slightly-better at
  32K/250K: 432 vs 437; 376 vs 392); the struct gap widens
  non-monotonically: +62% at 32K, +67% at 250K, +65% at 500K, +73% at 1M
  (545 vs 315; derived from the plotted series). Struct acceptance
  94.0–95.2% (DFlash2) vs 70.9–78.1% (MTP). Short-context 2-pass means
  (conv/struct/prose): plain 337/338/336; MTP 508/684/477; DFlash2
  524/1155/474.
- **Acceptance supersession (DEC8):** 69.5% was a subset-traffic artifact
  (13 lines); the stream-phase 75.0% (858 lines) is the acceptance-
  comparable number; the correction is recorded, not silently applied
  (C24).
- The recovered peer-dflash2 0.50/0.50 sweep is a third peer-share layout
  beyond the published 1;1 and 0.60/0.40; it joins the topology record in
  [category 04](04-single-vs-dual-gpu.md). The 400-token cold probes are
  not steady-state: the depth/window/suffix deltas (±5% class) describe
  cold-probe behavior only.

## Limitations

- Acceptance/draft-length instrumentation is engine-reported, not
  externally validated (limitations §5.3).
- DEC4 sweep values are cold 400-token probes, not steady-state decode;
  the width-2 collapse is a real recorded configuration failure (two dirs
  per width agreed; the mechanism line is verbatim in engine.log), not a
  probe artifact.
- The suffix and MTP-window sweeps recorded per-run flags only as directory
  names; exact flag values are inference from naming (limitations §3.7).
- DMTP is structurally unsupported (no pack carries a `dmtp` section;
  engine fatal); it was never measured; skip records are preserved
  (NGC-020).
- Drafter boundary: plain/MTP (early DEC5) vs DFlash2 (all RadixArk-era
  serving configs); the DFlash2 checkpoint has no recorded sha256; upstream
  acceptance tables were measured on different hardware, not this machine
  (limitations §4.3).
- Depth-resolved ladders are directory-specific; the do-not-splice rule
  (10–23% cross-ladder divergence at 250K/500K) accompanies every depth
  claim (findings F2; limitations §3.16).
- Fixture workloads are synthetic and opaque; "struct" is highly draftable:
  3.4× is a workload-conditional ceiling, never a general decode rate.
- Whether other engine versions fixed the width-2 auto-tuner trap is
  unknown ([negative-results.md](../negative-results.md) §1).
- The DEC5 short-context arm means carry ±sd over only 2 passes
  (limitations §5.1); the calibration-family ±sd tables are retained but
  cover 2 samples.

## Evidence

- Evidence records: RC1-R13/R14/R15 (DEC5 short-context arms),
  RC1-R32 (DEC4 width sweep), RC1-R05…R09/R12 (depth-resolved),
  NGC-020 (DMTP skip records), CMP7-001…016 (DEC7 acceptance context),
  plus recovery records (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Case study: [quantization and efficiency](../case-studies/quantization-and-efficiency.md)
  (drafter arms, KV precision, pack calibration). Related categories:
  [02 decode](02-decode-throughput.md) ·
  [04 single vs dual GPU](04-single-vs-dual-gpu.md) ·
  [15 negative and inconclusive results](15-negative-inconclusive.md).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).
- Historical references (pre-basalt eras, separate table):
  [`../data/historical-references.csv`](../data/historical-references.csv)
  NInfer-era acceptance rows are attributed upstream references (raw
  report dirs absent), not controlled comparisons; the December 1 record's
  engine/model attribution is unresolved (C34).

# 04. Single GPU versus dual GPU

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

What does the second RTX 5090 buy on this platform: one shared model
(expert placement, layer-split), independent serving instances, and the
FlashNext dual era? At what measured cost does each option pay?

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (two independent 32 GiB budgets, GPU0
  MSI / GPU1 PNY), PCIe Gen4 x16 per GPU, no NVLink (same NUMA node via
  PCIe host bridges); AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC
  quad-channel. Both cards run non-stock owner-configured GPU tuning
  (LACT VRAM overclock + custom fan curves; spot readings are not
  sustained benchmark clocks; historical per-campaign applicability
  under separate investigation), and platform PCIe P2P is non-stock
  (patched campaign-era driver, credited upstream, enabled throughout
  benchmarking, owner-confirmed). Figures reflect the platform as
  configured at measurement time; no stock-performance claim. Full
  detail, disclosures, and provenance classes:
  [hardware-and-software.md](../hardware-and-software.md).
- **P2P vs engine-level placement:** platform-level P2P availability is
  distinct from engine-level transport choices: the DEC4 A/B explicitly
  enabled/disabled particular P2P data paths per arm on a patched
  platform, while later campaigns' dual-GPU work used engine-side
  expert placement over PCIe and is not P2P-dependent. No P2P
  inference-speedup claim exists (zero end-to-end gain;
  [category 14](14-p2p-and-pcie.md)).
- **Topologies exercised:** DEC5: single GPU 0; dual peer (gpu-share 1;1
  and 0.60/0.40 variants); dual layer-split (K=19 and layers 20–39, with
  MTP); two independent instances (one per GPU, `--max-running 1` each).
  DEC7: single-GPU lanes (the 0.7.x-era Qwen4 dual retest was **skipped**).
  DEC8 FC2: FlashNext single/dual (v0.7.3 era, separate model family).
- **Peer-share layouts recorded:** 1;1 and 0.60/0.40 (published) plus
  0.50/0.50 (recovered, a third peer-share layout with previously zero
  published evidence). Expert-cache layouts at the 1M prompt-split: int8
  2048+8192 (the only layout that split the 1M prompt), int8 5120+5120, fp16
  2048+8192 (both fell back to single-card reads).

## Methodology

The placement-policy confound is structural: dual runs carry the standing
engine warning "device-planned MoE tail is off: an expert format the
kernels do not cover": GPU count and expert-placement policy moved
together, so this category is not a clean GPU-count experiment
([limitations.md](../limitations.md) §2.12). Topology vocabulary (do not
conflate): expert placement (peer/gpu-share) is not tensor parallelism:
zero TP measurements exist on this platform; TP appears only as
evaluated-and-rejected design reasoning ([decision record 002](../../decision-records/002-expert-split-not-tensor-parallel.md));
layer-split is not pipeline parallelism: pipeline parallelism was never
tested. The 1.93× instance figure is a short-output 128K-retrieval
aggregate (a derived sum of two per-instance rates), one request per
server; not continuous batching, not sustained long-form generation. FC2
arms are exploratory: strict batch-identity failed on both FlashNext
arms (NGC-016) and sustained workloads were owner-shortened to ~15 min.

## Results

### DEC5 topologies by context

**DEC5 topology comparison by context (single vs dual-peer; KV int8 vs fp16)**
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

Placement-policy confound: expert placement moved with GPU count ("device-planned MoE tail is off"); not a clean GPU-count experiment. The gpu column carries the recorded topology (single / dual-peer); the quant column carries KV precision and peer split (the recorded dual variants). Expert splitting is not tensor parallelism (zero TP measurements exist; DR 002 evaluated-and-rejected).

### FC2 FlashNext single vs dual (exploratory, v0.7.3 era)

**DEC8 FC2 FlashNext single (C) vs dual (D)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC8-FC2-LADDER | decode_tps | conv | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 186.65 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 354.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 204.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 196.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 314.85 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 216.1 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 135.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 384.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 186.4 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 226.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 415.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 200.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 203.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 312.4 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 219.8 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 192.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 441.75 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 176.8 |  | tok/s |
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

FC2 dual is exploratory: strict batch-identity failed both arms (NGC-016), never presented as a correctness pass. Power ≈1.78× for ≈1.82× throughput (≈energy-neutral); verdict: does not justify dedicating either GPU.

### Instance scaling and 8-slot aggregates

**Instance scaling, 8-slot aggregates, and layer-split**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| — | instance0_decode_tps | simultaneous 128K retrieval instance GPU0 | 128000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt (server-mode) | — | 899.7 |  | tok/s |
| — | instance1_decode_tps | simultaneous 128K retrieval instance GPU1 | 128000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt (server-mode) | — | 791.6 |  | tok/s |
| — | aggregate_decode_tps | simultaneous 128K retrieval, 2 independent instances | 128000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt (server-mode) | — | 1691.3 |  | tok/s |
| — | concurrent_decode_aggregate_tps | D8 8-slot active concurrency, short prompts, n=8 | short | — | FP8 HC / int8 dense | basalt v0.7.1 @ 7f065b409ba3 | — | 1305.75 |  | tok/s |

Two independent instances (1.93× aggregate) is short-output 128K retrieval scope: not continuous batching, not sustained long-form. Layer-split ≠ pipeline parallelism (never tested). The 8-slot aggregate row is the DEC7-D8 concurrency summary; DEC7/DEC8 concurrency-grid aggregates are in category 08; per-slot KV byte accounting is in t05_kv.

Chart: [instance-scaling.svg](../charts/instance-scaling.svg) (isolated
878.0 vs simultaneous GPU0 899.7 / GPU1 791.6 tok/s; the 1,691.3 aggregate
as a distinct derived-sum bar; per-instance deltas; batching-scope text).

### Expert reads over PCIe

**Expert reads over PCIe (dual/peer decode)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| — | expert_reads_over_pcie_pct | decode expert-read placement across dual/peer runs | 32768-1000000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt 0.6.2 @ 0b31983148 | — | 12.6–74.7 |  | % |

12.6–74.7% overall (C7 corrected); plotted final-scaling dual runs 22.8–37.5%; cache-experiment dual 65.7–74.7%. This is the measured mechanism behind the dual-GPU decode cost.

Chart: [pcie-expert-reads.svg](../charts/pcie-expert-reads.svg) (% of decode
expert reads crossing PCIe, per configuration family + overall;
placement-policy confound note).

## Interpretation

- **Prefill wins at depth:** dual-peer runs 1.5–1.82× single at ≥250K
  (250K: 8.660 vs 14.664 s; 500K: 19.218 vs 33.519 s; 1M: 48.327 vs
  87.744 s); parity at 32K with a first-request warm-up artifact on the
  dual arm. The range spans recorded dual layouts (17.1k–20.9k tok/s at 1M;
  C9). The 1M prompt-split win exists in exactly one recorded expert-cache
  layout (int8 2048+8192: 20,843.3–20,923.6 tok/s); other layouts fell back
  to single-card reads ("999993 tokens do not fit CUDA1's slots";
  RC1-R30).
- **Decode usually doesn't win:** single ≥ dual at every matched depth
  except 1M on the shipped ladder; dual loses up to 32.8% at 32K–500K
  (10.8–32.8% across the plotted configs; the study's corrected range is
  2.4–32.8% config-dependent, and the 2.4% floor's underlying configuration
  is not itemized in the shipped dataset (C4; findings F3). At 1M, near
  parity under the positive=slower convention: struct favors dual by up to
  10.7% (601 vs 543), prose 1.4% slower (212 vs 215), conv parity within
  noise (242 vs 241).
- **Mechanism measured:** 12.6–74.7% of decode expert reads cross
  PCIe/other-GPU across recorded dual/peer configurations (plotted
  final-scaling dual runs 22.8–37.5%; cache-experiment dual runs
  65.7–74.7%; C7); single-GPU runs keep every expert resident.
- **Layer-split is not a decode win:** 131K prefill 27,437 ±72 tok/s
  (1.53× single) but decode worse than single-MTP on all three workloads
  (468/632/428 vs 508/684/477); loaded 27.6 GiB vs single 19.4; at 1M, dual
  layer-split MTP decode (207/309/195) slightly worse than single MTP
  (214/315/190) (RC1-R16;
  [case study 1](../case-studies/dual-gpu-pcie-tradeoff.md)).
- **Independent instances:** 899.7 + 791.6 = **1,691.3 tok/s aggregate =
  1.93×** the 878.0 tok/s single-instance rate (aggregate is a derived sum;
  RC1-R20). Per-instance contention is asymmetric (GPU0 +2.5%, GPU1
  −9.8%; the aggregate is the flattering framing); wall time is dominated
  by ~7.0–7.3 s of 128K prefill with ~0.14 s decode phases (C10). Scope:
  short-output retrieval (118–125 completion tokens), not continuous
  batching; capacity beyond two instances was never exercised.
- **FlashNext dual era (DEC8 FC2, separate family, exploratory):** decode
  +70…+90%, prefill +10…+52%, 250K TTFT 24.95 → 16.77 s (−33%), useful/h
  938.9 → 1,707.7 (+81.9%) at ≈energy-neutral net (0.370 → 0.359 Wh/task);
  the dual arm draws ≈1.78× the single-arm power (647.0/364.0 = 1.7775; the
  campaign record quotes 1.77×; C30), and the single-arm 364 W is a
  campaign-record figure (its telemetry was lost to a resumed-session
  overwrite). The campaign verdict was that FlashNext does not justify
  dedicating either GPU; strict batch-identity failed on both arms
  (NGC-016); never presented as a correctness pass.
- **8-slot aggregates (DEC7, recovered):** A 921.9 / B 945.4 / C 934.4 /
  D 1468.3 tok/s identity runs at 8 slots; campaign-local letters (C26);
  full concurrency treatment in
  [category 08](08-concurrent-serving.md).

## Limitations

- **Placement-policy confound:** topology and expert-placement policy
  differ between arms ("device-planned MoE tail is off"); not a clean
  GPU-count experiment (limitations §2.12).
- All Qwen4 dual evidence is 0.6.2-era; the 0.7.x-era Qwen4 dual retest was
  skipped; newer-era dual figures exist only for the FlashNext family.
- **Expert splitting is not tensor parallelism:** zero TP measurements
  exist on this platform; TP was evaluated-and-rejected as a design option
  with zero local data ([decision record 002](../../decision-records/002-expert-split-not-tensor-parallel.md)).
  Layer-split is not pipeline parallelism (never tested).
- The 1.93× figure is short-output 128K-retrieval scope (one request per
  server), not continuous batching and not sustained long-form generation;
  capacity beyond 2 instances was never exercised.
- FC2 dual is exploratory: strict batch-identity failed on both arms
  (owner-approved amendment; NGC-016); sustained workloads were
  owner-shortened to ~15 min.
- Dual 32K-cold lacked the harness calibration warm-up (limitations §2.10).
- The dual-fp16 1M decode outlier (152/188/158 tok/s with expert-cache hit
  collapse 47.7–68.5%) is not representative; the later re-run
  (224/578/203) is published with the mechanism (RC1-R31).
- GPU1 VRAM bandwidth: failed probe read in 10 of 12 DEC4 runs; working
  reads 1590/1592 GB/s in spec-comparison run-4/5 (C40); no systematic
  GPU1 characterization.
- Power figures are GPU telemetry, never wall power; the 364 W single-arm
  figure is campaign-record (telemetry lost; C30); the 600 W figure is a
  configured limit, never consumption
  ([power-and-efficiency.md](../power-and-efficiency.md)).
- Campaign-era tuning applicability is unverified (owner-reported LACT VRAM
  overclock + fan curves; exact settings under separate investigation):
  thermal/VRAM/power figures reflect the platform as configured, not stock
  behavior.

## Evidence

- Evidence records: RC1-R10/R16/R17/R18/R20/R28/R30/R31 (DEC5 topologies),
  CMP7-001…016 (DEC7 8-slot), NGC-007/015/016 (DEC8 FC2), plus recovery
  records (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Decision records: [001: two lanes, one GPU each](../../decision-records/001-two-lanes-one-gpu-each.md)
  and [002: expert split is not tensor parallelism](../../decision-records/002-expert-split-not-tensor-parallel.md);
  the FlashNext dual verdict sits in
  [case study 1](../case-studies/dual-gpu-pcie-tradeoff.md).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/telemetry-summaries.csv`](../data/telemetry-summaries.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).

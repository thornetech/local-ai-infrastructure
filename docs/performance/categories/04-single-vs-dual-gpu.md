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

What does the second RTX 5090 buy on this platform — for one shared model
(expert placement, layer-split), for independent serving instances, and for
the FlashNext dual era — and at what measured cost?

## Configuration

- **Platform:** AMD Threadripper PRO 5955WX (16C/32T, Zen 3, single NUMA
  node, no AVX-512); Supermicro M12SWA-TF; AMI BIOS 2.4a (2025-07-17); 128 GB
  DDR4 ECC RDIMM quad-channel (4 × 32 GB — Kingston KSM32RD8/32MFR, all four
  configured at **3200 MT/s** per current system inspection; campaign
  artifacts do not log memory speed); 2× NVIDIA RTX 5090 (32 GiB each, two
  independent budgets — GPU0 MSI, GPU1 PNY); PCIe Gen4 x16 per GPU, **no
  NVLink** (both cards on the same NUMA node via PCIe host bridges). Full
  detail: [hardware-and-software.md](../hardware-and-software.md).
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
  incorporated**. Keep platform-level P2P availability distinct from
  engine-level transport choices: the DEC4 A/B explicitly enabled/disabled
  particular P2P data paths per arm on a patched platform, while later
  campaigns' dual-GPU work used engine-side expert placement over PCIe and
  is **not P2P-dependent**. Current bidirectional P2P read/write is
  system-verified; the owner confirms P2P was enabled throughout
  benchmarking. **No P2P inference-speedup claim exists** (zero
  end-to-end gain — [category 14](14-p2p-and-pcie.md)).
- **Configuration provenance discipline:** current system inspection,
  owner-confirmed historical configuration, and campaign-retained
  configuration are three distinct evidence classes and are NOT collapsed.
  No physical hardware changes occurred between benchmark configurations
  (owner-confirmed). All Qwen4 and FlashNext campaigns used the basalt
  engine (owner-confirmed; build stamps retained); the separate December 1
  historical record remains unresolved (C34).
- **Topologies exercised:** DEC5 — single GPU 0; dual peer (gpu-share 1;1
  and 0.60/0.40 variants); dual layer-split (K=19 and layers 20–39, with
  MTP); two independent instances (one per GPU, `--max-running 1` each).
  DEC7 — single-GPU lanes (the 0.7.x-era Qwen4 dual retest was **skipped**).
  DEC8 FC2 — FlashNext single/dual (v0.7.3 era, separate model family).
- **Peer-share layouts recorded:** 1;1 and 0.60/0.40 (published) plus
  0.50/0.50 (recovered — a third peer-share layout with previously zero
  published evidence). Expert-cache layouts at the 1M prompt-split: int8
  2048+8192 (the only layout that split the 1M prompt), int8 5120+5120, fp16
  2048+8192 (both fell back to single-card reads).

## Methodology

The placement-policy confound is structural: dual runs carry the standing
engine warning "device-planned MoE tail is off: an expert format the
kernels do not cover" — GPU count and expert-placement policy moved
together, so this category is **NOT a clean GPU-count experiment**
([limitations.md](../limitations.md) §2.12). Topology vocabulary (do not
conflate): expert placement (peer/gpu-share) is NOT tensor parallelism —
zero TP measurements exist on this platform; TP appears only as
evaluated-and-rejected design reasoning ([decision record 002](../../decision-records/002-expert-split-not-tensor-parallel.md));
layer-split is NOT pipeline parallelism — pipeline parallelism was never
tested. The 1.93× instance figure is a short-output 128K-retrieval
aggregate (DERIVED sum of two per-instance rates), one request per server —
NOT continuous batching, NOT sustained long-form generation. FC2 arms are
exploratory: strict batch-identity FAILED on both FlashNext arms
(NGC-016) and sustained workloads were owner-shortened to ~15 min.

## Results

### DEC5 topologies by context

**DEC5 topology comparison by context (single / dual-peer / split)**
_No rows matched this query in the canonical dataset._

Placement-policy confound: expert placement moved with GPU count ("device-planned MoE tail is off") — NOT a clean GPU-count experiment. Expert splitting is NOT tensor parallelism (zero TP measurements exist; DR 002 evaluated-and-rejected).

### FC2 FlashNext single vs dual (exploratory, v0.7.3 era)

**DEC8 FC2 FlashNext single (C) vs dual (D)**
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
| DEC8-FC1-LADDER | conv | 8192 | 692.2 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 641.35 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 637.6 |  | tok/s |
| DEC8-FC1-LADDER | conv | 8192 | 522.75 |  | tok/s |
| DEC8-FC1-LADDER | conv | 65536 | 449.75 |  | tok/s |
| DEC8-FC1-LADDER | conv | 131072 | 464.4 |  | tok/s |
| DEC8-FC1-LADDER | conv | 1000000 | 429.9 |  | tok/s |
| DEC8-FC1-LADDER | conv | 1000000 | 275.0 |  | tok/s |
| DEC8-FC1-LADDER | prose | 8192 | 611.15 |  | tok/s |
| DEC8-FC1-LADDER | prose | 65536 | 615.2 |  | tok/s |
| DEC8-FC1-LADDER | prose | 131072 | 517.05 |  | tok/s |
| DEC8-FC1-LADDER | prose | 8192 | 462.35 |  | tok/s |
| DEC8-FC1-LADDER | prose | 65536 | 441.5 |  | tok/s |
| DEC8-FC1-LADDER | prose | 131072 | 463.35 |  | tok/s |
| DEC8-FC1-LADDER | prose | 1000000 | 477.7 |  | tok/s |
| DEC8-FC1-LADDER | prose | 1000000 | 323.0 |  | tok/s |
| DEC8-FC1-LADDER | struct | 8192 | 714.7 |  | tok/s |
| DEC8-FC1-LADDER | struct | 65536 | 641.85 |  | tok/s |
| DEC8-FC1-LADDER | struct | 131072 | 591.15 |  | tok/s |
| DEC8-FC1-LADDER | struct | 8192 | 529.3 |  | tok/s |
| DEC8-FC1-LADDER | struct | 65536 | 485.55 |  | tok/s |
| DEC8-FC1-LADDER | struct | 131072 | 519.35 |  | tok/s |
| DEC8-FC1-LADDER | struct | 1000000 | 191.7 |  | tok/s |
| DEC8-FC1-LADDER | struct | 1000000 | 151.9 |  | tok/s |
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
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 250.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 511.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | conv | 1000000 | 291.8 |  | tok/s |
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
| DEC8-Q4OPT-LADDERS | prose | 1000000 | 212.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 1000000 | 379.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | prose | 1000000 | 311.2 |  | tok/s |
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
| DEC8-Q4OPT-LADDERS | struct | 1000000 | 137.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 1000000 | 21.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | struct | 1000000 | 21.7 |  | tok/s |

FC2 dual is exploratory — strict batch-identity FAILED both arms (NGC-016), never presented as a correctness pass. Power ≈1.78× for ≈1.82× throughput (≈energy-neutral); verdict: does not justify dedicating either GPU.

### Instance scaling and 8-slot aggregates

**Instance scaling, 8-slot aggregates, and layer-split**
| experiment | workload | context | value | sd | unit |
|---|---:|---:|---:|---:|---:|
|  | simultaneous 128K retrieval instance GPU0 | 128000 | 899.7 |  | tok/s |
|  | simultaneous 128K retrieval instance GPU1 | 128000 | 791.6 |  | tok/s |
|  | simultaneous 128K retrieval, 2 independent instances | 128000 | 1691.3 |  | tok/s |
|  | per-slot KV allocation (fp16) | 262144 | 177860096 |  | B |
|  | per-slot KV allocation (int8) | 262144 | 138014208 |  | B |
|  | D8 8-slot active concurrency, short prompts, n=8 | short | 1305.75 |  | tok/s |
| DEC7-CACHE | concurrent_cached |  | 21.4 |  | tok/s |
| DEC7-CACHE | concurrent_cached |  | 31.3 |  | tok/s |
| DEC7-CACHE | concurrent_cached |  | 26.1 |  | tok/s |
| DEC7-CACHE | concurrent_cached |  | 61.1 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 116.25 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 117.7 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 63.35 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 63.25 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 130.45 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 140.05 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 74.5 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 76.35 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 148.9 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 153.55 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 83.3 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 82.45 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 146.75 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 152.8 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 156.15 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 154.1 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 215.25 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 233.7 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 126.3 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 125.9 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 214.95 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 235.5 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 243.2 |  | tok/s |
| DEC7-CONC | 32k | 32768 | 235.15 |  | tok/s |
| DEC7-CONC | 64k | 64k | 65.7 |  | tok/s |
| DEC7-CONC | 64k | 64k | 65.85 |  | tok/s |
| DEC7-CONC | 64k | 64k | 34.45 |  | tok/s |
| DEC7-CONC | 64k | 64k | 34.5 |  | tok/s |
| DEC7-CONC | 64k | 64k | 73.65 |  | tok/s |
| DEC7-CONC | 64k | 64k | 75.9 |  | tok/s |
| DEC7-CONC | 64k | 64k | 40.8 |  | tok/s |
| DEC7-CONC | 64k | 64k | 40.65 |  | tok/s |
| DEC7-CONC | 64k | 64k | 80.5 |  | tok/s |
| DEC7-CONC | 64k | 64k | 81.55 |  | tok/s |
| DEC7-CONC | 64k | 64k | 42.95 |  | tok/s |
| DEC7-CONC | 64k | 64k | 42.7 |  | tok/s |
| DEC7-CONC | 64k | 64k | 80.35 |  | tok/s |
| DEC7-CONC | 64k | 64k | 80.65 |  | tok/s |
| DEC7-CONC | 64k | 64k | 78.2 |  | tok/s |
| DEC7-CONC | 64k | 64k | 76.65 |  | tok/s |
| DEC7-CONC | 64k | 64k | 116.4 |  | tok/s |
| DEC7-CONC | 64k | 64k | 121.05 |  | tok/s |
| DEC7-CONC | 64k | 64k | 65.15 |  | tok/s |
| DEC7-CONC | 64k | 64k | 64.8 |  | tok/s |
| DEC7-CONC | 64k | 64k | 118.95 |  | tok/s |
| DEC7-CONC | 64k | 64k | 121.55 |  | tok/s |
| DEC7-CONC | 64k | 64k | 113.55 |  | tok/s |
| DEC7-CONC | 64k | 64k | 110.05 |  | tok/s |
| DEC7-CONC | short | short | 382.2 |  | tok/s |
| DEC7-CONC | short | short | 475.7 |  | tok/s |
| DEC7-CONC | short | short | 426.55 |  | tok/s |
| DEC7-CONC | short | short | 416.7 |  | tok/s |
| DEC7-CONC | short | short | 409.65 |  | tok/s |
| DEC7-CONC | short | short | 582.55 |  | tok/s |
| DEC7-CONC | short | short | 458.5 |  | tok/s |
| DEC7-CONC | short | short | 442.65 |  | tok/s |
| DEC7-CONC | short | short | 359.35 |  | tok/s |
| DEC7-CONC | short | short | 555.1 |  | tok/s |
| DEC7-CONC | short | short | 475.7 |  | tok/s |
| DEC7-CONC | short | short | 467.9 |  | tok/s |
| DEC7-CONC | short | short | 343.2 |  | tok/s |
| DEC7-CONC | short | short | 519.4 |  | tok/s |
| DEC7-CONC | short | short | 699.5 |  | tok/s |
| DEC7-CONC | short | short | 848.95 |  | tok/s |
| DEC7-CONC | short | short | 380.25 |  | tok/s |
| DEC7-CONC | short | short | 668.45 |  | tok/s |
| DEC7-CONC | short | short | 533.9 |  | tok/s |
| DEC7-CONC | short | short | 558.2 |  | tok/s |
| DEC7-CONC | short | short | 383.0 |  | tok/s |
| DEC7-CONC | short | short | 634.65 |  | tok/s |
| DEC7-CONC | short | short | 938.2 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 225.95 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 230.5 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 235.5 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 234.65 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 236.05 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 131.75 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 131.25 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 70.3 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 60.6 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 57.6 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 51.75 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 36.45 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 74.75 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 78.05 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 79.7 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 42.2 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 144.2 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 150.1 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 154.75 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 150.25 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 152.3 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 151.6 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 221.8 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 231.75 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 236.7 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 136.25 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 132.5 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 130.55 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 143.65 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 148.6 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 151.95 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 154.1 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 82.65 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 204.9 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 226.4 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 137.5 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 126.05 |  | tok/s |
| DEC8-CONC-GRIDS | 32k | 32768 | 125.15 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 535.4 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 693.25 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 863.45 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 985.3 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 749.95 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 303.3 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 439.25 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 420.2 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 101.2 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 154.85 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 215.55 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 144.65 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 231.45 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 304.25 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 328.6 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 231.55 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 459.75 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 550.05 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 716.05 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 326.4 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 567.45 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 772.9 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 326.55 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 682.0 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 1032.6 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 348.15 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 446.8 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 654.45 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 341.6 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 531.9 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 633.4 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 720.65 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 563.0 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 382.6 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 665.0 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 577.1 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 523.45 |  | tok/s |
| DEC8-CONC-GRIDS | short | short | 559.25 |  | tok/s |

Two independent instances (1.93× aggregate) is short-output 128K retrieval scope — NOT continuous batching, NOT sustained long-form. Layer-split ≠ pipeline parallelism (never tested).

Chart: [instance-scaling.svg](../charts/instance-scaling.svg) (isolated
878.0 vs simultaneous GPU0 899.7 / GPU1 791.6 tok/s; the 1,691.3 aggregate
as a distinct DERIVED-sum bar; per-instance deltas; batching-scope text).

### Expert reads over PCIe

**Expert reads over PCIe (dual/peer decode)**
| experiment | workload | context | value | sd | unit |
|---|---:|---:|---:|---:|---:|
|  | decode expert-read placement across dual/peer runs | 32768-1000000 |  |  | % |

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
  to single-card reads ("999993 tokens do not fit CUDA1's slots" —
  RC1-R30).
- **Decode usually doesn't win:** single ≥ dual at every matched depth
  except 1M on the shipped ladder; dual loses up to 32.8% at 32K–500K
  (10.8–32.8% across the plotted configs; the study's corrected range is
  2.4–32.8% config-dependent, and the 2.4% floor's underlying configuration
  is not itemized in the shipped dataset — C4; findings F3). At 1M, near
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
  1.93×** the 878.0 tok/s single-instance rate (aggregate is a DERIVED sum;
  RC1-R20). Per-instance contention is asymmetric (GPU0 +2.5%, GPU1
  −9.8% — the aggregate is the flattering framing); wall time is dominated
  by ~7.0–7.3 s of 128K prefill with ~0.14 s decode phases (C10). Scope:
  short-output retrieval (118–125 completion tokens), NOT continuous
  batching; capacity beyond two instances was never exercised.
- **FlashNext dual era (DEC8 FC2, separate family, exploratory):** decode
  +70…+90%, prefill +10…+52%, 250K TTFT 24.95 → 16.77 s (−33%), useful/h
  938.9 → 1,707.7 (+81.9%) at ≈energy-neutral net (0.370 → 0.359 Wh/task);
  the dual arm draws ≈1.78× the single-arm power (647.0/364.0 = 1.7775; the
  campaign record quotes 1.77× — C30), and the single-arm 364 W is a
  campaign-record figure (its telemetry was lost to a resumed-session
  overwrite). The campaign verdict was that FlashNext does NOT justify
  dedicating either GPU; strict batch-identity FAILED on both arms
  (NGC-016) — never presented as a correctness pass.
- **8-slot aggregates (DEC7, recovered):** A 921.9 / B 945.4 / C 934.4 /
  D 1468.3 tok/s identity runs at 8 slots — campaign-local letters (C26);
  full concurrency treatment in
  [category 08](08-concurrent-serving.md).

## Limitations

- **Placement-policy confound:** topology AND expert-placement policy
  differ between arms ("device-planned MoE tail is off") — NOT a clean
  GPU-count experiment (limitations §2.12).
- All Qwen4 dual evidence is 0.6.2-era; the 0.7.x-era Qwen4 dual retest was
  skipped — newer-era dual figures exist only for the FlashNext family.
- **Expert splitting is NOT tensor parallelism:** zero TP measurements
  exist on this platform; TP was evaluated-and-rejected as a design option
  with zero local data ([decision record 002](../../decision-records/002-expert-split-not-tensor-parallel.md)).
  Layer-split is NOT pipeline parallelism (never tested).
- The 1.93× figure is short-output 128K-retrieval scope (one request per
  server), NOT continuous batching and NOT sustained long-form generation;
  capacity beyond 2 instances was never exercised.
- FC2 dual is exploratory: strict batch-identity FAILED on both arms
  (owner-approved amendment; NGC-016); sustained workloads were
  owner-shortened to ~15 min.
- Dual 32K-cold lacked the harness calibration warm-up (limitations §2.10).
- The dual-fp16 1M decode outlier (152/188/158 tok/s with expert-cache hit
  collapse 47.7–68.5%) is not representative; the later re-run
  (224/578/203) is published with the mechanism (RC1-R31).
- GPU1 VRAM bandwidth was never measured (the probe reports 0 for the peer
  card).
- Power figures are GPU telemetry, never wall power; the 364 W single-arm
  figure is campaign-record (telemetry lost — C30); the 600 W figure is a
  configured limit, never consumption
  ([power-and-efficiency.md](../power-and-efficiency.md)).
- Campaign-era tuning applicability is unverified (owner-reported LACT VRAM
  overclock + fan curves; exact settings under separate investigation) —
  thermal/VRAM/power figures reflect the platform as configured, not stock
  behavior.

## Evidence

- Evidence records: RC1-R10/R16/R17/R18/R20/R28/R30/R31 (DEC5 topologies),
  CMP7-001…016 (DEC7 8-slot), NGC-007/015/016 (DEC8 FC2), plus Phase 6J
  recovery records (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Decision records: [001 — two lanes, one GPU each](../../decision-records/001-two-lanes-one-gpu-each.md)
  and [002 — expert split is not tensor parallelism](../../decision-records/002-expert-split-not-tensor-parallel.md);
  the FlashNext dual verdict sits in
  [case study 1](../case-studies/dual-gpu-pcie-tradeoff.md).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/telemetry-summaries.csv`](../data/telemetry-summaries.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).

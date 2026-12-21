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

How do prefill, decode, memory, and cache behavior scale with context
depth on this platform? Configured context and measured context are
distinct numbers throughout; each table labels which one it reports.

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
- **Configured vs measured (the discipline of this category):** maximum
  configured context is 1,048,576 (2²⁰); maximum demonstrated context is
  1,000,000 tokens (decimal 10⁶); these are distinct and never merged.
  Tested depths per campaign: DEC4, 400-token cold probes and 131,072-
  context bench tables (fixtures were prepared at 8,192 / 32,768 / 131,072 /
  204,800; **the 204,800 set was never used by any experiment**); DEC5,
  short through 1,000,000, including the 996,223-token reproduction prompt
  (distinct from the exact 10⁶ fixture) and a 262,144 KV-accounting context;
  DEC7, short≈4K (actual prompt tokens recorded per cell, e.g. 249,839
  @250K, 999,862 @1M), 32,768 / 250,000 / 500,000 / 1,000,000 (B omits
  500K/1M by design) plus a 65,536 concurrency grid; DEC8, ladders
  short..250K with n=1 1M probes (variance-flagged); FlashNext native
  context is 262,144, so there are **no 1M cells for that family by design**.

## Methodology

The DEC5 batch engine allocated full 1M KV slots in **every** batch run
regardless of tested depth: the kv-slot allocation line is identical in all
engine logs. Allocation ≠ usage: this is the reason configured-vs-measured
must stay distinct, and it supports the "RESIDENT backing is elastic"
record (RC1-R24). Cold status is proven per row (serve lines log `0
reused`; validation logs `cached_tokens: 0`); warm rows log reuse % per
request. KV accounting distinguishes **allocated** (session KV at full
context, engine kv-slot totals), **resident** (elastic-backed cells), and
**peak** (observed VRAM ceiling incl. weights/caches): distinct numbers
that are never interchanged ([limitations.md](../limitations.md) §6.3).
Throughput classes (peak / sustained / per-request / aggregate) are defined
in [methodology.md](../methodology.md) §1.

## Results

### Depth matrix across campaigns

**Context depth → prefill / decode / VRAM (across campaigns)**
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
| DEC4-CCD | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=0;CCD_GROUPS=0 | 392.5–393.0 |  | tok/s |
| DEC4-CCD | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1;CCD_GROUPS=0 | 392.4–393.4 |  | tok/s |
| DEC4-CCD | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1;CCD_GROUPS=1 | 392.6–393.4 |  | tok/s |
| DEC4-CCD | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=0 | 393.2–394.8 |  | tok/s |
| DEC4-CCD | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1 | 392.8–393.3 |  | tok/s |
| DEC4-CCD | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=0;CCD_GROUPS=0 | 327.0–328.9 |  | tok/s |
| DEC4-CCD | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1;CCD_GROUPS=0 | 327.3–329.1 |  | tok/s |
| DEC4-CCD | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1;CCD_GROUPS=1 | 327.4–328.0 |  | tok/s |
| DEC4-CCD | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=0 | 330.0–330.3 |  | tok/s |
| DEC4-CCD | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1 | 327.4–328.5 |  | tok/s |
| DEC4-CCD | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=0;CCD_GROUPS=0 | 509.6–510.4 |  | tok/s |
| DEC4-CCD | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1;CCD_GROUPS=0 | 505.1–510.3 |  | tok/s |
| DEC4-CCD | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1;CCD_GROUPS=1 | 508.7–510.3 |  | tok/s |
| DEC4-CCD | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=0 | 504.9–513.1 |  | tok/s |
| DEC4-CCD | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | CCD_PIN=1 | 509.5–510.1 |  | tok/s |
| DEC4-EXP-BASELINE | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | engine=prod | 395.5–396.2 |  | tok/s |
| DEC4-EXP-BASELINE | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | engine=experimental | 392.9–398.5 |  | tok/s |
| DEC4-EXP-BASELINE | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | engine=prod | 330.5–331.0 |  | tok/s |
| DEC4-EXP-BASELINE | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | engine=experimental | 329.5–330.6 |  | tok/s |
| DEC4-EXP-BASELINE | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | engine=prod | 510.3–512.2 |  | tok/s |
| DEC4-EXP-BASELINE | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | engine=experimental | 509.7–512.4 |  | tok/s |
| DEC4-GOVERNOR | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | workers=15 | 392.9–397.4 |  | tok/s |
| DEC4-GOVERNOR | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | workers=8 | 388.4–389.5 |  | tok/s |
| DEC4-GOVERNOR | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | workers=15 | 327.9–328.3 |  | tok/s |
| DEC4-GOVERNOR | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | workers=8 | 319.1–323.3 |  | tok/s |
| DEC4-GOVERNOR | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | workers=15 | 508.1–509.2 |  | tok/s |
| DEC4-GOVERNOR | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | workers=8 | 494.1–504.1 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_conv | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=32768 | 380.2 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_conv | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=8192 | 384.8–389.8 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_conv | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=65536 | 353.8–354.4 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_prose | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=32768 | 338.3 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_prose | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=8192 | 343.9–343.9 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_prose | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=65536 | 335.9–336.6 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_struct | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=32768 | 648.2 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_struct | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=8192 | 654.2–654.9 |  | tok/s |
| DEC4-MTP-WINDOW | decode_tps_struct | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | window=65536 | 629.9–630.6 |  | tok/s |
| DEC4-P2P-HEAD | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | P2P_HEAD=0 | 398.2–399.5 |  | tok/s |
| DEC4-P2P-HEAD | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | P2P_HEAD=1 | 395.2–399.6 |  | tok/s |
| DEC4-P2P-HEAD | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | P2P_HEAD=0 | 330.2–332.9 |  | tok/s |
| DEC4-P2P-HEAD | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | P2P_HEAD=1 | 330.8–331.0 |  | tok/s |
| DEC4-P2P-HEAD | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | P2P_HEAD=0 | 511.1–511.8 |  | tok/s |
| DEC4-P2P-HEAD | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 + experimental unstamped | P2P_HEAD=1 | 511.5–512.2 |  | tok/s |
| DEC4-PROFILING | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | arm=A | 395.9 |  | tok/s |
| DEC4-PROFILING | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | arm=B | 90.9 |  | tok/s |
| DEC4-PROFILING | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | arm=A | 328.1 |  | tok/s |
| DEC4-PROFILING | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | arm=B | 83.5 |  | tok/s |
| DEC4-PROFILING | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | arm=A | 510.1 |  | tok/s |
| DEC4-PROFILING | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | arm=B | 83.3 |  | tok/s |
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
| DEC4-SPEC-WIDTH | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=4 | 405.9–410.3 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=6 | 387.8–392.9 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=2 | 247.2 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_conv | conv | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=8 | 398.6 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=4 | 341.2–344.7 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=6 | 336.1–338.7 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=2 | 225.9–226.0 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_prose | prose | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=8 | 330.3 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=4 | 451.2–464.4 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=6 | 481.6–491.6 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=2 | 235.9–236.9 |  | tok/s |
| DEC4-SPEC-WIDTH | decode_tps_struct | struct | 262144 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | width=8 | 505.6 |  | tok/s |
| DEC4-SUFFIX | decode_tps_conv | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=3 | 382.7–385.5 |  | tok/s |
| DEC4-SUFFIX | decode_tps_conv | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=0 | 379.4–393.5 |  | tok/s |
| DEC4-SUFFIX | decode_tps_conv | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=5 | 372.2–376.0 |  | tok/s |
| DEC4-SUFFIX | decode_tps_prose | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=3 | 338.0–338.5 |  | tok/s |
| DEC4-SUFFIX | decode_tps_prose | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=0 | 338.8–339.5 |  | tok/s |
| DEC4-SUFFIX | decode_tps_prose | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=5 | 343.4–345.7 |  | tok/s |
| DEC4-SUFFIX | decode_tps_struct | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=3 | 648.1–649.1 |  | tok/s |
| DEC4-SUFFIX | decode_tps_struct | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=0 | 646.3–647.9 |  | tok/s |
| DEC4-SUFFIX | decode_tps_struct | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | suffix=5 | 643.8–645.0 |  | tok/s |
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
| DEC5-ABBA-CALIB | decode_tps_conv | conv | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 542 | 1 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17999 | 19 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17986 | 7 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17980 | 12 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17978 | 2 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17712 | 13 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17693 | 13 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17863 | 7 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17916 | 54 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17901 | 48 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17858 | 68 | tok/s |
| DEC5-ABBA-CALIB | decode_tps_prose | prose | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 488 | 0 | tok/s |
| DEC5-ABBA-CALIB | decode_tps_prose | prose | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 500 | 0 | tok/s |
| DEC5-ABBA-CALIB | decode_tps_prose | prose | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 487 | 1 | tok/s |
| DEC5-ABBA-CALIB | decode_tps_struct | struct | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1165 | 1 | tok/s |
| DEC5-ABBA-CALIB | decode_tps_struct | struct | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1175 | 0 | tok/s |
| DEC5-ABBA-CALIB | decode_tps_struct | struct | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1174 | 1 | tok/s |
| DEC5-ABBA-CALIB | decode_tps_struct | struct | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1164 | 0 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_conv | conv | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 608 | 1 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_conv | conv | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 512 | 8 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_conv | conv | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 513 | 8 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 18001 | 17 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17991 | 14 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17990 | 5 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17981 | 3 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17712 | 13 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17703 | 0 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17712 | 13 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17839 | 27 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17849 | 81 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17796 | 20 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17935 | 14 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_prose | prose | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 500 | 0 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_prose | prose | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 424 | 0 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_struct | struct | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1175 | 0 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_struct | struct | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1131 | 3 | tok/s |
| DEC5-ABBA-DQ8 | decode_tps_struct | struct | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1174 | 1 | tok/s |
| DEC5-ABBA-KV | decode_tps_conv | conv | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 608 | 1 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17998 | 21 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16932 | 15 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16930 | 6 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17975 | 5 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17703 | 0 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16751 | 12 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16718 | 12 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17675 | 13 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17949 | 34 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16834 | 6 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16830 | 12 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17873 | 75 | tok/s |
| DEC5-ABBA-KV | decode_tps_prose | prose | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 500 | 0 | tok/s |
| DEC5-ABBA-KV | decode_tps_prose | prose | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 451 | 0 | tok/s |
| DEC5-ABBA-KV | decode_tps_prose | prose | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 450 | 0 | tok/s |
| DEC5-ABBA-KV | decode_tps_struct | struct | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1174 | 0 | tok/s |
| DEC5-ABBA-KV | decode_tps_struct | struct | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1081 | 2 | tok/s |
| DEC5-CPU-WORKERS | decode_tps_conv | conv | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 225 |  | tok/s |
| DEC5-CPU-WORKERS | decode_tps_conv | conv | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 225 |  | tok/s |
| DEC5-CPU-WORKERS | decode_tps_conv | conv | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 225 |  | tok/s |
| DEC5-CPU-WORKERS | decode_tps_conv | conv | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 225 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17127.1 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17132.5 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17134.2 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17135.8 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17154.0 |  | tok/s |
| DEC5-DUAL-FP16 | decode_tps_conv | conv | 500000 | dual-layer-split | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 343 |  | tok/s |
| DEC5-DUAL-FP16 | decode_tps_prose | prose | 500000 | dual-layer-split | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 327 |  | tok/s |
| DEC5-DUAL-FP16 | decode_tps_struct | struct | 500000 | dual-layer-split | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 513 |  | tok/s |
| DEC5-DUAL-FP16 | decode_tps_prose | prose | 1000000 | dual-layer-split | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 158 |  | tok/s |
| DEC5-DUAL-FP16 | decode_tps_struct | struct | 1000000 | dual-layer-split | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 188 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 32768 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 413 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 495 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 32768 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 409 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 437 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_struct | struct | 32768 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 615 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_struct | struct | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 694 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 250000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 441 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 452 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 250000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 356 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 392 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_struct | struct | 250000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 555 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_struct | struct | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 647 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 500000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 363 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 430 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 500000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 336 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 376 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_struct | struct | 500000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 528 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_struct | struct | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 617 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 1000000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 207 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_conv | conv | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 214 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 1000000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 195 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_prose | prose | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 190 |  | tok/s |
| DEC5-DUAL-LONG | decode_tps_struct | struct | 1000000 | dual-layer-split | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 309 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 606 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 464 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 425 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 700.7 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 761.9 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 650.5 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 499 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 389 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 357 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1174 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1001 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 941 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 522 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 351 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 367 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17949.1 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 21805.3 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 19379.8 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 426 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 334 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 337 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1111 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 943 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 898 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 420 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 362 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 347 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17238.7 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 29208.6 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 24077.0 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 323 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 288 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 271 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 970 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 846 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 791 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 372 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 299 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 297 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 15112.1 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 26351.9 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 21670.5 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 295 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 257 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 232 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 841 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 735 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 707 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 241 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 242 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 224 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11556.6 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20937.8 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17171.1 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 215 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 212 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_prose | prose | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 203 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 543 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 601 |  | tok/s |
| DEC5-FINAL-SCALING | decode_tps_struct | struct | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 578 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 11;9) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 205 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 246 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 225 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 4;3) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 256 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 5;3) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 241 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 239 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 256 |  | tok/s |
| DEC5-FP16-TUNING | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 246 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 11;9) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10871.8 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 13971.5 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17138.0 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 4;3) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10861.2 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 5;3) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16855.7 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 6909.3 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 8814.4 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 13989.6 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17121.0 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_conv | conv | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 531 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_prose | prose | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 432 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_struct | struct | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1124 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_conv | conv | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 486 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_prose | prose | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 376 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_struct | struct | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1080 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_conv | conv | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 477 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_prose | prose | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 382 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_struct | struct | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1016 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_conv | conv | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 241 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_prose | prose | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 215 |  | tok/s |
| DEC5-LONG-DECODE | decode_tps_struct | struct | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 545 |  | tok/s |
| DEC5-MILLION-CONTEXT | prefill_tps | pp1000000 | 1048576 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | — | 11466 |  | tok/s |
| DEC5-MILLION-CONTEXT | prefill_tps | pp250000 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | — | 17075 |  | tok/s |
| DEC5-MILLION-CONTEXT | prefill_tps | pp500000 | 524288 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | — | 15033 |  | tok/s |
| DEC5-PEER-DFLASH2 | decode_tps_conv | conv | 32768 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 424 |  | tok/s |
| DEC5-PEER-DFLASH2 | decode_tps_prose | prose | 32768 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 347 |  | tok/s |
| DEC5-PEER-DFLASH2 | decode_tps_struct | struct | 32768 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 968 |  | tok/s |
| DEC5-PEER-DFLASH2 | decode_tps_conv | conv | 500000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 368 |  | tok/s |
| DEC5-PEER-DFLASH2 | decode_tps_prose | prose | 500000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 273 |  | tok/s |
| DEC5-PEER-DFLASH2 | decode_tps_struct | struct | 500000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 881 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_conv | conv | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 242 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_conv | conv | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 242 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_conv | conv | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 271 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10862.4 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10876.5 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10884.4 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20843.3 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20900.4 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20923.6 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11625.6 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11629.0 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11629.3 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_prose | prose | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 215 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_prose | prose | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 212 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_prose | prose | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 203 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_struct | struct | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 576 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_struct | struct | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 601 |  | tok/s |
| DEC5-PEER-MILLION | decode_tps_struct | struct | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 609 |  | tok/s |
| DEC5-PLE-IO | decode_tps_conv | conv | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 527 | 23 | tok/s |
| DEC5-PLE-IO | decode_tps_conv | conv | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 542 | 2 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17997 | 12 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17980 | 9 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17981 | 7 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17975 | 2 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16309 | 1971 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17693 | 13 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16313 | 1938 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17940 | 61 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17911 | 34 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17858 | 54 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17911 | 61 | tok/s |
| DEC5-PLE-IO | decode_tps_prose | prose | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 473 | 20 | tok/s |
| DEC5-PLE-IO | decode_tps_prose | prose | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 488 | 0 | tok/s |
| DEC5-PLE-IO | decode_tps_struct | struct | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1155 | 14 | tok/s |
| DEC5-PLE-IO | decode_tps_struct | struct | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1166 | 1 | tok/s |
| DEC5-PLE-IO | decode_tps_struct | struct | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1164 | 1 | tok/s |
| DEC5-PLE-IO | decode_tps_struct | struct | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 1153 | 14 | tok/s |
| DEC5-SINGLE-SPEC | decode_tps_conv | conv | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 524 | 27 | tok/s |
| DEC5-SINGLE-SPEC | decode_tps_conv | conv | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 508 | 19 | tok/s |
| DEC5-SINGLE-SPEC | decode_tps_conv | conv | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 337 | 10 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17987 | 5 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 17959 | 7 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 17964 | 0 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16363 | 1895 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 16237 | 1888 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 16110 | 1912 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17925 | 55 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 17763 | 0 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 17806 | 34 | tok/s |
| DEC5-SINGLE-SPEC | decode_tps_prose | prose | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 474 | 20 | tok/s |
| DEC5-SINGLE-SPEC | decode_tps_prose | prose | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 477 | 19 | tok/s |
| DEC5-SINGLE-SPEC | decode_tps_prose | prose | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 336 | 11 | tok/s |
| DEC5-SINGLE-SPEC | decode_tps_struct | struct | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 684 | 4 | tok/s |
| DEC5-SPLIT | decode_tps_conv | conv | 262144 | dual-layer-split | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 468 | 0 | tok/s |
| DEC5-SPLIT | prefill_tps | pp16384 | 262144 | dual-layer-split | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 16872 | 278 | tok/s |
| DEC5-SPLIT | prefill_tps | pp32768 | 262144 | dual-layer-split | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 17037 | 99 | tok/s |
| DEC5-SPLIT | decode_tps_prose | prose | 262144 | dual-layer-split | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 428 | 0 | tok/s |
| DEC5-SPLIT | decode_tps_struct | struct | 262144 | dual-layer-split | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 632 | 2 | tok/s |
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
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17860.0 | 7.572 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 509.6 | 39.907 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23710.0 | 128.877 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 712.8 | 26.202 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24259.0 | 64.081 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 747.5 | 30.042 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38114.0 | 90.666 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 480.9 | 9.147 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17854.0 | 11.24 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 599.8 | 49.416 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23638.0 | 65.256 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 474.4 | 7.257 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24179.0 | 79.008 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 504.2 | 12.371 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38306.0 | 133.095 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 767.8 | 131.713 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17858.0 | 8.718 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 541.4 | 26.108 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23754.0 | 72.597 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 779.4 | 40.258 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24196.0 | 51.176 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1085.4 | 95.784 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38248.0 | 77.022 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 538.8 | 39.76 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17247.0 | 5.859 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 445.4 | 19.903 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 21509.0 | 72.597 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 574.8 | 31.383 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 22078.0 | 57.274 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 591.5 | 11.6 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 33335.0 | 98.504 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 399.0 | 6.772 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17240.0 | 5.508 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 530.8 | 57.027 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 20983.0 | 1039.585 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 402.3 | 2.8 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 18651.0 | 685.551 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 444.6 | 16.042 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27117.0 | 732.373 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 648.0 | 37.63 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17239.0 | 8.083 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 405.4 | 30.87 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 19260.0 | 1060.729 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 655.4 | 18.293 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19723.0 | 48.336 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 685.8 | 1.9 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 32545.0 | 2399.224 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 447.4 | 24.484 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15066.0 | 13.892 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 439.2 | 31.662 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 18310.0 | 560.171 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 495.1 | 17.251 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 26813.0 | 947.26 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 334.1 | 6.86 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15066.0 | 13.229 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 342.5 | 3.503 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19217.0 | 33.975 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 368.4 | 6.56 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27157.0 | 125.742 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 527.4 | 14.839 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15071.0 | 13.229 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 545.1 | 12.162 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19228.0 | 37.041 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 555.1 | 62.125 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27186.0 | 138.699 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 284.6 | 35.229 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 11469.0 | 50.846 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 271.0 | 27.317 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 14923.0 | 22.279 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 309.5 | 44.789 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19412.0 | 23.516 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 222.4 | 4.202 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 11485.0 | 77.371 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 214.3 | 6.159 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 14945.0 | 19.604 | tok/s |
| DEC7-TPM-GRID | decode_tps | prose | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 231.1 | 8.711 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19439.0 | 27.062 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 263.8 | 10.155 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 11444.0 | 58.412 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 247.9 | 42.074 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 14929.0 | 32.254 | tok/s |
| DEC7-TPM-GRID | decode_tps | struct | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 261.3 | 5.164 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19449.0 | 21.008 | tok/s |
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
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17168.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 628.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23764.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 765.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24326.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 749.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38234.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 486.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17884.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 541.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23730.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 473.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24228.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 537.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38419.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 927.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17900.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 510.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23761.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 774.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24236.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1218.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38333.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 535.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17290.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 436.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 21541.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 501.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 22155.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 582.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 33525.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 399.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17256.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 581.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 19276.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 395.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19790.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 437.1 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28298.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 597.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17261.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 433.7 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 19254.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 616.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19813.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 690.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28364.0 | 0.0 | tok/s |
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 134.0 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | as recorded | basalt v0.7.1 | — | 277.3 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 400.0 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 223.5 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | prose | 1000000 | single | as recorded | basalt v0.7.1 | — | 230.3 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 371.6 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 144.6 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | struct | 1000000 | single | as recorded | basalt v0.7.1 | — | 146.6 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 23.2 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 680.3 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 516.6 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 715.5 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | prose | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 540.3 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 634.1 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | struct | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 522.7 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 676.6 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 566.8 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | prose | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 661.4 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | prose | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 440.0 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | struct | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 651.1 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | struct | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 530.6 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | short | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 188.0 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | short | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 685.0 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | prose | short | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 219.1 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | prose | short | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 499.7 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | struct | short | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 126.5 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | struct | short | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 687.1 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 32768 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 206.2 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 32768 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 679.4 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | prose | 32768 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 211.3 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | prose | 32768 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 535.5 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | struct | 32768 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 184.7 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | struct | 32768 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 578.2 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 131072 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 163.4 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 131072 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 623.1 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | prose | 131072 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 156.0 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | prose | 131072 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 565.4 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | struct | 131072 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 155.9 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | struct | 131072 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 699.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 692.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 565.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 623.0 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 483.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 748.8 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 517.7 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 690.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 32768 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 540.25 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 559.45 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 32768 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 511.4 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 606.5 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 32768 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 503.2 |  | tok/s |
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
| DEC8-FC1-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 692.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 641.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 637.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 522.75 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 65536 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 449.75 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 131072 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 464.4 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 611.15 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 65536 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 615.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 131072 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 517.05 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 462.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 65536 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 441.5 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | prose | 131072 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 463.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 714.7 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 65536 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 641.85 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 131072 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 591.15 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 529.3 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 65536 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 485.55 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | struct | 131072 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 519.35 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 186.65 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 354.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 204.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 196.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 314.85 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 216.1 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 135.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 384.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 186.4 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 32768 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 232.0 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 32768 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 383.25 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 32768 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 211.0 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 32768 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 284.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 32768 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 157.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 32768 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 431.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 250000 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 215.15 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 250000 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 366.1 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 250000 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 187.0 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 250000 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 300.35 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 250000 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 172.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 250000 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 434.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 226.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 65536 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 217.25 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 131072 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 206.05 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 415.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 65536 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 376.85 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 426.15 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 200.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 203.2 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 65536 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 212.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 131072 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 185.6 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 312.4 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 65536 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 357.95 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 320.8 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | prose | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 219.8 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 192.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 65536 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 175.95 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 131072 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 151.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 441.75 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 65536 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 373.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 454.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | struct | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 176.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 622.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 632.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 713.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 529.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 645.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 554.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 529.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 546.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 582.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 470.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 488.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 624.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 661.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 635.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 671.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 310.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 615.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 727.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 549.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 541.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 677.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 540.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 645.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 710.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 525.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 524.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 540.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 472.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 555.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 599.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 522.45 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 597.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 553.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 457.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 565.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 688.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 463.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 473.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 578.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 164.3 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 651.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 387.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 417.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 486.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 116.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 559.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 426.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 599.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 715.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 473.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 627.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 250.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | NVFP4 | basalt v0.7.3 | — | 511.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | MXFP8 experts | basalt v0.7.3 | — | 291.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 212.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 1000000 | single | NVFP4 | basalt v0.7.3 | — | 379.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 1000000 | single | MXFP8 experts | basalt v0.7.3 | — | 311.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 137.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 1000000 | single | NVFP4 | basalt v0.7.3 | — | 21.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 1000000 | single | MXFP8 experts | basalt v0.7.3 | — | 21.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 561.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 587.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 451.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 601.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 660.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 579.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 714.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 662.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 656.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 559.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 515.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 445.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 633.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 636.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 501.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 443.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 386.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 521.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 486.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 493.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 590.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 555.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 548.35 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 8192 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 490.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 65536 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 450.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 410.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 408.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | prose | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 504.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 613.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 513.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 559.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 618.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 496.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 519.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 709.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 608.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 591.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 8192 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 527.45 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 65536 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 489.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 491.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 417.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | struct | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 609.8 |  | tok/s |
| — | prefill_tps | 1M peer prompt-split int8 expert-cache 5120+5120 (FAILED split) | 1000000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt 0.6.2 @ 0b31983148 | — | 11625.6–11629.3 |  | tok/s |
| — | prefill_tps | 1M-token retrieval prefill (cold) | 1000000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt (server-mode) | — | 11483.7 |  | tok/s |
| — | prefill_tps | CPU expert-pool workers 8/15/23/31 (1M prompt, dual) | 1000000 | — | NVFP4 experts + Q6_K dense; KV precision unrecorded | basalt 0.6.2 @ 0b31983148 | — | 17127.1–17154.0 |  | tok/s |
| — | decode_tps_conv | dual fp16 1M decode OUTLIER run | 1000000 | — | NVFP4 experts + Q6_K dense; KV fp16 | basalt 0.6.2 @ 0b31983148 | — | 152 |  | tok/s |
| — | decode_tps_struct | struct decode at 1M, single MTP | 1000000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt 0.6.2 @ 0b31983148 | — | 315 |  | tok/s |
| — | prefill_tps | 131K prefill layer-split dual + MTP | 262144 | — | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | — | 27437 |  | tok/s |
| — | decode_tps_conv | cold 400-token probe decode, spec width 2 | 262144 | — | NVFP4 + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | — | 245.7 |  | tok/s |
| — | decode_tps_conv | cold probe decode, spec width 8 (comparison anchor) | 262144 | — | NVFP4 + DQ6_K dense | basalt 0.6.0 @ dc1b6cf34d | — | 398 |  | tok/s |
| — | decode_tps_conv | conv decode, DQ8 (Q8_0 dense) | 262144 | — | NVFP4 experts + Q8_0 dense; KV int8 (signature) | basalt 0.6.2 @ 0b31983148 | — | 512.5 |  | tok/s |
| — | decode_tps_conv | conv decode, KV fp16 | 262144 | — | NVFP4 experts + Q6_K dense; KV fp16 | basalt 0.6.2 @ 0b31983148 | — | 551 |  | tok/s |
| — | decode_tps_conv | conv decode, calibrated NVFP4 pack | 262144 | — | NVFP4 experts + Q6_K dense; KV int8 (signature) | basalt 0.6.2 @ 0b31983148 | — | 608 |  | tok/s |
| — | decode_tps_struct | struct fixture short-context decode, DFlash2 spec-8 | 262144 | — | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | — | 1155 |  | tok/s |
| — | decode_tps_struct | struct fixture short-context decode, plain (no spec) | 262144 | — | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | — | 338 |  | tok/s |

Configured ≠ measured: DEC5 allocates full 1M KV slots in every batch run regardless of tested depth; FlashNext native context is 262,144 (no 1M cells for that family); the 204,800 fixture set was never used. The 'dual fp16 1M decode OUTLIER run' row is a recorded outlier (expert-cache hit collapse; the published re-run values appear alongside; mechanism in the dataset's limitations).

Rows span disjoint campaigns: era-labeled context-scaling references, not
controlled comparisons (cross-campaign throughput comparison is invalid;
limitations.md §1.4).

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

### Cache ladder: cold vs warm, reuse

**Cache ladder: cold vs warm (TTFT + reuse)**
| campaign | experiment | workload | metric | value | unit |
|---|---:|---:|---:|---:|---:|
| DEC5-QWEN4 |  | cold 1M prefill (cache experiment) | prefill_seconds | 87.744 | s |
| DEC5-QWEN4 |  | cold prefill (dual-fp16) | prefill_seconds | 1.799 | s |
| DEC5-QWEN4 |  | cold prefill (dual-fp16) | prefill_seconds | 10.518 | s |
| DEC5-QWEN4 |  | cold prefill (dual-fp16) | prefill_seconds | 23.447 | s |
| DEC5-QWEN4 |  | cold prefill (dual-fp16) | prefill_seconds | 59.184 | s |
| DEC5-QWEN4 |  | cold prefill (dual-int8) | prefill_seconds | 1.612 | s |
| DEC5-QWEN4 |  | cold prefill (dual-int8) | prefill_seconds | 8.66 | s |
| DEC5-QWEN4 |  | cold prefill (dual-int8) | prefill_seconds | 19.218 | s |
| DEC5-QWEN4 |  | cold prefill (dual-int8) | prefill_seconds | 48.327 | s |
| DEC5-QWEN4 |  | cold prefill (single-int8) | prefill_seconds | 1.783 | s |
| DEC5-QWEN4 |  | cold prefill (single-int8) | prefill_seconds | 14.664 | s |
| DEC5-QWEN4 |  | cold prefill (single-int8) | prefill_seconds | 33.519 | s |
| DEC5-QWEN4 |  | cold prefill (single-int8) | prefill_seconds | 87.744 | s |
| DEC5-QWEN4 |  | warm prefix-cache hit at 1M | ttft_seconds | 0.226 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | concurrent_cached | reuse_pct | 0.0 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | concurrent_cached | reuse_pct | 0.0 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | concurrent_cached | reuse_pct | 0.0 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | concurrent_cached | reuse_pct | 49.955 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | crosschat | warm_reuse_pct | 0.0 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | cold_ttft_s | 2.5037 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_ttft_s | 0.1229 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | ttft_reduction_pct | 95.1 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | cold_ttft_s | 1.5373 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_ttft_s | 0.1626 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | ttft_reduction_pct | 89.4 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | cold_ttft_s | 7.8269 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_ttft_s | 0.1154 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | ttft_reduction_pct | 98.5 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | cold_ttft_s | 6.919 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_ttft_s | 0.1247 | s |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | warm_reuse_pct | 99.9 | % |
| DEC7-ENGINE-PACK | DEC7-CACHE | session | ttft_reduction_pct | 98.2 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold q4opt-q1/a | cold_reuse_pct | 0.0 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold q4opt-q1/a | cold_ttft_s | 1.4637 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold q4opt-q1/b | cold_reuse_pct | 0.0 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold q4opt-q1/b | cold_ttft_s | 1.4149 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold q4opt-q2/c | cold_reuse_pct | 0.0 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold q4opt-q2/c | cold_ttft_s | 0.8765 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold w1/a | cold_reuse_pct | 0.0 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold w1/a | cold_ttft_s | 1.9195 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold w1/b | cold_reuse_pct | 0.0 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache cold w1/b | cold_ttft_s | 1.4412 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm q4opt-q1/a | warm_reuse_pct | 0.0 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm q4opt-q1/a | warm_ttft_s | 1.5218 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm q4opt-q1/b | warm_reuse_pct | 99.92 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm q4opt-q1/b | warm_ttft_s | 0.123 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm q4opt-q2/c | warm_reuse_pct | 99.92 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm q4opt-q2/c | warm_ttft_s | 0.1323 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm w1/a | warm_reuse_pct | 0.0 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm w1/a | warm_ttft_s | 1.558 | s |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm w1/b | warm_reuse_pct | 99.92 | % |
| DEC8-NEXTGEN | DEC8-CACHE | cache warm w1/b | warm_ttft_s | 0.1181 | s |

Cold 1M 87.744 s (0.000% reuse) vs warm 0.226 s (99.919%) ≈ 388× TTFT reduction (C6 corrected from ≈390×; C11: warm 0.226 s is ~813 fresh tokens, not a 1M prefill). Warm-path t/s is a cache artifact. Rows: the DEC5 cold-prefill/warm-hit cache ladder (prefill_seconds/ttft_seconds) + every era's cold/warm TTFT and reuse rows.

Chart: [cold-warm-ttft.svg](../charts/cold-warm-ttft.svg) (cold vs warm
prefill seconds on a labeled log scale, reuse % annotations, and the
cache-artifact rule on the chart face).

## Interpretation

- Prefill rate decays with depth (DEC5 single-int8 serve lines): ≈16.8–17.9k
  tok/s at 32,768 down to ≈11.54–11.56k at 1,000,000; dual 1M prefill
  20,860–20,938 tok/s (1.81–1.82× single). Decode by workload class: every
class degrades with depth on the published ladders, differing in absolute
margin: struct holds the widest (final-
scaling single-int8 1174 → 543–545 tok/s short → 1M) and the DFlash2-vs-
MTP struct gap widens with depth (+73% at 1M, 545 vs 315; plotted
long-decode series, derived; findings.md F2); conv 241 / prose 215 at
1M.
- Peak VRAM at 1M: **31,358–31,418 MiB of 32,607 MiB** recorded capacity;
  headroom 1,189–1,249 MiB (3.6–3.8%): "fits" is measured, not guaranteed;
  any additional resident allocation could overflow (C1; RC1-R23/R24).
- KV accounting (published figures): int8 KV **12,189 B/token** (12.19 KB) =
  12.19 GB (11.35 GiB) per 10⁶ tokens; engine allocation at the configured
  1,048,576 context = **12,781,219,328 B** (11.90 GiB). The per-token
  fp16:int8 ratio is exactly **1.814** = (2×9,920 + 2,269)/(9,920 + 2,269):
  the quantized K/V portion doubles, the invariant state is constant.
  Per-slot at 262,144: int8 138,014,208 B vs fp16 177,860,096 B: fp16 is
  **128.9% of** the int8 per-slot figure, a **+28.9% per-slot increase**
  (the historical "+128.9%" notation is percent-of-baseline; C22). The
  naive constant arithmetic (10,240 B/token) misses the measured 9,920 by
  −3.1%; the engine's KV layout is not recorded, so the recorded byte
  totals are authoritative.
- Cache behavior at 1M (DEC5): cold 87.744 s (0.000% reuse) vs warm 0.226 s
  (99.919% reuse) = ≈388× TTFT reduction (C6 corrected the study's early
  ≈390×); the warm 0.226 s is engine processing of the ~813 fresh tokens
  after the prefix hit, not a prefill of 1M tokens (C11). Recovered
  DEC7/DEC8 cache rows add the contention edge: DEC7 concurrent-session
  thrash (config A 21.4 t/s at 0% reuse vs D 61.1 t/s at 49.955% reuse) and
  DEC8 W1 continuation reuse (A 0% vs B 99.9%): cache behavior under
  concurrency is workload- and config-dependent, and cache contention under
  concurrency is a real production concern.
- Quality at depth is **retrieval only**: 3 embedded codes recovered at
  128K/500K/1M (temperature 0, `cached_tokens: 0`, n=9 deterministic
  samples). **No million-token reasoning evaluation exists**; this is the
  publication's named biggest credibility gap (limitations §1.1). Do not
  read depth results as reasoning claims.

## Limitations

- **Configured ≠ measured:** the DEC5 batch engine allocated 1M KV slots in
  every batch run regardless of tested depth; FlashNext native context is
  262,144: no 1M cells exist for that family by design; the 204,800-token
  fixture set was prepared but never used.
- 1M-context inputs are synthetic fixtures (opaque token-ID fixtures;
  generated filler records). Natural-text 1M behavior (KV locality,
  attention-sparsity effects on real corpora) is untested (limitations
  §2.15).
- Backed-KV residual: the recorded elastic backing at 1M runs ~1.1% below
  allocated×tokens; disclosed, not explained (limitations §2.16; C3).
- Cross-ladder divergence accompanies any depth claim: the final-scaling
  int8 and long-decode DFlash2 series disagree 10–23% at 250K/500K
  (cause not recorded); do not splice ladders (findings F2; limitations
  §3.16).
- DEC7-B omitted 500K/1M cells by design; DEC8 1M probes are n=1
  (variance-flagged): keep the n=1-probe and 3-rep-confirmation scopes
  attached (D-6I-3).
- KV precision was never explicitly logged in any run; int8/fp16 identity
  rests on directory names + kv-slot byte signatures (limitations §2.2).
- Retrieval at depth is needle retrieval (n=3 codes × 3 depths × 1 run, no
  absent-needle controls, no variance); it does not measure million-token
  reasoning ([methodology.md](../methodology.md) §7).
- The 996,223-vs-exact-10⁶ prompt distinction must accompany 1M figures
  (RC1-R21 used the 996,223-token prompt; RC1-R05 the exact 10⁶ fixture).
- Campaign-era tuning applicability is unverified (owner-reported LACT VRAM
  overclock + fan curves; exact settings under separate investigation):
  thermal/VRAM/power figures reflect the platform as configured, not stock
  behavior.

## Evidence

- Evidence records: RC1-R21/R23/R24 (1M context, KV accounting, VRAM),
  RC1-R17 (cache ladder), RC1-R03/R04 + RC1-R05…R12 (ladders),
  CMP7-001…016 (DEC7), NGC-001…026 (DEC8), plus recovery records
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
  NInfer-era context depths (7,680; 260,096-prompt tables) are attributed
  references from doc tables (raw report dirs absent), not controlled
  comparisons; the December 1 record's engine/model attribution is
  unresolved (C34).

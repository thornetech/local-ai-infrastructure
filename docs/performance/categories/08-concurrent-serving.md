# 08. Concurrent serving

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

How does throughput behave under concurrent load: offered vs active
slots, multi-slot grids, timed stream windows, and independent serving
instances? The Limitations section lists the concurrency claims this
evidence does not support.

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
- **Concurrency semantics (differ per campaign; labeled per row,
  `concurrency_semantics`; [methodology.md](../methodology.md) §12.4):**
  DEC7 grid `n` = offered slots; DEC7 8-slot variants (A8/C8/D8) measure
  **active** slots, distinct from offered (CMP7-008); DEC7 2-slot configs
  measure offered concurrency (levels beyond 2 queue). DEC8 streams are
  fixed-concurrency timed windows (conc 4, 900 s). DEC5 two-instance work is
  independent full-model servers (one per GPU, `--max-running 1` each),
  not continuous batching. DEC5 live servers were configured `--max-running
  2`; capacity beyond 2 instances was never exercised. DEC7 ran GPU0 as the
  bench lane and GPU1 as the controller lane.

## Methodology

DEC7 concurrency records are medians of 2 reps (165 records retained across
the campaign); DEC8 grids are 2-rep medians and the stream windows are
token-accounted task records (13,726 DEC8 stream/toolcheck tasks). The DEC5
journal-window case study carries provenance labels: **journal-verified**
(counts, tokens, reuse, TTFT, slot usage), **derived** (aggregates, overlap
counts), **owner-reported** (client-side denominators), with nothing
estimated beyond the arithmetic ([methodology.md](../methodology.md) §9/§12.5).
The A8 21/24-incomplete history and the 966.5-stale-vs-933-valid correction
accompany those rows (C23; CMP7-015). Sustained multi-slot long-form
curves and >8 slots were never measured. Mock dry-run data is excluded
everywhere; no synthetic-fixture-runner output appears in this category
([methodology.md](../methodology.md) §12.2).

## Results

### DEC7 offered/active grids (n = 1…8, 2-slot and 8-slot variants)

**DEC7 concurrency grid (offered vs active, n=1..8, 2/8-slot)**
| experiment | concurrency | workload | engine | semantics | metric | value | unit |
|---|---:|---:|---:|---:|---:|---:|---:|
|  |  | D8 8-slot active concurrency, short prompts, n=8 | basalt v0.7.1 @ 7f065b409ba3 |  | concurrent_decode_aggregate_tps | 1305.75 | tok/s |
| DEC7-ACCEPTANCE | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 146.4 | tok/s |
| DEC7-ACCEPTANCE | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 146.5003 | tok/s |
| DEC7-ACCEPTANCE | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 78.8 | tok/s |
| DEC7-ACCEPTANCE | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 78.9149 | tok/s |
| DEC7-ACCEPTANCE | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 465.45 | tok/s |
| DEC7-ACCEPTANCE | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 466.2753 | tok/s |
| DEC7-ACCEPTANCE | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 151.15 | tok/s |
| DEC7-ACCEPTANCE | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 75.9044 | tok/s |
| DEC7-ACCEPTANCE | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 80.3 | tok/s |
| DEC7-ACCEPTANCE | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 40.2614 | tok/s |
| DEC7-ACCEPTANCE | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 556.15 | tok/s |
| DEC7-ACCEPTANCE | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 296.9731 | tok/s |
| DEC7-ACCEPTANCE | 3 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 153.6 | tok/s |
| DEC7-ACCEPTANCE | 3 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 51.3438 | tok/s |
| DEC7-ACCEPTANCE | 3 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 81.5 | tok/s |
| DEC7-ACCEPTANCE | 3 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 27.2225 | tok/s |
| DEC7-ACCEPTANCE | 3 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 661.75 | tok/s |
| DEC7-ACCEPTANCE | 3 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 242.0516 | tok/s |
| DEC7-ACCEPTANCE | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 157.15 | tok/s |
| DEC7-ACCEPTANCE | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 39.3439 | tok/s |
| DEC7-ACCEPTANCE | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 80.9 | tok/s |
| DEC7-ACCEPTANCE | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 20.4124 | tok/s |
| DEC7-ACCEPTANCE | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_aggregate_tps | 732.8 | tok/s |
| DEC7-ACCEPTANCE | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | active-slots | research_c_per_request_tps | 199.9196 | tok/s |
| DEC7-CACHE |  | concurrent_cached | basalt 0.6.2-dev @ 0b31983148e9 | n-a | aggregate_tps | 21.4 | tok/s |
| DEC7-CACHE |  | concurrent_cached | basalt v0.7.0 @ bf55f01d0fca | n-a | aggregate_tps | 31.3 | tok/s |
| DEC7-CACHE |  | concurrent_cached | basalt v0.7.1 @ 7f065b409ba3 | n-a | aggregate_tps | 26.1 | tok/s |
| DEC7-CACHE |  | concurrent_cached | basalt v0.7.1 @ 7f065b409ba3 | n-a | aggregate_tps | 61.1 | tok/s |
| DEC7-CONC | 1 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 116.25 | tok/s |
| DEC7-CONC | 1 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 116.38 | tok/s |
| DEC7-CONC | 1 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 65.7 | tok/s |
| DEC7-CONC | 1 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 65.75 | tok/s |
| DEC7-CONC | 1 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 382.2 | tok/s |
| DEC7-CONC | 1 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 382.4 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 130.45 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 130.61 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 73.65 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 73.71 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 409.65 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 410.26 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 148.9 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 149.04 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 80.5 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 80.52 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 359.35 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 359.95 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 146.75 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 146.96 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 80.35 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 80.43 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 343.2 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 343.73 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 215.25 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 215.68 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 116.4 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 116.55 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 380.25 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 380.64 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 214.95 | tok/s |
| DEC7-CONC | 1 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 215.32 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 118.95 | tok/s |
| DEC7-CONC | 1 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 119.07 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 383.0 | tok/s |
| DEC7-CONC | 1 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 383.04 | tok/s |
| DEC7-CONC | 2 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 117.7 | tok/s |
| DEC7-CONC | 2 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 59.09 | tok/s |
| DEC7-CONC | 2 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 65.85 | tok/s |
| DEC7-CONC | 2 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 33.15 | tok/s |
| DEC7-CONC | 2 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 475.7 | tok/s |
| DEC7-CONC | 2 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 255.01 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 140.05 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 70.92 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 75.9 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 38.08 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 582.55 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 294.64 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 153.55 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 77.35 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 81.55 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 40.89 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 555.1 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 295.23 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 152.8 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 76.77 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 80.65 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 40.62 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 519.4 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 275.76 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 233.7 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 117.62 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 121.05 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 61.17 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 668.45 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 338.24 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 235.5 | tok/s |
| DEC7-CONC | 2 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 118.19 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 121.55 | tok/s |
| DEC7-CONC | 2 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 61.41 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 634.65 | tok/s |
| DEC7-CONC | 2 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 320.92 | tok/s |
| DEC7-CONC | 4 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 63.35 | tok/s |
| DEC7-CONC | 4 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 18.51 | tok/s |
| DEC7-CONC | 4 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 34.45 | tok/s |
| DEC7-CONC | 4 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 9.27 | tok/s |
| DEC7-CONC | 4 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 426.55 | tok/s |
| DEC7-CONC | 4 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 121.54 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 74.5 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 20.99 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 40.8 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 11.47 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 458.5 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 134.84 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 83.3 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 23.37 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 42.95 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 11.56 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 475.7 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 137.88 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 156.15 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 39.66 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 78.2 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 19.7 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 699.5 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 193.07 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 126.3 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 36.71 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 65.15 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 17.61 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 533.9 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 152.85 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 243.2 | tok/s |
| DEC7-CONC | 4 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 61.97 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 113.55 | tok/s |
| DEC7-CONC | 4 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 28.59 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 938.2 | tok/s |
| DEC7-CONC | 4 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 255.52 | tok/s |
| DEC7-CONC | 8 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 63.25 | tok/s |
| DEC7-CONC | 8 | 32k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 9.62 | tok/s |
| DEC7-CONC | 8 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 34.5 | tok/s |
| DEC7-CONC | 8 | 64k | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 5.25 | tok/s |
| DEC7-CONC | 8 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | aggregate_tps | 416.7 | tok/s |
| DEC7-CONC | 8 | short | basalt 0.6.2-dev @ 0b31983148e9 | offered-slots | per_request_tps | 64.37 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 76.35 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 11.31 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 40.65 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 6.06 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | aggregate_tps | 442.65 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.0 @ bf55f01d0fca | offered-slots | per_request_tps | 67.03 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 82.45 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 12.29 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 42.7 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 6.48 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 467.9 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 73.56 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 154.1 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 19.37 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 76.65 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 9.69 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 848.95 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 110.82 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 125.9 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 18.73 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 64.8 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 9.83 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 558.2 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 89.97 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 235.15 | tok/s |
| DEC7-CONC | 8 | 32k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 30.01 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | aggregate_tps | 110.05 | tok/s |
| DEC7-CONC | 8 | 64k | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 13.87 | tok/s |
| DEC7-CONC | 8 | short | basalt v0.7.1 @ 7f065b409ba3 | offered-slots | per_request_tps | 174.12 | tok/s |

Offered-vs-active semantics are distinct (CMP7-008). A8 had a 21/24-incomplete history and a 966.5-stale vs 933-valid correction (C23). Sustained multi-slot long-form curves and >8 slots were never measured.

### DEC8 concurrency grids: including the n=8 dip

**DEC8 concurrency grids (the n=8 dip is visible only in retained data)**
| experiment | concurrency | workload | engine | aggregate tok/s | unit | semantics |
|---|---:|---:|---:|---:|---:|---:|
| DEC8-CONC-GRIDS | 1 | short | basalt 0.7.2 | 535.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt 0.7.2 | 225.95 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt 0.7.2 | 303.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt 0.7.2 | 131.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt 0.7.3 | 101.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt 0.7.3 | 60.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt 0.7.3 | 231.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt 0.7.3 | 74.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt v0.7.1 | 459.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt v0.7.1 | 144.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt v0.7.3 | 326.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt v0.7.3 | 150.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt v0.7.3 | 326.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt v0.7.3 | 221.8 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt v0.7.3 | 348.15 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt v0.7.3 | 136.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt v0.7.1 | 341.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt v0.7.1 | 143.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | short | basalt v0.7.1 | 382.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 32k | basalt v0.7.1 | 204.9 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt 0.7.2 | 693.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt 0.7.2 | 230.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt 0.7.2 | 439.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt 0.7.2 | 131.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt 0.7.3 | 154.85 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt 0.7.3 | 57.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt 0.7.3 | 304.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt 0.7.3 | 78.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt v0.7.1 | 550.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt v0.7.1 | 150.1 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt v0.7.3 | 567.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt v0.7.3 | 152.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt v0.7.3 | 682.0 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt v0.7.3 | 231.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt v0.7.3 | 446.8 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt v0.7.3 | 132.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt v0.7.1 | 531.9 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt v0.7.1 | 148.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | short | basalt v0.7.1 | 665.0 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 32k | basalt v0.7.1 | 226.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | short | basalt 0.7.2 | 863.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 32k | basalt 0.7.2 | 235.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | short | basalt v0.7.1 | 633.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 32k | basalt v0.7.1 | 151.95 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | short | basalt v0.7.1 | 577.1 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 32k | basalt v0.7.1 | 137.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt 0.7.2 | 985.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt 0.7.2 | 234.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt 0.7.2 | 420.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt 0.7.2 | 70.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt 0.7.3 | 215.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt 0.7.3 | 51.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt 0.7.3 | 328.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt 0.7.3 | 79.7 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt v0.7.1 | 716.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt v0.7.1 | 154.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt v0.7.3 | 772.9 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt v0.7.3 | 151.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt v0.7.3 | 1032.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt v0.7.3 | 236.7 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt v0.7.3 | 654.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt v0.7.3 | 130.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt v0.7.1 | 720.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt v0.7.1 | 154.1 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | short | basalt v0.7.1 | 523.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 32k | basalt v0.7.1 | 126.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | short | basalt 0.7.2 | 749.95 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 32k | basalt 0.7.2 | 236.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | short | basalt 0.7.3 | 144.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 32k | basalt 0.7.3 | 36.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | short | basalt 0.7.3 | 231.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 32k | basalt 0.7.3 | 42.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | short | basalt v0.7.1 | 563.0 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 32k | basalt v0.7.1 | 82.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | short | basalt v0.7.1 | 559.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 32k | basalt v0.7.1 | 125.15 | tok/s | offered-slots |

FC1 A short n1..n8 = 535.4/693.25/863.45/985.3/749.95 tok/s; the n=8 dip (749.95 vs 985.3 at n=4) is retained-only detail. Stream windows are conc 4; not continuous batching where stated.

### Stream absolutes, pass rates, and latency percentiles

**DEC8 stream absolutes (useful/h, pass rate, latency percentiles)**
| experiment | metric | model | gpu | value | unit | workload |
|---|---:|---:|---:|---:|---:|---:|
|  | flashnext_dual_latency_p50_s | FlashNext pack |  | 465.5 | s | FC2 FlashNext dual latency p50 |
|  | flashnext_dual_useful_per_hour | FlashNext pack |  | 1707.7 | useful/h | FC2 FlashNext dual useful tasks/hour |
|  | mxfp8_energy_per_useful_task_wh | official MXFP8 pack |  | 0.1576 | Wh | MXFP8 arm net Wh per useful task (its only measured win: -10.4% vs NVFP4 arm 0.1759) |
|  | useful_tasks_per_hour_stream | official NVFP4 pack (09bc931b...) |  | 3089.2 | useful/h | q4opt W2 900 s stream, candidate C (v0.7.3 + official NVFP4) |
|  | w1_energy_per_useful_task_delta_pct | RadixArk NVFP4 pack |  | -29.2 | % | q4opt W1 (v0.7.1 window) energy per useful task, B vs A |
| DEC8-ENERGY | fc1_mxfp8_vs_nvfp4_energy_per_useful_task_delta_pct | official MXFP8 (70435cde) | single | -10.4 | % | FC1 MXFP8 vs NVFP4 net Wh per useful task delta |
| DEC8-ENERGY | fc1_nvfp4_net_wh_per_useful_task | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 0.1759 | Wh | FC1 A-stream (NVFP4) net Wh per useful task |
| DEC8-F2-VERDICT | dual_vs_single_pass_rate_delta_pct | Qwen3.8 Flash Next (177f9b70) | dual-peer | 0.3 | % | mixed-tool stream |
| DEC8-F2-VERDICT | dual_vs_single_useful_per_hour_delta_pct | Qwen3.8 Flash Next (177f9b70) | dual-peer | 81.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 1444.24 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | official MXFP8 (70435cde) | single | 472.38 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | Qwen3.8 Flash Next (177f9b70) | single | 470.66 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | Qwen3.8 Flash Next (177f9b70) | dual-peer | 465.5 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 493.18 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 482.08 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | official NVFP4 (09bc931b) | single | 458.02 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | official MXFP8 (70435cde) | single | 479.02 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2617.79 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | official MXFP8 (70435cde) | single | 885.59 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | Qwen3.8 Flash Next (177f9b70) | single | 997.27 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | Qwen3.8 Flash Next (177f9b70) | dual-peer | 869.76 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 900.03 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 914.41 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | official NVFP4 (09bc931b) | single | 867.93 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | official MXFP8 (70435cde) | single | 932.44 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 95.8 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate | official MXFP8 (70435cde) | single | 97.52 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate | Qwen3.8 Flash Next (177f9b70) | single | 97.04 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate | Qwen3.8 Flash Next (177f9b70) | dual-peer | 97.33 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 97.78 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 97.78 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate | official NVFP4 (09bc931b) | single | 95.8 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate | official MXFP8 (70435cde) | single | 97.22 | % | mixed-tool stream |
| DEC8-STREAMS | pass_rate_code | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_code | official MXFP8 (70435cde) | single | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_code | Qwen3.8 Flash Next (177f9b70) | single | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_code | Qwen3.8 Flash Next (177f9b70) | dual-peer | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_code | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_code | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_code | official NVFP4 (09bc931b) | single | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_code | official MXFP8 (70435cde) | single | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_long | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_long | official MXFP8 (70435cde) | single | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_long | Qwen3.8 Flash Next (177f9b70) | single | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_long | Qwen3.8 Flash Next (177f9b70) | dual-peer | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_long | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_long | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_long | official NVFP4 (09bc931b) | single | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_long | official MXFP8 (70435cde) | single | 100.0 | % | stream class long |
| DEC8-STREAMS | pass_rate_obj | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_obj | official MXFP8 (70435cde) | single | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_obj | Qwen3.8 Flash Next (177f9b70) | single | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_obj | Qwen3.8 Flash Next (177f9b70) | dual-peer | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_obj | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_obj | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_obj | official NVFP4 (09bc931b) | single | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_obj | official MXFP8 (70435cde) | single | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 92.6 | % | stream class tool |
| DEC8-STREAMS | pass_rate_tool | official MXFP8 (70435cde) | single | 99.0 | % | stream class tool |
| DEC8-STREAMS | pass_rate_tool | Qwen3.8 Flash Next (177f9b70) | single | 97.2 | % | stream class tool |
| DEC8-STREAMS | pass_rate_tool | Qwen3.8 Flash Next (177f9b70) | dual-peer | 98.3 | % | stream class tool |
| DEC8-STREAMS | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class tool |
| DEC8-STREAMS | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class tool |
| DEC8-STREAMS | pass_rate_tool | official NVFP4 (09bc931b) | single | 92.6 | % | stream class tool |
| DEC8-STREAMS | pass_rate_tool | official MXFP8 (70435cde) | single | 97.9 | % | stream class tool |
| DEC8-STREAMS | raw_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 3248.4 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | official MXFP8 (70435cde) | single | 2938.3 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | Qwen3.8 Flash Next (177f9b70) | single | 967.5 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | Qwen3.8 Flash Next (177f9b70) | dual-peer | 1754.5 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2873.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2416.7 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | official NVFP4 (09bc931b) | single | 3224.6 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | official MXFP8 (70435cde) | single | 2040.1 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 3111.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | official MXFP8 (70435cde) | single | 2865.3 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | Qwen3.8 Flash Next (177f9b70) | single | 938.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | Qwen3.8 Flash Next (177f9b70) | dual-peer | 1707.7 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2810.0 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2363.0 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | official NVFP4 (09bc931b) | single | 3089.2 | useful/h | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | official MXFP8 (70435cde) | single | 1983.4 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | latency_p50_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 1263.36 | s | mixed-tool stream |
| DEC8-W1-STREAM | latency_p50_s | official pack (2-slot) | single | 1333.58 | s | mixed-tool stream |
| DEC8-W1-STREAM | latency_p95_s | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2528.33 | s | mixed-tool stream |
| DEC8-W1-STREAM | latency_p95_s | official pack (2-slot) | single | 2585.87 | s | mixed-tool stream |
| DEC8-W1-STREAM | pass_rate | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 97.78 | % | mixed-tool stream |
| DEC8-W1-STREAM | pass_rate | official pack (2-slot) | single | 95.56 | % | mixed-tool stream |
| DEC8-W1-STREAM | pass_rate_code | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 91.7 | % | stream class code |
| DEC8-W1-STREAM | pass_rate_code | official pack (2-slot) | single | 91.7 | % | stream class code |
| DEC8-W1-STREAM | pass_rate_long | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class long |
| DEC8-W1-STREAM | pass_rate_long | official pack (2-slot) | single | 100.0 | % | stream class long |
| DEC8-W1-STREAM | pass_rate_obj | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class obj |
| DEC8-W1-STREAM | pass_rate_obj | official pack (2-slot) | single | 100.0 | % | stream class obj |
| DEC8-W1-STREAM | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 100.0 | % | stream class tool |
| DEC8-W1-STREAM | pass_rate_tool | official pack (2-slot) | single | 91.7 | % | stream class tool |
| DEC8-W1-STREAM | raw_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2954.7 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | raw_tasks_per_hour | official pack (2-slot) | single | 4470.8 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | useful_tasks_per_hour | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | single | 2889.1 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | useful_tasks_per_hour | official pack (2-slot) | single | 4272.1 | useful/h | mixed-tool stream |

Useful-work vs raw-token distinction is central (the fastest candidate was rejected on reliability, not speed). Latency percentiles are stream-window aggregates; W1-A latency fields are stream-relative positions (runner metric-semantics caveat).

Chart: [concurrency-window.svg](../charts/concurrency-window.svg)
(journal-verified 94 s window: one bar per completion, colored by instance
lane, with the stats panel and provenance labels).

### Instances and the journal window

**Two-independent-instances and the journal-verified window**
_The two-independent-instances records (1.93× aggregate decode, short-output 128K retrieval scope) are the t04_scaling rows in category 04: not continuous batching, not sustained long-form. The F10 supplemental concurrency window (4-request ceiling) is the journal-verified observation published in findings.md (F10); no separate measurement rows are retained for it._

1.93× aggregate decode (1,691.3 vs 878.0 tok/s) on a short-output 128K retrieval task: not continuous batching, not sustained long-form. The F10 journal window is a 4-request ceiling (journal-verified observation).

## Interpretation

- **DEC7 D8 (8-slot active):** short-prompt aggregate 383.0 → 1,305.75
  tok/s from n=1 to n=8 (3.4×), TTFT 0.404 → 0.842 s (intermediate points:
  n=2 634.65; n=4 938.2); 32K and 64K aggregates are flat across slots
  (32K n=8 TTFT 8.28 s) (CMP7-008). The offered-vs-active distinction
  matters: a row's `n` is the offered count unless the record states
  active.
- **The A8 history:** the stale "966 t/s" figure traces to an
  interrupted A8 attempt (short/n8 966.5; overlap_pairs 14 = partial
  coverage; 64k/n8 null; short/n1 209.8 vs valid 331); the valid A8 re-run
  recorded 922.3 / 943.5 → 933 tok/s with 21/24 cells complete. This
  repository uses 933 (C23; CMP7-015).
- **DEC8 FC1 A short-prompt grid** n=1/2/3/4/8 = 535.4 / 693.25 / 863.45 /
  985.3 / 749.95 tok/s; the **n=8 dip** is visible only in the retained
  (recovered) data; q4opt C short n=4 recorded 1032.6 tok/s (+44% vs the
  q4opt A n=4 baseline 716.05, not vs the FC1 A grid above).
  Before this recovery the published record carried one 8-slot point (D8
  1,305.75) and no scaling curve.
- **Stream absolutes complete the useful/h picture:** published
  production-gate values A 2810.0 / B 2363.0 / C 3089.2 / D 1983.4 / CAND
  2183.4 useful tasks/hour (NGC-008), plus recovered W1 absolutes (a
  2889.1; W1b 4272.1) and the deploy toolcheck stream (3063.5 useful/h);
  the 13,726 token-accounted tasks carry per-task latency fields, enabling
  tail-latency distributions rather than averages alone. Faster is not
  better for a tool-using workload: candidate C (+10% useful/h) was
  rejected at the 0.833-vs-0.95 tool-reliability gate (NGC-008/009;
  [category 11](11-quality-and-reliability.md);
  [case study 2](../case-studies/production-gate-case-study.md)).
- **Journal-window observation (DEC5-era; F10):** a 94.0 s window produced
  54 completions, 58,487 generated tokens, aggregate 615.7 tok/s, 88.51%
  weighted prompt-cache reuse, median TTFT 0.20 s, and 83 overlapping
  request pairs; a synthetic four-request burst generated exactly 6,969
  tokens with overlapping intervals on all four slots. Observed concurrency
  ≠ configured capacity: 4 requests is the ceiling, with no scaling curve.
- **Independent instances (DEC5):** 1,691.3 tok/s aggregate = 1.93× on
  short-output 128K retrieval; scope limits in
  [category 04](04-single-vs-dual-gpu.md).
- **Cache contention under concurrency (DEC7, recovered):** config A
  thrashed a concurrent session (21.4 t/s, 0% reuse) where config D held
  61.1 t/s at 49.955% reuse; production-relevant, absent from the
  pre-recovery public record.

## Limitations

- Observed concurrency ≠ configured capacity: the journal window's
  4-request ceiling is an observation, not a scaling curve (limitations
  §2.18).
- Sustained multi-slot long-form generation under concurrency was not
  measured; >8 slots were never tested; ≥8-concurrency sweeps remain an
  open evidence gap (limitations §1.5).
- The A8 grid is 21/24 complete with the stale-966 history (C23); keep
  the valid-933 scope attached when quoting.
- Where 1M figures appear in concurrency-adjacent contexts: DEC8 1M probes
  are n=1 (variance-flagged) vs the 3-rep production confirmation; keep
  the scopes attached (D-6I-3).
- DEC5 two-instance scope: one request per server, short-output 118–125-
  token completions; not continuous batching; capacity beyond 2 instances
  was never exercised (limitations §3.10).
- DEC8 windows were owner-shortened in places (FC1 B-stream 15.6 min; FC2
  streams ~15 min): wall-clock aggregates over shortened windows are not
  comparable to full-length windows without the shortening noted
  (limitations §3.15).
- Per-request role attribution is not recorded in the journal evidence:
  no advisor/agent accuracy claim exists (findings F10).
- Client-side denominators (95 s / 6.37 s) are owner-reported; the client
  script is not retained ([methodology.md](../methodology.md) §9).
- DEC7 8-slot VRAM unit looseness: the documented "28.5–30.6 GiB" peak
  carries decimal looseness; the telemetry CSV exact peaks are
  28,894 / 30,554 / 30,432 MiB (C27).
- DEC7 srv_rss mis-tracked the server PID (0.4 GiB = wrapper); any
  RSS-based memory claims from DEC7 telemetry are suspect; GPU/card memory
  fields are unaffected (D-6I-5).
- Campaign-era tuning applicability is unverified (owner-reported LACT VRAM
  overclock + fan curves; exact settings under separate investigation):
  thermal/VRAM/power figures reflect the platform as configured, not stock
  behavior.

## Evidence

- Evidence records: RC1-R20 (DEC5 instances), CMP7-001…016 (DEC7 grids;
  CMP7-008 D8; CMP7-015 A8 provenance), NGC-001…026 (DEC8 streams/gates/
  aborts), plus recovery records (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Case study: [production gate](../case-studies/production-gate-case-study.md)
  (the reliability decision that rejected the fastest candidate; decision
  record 005). Related categories:
  [04 single vs dual GPU](04-single-vs-dual-gpu.md) ·
  [11 quality and reliability](11-quality-and-reliability.md) ·
  [09 GPU power consumption](09-gpu-power-consumption.md).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload; concurrency
  semantics per row).

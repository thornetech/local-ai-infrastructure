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

How does throughput behave under concurrent load — offered vs active slots,
multi-slot grids, timed stream windows, and independent serving instances —
and which concurrency claims does this evidence NOT support?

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
- **Concurrency semantics (differ per campaign; labeled per row,
  `concurrency_semantics`; [methodology.md](../methodology.md) §12.4):**
  DEC7 grid `n` = offered slots; DEC7 8-slot variants (A8/C8/D8) measure
  **active** slots — distinct from offered (CMP7-008); DEC7 2-slot configs
  measure offered concurrency (levels beyond 2 queue). DEC8 streams are
  fixed-concurrency timed windows (conc 4, 900 s). DEC5 two-instance work is
  independent full-model servers (one per GPU, `--max-running 1` each) —
  NOT continuous batching. DEC5 live servers were configured `--max-running
  2`; capacity beyond 2 instances was never exercised. DEC7 ran GPU0 as the
  bench lane and GPU1 as the controller lane.

## Methodology

DEC7 concurrency records are medians of 2 reps (165 records retained across
the campaign); DEC8 grids are 2-rep medians and the stream windows are
token-accounted task records (13,726 DEC8 stream/toolcheck tasks). The DEC5
journal-window case study carries provenance labels — **journal-verified**
(counts, tokens, reuse, TTFT, slot usage), **derived** (aggregates, overlap
counts), **owner-reported** (client-side denominators) — with nothing
estimated beyond the arithmetic ([methodology.md](../methodology.md) §9/§12.5).
The A8 21/24-incomplete history and the 966.5-stale-vs-933-valid correction
travel with those rows (C23; CMP7-015). Sustained multi-slot long-form
curves and >8 slots were never measured. Mock dry-run data is excluded
everywhere; no synthetic-fixture-runner output appears in this category
([methodology.md](../methodology.md) §12.2).

## Results

### DEC7 offered/active grids (n = 1…8, 2-slot and 8-slot variants)

**DEC7 concurrency grid (offered vs active, n=1..8, 2/8-slot)**
| experiment | concurrency | semantics | metric | value | unit |
|---|---:|---:|---:|---:|---:|
|  |  |  | ttft_1m_a_s | 88.237 | s |
|  |  |  | ttft_1m_c_s | 69.22 | s |
|  |  |  | ttft_1m_d_s | 53.468 | s |
|  |  |  | ttft_tail_after_1m_s | 5.55 | s |
|  |  |  | concurrent_decode_aggregate_tps | 1305.75 | tok/s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 14.698 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 1.923 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 33.419 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.91 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 88.347 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 14.837 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 2.183 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 36.987 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 2.384 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 94.697 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 15.072 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 2.191 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 36.812 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.373 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 14.669 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 2.019 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.16 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 14.853 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 2.199 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 2.377 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 15.08 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 2.02 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 0.368 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 12.568 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 2.107 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.709 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 13.859 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 2.932 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 2.701 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 13.611 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 1.74 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.413 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 12.69 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.711 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.179 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 14.899 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 2.88 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 2.697 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 13.546 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.778 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 0.41 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 11.531 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 1.44 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 27.557 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 6.991 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 73.754 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 13.832 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 1.702 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 28.039 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 2.503 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 74.269 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 13.227 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 1.686 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 28.38 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.373 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 11.517 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.425 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.138 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 12.976 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.634 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 2.505 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 13.188 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.708 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 0.42 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 7.663 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.961 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 18.863 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 6.623 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 55.448 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 9.589 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 1.138 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 20.335 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 1.213 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 55.969 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 8.239 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.999 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 20.725 | s |
| DEC7-TPM-GRID |  | n-a | ttft_s | 0.329 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 7.641 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 0.939 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.077 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 9.437 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.036 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 1.21 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 9.223 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 0.944 | s |
| DEC7-TPM-P2 |  | n-a | ttft_s | 0.374 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 116.25 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 116.38 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 2.05 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 117.7 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 59.09 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 4.07 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 63.35 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 18.51 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 13.39 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 63.25 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 9.62 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 25.51 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 65.7 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 65.75 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 3.76 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 65.85 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 33.15 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 7.43 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 34.45 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 9.27 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 23.83 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 34.5 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 5.25 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 46.92 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 382.2 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 382.4 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 0.3 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 475.7 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 255.01 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 0.5 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 426.55 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 121.54 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 1.3 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 416.7 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 64.37 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 2.81 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 130.45 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 130.61 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 1.71 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 140.05 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 70.92 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 3.32 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 74.5 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 20.99 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 10.38 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 76.35 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 11.31 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 20.47 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 73.65 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 73.71 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 3.21 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 75.9 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 38.08 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 6.28 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 40.8 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 11.47 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 20.73 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 40.65 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 6.06 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 38.91 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 409.65 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 410.26 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 0.3 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 582.55 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 294.64 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 0.38 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 458.5 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 134.84 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 1.32 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 442.65 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 67.03 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 2.77 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 148.9 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 149.04 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 1.55 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 153.55 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 77.35 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 3.11 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 83.3 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 23.37 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 9.83 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 82.45 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 12.29 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 19.19 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 80.5 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 80.52 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 3.04 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 81.55 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 40.89 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 6.03 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 42.95 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 11.56 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 19.13 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 42.7 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 6.48 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 37.96 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 359.35 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 359.95 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 0.49 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 555.1 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 295.23 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 0.43 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 475.7 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 137.88 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 1.09 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 467.9 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 73.56 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 2.62 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 146.75 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 146.96 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 1.62 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 152.8 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 76.77 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 3.12 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 156.15 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 39.66 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 6.15 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 154.1 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 19.37 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 12.77 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 80.35 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 80.43 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 3.05 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 80.65 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 40.62 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 6.03 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 78.2 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 19.7 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 12.64 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 76.65 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 9.69 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 25.93 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 343.2 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 343.73 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 0.51 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 519.4 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 275.76 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 0.46 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 699.5 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 193.07 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 0.7 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 848.95 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 110.82 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 1.3 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 215.25 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 215.68 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 1.07 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 233.7 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 117.62 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 2.03 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 126.3 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 36.71 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 6.41 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 125.9 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 18.73 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 12.79 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 116.4 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 116.55 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 2.04 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 121.05 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 61.17 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 3.95 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 65.15 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 17.61 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 12.53 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 64.8 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 9.83 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 24.4 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 380.25 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 380.64 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 0.42 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 668.45 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 338.24 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 0.28 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 533.9 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 152.85 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 0.92 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 558.2 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 89.97 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 2.16 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 214.95 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 215.32 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 1.08 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 235.5 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 118.19 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 2.02 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 243.2 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 61.97 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 3.92 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 235.15 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 30.01 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 8.28 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 118.95 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 119.07 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 2.03 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 121.55 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 61.41 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 3.96 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 113.55 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 28.59 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 8.64 | s |
| DEC7-CONC | 8 | offered-slots | aggregate_tps | 110.05 | tok/s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 13.87 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 18.11 | s |
| DEC7-CONC | 1 | offered-slots | aggregate_tps | 383.0 | tok/s |
| DEC7-CONC | 1 | offered-slots | per_request_tps | 383.04 | tok/s |
| DEC7-CONC | 1 | offered-slots | ttft_s | 0.4 | s |
| DEC7-CONC | 2 | offered-slots | aggregate_tps | 634.65 | tok/s |
| DEC7-CONC | 2 | offered-slots | per_request_tps | 320.92 | tok/s |
| DEC7-CONC | 2 | offered-slots | ttft_s | 0.28 | s |
| DEC7-CONC | 4 | offered-slots | aggregate_tps | 938.2 | tok/s |
| DEC7-CONC | 4 | offered-slots | per_request_tps | 255.52 | tok/s |
| DEC7-CONC | 4 | offered-slots | ttft_s | 0.54 | s |
| DEC7-CONC | 8 | offered-slots | per_request_tps | 174.12 | tok/s |
| DEC7-CONC | 8 | offered-slots | ttft_s | 0.84 | s |
| DEC7-CACHE |  | n-a | cold_ttft_s | 2.5037 | s |
| DEC7-CACHE |  | n-a | warm_ttft_s | 0.1229 | s |
| DEC7-CACHE |  | n-a | ttft_reduction_pct | 95.1 | % |
| DEC7-CACHE |  | n-a | aggregate_tps | 21.4 | tok/s |
| DEC7-CACHE |  | n-a | ttft_s | 13.4753 | s |
| DEC7-CACHE |  | n-a | cold_ttft_s | 1.5373 | s |
| DEC7-CACHE |  | n-a | warm_ttft_s | 0.1626 | s |
| DEC7-CACHE |  | n-a | ttft_reduction_pct | 89.4 | % |
| DEC7-CACHE |  | n-a | aggregate_tps | 31.3 | tok/s |
| DEC7-CACHE |  | n-a | ttft_s | 9.795 | s |
| DEC7-CACHE |  | n-a | cold_ttft_s | 7.8269 | s |
| DEC7-CACHE |  | n-a | warm_ttft_s | 0.1154 | s |
| DEC7-CACHE |  | n-a | ttft_reduction_pct | 98.5 | % |
| DEC7-CACHE |  | n-a | aggregate_tps | 26.1 | tok/s |
| DEC7-CACHE |  | n-a | ttft_s | 8.0031 | s |
| DEC7-CACHE |  | n-a | cold_ttft_s | 6.919 | s |
| DEC7-CACHE |  | n-a | warm_ttft_s | 0.1247 | s |
| DEC7-CACHE |  | n-a | ttft_reduction_pct | 98.2 | % |
| DEC7-CACHE |  | n-a | aggregate_tps | 61.1 | tok/s |
| DEC7-CACHE |  | n-a | ttft_s | 4.406 | s |
| DEC7-TTFT-PROBE |  | n-a | ttft_probe_delay_s | -0.01 | s |
| DEC7-TTFT-PROBE |  | n-a | ttft_probe_delay_s | -0.05 | s |
| DEC7-TTFT-PROBE |  | n-a | ttft_probe_delay_s | 5.5 | s |
| DEC7-TTFT-PROBE |  | n-a | ttft_probe_delay_s | 5.6 | s |

Offered-vs-ACTIVE semantics are distinct (CMP7-008). A8 had a 21/24-incomplete history and a 966.5-stale vs 933-valid correction (C23). Sustained multi-slot long-form curves and >8 slots were never measured.

### DEC8 concurrency grids — including the n=8 dip

**DEC8 concurrency grids (the n=8 dip is visible only in retained data)**
| experiment | concurrency | aggregate tok/s | unit | semantics |
|---|---:|---:|---:|---:|
| DEC8-CONC-GRIDS | 1 | 535.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 693.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 863.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 985.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 749.95 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 225.95 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 230.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 235.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 234.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 236.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 303.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 439.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 420.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 131.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 131.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 70.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 101.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 154.85 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 215.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 144.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 60.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 57.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 51.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 36.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 231.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 304.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 328.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 231.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 74.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 78.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 79.7 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 42.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 459.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 550.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 716.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 144.2 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 150.1 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 154.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 326.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 567.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 772.9 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 150.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 152.3 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 151.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 326.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 682.0 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 1032.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 221.8 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 231.75 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 236.7 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 348.15 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 446.8 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 654.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 136.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 132.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 130.55 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 341.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 531.9 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 633.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 720.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 563.0 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 143.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 148.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 151.95 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 154.1 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 82.65 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 382.6 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 665.0 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 577.1 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 523.45 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 559.25 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 1 | 204.9 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 2 | 226.4 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 3 | 137.5 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 4 | 126.05 | tok/s | offered-slots |
| DEC8-CONC-GRIDS | 8 | 125.15 | tok/s | offered-slots |

FC1 A short n1..n8 = 535.4/693.25/863.45/985.3/749.95 tok/s — the n=8 dip (749.95 vs 985.3 at n=4) is retained-only detail. Stream windows are conc 4; not continuous batching where stated.

### Stream absolutes, pass rates, and latency percentiles

**DEC8 stream absolutes (useful/h, pass rate, latency percentiles)**
| experiment | metric | value | unit | workload |
|---|---:|---:|---:|---:|
|  | mxfp8_energy_per_useful_task_wh | 0.1576 | Wh | MXFP8 arm net Wh per useful task (its only measured win: -10.4% vs NVFP4 arm 0.1759) |
|  | flashnext_dual_useful_per_hour | 1707.7 | useful/h | FC2 FlashNext dual useful tasks/hour |
|  | useful_tasks_per_hour_stream | 3089.2 | useful/h | q4opt W2 900 s stream, candidate C (v0.7.3 + official NVFP4) |
|  | flashnext_dual_latency_p50_s | 465.5 | s | FC2 FlashNext dual latency p50 |
|  | w1_energy_per_useful_task_delta_pct | -29.2 | % | q4opt W1 (v0.7.1 window) energy per useful task, B vs A |
| DEC8-STREAMS | useful_tasks_per_hour | 3111.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 3248.4 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 95.8 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 1444.24 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 2617.79 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 92.6 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-STREAMS | useful_tasks_per_hour | 2865.3 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 2938.3 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 97.52 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 472.38 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 885.59 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 99.0 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-STREAMS | useful_tasks_per_hour | 938.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 967.5 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 97.04 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 470.66 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 997.27 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 97.2 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-STREAMS | useful_tasks_per_hour | 1707.7 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 1754.5 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 97.33 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 465.5 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 869.76 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 98.3 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-STREAMS | useful_tasks_per_hour | 2810.0 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 2873.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 97.78 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 493.18 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 900.03 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 100.0 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-STREAMS | useful_tasks_per_hour | 2363.0 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 2416.7 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 97.78 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 482.08 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 914.41 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 100.0 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-STREAMS | useful_tasks_per_hour | 3089.2 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 3224.6 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 95.8 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 458.02 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 867.93 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 92.6 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-STREAMS | useful_tasks_per_hour | 1983.4 | useful/h | mixed-tool stream |
| DEC8-STREAMS | raw_tasks_per_hour | 2040.1 | useful/h | mixed-tool stream |
| DEC8-STREAMS | pass_rate | 97.22 | % | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 479.02 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 932.44 | s | mixed-tool stream |
| DEC8-STREAMS | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-STREAMS | pass_rate_code | 91.7 | % | stream class code |
| DEC8-STREAMS | pass_rate_tool | 97.9 | % | stream class tool |
| DEC8-STREAMS | pass_rate_long | 100.0 | % | stream class long |
| DEC8-W1-STREAM | useful_tasks_per_hour | 2889.1 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | raw_tasks_per_hour | 2954.7 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | pass_rate | 97.78 | % | mixed-tool stream |
| DEC8-W1-STREAM | latency_p50_s | 1263.36 | s | mixed-tool stream |
| DEC8-W1-STREAM | latency_p95_s | 2528.33 | s | mixed-tool stream |
| DEC8-W1-STREAM | pass_rate_code | 91.7 | % | stream class code |
| DEC8-W1-STREAM | pass_rate_tool | 100.0 | % | stream class tool |
| DEC8-W1-STREAM | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-W1-STREAM | pass_rate_long | 100.0 | % | stream class long |
| DEC8-W1-STREAM | useful_tasks_per_hour | 4272.1 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | raw_tasks_per_hour | 4470.8 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | pass_rate | 95.56 | % | mixed-tool stream |
| DEC8-W1-STREAM | latency_p50_s | 1333.58 | s | mixed-tool stream |
| DEC8-W1-STREAM | latency_p95_s | 2585.87 | s | mixed-tool stream |
| DEC8-W1-STREAM | pass_rate_obj | 100.0 | % | stream class obj |
| DEC8-W1-STREAM | pass_rate_code | 91.7 | % | stream class code |
| DEC8-W1-STREAM | pass_rate_tool | 91.7 | % | stream class tool |
| DEC8-W1-STREAM | pass_rate_long | 100.0 | % | stream class long |

Useful-work vs raw-token distinction is central (the fastest candidate was rejected on reliability, not speed). Latency percentiles are stream-window aggregates; W1-A latency fields are stream-relative positions (runner metric-semantics caveat).

Chart: [concurrency-window.svg](../charts/concurrency-window.svg)
(journal-verified 94 s window: one bar per completion, colored by instance
lane, with the stats panel and provenance labels).

### Instances and the journal window

**Two-independent-instances and the journal-verified window**
| metric | value | unit | baseline | workload |
|---|---:|---:|---:|---:|
| aggregate_tps | 535.4 | tok/s |  | short |
| aggregate_tps | 693.25 | tok/s |  | short |
| aggregate_tps | 863.45 | tok/s |  | short |
| aggregate_tps | 985.3 | tok/s |  | short |
| aggregate_tps | 749.95 | tok/s |  | short |
| aggregate_tps | 225.95 | tok/s |  | 32k |
| aggregate_tps | 230.5 | tok/s |  | 32k |
| aggregate_tps | 235.5 | tok/s |  | 32k |
| aggregate_tps | 234.65 | tok/s |  | 32k |
| aggregate_tps | 236.05 | tok/s |  | 32k |
| aggregate_tps | 303.3 | tok/s |  | short |
| aggregate_tps | 439.25 | tok/s |  | short |
| aggregate_tps | 420.2 | tok/s |  | short |
| aggregate_tps | 131.75 | tok/s |  | 32k |
| aggregate_tps | 131.25 | tok/s |  | 32k |
| aggregate_tps | 70.3 | tok/s |  | 32k |
| aggregate_tps | 101.2 | tok/s |  | short |
| aggregate_tps | 154.85 | tok/s |  | short |
| aggregate_tps | 215.55 | tok/s |  | short |
| aggregate_tps | 144.65 | tok/s |  | short |
| aggregate_tps | 60.6 | tok/s |  | 32k |
| aggregate_tps | 57.6 | tok/s |  | 32k |
| aggregate_tps | 51.75 | tok/s |  | 32k |
| aggregate_tps | 36.45 | tok/s |  | 32k |
| aggregate_tps | 231.45 | tok/s |  | short |
| aggregate_tps | 304.25 | tok/s |  | short |
| aggregate_tps | 328.6 | tok/s |  | short |
| aggregate_tps | 231.55 | tok/s |  | short |
| aggregate_tps | 74.75 | tok/s |  | 32k |
| aggregate_tps | 78.05 | tok/s |  | 32k |
| aggregate_tps | 79.7 | tok/s |  | 32k |
| aggregate_tps | 42.2 | tok/s |  | 32k |
| aggregate_tps | 459.75 | tok/s |  | short |
| aggregate_tps | 550.05 | tok/s |  | short |
| aggregate_tps | 716.05 | tok/s |  | short |
| aggregate_tps | 144.2 | tok/s |  | 32k |
| aggregate_tps | 150.1 | tok/s |  | 32k |
| aggregate_tps | 154.75 | tok/s |  | 32k |
| aggregate_tps | 326.4 | tok/s |  | short |
| aggregate_tps | 567.45 | tok/s |  | short |
| aggregate_tps | 772.9 | tok/s |  | short |
| aggregate_tps | 150.25 | tok/s |  | 32k |
| aggregate_tps | 152.3 | tok/s |  | 32k |
| aggregate_tps | 151.6 | tok/s |  | 32k |
| aggregate_tps | 326.55 | tok/s |  | short |
| aggregate_tps | 682.0 | tok/s |  | short |
| aggregate_tps | 1032.6 | tok/s |  | short |
| aggregate_tps | 221.8 | tok/s |  | 32k |
| aggregate_tps | 231.75 | tok/s |  | 32k |
| aggregate_tps | 236.7 | tok/s |  | 32k |
| aggregate_tps | 348.15 | tok/s |  | short |
| aggregate_tps | 446.8 | tok/s |  | short |
| aggregate_tps | 654.45 | tok/s |  | short |
| aggregate_tps | 136.25 | tok/s |  | 32k |
| aggregate_tps | 132.5 | tok/s |  | 32k |
| aggregate_tps | 130.55 | tok/s |  | 32k |
| aggregate_tps | 341.6 | tok/s |  | short |
| aggregate_tps | 531.9 | tok/s |  | short |
| aggregate_tps | 633.4 | tok/s |  | short |
| aggregate_tps | 720.65 | tok/s |  | short |
| aggregate_tps | 563.0 | tok/s |  | short |
| aggregate_tps | 143.65 | tok/s |  | 32k |
| aggregate_tps | 148.6 | tok/s |  | 32k |
| aggregate_tps | 151.95 | tok/s |  | 32k |
| aggregate_tps | 154.1 | tok/s |  | 32k |
| aggregate_tps | 82.65 | tok/s |  | 32k |
| aggregate_tps | 382.6 | tok/s |  | short |
| aggregate_tps | 665.0 | tok/s |  | short |
| aggregate_tps | 577.1 | tok/s |  | short |
| aggregate_tps | 523.45 | tok/s |  | short |
| aggregate_tps | 559.25 | tok/s |  | short |
| aggregate_tps | 204.9 | tok/s |  | 32k |
| aggregate_tps | 226.4 | tok/s |  | 32k |
| aggregate_tps | 137.5 | tok/s |  | 32k |
| aggregate_tps | 126.05 | tok/s |  | 32k |
| aggregate_tps | 125.15 | tok/s |  | 32k |

1.93× aggregate decode (1,691.3 vs 878.0 tok/s) on a short-output 128K retrieval task — NOT continuous batching, NOT sustained long-form. The F10 journal window is a 4-request ceiling (journal-verified observation).

## Interpretation

- **DEC7 D8 (8-slot ACTIVE):** short-prompt aggregate 383.0 → 1,305.75
  tok/s from n=1 to n=8 (3.4×), TTFT 0.404 → 0.842 s (intermediate points:
  n=2 634.65; n=4 938.2); 32K and 64K aggregates are flat across slots
  (32K n=8 TTFT 8.28 s) (CMP7-008). The offered-vs-active distinction is
  load-bearing: a row's `n` is the offered count unless the record states
  active.
- **The A8 history travels:** the stale "966 t/s" figure traces to an
  INTERRUPTED A8 attempt (short/n8 966.5; overlap_pairs 14 = partial
  coverage; 64k/n8 null; short/n1 209.8 vs valid 331); the valid A8 re-run
  recorded 922.3 / 943.5 → 933 tok/s with 21/24 cells complete. This
  repository uses 933 (C23; CMP7-015).
- **DEC8 FC1 A short-prompt grid** n=1/2/3/4/8 = 535.4 / 693.25 / 863.45 /
  985.3 / 749.95 tok/s — the **n=8 dip** is visible only in the retained
  (recovered) data; q4opt C short n=4 recorded 1032.6 tok/s (+44% vs A).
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
  short-output 128K retrieval — scope limits in
  [category 04](04-single-vs-dual-gpu.md).
- **Cache contention under concurrency (DEC7, recovered):** config A
  thrashed a concurrent session (21.4 t/s, 0% reuse) where config D held
  61.1 t/s at 49.955% reuse — production-relevant, absent from the
  pre-recovery public record.

## Limitations

- Observed concurrency ≠ configured capacity: the journal window's
  4-request ceiling is an observation, not a scaling curve (limitations
  §2.18).
- Sustained multi-slot long-form generation under concurrency was NOT
  measured; >8 slots were never tested; ≥8-concurrency sweeps remain an
  open evidence gap (limitations §1.5).
- The A8 grid is 21/24 complete with the stale-966 history (C23) — keep
  the valid-933 scope attached when quoting.
- Where 1M figures appear in concurrency-adjacent contexts: DEC8 1M probes
  are n=1 (variance-flagged) vs the 3-rep production confirmation — keep
  the scopes attached (D-6I-3).
- DEC5 two-instance scope: one request per server, short-output 118–125-
  token completions; NOT continuous batching; capacity beyond 2 instances
  was never exercised (limitations §3.10).
- DEC8 windows were owner-shortened in places (FC1 B-stream 15.6 min; FC2
  streams ~15 min) — wall-clock aggregates over shortened windows are not
  comparable to full-length windows without the shortening noted
  (limitations §3.15).
- Per-request role attribution is not recorded in the journal evidence —
  no advisor/agent accuracy claim exists (findings F10).
- Client-side denominators (95 s / 6.37 s) are owner-reported; the client
  script is not retained ([methodology.md](../methodology.md) §9).
- DEC7 8-slot VRAM unit looseness: the documented "28.5–30.6 GiB" peak
  carries decimal looseness; the telemetry CSV exact peaks are
  28,894 / 30,554 / 30,432 MiB (C27).
- DEC7 srv_rss mis-tracked the server PID (0.4 GiB = wrapper) — any
  RSS-based memory claims from DEC7 telemetry are suspect; GPU/card memory
  fields are unaffected (D-6I-5).
- Campaign-era tuning applicability is unverified (owner-reported LACT VRAM
  overclock + fan curves; exact settings under separate investigation) —
  thermal/VRAM/power figures reflect the platform as configured, not stock
  behavior.

## Evidence

- Evidence records: RC1-R20 (DEC5 instances), CMP7-001…016 (DEC7 grids;
  CMP7-008 D8; CMP7-015 A8 provenance), NGC-001…026 (DEC8 streams/gates/
  aborts), plus Phase 6J recovery records (REC5/REC7/REC8 schemes in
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

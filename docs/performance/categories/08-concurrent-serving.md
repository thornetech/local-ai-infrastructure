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
_No rows matched._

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
_No rows matched._

Useful-work vs raw-token distinction is central (the fastest candidate was rejected on reliability, not speed). Latency percentiles are stream-window aggregates; W1-A latency fields are stream-relative positions (runner metric-semantics caveat).

Chart: [concurrency-window.svg](../charts/concurrency-window.svg)
(journal-verified 94 s window: one bar per completion, colored by instance
lane, with the stats panel and provenance labels).

### Instances and the journal window

**Two-independent-instances and the journal-verified window**
_No rows matched._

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

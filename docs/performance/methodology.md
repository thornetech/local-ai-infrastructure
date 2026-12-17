# Methodology

How every class of measurement was produced, what each number means, and
what it does not mean. This document is the port of the source study's
methodology with this repository's additions (dataset conventions, chart
regeneration, fixture runner) clearly separated.

## 1. Measurement classes (definitions used throughout)

| Class | Definition | Example |
|---|---|---|
| Peak throughput | Highest instantaneous rate recorded in a run | best-of-3 prefill runs |
| Sustained throughput | Engine-reported rate over a full request (tokens / ms) | serve lines: `1000000 read in 86689 ms (11535.6 tok/s)` |
| Per-request throughput | One client-observed request end-to-end (wall includes API overhead) | validation `wall_seconds`; cache summary pp/tg per request |
| Aggregate throughput | Sum of concurrent per-instance rates (DERIVED) | simultaneous dual-instance decode 1,691.3 tok/s |
| Cold | Fresh prompt, reuse 0.000% / `cached_tokens: 0`, fresh token-ID fixtures | cache `-cold` rows; serve lines `0 reused` |
| Warm | Prefix-cache hit; reuse % logged per request | cache `-warm1/-warm2` (97.5–99.9% reuse) |
| Configured vs verified capacity | A limit passed on the command line vs a load actually exercised | `--max-context 1048576` configured; 1M exercised at 1 instance; >2 concurrent instances never exercised |

**Never publish a warm-path "prefill t/s" as throughput.** Warm rows
computed over total prompt length including reused tokens yield 4.9k–5.5k
"tok/s" on the DEC5 ladder (the DEC1 historical warm-cache references of
100k–560k "tok/s" are a different campaign and metric family); these are
cache-hit artifacts. Publish TTFT reduction + reuse ratio instead. The
4.9k–5.5k bounds are the campaign record's recorded warm-path accounting;
a fresh-tokens/warm-time recomputation from the shipped chart07 series
spans ≈3.6k–5.4k across depths, so the bounds are definition-dependent
(cite them with their recorded definition; do not recompute from chart
geometry).

## 2. Throughput benchmarks (DEC5 campaign)

- Harness: `basalt-bench` (engine-repo binary) driving the engine binary;
  fixtures are stored token-ID files (conv/struct/prose/prefill) from the
  engine repo's bench data and per-experiment fixture dirs. Workload names
  are opaque; their token distributions are not published artifacts —
  report throughput as workload-conditional.
- Each `results.txt`: header (binary + model path), per-run raw lines
  (`run N <test> <rate> tok/s, <n> tokens`), summary table (mean ± sd over
  2 internal passes; accept % and draft length for speculative runs),
  footer (`basalt-bench build <stamp> power limit 600 W`).
- Per-request detail in engine logs: `prompt N tokens = R reused + F read
  in X ms (T tok/s), G generated in Y ms (Z tok/s), drafts accepted A of
  B`.
- Environment guards: membench-nt RAM probes (4 threads, checksum)
  before/after every experiment; ~1 s GPU sampling (util/mem/temp/power);
  peak VRAM/temp/power per run; CPU/RAM/PCIe hardware baseline in 2 dirs
  only.
- Ordering: A/B comparisons interleaved ABBA where repeats exist
  (calibration, DQ6/DQ8, KV studies); most long-context runs single-pass.
- Cold status proof: cache harness logs `reused=`/`fresh=` per request;
  validation logs `cached_tokens`; long-context serve lines log `0 reused`.
- Known harness artifacts: pp16384 first-run warm-up penalty (±1900 sd in
  early tables); generated-token counts vary run-to-run (922–7230) so
  cross-config per-test comparisons are per-token-rate comparisons over
  different output sets; chunk-width-dependent GEMM bits — bit-exactness
  not claimable, throughput comparisons fine.

## 3. Speculative-decoding measurements

- Configs compared on identical fixtures/harness within a directory: plain
  (no speculation), built-in MTP drafter, external DFlash2
  (`--drafter dflash2 --spec 8`).
- Instrumentation: accept % and draft length per workload in results
  tables; `drafts accepted A of B` per serve line; draft telemetry logs
  (temp 0.6 / 0 alternating per test).
- DEC4 sweeps (Flash Next engine, separate campaign): spec width 2/4/6/8;
  MTP depth 4/6/8; suffix drafting 0/3/5 at 131K; MTP window
  8192/32768/65536 at 131K. Caveat: per-run flags for the last two sweeps
  were recorded only as directory names — exact flag values are inference
  from naming.
- The DEC4 probe harness measures *cold* 400-token generations
  (prefill+decode mixed) — deltas in the depth/window/suffix sweeps are
  small (±5%) and are not steady-state throughput; the width-2 arm is
  the recorded exception (engine auto-tuner collapse,
  negative-results.md §1), not a probe artifact.

## 4. Accuracy evaluations

- Two suites (18+3 and 12+3 tasks), four serving variants, reasoning
  effort off/high; identical prompts/order/grader/sandbox across variants;
  GPU-idle asserted before each server.
- Strict-shape JSON scoring; `finish_reason != stop` → incorrect; coding
  graded in a Docker sandbox; three grader versions with a documented
  mid-study correction (both score states published; the corrected cell is
  excluded from headline conclusions).
- n=1 per cell; paired-by-item design; any variant claim requires a
  paired test (McNemar) on per-task data — aggregates alone are noise-
  prone at 5.6/8.3 pp per task.

## 5. Memory/PCIe/P2P micro-measurements (DEC4 campaign)

- **Non-stock platform P2P (documented prominently).** The PCIe
  peer-to-peer between the two RTX 5090 cards is non-stock. The
  campaign-era NVIDIA open kernel module (620.70.06, DEC4/DEC5/DEC7/DEC8 —
  all post-date the 2026-12-04 migration) is the upstream
  **QuixiAI/open-gpu-kernel-modules** fork (Eric Hartford, derived from the
  tinygrad P2P work), commit
  `40b9ec2a177433fa9c22c9c96295ef177661caed` (2026-11-28, branch `main`,
  clean tree); the retained compiled `nvidia.ko` and the installed one are
  SHA-256-identical (the full module hash is retained in the private
  provenance record), so installed-module provenance is **strongly
  established**. The historical 615.71.09 driver (DEC1/Nov-30 era) used a
  separate `EKI-INDRADI/open-gpu-kernel-module-ai-patch` checkout with local
  CXL changes — **do not attribute QuixiAI 620.70.06 to campaigns that
  predate its installation.** The owner did not author the kernel module
  (contribution = deployment/configuration/measurement/integration/
  operations); the upstream projects are credited. Current bidirectional P2P
  read/write is independently confirmed by system inspection
  (`nvidia-smi topo -p2p r`/`w` OK both directions); the owner confirms P2P
  was enabled consistently throughout benchmarking. **No stock-versus-patched
  comparison is claimed** (no retained local stock-vs-patched measurement
  exists), and upstream benchmark results are not incorporated into the
  empirical dataset. Distinguish platform connectivity (PCIe Gen4 x16 per
  GPU, no NVLink, same NUMA via host bridges) from enabled P2P (direct
  GPU-to-GPU PCIe transfers, microbenchmark-verified) from engine-level
  utilization (DEC4 A/B: zero end-to-end decode gain; no P2P inference
  speedup claim; no deployment claim depends on P2P). P2P was exercised in
  DEC4 via an env-gated experimental build with host-staged vs direct-pitched
  and mapped-host vs direct-vram controlled arms (the host-staged /
  mapped-host arms explicitly not P2P); later campaigns' dual-GPU work is not
  P2P-dependent. Full note: hardware-and-software.md.
- **Non-stock GPU tuning (disclosed).** Both cards run owner-configured LACT
  VRAM overclocking + custom fan curves; campaign-era temperature/power/VRAM
  figures reflect the platform as configured, not stock behavior, and
  historical per-campaign tuning applicability is under separate
  investigation. Current memory-clock readings are inspection spot readings,
  not sustained benchmark clocks. See hardware-and-software.md.
- Three RAM-bandwidth methodologies coexist (all-core read probe
  74.7–74.8; 4-thread NT triad 81.9–85.9; under-load probe 66–70 GB/s).
  They measure different access patterns and thread counts — never compare
  across methodologies.
- P2P head-transport A/B: env-gated experimental build; transport asserted
  per run from engine logs (`host-staged` vs `direct-pitched`); greedy
  identity checked by SHA256 of 400-token outputs across arms.
- Peer-transport stress: mapped-host vs direct-vram up to 5000 windows
  with bitwise parity checks and per-window cudaEvent timing.
- CCD scheduler patch: env-gated pinning/grouping; activation verified
  from engine-log lines; result: null.
- Profiling attempts: `--profile --wait-stats` invalidated the probe; nsys
  node-level graph tracing incompatible with verify-window capture
  (aborted); graph-level tracing worked with small overhead.
- GPU1 VRAM bandwidth was never measured (probe reports 0 for the peer
  card).

## 6. Concurrency validation

- Design: two independent full-model servers (one per GPU, identical args,
  `--max-running 1` each); a thread pool fires one 128K retrieval request
  per instance simultaneously; compared against isolated per-instance
  runs.
- Outputs: per-test JSON with expected codes, `correct`, wall, usage
  (`cached_tokens`), server timings incl. draft acceptance; RAM headroom
  (≥32 GiB MemAvailable) checked before the second instance loads.
- Scope: **short-output retrieval workload** (118–125 completion tokens).
  This is NOT continuous batching (one request per server) and NOT
  sustained long-form generation. Capacity beyond 2 instances was never
  exercised.

## 7. Retrieval validation at depth (the only 1M quality evidence)

- Task: 3 random 16-hex-digit codes embedded at record positions n//20,
  n//2, 19n//20 among ~36-token filler records; depth calibrated first
  (36.14 tokens/record over 1024 records); temperature 0, seed 20261205,
  max_tokens 1024.
- Result: all correct at 128K / 500K / 1M; `cached_tokens=0` everywhere.
- This is needle retrieval, n=3 codes × 3 depths × 1 run, no absent-needle
  controls, no variance. **It does not measure million-token reasoning.**

## 8. Chart generation (source study)

- `build_chart_data.py` writes per-chart CSVs (single source of truth;
  every value carries its sanitized evidence reference).
- `make_charts.py` renders dependency-free SVG from those CSVs;
  `render_charts.sh` converts SVG→PNG (2×) via headless Chromium.
- Rules enforced: consistent palette across charts; no error bars except
  recorded ±sd (labeled); derived values annotated "(derived)";
  confounded comparisons carry disclosure text in-chart; footers carry
  campaign, model hash, engine build, date.

## 9. Supplemental concurrency evidence (case study)

- Source: read-only mining of the retained systemd journals (2.8 GB,
  spanning 2026-09-06→present). Windows were identified by timestamp
  search (2026-12-05 12:17:02–03 and 12:20:08–12:21:42 UTC), not assumed;
  membership criteria: completion counts and token totals.
- Per-request decode intervals are derived as `tg ÷ server-reported decode
  rate`; overlap = interval intersection (83 pairs in the real-world
  window). Nothing is estimated beyond this arithmetic.
- Provenance labels used throughout: **journal-verified** (counts, tokens,
  reuse, TTFT, slot usage), **derived** (aggregates, overlap counts,
  durations), **owner-reported** (client-side denominators 95 s / 6.37 s;
  the client script is not retained).
- Journal retention: the audited windows are fully retained inside the
  current boot; two short inter-boot gaps fall outside every audited
  window — disclosed, not concealed.

## 10. This repository's dataset and chart pipeline (new in the integration)

- `data/evidence-index.csv` (record-level) + `data/measurements.csv`
  (value-level, long format) are the sanitized machine-readable dataset;
  schema and units in [`data/schema.md`](data/schema.md). Every public
  quantitative claim traces to a measurement row or a documented
  derivation (arithmetic shown in the `derivation` column).
- Charts live in `charts/` and are regenerated deterministically by
  `charts/generate.py` (Python 3 standard library only) from
  `data/chart-data/*.csv`. Regeneration procedure: run the generator from
  the repository root; the quality gate verifies byte-identical output
  against the committed SVGs. Chart footers and metadata carry sanitized
  identifiers only — the source study's chart code baked in the study
  codename, so charts were **regenerated, not label-edited**.
- The CPU-only fixture runner (`bench/harness/`) demonstrates the
  result-processing pipeline on synthetic data; it is new repository
  functionality, is not the historical harness, and never mixes synthetic
  output with measured evidence (separate directories, explicit
  SYNTHETIC-FIXTURE labeling, validator-enforced separation).

## 11. Verification levels and classifications

- Verification levels (how a value was confirmed): `direct-open` (source
  artifact opened during the study audit), `scout-cited` (cited by the
  study's independent scout pass — a verification reader independent of
  the original recording, whose confirmed citations are the dataset's
  `source_ref` values), `scout-cited+spot` (scout-cited plus a direct
  spot-check of the same artifact), `recomputed` (audit recomputation,
  e.g. pack hashes), `derived-arithmetic` (computed from recorded
  values), and `script-verified` (Phase 6J: a deterministic parser
  extracted the value programmatically from the retained source artifact,
  with an independent-transcription crosscheck recorded in the private
  recovery ledger; see §12).
- Verification classes (seven, mutually exclusive): MEASURED,
  INDEPENDENTLY RE-DERIVED, HISTORICALLY DOCUMENTED, DERIVED, ESTIMATED,
  UNVERIFIED, EXCLUDED — definitions in
  [`data/schema.md`](data/schema.md).
- Independent re-derivation performed on the later campaigns: validator
  re-derivation of evaluator outputs (counts recorded with the campaign
  evidence rows) — see the case studies for what each count covered.

## 12. Phase 6J research-recovery methodology

The 2026-12-15 recovery pass expanded the dataset from the curated headline
subset toward the full retained research base. Its method, and the
methodology items it consolidates, are recorded here so every recovered
number carries its provenance, scope, and limits.

### 12.1 Recovery pipeline (deterministic, read-only, gated)

1. **Inventory.** A private assessment (Phase 6I) inventoried the retained
   campaign artifacts into 561 candidate measurement groups across the
   campaign generations (DEC1, DEC4, DEC5, DEC7, DEC8), the pre-basalt NInfer
   era, and side tracks, each with source-file provenance, units, repetition
   counts, and caveats. That inventory is the private staging record; it is
   not published.
2. **Parse from source, not from transcription.** Each recovered value is
   extracted programmatically by a deterministic, stdlib-only parser that
   opens the retained source artifact (DEC7 analysis CSVs/JSONL, DEC8
   evidence JSON summaries, DEC5 results/summary/performance text, DEC4
   per-arm results, telemetry sampler files). The source artifact is
   authoritative; the parser never estimates, never fills a missing cell,
   and never invents a range midpoint.
3. **Independent crosscheck.** Every parsed value is crosschecked against
   the Phase 6I independent transcription. Agreement is recorded per value;
   any mismatch is resolved in favor of the source artifact and logged. This
   two-source agreement is what licenses the `script-verified` level (§11).
4. **Sanitization + disclosure gate.** Recovered text passes the same
   disclosure audit as the rest of the repository (no private hostnames,
   user paths, GPU UUIDs, serial numbers, credentials, raw model outputs, or
   conversation content). Campaign-relative `source_ref` only; the private
   source-path mapping never enters this repository.
5. **Deduplication.** Values already published as machine-readable rows or
   chart series are not re-ingested; the overlap is logged. Aggregate-only
   publications (P4) are the reason per-cell detail is recovered: the detail
   is ingested, the published aggregate is left intact.
6. **Verification gate.** The full quality gate (`./scripts/check`) must be
   green, including the new Phase 6J validators (recovery-tables,
   research-counts, category-navigation, telemetry-discipline) and their
   negative controls.

### 12.2 Data-class separation (five layers, never mixed)

The dataset separates five data classes (the `data_class` column; see
[`data/schema.md`](data/schema.md)):

- **empirical** — result-table measurement values (`measurements.csv`).
- **repetition** — per-repetition detail behind a summary value
  (`repetitions.csv`), keyed to its summary `measurement_id`.
- **telemetry-summary** — per-window GPU telemetry aggregates re-derived
  from retained sampler files (`telemetry-summaries.csv`); GPU scope only.
- **historical-reference** — pre-basalt / historical-era values kept in a
  separate table (`historical-references.csv`) with attribution and
  re-verifiability caveats; NOT controlled comparisons against campaigns.
- **synthetic** — the CPU-only fixture runner (`bench/`); validator-enforced
  separation; never appears in the measured dataset.

Per-request token-level data (e.g. the DEC8 task records) is deliberately
NOT ingested row-per-request; it is summarized (token totals, pass rates,
latency percentiles) rather than force-fitted into the measurement schema.

### 12.3 Power measurement intervals (era-verified; correction C33)

Sampling intervals were re-verified from the raw retained timestamps
(2026-12-15), not taken from campaign labels:

- **DEC5** gpu-monitor.csv: true ~1 Hz per GPU (median per-GPU gap 1.0010 s).
  No clock/voltage fields (documented gap RC1-S07).
- **DEC7** telemetry JSONL: the campaign labeled it "1 Hz", but that is the
  sampler's *configured* interval; the *observed* median gap is **1.825 s**
  (≈0.548 Hz) because the sampler pays ~0.82 s of per-iteration subprocess
  overhead on top of its 1.0 s sleep. Correction **C33** records this. The
  J/token arithmetic used client-measured wall times, so the label never
  entered the formula; but anyone recomputing window energy from sample
  counts must use 1.825 s, not 1 s/sample.
- **DEC8** metrics JSONL: true 1.000 s (median gap 1.0000 s across all 11
  files); clock fields retained.

Every recovered telemetry row carries its era-verified `sampling_interval_s`
and a GPU-scope label. Power is **GPU telemetry, never wall power** — wall
power is a separate measurement boundary (whole-system AC input at the wall
outlet, inclusive of both GPUs, CPU, platform, cooling, and PSU conversion
losses); the 600 W per-card figure is a configured **limit**, never
consumption. Sampled peaks, window averages, and configured limits are
distinct and are never interchanged. Benchmark energy figures are GPU-scoped;
whole-system AC wall telemetry was recorded continuously from 2026-10-27
through 2026-12-17 (99.878% of the record span supported); benchmark
harnesses did not natively log wall telemetry, so wall correlation is
retrospective — published in the
[Whole-system AC wall power](categories/16-whole-system-ac-wall-power.md)
category with explicit scope labels.

### 12.4 Concurrency semantics (offered vs active vs window vs instances)

"Concurrency" means different things per campaign and is labeled per row
(`concurrency_semantics`):

- **offered-slots** — the load offered to the server (DEC7 grid `n`).
- **active-slots** — the measured active concurrency (DEC7 ACTIVE; distinct
  from offered — CMP7-008; the A8 21/24-incomplete and 966.5-stale-vs-933-valid
  history travels with these rows).
- **stream-window** — a fixed-concurrency timed window (DEC8 streams, conc 4).
- **instances** — independent full-model servers, one per GPU (DEC5
  two-instance; NOT continuous batching).

The DEC7 offered-vs-active distinction is load-bearing: a row's `n` is the
offered count unless the record states active. Sustained multi-slot
long-form curves and >8 slots were never measured.

### 12.5 Statistical summaries, variability, and acceptance criteria

- **Repetition structure** differs by campaign and is recorded per row
  (`sample_count`, `stat_summary`): DEC5 mostly single-pass with ABBA ×2 in
  the calibration/DQ8/KV/ple families and best-of-3 prefill; DEC7 3 reps/cell
  (median + recorded sd) plus median-of-2 concurrency; DEC8 2 reps/cell
  ladders (medians), n=1 probes (variance-flagged), 3-rep production
  confirmation; DEC4 2 runs/arm plus 200-rep microbench points.
- **Variability** is reported only where the source retained it
  (`variability_sd`); it is never computed post hoc, and no confidence
  intervals are invented from insufficient sampling.
- **Acceptance criteria**: the production gate is a tool-class reliability
  threshold (0.95) with a 0.926 hold-band floor that is a TOOL-CLASS
  criterion only; the overall task-accuracy score (0.9333) is compared
  solely against the 0.95 gate and must never be described as below the
  floor. A tool-class score below the floor records a decisive FAIL (not a
  HOLD). The gate is a production gate, not proof of general reliability.
- **Known bias sources** (preserved, not polished away): only successful
  directories reached headlines (selection effect); n=1 accuracy cells are
  exploratory (1 task ≈ 5.6/8.3 pp); acceptance is engine-reported, not
  externally validated; fixture workloads are synthetic and opaque
  (workload-conditional labels); generated-output lengths vary run-to-run,
  so cross-config per-test comparisons are per-token-rate comparisons over
  different output sets; warm-path "t/s over total prompt" is a cache
  artifact, never throughput.

### 12.6 Reproduction limits (stated, not implied away)

Exact re-run is NOT possible where artifacts are incomplete: launch args
are unrecorded in most DEC5 directories (reconstructable from engine-log
lines); the bench/probe harnesses are engine-repo binaries; the DEC8
net-energy integration script and exact window bounds were lost (C31);
NInfer-era raw report directories are absent (doc tables only, not
independently re-verifiable); DEC1 logs are header-free (attribution
unresolved, C34). Each evidence record carries a `reproduction_limitation`
field; the CPU-only fixture runner demonstrates the result-processing
pipeline on synthetic data and does NOT reproduce the historical GPU
experiments.
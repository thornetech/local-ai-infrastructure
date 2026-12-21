# Research inventory: the extent of the benchmarking

[Benchmark research index](README.md) · [Dataset](data/schema.md) ·
[Explorer](explorer/README.md) · [Methodology](methodology.md) ·
[Limitations](limitations.md)

This page makes the **extent** of the research visible: how much was measured,
retained, and is now machine-readable. Every scale figure below is a verified
count or a stated **lower bound** with its counting unit defined. Where an
exact total is not computable from retained artifacts, a bound is given and
the reason is stated. Synthetic fixture output (`bench/`), mock dry-run data,
superseded duplicates, and derived copies are excluded from empirical totals
and listed separately (§7).

Dataset: **4488 measurements** · **177 evidence records** · **19 charts** · **24 chart datasets** · **17 telemetry windows** · **1220 repetition records** · **442 historical-reference records** · **16 research categories**

*(Counts above are the published-dataset totals; the `research-counts`
validator recomputes them from the canonical CSVs and fails on drift. The
research-extent figures in §2–§6 describe the retained artifact base, which is
larger than the published dataset by design.)*

## 1. What is counted, and how

Counting units (a single "total" would be misleading; the basis matters):

- **Campaign generation**: a distinct dated engine/model/topology era (DEC1,
  DEC4, DEC5, DEC7, DEC8) plus retained side tracks (NInfer era, historical
  logs, P2P microbench, early scripts). DEC8 sub-streams (FC1/FC2/q4opt/W1/…)
  count within DEC8.
- **Experiment directory**: one timestamped run directory in a campaign root.
- **Individual experiment / cell**: one arm/cell configuration inside a
  directory (e.g. DEC5 final-scaling = 15 cells; DEC4 affinity-advanced =
  8 arms).
- **Benchmark invocation**: one harness run producing one results/summary
  record.
- **Measured request**: one inference request recorded with token accounting.
- **Retained measurement**: one numerical value in a retained artifact
  (table row, serve line, telemetry aggregate cell). Telemetry **samples**
  are counted separately.
- **Telemetry sample**: one row of a GPU-monitor/metrics file.

## 2. Campaign generations and experiment totals

Nine eras carry retained measurements: five campaign generations (DEC1,
DEC4, DEC5, DEC7, DEC8), the three integration-era campaigns of
2026-12-18→20 (V080, DF2, MGG — shipped as machine-readable campaign
datasets rather than retained experiment directories; table below), plus
the retained NInfer-era side track (§1 counting definitions), plus two
eras documented without retained measurements (Ollama, vLLM) and the
retained side tracks:

| Unit | DEC1 | DEC4 | DEC5 | DEC7 | DEC8 | NInfer | Side | Total |
|---|---|---|---|---|---|---|---|---|
| Experiment directories | 1 | ~30 | 29 | ~14 | ~21 | 4 docs | 4 | **~100+** |
| Individual cells / arms | 6 runs | ~40 | ~24 dirs + ladders/families | 7 tags × grids | 11 streams + ladders + gates | ~31 config points | — | **~350+** |
| Benchmark invocations | 6 | ~60 | ~120+ | ~90 | ~150 | — | — | **~430+** |

Recent campaign eras (integration era, 2026-12-18→20; record and row counts verified against the canonical CSVs by campaign):

| Era | Dates | Focus | Evidence IDs | Dataset records | Measurement rows |
|---|---|---|---|---|---|
| V080-SINGLE-GPU | 2026-12-18 | Basalt v0.8.0 single-GPU evaluation, RadixArk re-conversion, 7-of-7 section-transplant isolation | V80-001…007 | 7 | 358 |
| DF2-DOMAIN-ADAPT | 2026-12-18→19 | DFlash2 domain adaptation, model soup, v0.10.0 verification | DF2-001…005 | 5 | 135 |
| MGG-VS-QWEN4 | 2026-12-20 | Muse Glimmer 1.5 30B vs Qwen4-35B-A3B on v0.10.0 | MGG-001…009 | 9 | 135 |

Verified directory/file census (selected): DEC4 396 files (199 MiB); DEC5 981
files across 29 dirs (76 results.txt, 12 summary.txt, 29 performance.txt, 44
peak-gpu.txt, 54 gpu-monitor.csv with 14,878 rows, 20 placement.txt, 13
command.json, 37 cache-JSONL records, 95 RAM-probe blocks); DEC7 ~4.2 MB tree
(162 throughput-grid rows + 36 pass-2 + 165 concurrency records + 12 cache +
6 correctness + 12 suite + 3 energy + TTFT probe + identity batteries; 7
telemetry JSONL with 3,304 rows); DEC8 evidence tree ~1.1 GB (985 MB of it is
the excluded dry-run mock; 11 streams / 13,726 tasks; ladders 18 cells × 10
configs; 10 concurrency-grid cells; 11 metrics files with ~26,278 rows);
study tree VERIFIED_RESULTS.csv 78 audit rows (43-row public subset); NInfer
~193 numeric doc-table rows (raw report dirs absent).

## 3. Measured requests and tokens (verified lower bounds)

- **≥ 14,300 token-accounted measured requests** across all eras (verified
  component sum 14,309): 13,726 DEC8 stream/toolcheck tasks + 198 DEC7
  single-request grid cells + 288 DEC5 suite-grid requests + 60 DEC5
  api-retry + 37 DEC5 cache-ladder records. DEC7 concurrency-window records
  are excluded conservatively.
- **DEC8 alone (verified floor):** 13,726 tasks; **212,043,601 prompt
  tokens**; **676,341 completion tokens**; 7,092 cached-token hits; 13,234
  passes; bounded re-aggregation with mocks excluded.
- **≥ 212M observed prompt tokens** and **≥ 676k completion tokens** (DEC8
  verified floor). A cross-campaign token total is not computable without
  re-aggregating every results.txt; DEC7 1M-class cells dominate its prompt
  total (order-of-magnitude estimate from recorded prompt_tokens fields, not
  a verified sum).

## 4. Retained value base (tiered; the counting basis matters)

There is no single total; the base is tiered:

- **Tier 1: result-table measurement values** (results/summary/serve-line/
  table rows; telemetry and task logs excluded): **≈ 4,000** (DEC5 ~1,350 +
  DEC7 ~700 + DEC8 ~500 + DEC4 ~1,200 + DEC1 72 + NInfer ~193; order of
  magnitude from the row censuses).
- **Tier 2: Tier 1 + DEC8 task-level token-accounting records (13,726):**
  **≈ 17,700**.
- **Tier 3: Tier 2 + telemetry samples (~44,460):** **≈ 62,000**.

Duplicate per-run/summary copies of the same cell are excluded from all tiers.

**Telemetry retained:** **~44,460 samples** across 72 files (DEC5 14,878 +
DEC7 3,304 + DEC8 ~26,278).

## 5. Time and resource accounting (bounds, not exact totals)

- **Recorded campaign windows:** DEC4 ~16.5 h elapsed; DEC5 one night
  (~9.3 h wall, not all GPU-busy); DEC7 one day; DEC8 five elapsed days
  (≈4.6 h of recorded window walls; ~7.3 h telemetry span if sequential).
- **Approximate summed recorded sampling span:** ~14.5 h (DEC5 2.05 + DEC7
  5.2 + DEC8 ~7.3); labeled approximate and overlap-prone.
- **GPU-hours are not defensibly computable** as a single total: per-run
  GPU-busy minutes were never separately logged, and per-file telemetry spans
  can overlap (multi-GPU rows; A/A8, C/C8, D/D8 variant runs). Any GPU-hour
  claim must state this basis.
- **Recorded electrical energy (GPU scope):** DEC8 1-Hz integrations exist
  for stream windows (FC1 gross 432.5 + 122.7 Wh; FC2 dual net 157.2 Wh);
  q4opt/FC2 windows are not summed into any published total. **No
  defensible campaign-total energy figure exists**; benchmark energy figures are
  GPU-scoped. Continuous whole-system AC wall telemetry was recorded from
  2026-10-27 through 2026-12-17 (99.878% of the record span supported);
  benchmark harnesses did not natively log wall telemetry, so wall correlation is retrospective and published findings live in the [Whole-system AC wall-power](categories/16-whole-system-ac-wall-power.md) category; see
  [power-and-efficiency.md](power-and-efficiency.md) §1. Electricity cost is
  not estimated (no owner-supplied rate; no campaign-total energy figure).
- **Telemetry sampling intervals (era-verified from raw timestamps,
  2026-12-15):** DEC5 ~1.001 s per GPU; DEC8 1.000 s; DEC7 **1.825 s
  observed**: the campaign's "1 Hz" label was the *configured* interval
  (correction C33). Power figures are GPU-telemetry scope, never wall
  power.

## 6. Publication coverage (candidate-group level)

The private assessment inventoried **561 candidate measurement
groups** (P1–P10 by publication status). At baseline, publication coverage
was: 28/561 (5.0%) fully machine-readable; 361/561 (64.3%) partially
published (narrative/aggregate/reference); 154/561 (27.4%) retained
unpublished and potentially suitable; 18/561 (3.2%) unsuitable/empty/
duplicate. The 2026-12-15 recovery ingests the eligible verified subset; the
published-dataset counts in the header above reflect the post-recovery state.

## 7. Exclusions (never counted in empirical totals)

- Repo `bench/` fixture-runner output: **SYNTHETIC** (methodology §12.2);
  validator-enforced separation from measured evidence.
- DEC8 `dryrun/` (18,945 mock tasks) and `dryrun-cont/` (4,004,506 mock rows,
  985 MB): harness validation only; never counted or published as results.
- Superseded/duplicate artifacts: DEC4 worker-comparison ×2 (7-min repeat),
  peer-tags-stress ×2 (content-identical), p2p-head v1/v1.5, DEC7 attempts/
  (pre-rerun), study V29 (pre-correction row).
- Derived/reprocessed copies: 05-analysis tables duplicate 04-results values;
  07-public/data duplicates 05-analysis; chart-data CSVs derive from
  measurements; published measurement rows restate campaign values.
- Wrong-host / upstream corpora: H100 APM sample logs (not this platform),
  Strata upstream community benchmark directories (other machines), excluded
  from recovery totals; cited only with attribution where relevant.
- Raw model outputs / conversation-derived content / request logs: never
  copied into the dataset; token counts and pass flags are the only fields
  extracted from task records.

## 8. Summary

The research base is large and the retained artifacts are real, but the
published dataset is a **curated, verifiable subset**: every published number
traces to a cited artifact with its scope, derivation, and limitations. Scale
figures here are bounds with defined counting units; no GPU-hour,
whole-system-energy, or electricity-cost total is claimed, and none is
estimable from the retained evidence. The recovery pass narrows the gap
between the retained base and the published dataset; every ingested value
comes from a retained artifact.
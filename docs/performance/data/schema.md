# Evidence dataset schema

This directory is the machine-readable, sanitized evidence dataset for the
benchmark research in this repository. Every quantitative claim in the
documentation and every plotted value traces to a row here or to a documented
derivation over rows here.

Files:

| File | Contents |
|---|---|
| `evidence-index.csv` | One row per source evidence record. Stable `evidence_id` is unique here and is the traceability key for every claim. |
| `measurements.csv` | One row per individual measurement value (long format). Each row references an `evidence_id` and carries the full claim metadata required for validation. Recovery-era additive columns documented below. |
| `repetitions.csv` | (added by the 2026-12-15 recovery) Per-repetition detail rows behind aggregate/median measurements. Each row references its summary `measurement_id`. Separates repetition-level data from the empirical summary rows. |
| `telemetry-summaries.csv` | (added by the 2026-12-15 recovery) Per-window GPU telemetry summaries (power/temp/VRAM/clock aggregates) re-derived from retained sampler files. GPU-scope; never wall power. Each row references an `evidence_id` and carries its observed sampling interval. |
| `historical-references.csv` | (added by the 2026-12-15 recovery) Pre-basalt / historical-era reference measurements (NInfer era, DEC1) kept separate from the empirical campaign dataset, with attribution and re-verifiability caveats on every row. |
| `chart-data/` | Per-chart series CSVs. Every row carries its source (`measurement_id`/`evidence_id` list or derivation note). Charts are rendered from these by `../charts/generate.py`. |
| `schema.md` | This document: columns, units, classifications, derivation rules. |

## evidence-index.csv columns

| Column | Meaning |
|---|---|
| `evidence_id` | Stable sanitized identifier (unique). Schemes: `RC1-Rnn` (sanitized study release rows), `RC1-Snn` (supplementary study records: identity, bandwidth, telemetry), `CMP7-nnn` (engine/pack comparison campaign), `NGC-nnn` (next-generation comparison campaign). The 2026-12-15 recovery adds: `REC4-nnn` (DEC4/early-era recovery), `REC5-nnn` (DEC5 recovery), `REC7-nnn` (DEC7 recovery), `REC8-nnn` (DEC8 recovery), `RECT-nnn` (telemetry-window records), `RECH-nnn` (DEC1 historical detail), `RECN-nnn` (NInfer-era historical reference). The 2026-12-20 integration adds: `V80-nnn` (Basalt v0.8.0 single-GPU era), `DF2-nnn` (DFlash2 domain adaptation / model soup / v0.10.0 verification), `MGG-nnn` (Muse Glimmer vs Qwen4). |
| `campaign` | `DEC1-HISTORICAL`, `DEC4-FLASHNEXT`, `DEC5-QWEN4`, `DEC7-ENGINE-PACK`, `DEC8-NEXTGEN`, and (added 2026-12-15) `NINFER-ERA` for the pre-basalt reference era. Added 2026-12-20: `V080-SINGLE-GPU` (Basalt v0.8.0 single-GPU evaluation, RadixArk re-conversion, and 7-of-7 section-transplant isolation; 2026-12-18), `DF2-DOMAIN-ADAPT` (DFlash2 drafter fine-tuning, model soup, and Basalt v0.10.0 verification; 2026-12-18→19), `MGG-VS-QWEN4` (Muse Glimmer 1.5 30B vs Qwen4-35B-A3B on Basalt v0.10.0; 2026-12-20). Campaigns are disjoint eras; no cross-campaign throughput comparison is meaningful (see `../limitations.md`). |
| `purpose` | What the experiment tested. |
| `measurement_date` | Date where documented (`2026-12-01`, `2026-12-04`, `2026-12-05`, `2026-12-07`, `2026-12-08/13`); empty where not recorded. |
| `hardware` | Reference platform label (see `../hardware-and-software.md`). All campaigns ran on the same physical platform; era differences are software/model, not hardware. |
| `engine_version` | Engine + build stamp for the record's era. |
| `model` | Model family + pack identifier at category level. |
| `quantization` | Expert/dense/KV precision as recorded. |
| `gpu_placement` | Single GPU / dual peer / dual layer-split / two independent instances, with expert placement where recorded. Multi-configuration evidence records (experiments covering several topologies) describe ALL configurations and defer to the per-row `gpu_config`; the explorer's conservative text bucket never over-claims from such records. |
| `workload` | Fixture or task class (opaque fixture names are workload-conditional labels). |
| `context_length` | Configured/exercised context where recorded. |
| `sample_count` | Repetitions recorded (e.g. `2-pass ABBA`, `single-pass`, `1 per cell`). Never invented. |
| `verification_class` | One of the seven classifications below. |
| `limitations` | Record-level caveats (recorded with every claim). |
| `reproduction_limitation` | What blocks exact re-runs (launch args not recorded, harness binaries in engine repo, etc.). |
| `source_ref` | Sanitized artifact reference (campaign-relative directory/file). Full private paths are held in the private audit record only. |

## measurements.csv columns

| Column | Meaning |
|---|---|
| `measurement_id` | Unique row id (`M001`…). Stable; docs and charts reference these. |
| `evidence_id` | Source record (FK to evidence-index.csv). |
| `campaign` | Copied from the evidence record (denormalized for single-file validation). |
| `metric` | Machine-readable metric name (e.g. `decode_tps_struct`, `prefill_seconds`, `kv_bytes_per_token`). |
| `value` | Numeric value at recorded precision. Multi-valued records are split into one row per value; range records use `value_min`/`value_max` columns instead. Generated category tables render range records as the recorded `value_min`–`value_max` band (never a midpoint). Exception: a count-style unit may carry a compact non-numeric score string in one row; the validator allowlist `NONNUMERIC_UNITS` currently contains only `unit tests / solved` (the sole unit with non-numeric scores in the data, e.g. `18/18, 3/3`). The other count-style units (`codes (of 3)`, `tasks (of 18)`, `tasks (of 12)`) carry numeric values. |
| `value_min`, `value_max` | Optional range bounds (mutually exclusive with `value`). Every row carries exactly one of `value` or the pair. |
| `unit` | See the units table below (non-exhaustive; the authoritative vocabulary is `UNIT_VOCAB` in `scripts/validate.py`). |
| `workload` | Workload class for the value. |
| `context_length` | Context for the value, as recorded: decimal prompt-token counts (10⁶ convention per FINDINGS), engine-configured context sizes (binary values such as 131072 / 262144 / 1048576 where the record states a configured context), ranges (e.g. `32768-1000000`), or a workload-window descriptor (e.g. `900 s stream, conc 4`) where no single context applies. The decimal-prompt vs configured-context distinction is documented in FINDINGS. |
| `model` | Pack identifier at category level. |
| `quantization` | Precision configuration. |
| `engine_version` | Engine + stamp. |
| `hardware` | Reference platform label. |
| `baseline` | What this value is compared against, where the claim is a comparison (e.g. `single-GPU int8, same depth`); empty for absolute values. |
| `sample_count` | Repetitions for this value. |
| `verification_class` | Classification below. |
| `verification_level` | How the value was confirmed: `direct-open` (source artifact opened), `scout-cited` (cited by the study's independent scout pass, an independent verification reader; confirmed citations appear in `source_ref`), `scout-cited+spot` (scout-cited plus a direct spot-check of the same artifact), `recomputed` (audit recomputation), `derived-arithmetic` (computed from recorded values), and (added 2026-12-15) `script-verified` (a deterministic parser extracted the value programmatically from the retained source artifact, with an independent-transcription crosscheck recorded in the private recovery ledger). |
| `measurement_date` | Date where documented. |
| `source_ref` | Sanitized artifact reference. |
| `limitations` | Value-level caveats. |
| `derivation` | For `DERIVED` rows: the arithmetic (e.g. `899.7 + 791.6`). Typically empty for measured values; a measured row may carry a derivation note when it adds provenance context (e.g. an independent re-derivation). |

### Additive columns from the 2026-12-15 recovery (measurements.csv)

The 2026-12-15 recovery expansion added thirteen columns. They are strictly
additive: every pre-recovery row keeps its `measurement_id`, `evidence_id`, and all
original values; the new columns are populated for recovered rows and carry
`data_class=empirical` (migration default) with the remaining new columns empty
where the original record did not classify them. The explorer and every
generator read these columns; the `evidence-dataset` validator enforces their
vocabulary.

| Column | Meaning |
|---|---|
| `data_class` | Data-layer separation (never mix within a table): `empirical` (result-table measurement value), `repetition` (per-repetition rows live in `repetitions.csv`; this value marks summary rows they belong to), `telemetry-summary` (aggregates of retained telemetry windows; details in `telemetry-summaries.csv`), `historical-reference` (pre-basalt era; details in `historical-references.csv`), `synthetic` (never used in this directory: synthetic demonstration data lives in `bench/fixtures/` only, and the validator rejects it here). |
| `gpu_config` | Structured GPU topology: `single`, `dual-peer`, `dual-layer-split`, `independent-instances`, `n-a`, or empty where the original record did not classify (the free-text `gpu_placement`/`hardware` fields remain authoritative for pre-recovery rows). The explorer's GPU classification uses the recorded `gpu_config` where present (authoritative) and falls back to the evidence `gpu_placement` text otherwise; single GPU / dual-peer expert placement / independent instances / unknown remain distinct buckets, and the bucket is included in the filtered CSV export. |
| `gpu_scope` | Power/telemetry scope per card: `gpu0`, `gpu1`, `gpu0+1`, `n-a`. GPU telemetry scope is never wall power. |
| `concurrency` | Numeric slots / streams / instances where the record states one. |
| `concurrency_semantics` | What the concurrency count means: `offered-slots` (offered load), `active-slots` (measured active), `stream-window` (fixed-concurrency time window), `instances` (independent servers), `n-a`. DEC7 offered-vs-active semantics are distinct (CMP7-008); the label is recorded with the row. |
| `spec_config` | Speculative-decoding configuration where applicable, e.g. `drafter=plain`, `drafter=dflash2;spec=8`, `drafter=mtp;depth=4`, `width=2`, `suffix=3`. |
| `cache_state` | `cold`, `warm`, `mixed`, or `n-a` (prompt-cache state of the measured window/record). |
| `stat_summary` | Statistical form of the value: `single`, `median`, `mean`, `best-of-3`, `2-run-mean`, `band`, `window-aggregate`, `recorded` (as-recorded engine/harness value with no stated aggregation). |
| `variability_sd` | Recorded standard deviation where the source artifact retained one (e.g. DEC7 per-cell sd). Never computed post hoc; empty when the source did not record it. |
| `comparison_class` | The comparability taxonomy (equivalent-workload / controlled-single-variable / context-scaling / hardware-scaling / different-workload / different-campaign / historical-reference / absolute) so guarded comparisons use the recorded class instead of re-deriving it. Empty for non-comparison rows. |
| `telemetry_ref` | Sanitized campaign-relative pointer to the retained telemetry window a value derives from (telemetry rows). |
| `sampling_interval_s` | Observed telemetry sampling interval in seconds for telemetry-derived rows. Era-verified 2026-12-15 from raw timestamps: DEC5 ≈1.001 (per GPU), DEC7 1.825 (the campaign's "1 Hz" label was the configured interval; correction C33), DEC8 1.000. A bare "1 Hz" claim near DEC7 energy content is rejected by the `telemetry-discipline` validator. |
| `experiment_id` | Stable experiment-family slug (e.g. `DEC7-TPM-GRID`, `DEC5-FINAL-SCALING`, `DEC8-CONC-GRIDS`) grouping the rows of one recovered experiment family; the join key between measurement, repetition, and telemetry rows and the private recovery ledger. Baseline-era rows (pre-recovery curation) predate this vocabulary and carry an empty `experiment_id`; generated grid tables render those cells as "—" (other generated tables leave them blank; the same convention) and suppress a baseline row wherever a labeled recovered twin of the same measurement exists (same campaign/metric/value/context/source_ref), so one measurement is never published twice under two labels. |

### Recovery-related tables

`repetitions.csv`: per-repetition detail behind summary measurements:

| Column | Meaning |
|---|---|
| `repetition_key` | Unique stable key for the repetition row. |
| `measurement_id` | FK to the summary row in `measurements.csv` (required). |
| `campaign`, `experiment_id`, `rep_label` | Era, family slug, and repetition label (`rep1`, `pass-2`, `A1`, `round1-core9`, …). |
| `metric`, `value`, `unit` | The per-repetition value at recorded precision. |
| `source_ref`, `limitations` | Sanitized campaign-relative source and value-level caveats. |

Retained coverage is DEC7-only (1,220 rows: the DEC7 3-rep/cell grid
structure). Other eras' repetition counts are recorded in row-level
`limitations`/`sample_count` fields of `measurements.csv` (e.g. DEC8
"2 reps/cell median"); per-repetition rows for those eras are not part
of the published set.

`telemetry-summaries.csv`: per-window GPU telemetry aggregates (power in
watts first; GPU scope on every row; never wall power):

| Column | Meaning |
|---|---|
| `telemetry_id` | Unique stable key. |
| `evidence_id` | FK to evidence-index.csv (`RECT-nnn` telemetry records). |
| `campaign`, `experiment_id`, `window_label`, `gpu` | Era, family, the recorded window/stream label, and card scope (`0`/`1`/`gpu0+1`). |
| `samples`, `sampling_interval_s` | Sample count and the observed interval (era-verified; C33). |
| `window_first_ts`, `window_last_ts` | Retained-window bounds as recorded. |
| `avg_w`, `max_w`, `min_w` | Power statistics (W, GPU scope). Sampled peaks, configured limits, and averages are distinct and never interchanged. |
| `temp_max_c`, `vram_max_mib` | Peak temperature (°C) and peak VRAM (MiB) where retained. |
| `sm_clock_min_mhz`, `sm_clock_avg_mhz`, `sm_clock_max_mhz` | SM-clock behavior where the era retained clock fields (DEC7/DEC8 only; DEC5 telemetry has none: documented gap). |
| `source_ref`, `verification_class`, `verification_level`, `limitations`, `derivation` | Sanitized source, classification (`DERIVED`/`recomputed` for window re-integrations), scope-labelled caveats, and the aggregation arithmetic. |

`historical-references.csv`: pre-basalt/historical-era reference values kept
separate from the empirical campaign dataset:

| Column | Meaning |
|---|---|
| `history_key` | Unique stable key. |
| `evidence_id` | FK to evidence-index.csv (`RECH-nnn` DEC1 detail, `RECN-nnn` NInfer era). |
| `era` | `NINFER (2026-07→2026-09)` or `DEC1 (2026-12-01)`. |
| `model`, `engine_attribution` | Model family and the engine attribution state. DEC1 rows MUST state `UNRESOLVED` (correction C34: retained artifacts do not conclusively establish basalt-vs-vLLM). NInfer rows carry the NInfer-project attribution. |
| `metric`, `value`, `unit`, `config`, `sample_count`, `context`, `workload` | The recorded reference value with its configuration. |
| `independently_reverifiable` | `no` for NInfer (doc tables only; raw report dirs absent) and DEC1 detail (logs retained verbatim; engine identity unresolved), `yes`/`partial` where applicable. |
| `source_ref`, `limitations` | Sanitized source and the attribution/era caveats recorded with every row. |

These values are historical references, not controlled comparisons against the
campaign-era dataset (different engine, era, and drivers); the category tables
that show them label them as such.

### Research-scale statistics marker

`README.md`, `docs/performance/README.md`, and `docs/performance/inventory.md`
each carry one canonical `Dataset: …` statistics line. The `research-counts`
validator recomputes every number in that line from the canonical CSVs and
chart inventory and fails on any drift, so published statistics, generated
tables, charts, and the explorer stay synchronized with the dataset.

## Units (conventions carried from the study's limitations document)

| Unit | Convention |
|---|---|
| `tok/s` | Tokens per second, per the engine's recorded rate definition. Decode vs prefill vs aggregate are distinct metrics; never mix. |
| `s`, `ms`, `us` | Seconds/milliseconds/microseconds as recorded. |
| `MiB`, `GiB` | Binary (1024-based). VRAM figures are MiB as recorded; capacity 32,607 MiB = 31.8 GiB. |
| `GB` | Decimal (10⁹). KV byte totals are quoted in both; always state which. |
| `KB/token` | Decimal 10³ per token for KV per-token figures (12.19 KB/token = 12,189 B/token). |
| `W` | Watts. GPU-telemetry power is GPU-scope, never whole-system wall power. |
| `Wh`, `J` | Energy as recorded; metric definition must accompany any energy figure. |
| `%` | Percentage. Direction convention: decode deficits are stated as % slower (positive = slower); improvements as % faster. Denominators are documented per claim. |
| `x` | Dimensionless ratio (e.g. 1.93× aggregate). |
| `B`, `B/token` | Bytes (decimal 10³ per token for KV per-token figures); engine-recorded byte totals. |
| `GB/s` | Bandwidth (decimal); RAM/PCIe/VRAM bandwidth probes. |
| `J/token`, `Wh/token` | Energy per token (metric definition must accompany; see power chapter). |
| `kJ`, `kWh` | Energy (kWh = 10³ Wh = 3.6×10⁶ J); operating-cost and integrated-energy figures. |
| `useful/h` | Useful tasks per hour (completed, correct work incl. tool-use outcomes). |
| `codes (of 3)`, `tasks (of 18)`, `tasks (of 12)`, `unit tests / solved`, `cells`, `score`, `sizes` | Count-style / score units. Only `unit tests / solved` is a validator allowlist entry (`NONNUMERIC_UNITS`) for compact non-numeric score strings; the rest carry numeric values. |
| Recovery additions: `tokens`, `tokens/draft`, `C`, `windows`, `tasks`, `count`, `ms/window` | `tokens` = recorded token counts (prompt/completion populations); `tokens/draft` = mean accepted tokens per draft round (draft length); `C` = degrees Celsius (GPU temperature as recorded); `windows` = stress-test window counts; `tasks` = task counts; `count` = dimensionless recorded counts (e.g. error/overlap counters); `ms/window` = milliseconds per engine window. |
| 2026-12-20 additions: `nats`, `probes (of 7)`, `probes (of 10)`, `probes (of 2)`, `tasks (of 16)`, `checks (of 14)`, `prompts (of 5)` | `nats` = information-theoretic loss units (drafter eval loss); the count-style suite units carry the numeric passed count with the suite size in the unit (e.g. `5` `probes (of 7)`); the expected-fail identity pin (`3_identity_gpu`) is excluded from the functional count and documented per row. |
| 2026-12-21 phase-2 additions: `KiB/s`, `lines`, `samples`, `gates passed (of 4)`, `flag (1=true 0=false)` | Source-honest measurement units from the recovery-package integration: `KiB/s` = binary-prefix bandwidth (physical); `lines` and `samples` = dimensionless recorded counts; `gates passed (of 4)` = count-style suite unit carrying the passed count with the suite size in the unit; `flag (1=true 0=false)` = CATEGORICAL boolean encoding (0/1) — deliberately not a physical unit and excluded from physical-unit comparisons. Verdict-style encodings remain under `unit tests / solved` (`NONNUMERIC_UNITS`). |

The table above is non-exhaustive; the authoritative machine-readable
vocabulary is `UNIT_VOCAB` in `scripts/validate.py` (kept in sync by the
`evidence-dataset` validator).

## Verification classifications (mutually exclusive; never merge)

| Class | Meaning |
|---|---|
| `MEASURED` | A campaign artifact records the value. Carries its verification level. |
| `INDEPENDENTLY RE-DERIVED` | An independent pass recomputed the value (hash recomputation, validator re-derivation of evaluator outputs). |
| `HISTORICALLY DOCUMENTED` | Recorded in prior artifacts, not re-measured this integration (e.g. Dec-1 logs with inferred attribution). |
| `DERIVED` | Arithmetic over measured values (sums, percentage changes, decompositions). The `derivation` column shows the arithmetic. |
| `ESTIMATED` | Rough estimate; always labeled (illustrative cost examples; mixed measured/estimated sums such as a coexistence peak-demand estimate). |
| `UNVERIFIED` | Claimed elsewhere, not confirmable from artifacts. Documented as gaps; never presented as results. |
| `EXCLUDED` | Not publishable (private-evidence class, vendor tables from other machines, foreign-machine outputs). Never appears as a data row; recorded in the private coverage matrix. |

## Derivation rules

1. A percentage change is `(new − old) / |old| × 100` with the baseline named
   in `baseline`; the denominator must be a measured value, never an estimate.
2. An aggregate throughput is a labeled sum of concurrent per-instance rates
   (`DERIVED`); it is not a wall-time ratio unless stated.
3. A KV per-token decomposition quotes recorded byte totals verbatim and shows
   the arithmetic; it never rounds away the exactness (12,189 / 22,109 B/token,
   ratio 1.814 = (2×9,920 + 2,269)/(9,920 + 2,269)).
4. No confidence intervals are computed from insufficient sampling data; no
   repeat counts are invented; missing measurements are never manufactured.
5. Warm-path "tokens per second over total prompt" is a cache artifact and is
   never published as throughput (study rule; TTFT + reuse % instead).
6. Rounding: dataset values keep recorded precision; presentation documents may
   round with the rounding stated.

## Provenance and privacy

- `source_ref` values are sanitized (campaign-relative). The private audit
  record holds the full source-path mapping; it never enters this repository.
- Model checkpoint hashes shown are public-checkpoint references permitted by
  the disclosure policy; no model files are redistributed.
- No conversation-derived data, engine request logs, or private identifiers
  appear in this directory. The disclosure audit covers it like the rest of
  the repository.

## Evidence coverage and how the files relate

The data layers answer different questions; not every evidence record
carries a measurement row, and that is by design:

- `evidence-index.csv` is the **complete sanitized inventory**: one row per
  source evidence record (177 at this integration: `RC1-Rnn`/`RC1-Snn` study
  rows, `CMP7-nnn` engine/pack comparison, `NGC-nnn` next-gen comparison,
  the 2026-12-20 `V80-nnn`/`DF2-nnn`/`MGG-nnn` campaign records, and the
  30 `RCV-<FAM>-nn` recovery-series records added 2026-12-21).
  It is the traceability key for every claim, quantitative or not.
- `measurements.csv` is the **quantitative subset**: one row per individual
  measured or derived value (4,488 rows: the 156 preserved baseline rows,
  the 2,428 rows of the 2026-12-15 recovery, the 628 rows integrated
  2026-12-20 from the six campaign JSON records, plus the 1,276
  recovery-package rows integrated 2026-12-21 after 163 semantic
  duplicate ties were suppressed per the duplicate-key contract).
  Each row references an `evidence_id`; the 4,488 rows reference 133
  distinct evidence records.
  The other 44 inventory records deliberately carry no measurement row.
  Their role is one of: qualitative findings; negative results;
  methodology/provenance records (identity hashes, build stamps, acceptance
  and re-derivation records); historical context (superseded or excluded
  figures, ladder / micro-sweep background); cross-reference records
  (e.g. `MGG-004`, which points at the `DF2-005` v0.10.0 verification rows
  instead of ingesting them twice); external documentation context
  (`MGG-009`, the upstream 400 W reference — never a measurement row); or
  quantitative records whose values are reflected in prose and/or a chart
  series rather than as a standalone row. They are retained for
  completeness and traceability; no measurement is manufactured to close
  the gap.
- `chart-data/` holds the **per-chart series**. Each row's `source` column
  carries provenance (model / engine / campaign-relative artifact path) and,
  for the campaign charts, the governing `evidence_id`(s); the rendered
  chart footers (`../charts/generate.py`) cite the evidence IDs behind each
  chart. A chart value corresponds to a `measurements.csv` row where one
  exists, and to an inventory record (via the footer / source reference)
  where the series is background ladder or micro-sweep data.

Net relationship: every chart value and every quantitative claim traces to
an `evidence_id`; a subset of those records (133 of 177 at this integration)
also carry explicit `measurements.csv` rows; the remainder are qualitative,
negative, provenance, or historical-context records, or quantitative
records reflected in prose/charts, that anchor the documentation without
a standalone numeric row.

## Whole-system AC wall-power datasets (curated, December 2026 integration)

Seven curated datasets back the Whole-system AC wall-power research category
(`categories/16-whole-system-ac-wall-power.md`); every row carries its
measurement scope and provenance, and no row carries private identifiers:

- `whole-system-idle.csv`: qualified idle 2-hour windows (population,
  basis, window count, median/q1/q3/quietest tw mean W, GPU-utilization
  threshold, qualification rule). Scope: AC wall at the metered outlet.
- `whole-system-matched-gpu-wall.csv`: 72 common-support campaign windows:
  window boundaries, matched duration/coverage, wall tw mean, GPU0/GPU1/
  combined tw means, residual W, GPU share %, campaign-side GPU means,
  classification (matched/unavailable) and residual cause. Wall and GPU
  scopes are separate columns and never merged.
- `whole-system-sustained.csv`: threshold rows (500–1400 W) for unbroken
  qualifying runs vs 300 s merged clusters (runs, samples, supported
  seconds, tw-in-runs W) plus one cluster-detail row (November high-load
  cluster: runs and interruptions).
- `whole-system-peaks.csv`: top sampled wall-power observations with
  cluster/run structure, interruptions, attribution and attribution basis
  (serving-lane inference corroborated by server request logs; lane-to-GPU
  mapping inferred from service configuration; DEC8 FC2 dual-arm window;
  unattributed retained as unattributed).
- `whole-system-q4opt-efficiency.csv`: DEC8 q4opt stream records: spans,
  attempted/successful/failed tasks, completion tokens (attempted and
  successful totals), tw mean W, gross AC Wh, Wh per attempted/successful
  task, completion tok/kWh, beside the published GPU-scope net figure in
  its own column.
- `whole-system-energy-reconciliation.csv`: 18 gap-free segments plus the
  aggregate row: nominal/supported seconds, integrated Wh vs counter Wh,
  diff, counter edge offsets, flag (short-segment cadence quantization /
  transitional-load sampling error).
- `whole-system-gap-ledger.csv`: every stored gap >45 s with
  classification, plus the record-summary row (nominal/supported span,
  coverage %, ledger sum, counter resets).

Derivation rules: boundary-clamped half-open `[t0, t1)` step integration
over stored samples; inter-sample intervals >45 s unsupported; unbroken
runs require gap ≤45 s with reset on any below-threshold sample; idle
windows require ≥7,080 s supported, max <250 W, GPU utilization <10%,
VRAM coverage ≥50%. Values keep recorded literals; the display-rounding
rules above apply to rendered tables.


## Research-integrity metadata extension (2026-12-20)

The 2026-12-20 integration added 34 additive research-integrity columns
(`MEASUREMENT_RI_COLS` in `scripts/validate.py`) to `measurements.csv`
and integrated the three campaigns merged after the dataset freeze
(`V080-SINGLE-GPU`, `DF2-DOMAIN-ADAPT`, `MGG-VS-QWEN4`). The extension
is strictly additive: every pre-existing row keeps its `measurement_id`,
`evidence_id`, and all original values, and an empty cell means
unrecorded — the explorer and the exports surface that state explicitly
and never hide rows because metadata is missing.

### Column groups and vocabularies

- **MODEL IDENTITY**: `model_family`, `model_exact`, `model_variant`
  (pack/variant slug), `architecture` (`moe` | `dense`), `total_params_b`,
  `active_params_b`, `variant_class` (`base` | `fine-tune` | `model-soup`
  | `reconverted` | `section-transplant` | `control`), `pack_provider`
  (`RadixArk` | `engine-author` | `Meta` | `derived`),
  `calibration_variant` (`modelopt-calibrated` | `error-feedback-gptq` |
  `nvfp4-qat-release` | `unrecorded`), `drafter_model`.
- **QUANTIZATION** (the weight and KV-cache dimensions are never merged;
  the recorded free-text `quantization` column remains authoritative for
  the full mixed configuration): `weight_quant`, `dense_quant`,
  `kv_quant`, `activation_quant` (not recorded in any campaign artifact —
  empty everywhere by evidence, not by omission), `drafter_quant`.
- **ENGINE AND SERVING**: `engine_build` (commit stamp), `serving_mode`
  (`bench` | `gate-serve` | `serve`), `max_running_requests`,
  `batch_config` (engine-internal batch windows are not recorded
  configuration on this platform — empty by evidence), `spec_method`,
  `spec_width`, `spec_depth`, `tuning_config`.
- **HARDWARE**: `gpu_model`, `gpu_count`, `vram_capacity_mib`,
  `pcie_config`, `p2p_status`, `power_limit_w` (a CONFIGURED limit —
  never consumption), `hardware_tuning`.
- **WORKLOAD TOKEN ACCOUNTING**: `context_nominal` (nominal target),
  `context_actual_tokens` (actual tokenized input length), `output_tokens`
  — nominal target and actual token count are never merged (the 512K-target
  NIAH rows record 420,762 actual prompt tokens).
- **DISPOSITION**: `disposition` (`pass` | `fail` | `rejected` |
  `not-promoted` | `promoted` | `negative-result` | `control`).

### Historical-row reconstruction (source, method, confidence)

For pre-existing rows the new columns are filled ONLY where a shipped,
citable source documents the value — implemented by
`integrate_recent_campaigns.py` (deterministic, idempotent; `--check`
byte-compares a regeneration). Rules and sources:

| Columns | Rule | Source | Confidence |
|---|---|---|---|
| `gpu_model`, `vram_capacity_mib`, `pcie_config`, `hardware_tuning` | Platform constants on every row | This file's platform statement ("All campaigns ran on the same physical platform"); `../hardware-and-software.md` | High (platform invariance owner-confirmed) |
| `p2p_status` | `patched-enabled` for DEC4+; empty for DEC1 | `../hardware-and-software.md` (owner-confirmed enabled throughout benchmarking; the DEC1 driver state is unrecorded) | High for DEC4+; DEC1 unrecorded |
| `power_limit_w` | `600` for DEC4+; empty for DEC1 | `../hardware-and-software.md` platform paragraph; era-specific records where one exists (DEC5 `RC1-S07`; the new campaigns' JSON records) | Medium-high (platform-wide statement; era-specific configuration records are sparse) |
| `model_family`, `model_exact`, `architecture`, `total_params_b`, `active_params_b` | From the recorded `model` string (Qwen4 → Qwen4-35B-A3B, `moe`, 35B total / 3B active from the name; FlashNext → Qwen3.8-FlashNext family-level; architecture unrecorded for that family). Campaign-era inference: DEC5/DEC7/DEC8 rows whose recorded model text names no family (e.g. "official pack (2-slot)", "official NVFP4 pack") are Qwen4-35B-A3B; rows whose model text is "n/a" stay unrecorded (no inference), and DEC1 (attribution UNRESOLVED) is never inferred | Recorded `model` text; findings F1/F8 and the findings statement that DEC7/DEC8 are "later engine/pack-comparison campaigns on the current model family" | High for Qwen4; family-level only for FlashNext; campaign-era inference Medium-high |
| `model_variant`, `pack_provider`, `calibration_variant` | Pack-slug rules from the recorded model text (hash when present); comparison rows ("X vs Y") stay unrecorded | Recorded `model` text; the pack-provenance statements in the research README; the v0.8.0 report §5 (calibration attribution) | High where the hash is present; family-level otherwise |
| `variant_class` | `base` for single-configuration rows; comparison rows stay unrecorded | Recorded model text | High |
| `weight_quant`, `dense_quant`, `kv_quant` | From the recorded `quantization` text; mutually exclusive precision mentions (comparison rows) stay unrecorded | Recorded `quantization` text | High; KV precision was never explicitly logged in the early eras (empty where not derivable) |
| `engine_build` | The `@ <hash>` stamp from `engine_version` | Recorded `engine_version` text | High |
| `spec_method`, `spec_width`, `spec_depth`, `drafter_model` | From `spec_config` / workload text where recorded | Recorded columns | High where recorded; empty otherwise |
| `max_running_requests` | `--max-running N` where the row text states one | Row text (e.g. RC1-R20) | High where stated |
| `context_actual_tokens`, `context_nominal`, `output_tokens` | Only where the row's own text records the value (e.g. the 996,223-token prompt; 118–125 completion tokens) | Row text; findings F1/F4 | High where present; unrecorded elsewhere (the RC1-R20 128K fixture's actual tokenized length is not recorded — documented gap) |
| `gpu_count` | From the recorded `gpu_config` (single→1, dual→2, independent→2); empty where unrecorded | `gpu_config` column | High |

`hardware_tuning=lact-nonstock` is a platform-state reconstruction: the
exact offsets and per-campaign tuning applicability remain under separate
investigation (`../hardware-and-software.md`); the column records the
platform state as configured at measurement time, not a per-campaign
recorded fact.

### Campaign integration rules (2026-12-18→20 records)

- The six campaign JSON records under `data/` remain the source
  artifacts; rows are derived deterministically by
  `integrate_recent_campaigns.py` (`source_ref` points at them).
  Re-running the script on an integrated dataset is a no-op
  (campaign-granular idempotence); `--check` byte-compares a regeneration.
- Values extracted programmatically from a retained JSON carry
  `verification_level=script-verified`; values recorded only in a shipped
  campaign report table (raw artifacts not retained in the JSON) carry
  `direct-open` with an explicit provenance note in `limitations` (e.g.
  the v0.8.0 stock control rows of the v0.10.0 verification table —
  flagged in `../corrections.md` C36, not reconciled).
- **No double ingestion**: the Qwen4 v0.10.0 stock/soup baseline values
  live once, under `DF2-005` (measured 2026-12-19); `MGG-004` is a
  cross-reference record. The upstream 400 W reference (`MGG-009`) is
  external documentation context — never a measurement row.
- Delta rows (`DERIVED`) name their baseline in `baseline` and record the
  arithmetic in `derivation`; stacked end-to-end gains are labeled
  stacked, not controlled.

### Generated-surface boundary

The 16 generated research-category documents remain the DEC-era +
whole-system surface (publication rule: campaigns are disjoint eras).
The v0.8.0+ era campaigns are published from the same canonical dataset
in their campaign documents, case studies, the interactive dashboard,
and the interactive explorer. The category generator excludes new-era
rows by default (`NEW_ERA_CAMPAIGNS` in `generate_categories.py`); a
table that explicitly renders them opts in with `include_new_era=True`.
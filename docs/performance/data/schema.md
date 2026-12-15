# Evidence dataset schema

This directory is the machine-readable, sanitized evidence dataset for the
benchmark research in this repository. Every quantitative claim in the
documentation and every plotted value traces to a row here or to a documented
derivation over rows here.

Files:

| File | Contents |
|---|---|
| `evidence-index.csv` | One row per source evidence record. Stable `evidence_id` is unique here and is the traceability key for every claim. |
| `measurements.csv` | One row per individual measurement value (long format). Each row references an `evidence_id` and carries the full claim metadata required for validation. |
| `chart-data/` | Per-chart series CSVs. Every row carries its source (`measurement_id`/`evidence_id` list or derivation note). Charts are rendered from these by `../charts/generate.py`. |
| `schema.md` | This document: columns, units, classifications, derivation rules. |

## evidence-index.csv columns

| Column | Meaning |
|---|---|
| `evidence_id` | Stable sanitized identifier (unique). Schemes: `RC1-Rnn` (sanitized study release rows), `RC1-Snn` (supplementary study records: identity, bandwidth, telemetry), `CMP7-nnn` (engine/pack comparison campaign), `NGC-nnn` (next-generation comparison campaign). |
| `campaign` | `DEC1-HISTORICAL`, `DEC4-FLASHNEXT`, `DEC5-QWEN4`, `DEC7-ENGINE-PACK`, `DEC8-NEXTGEN`. Campaigns are disjoint eras; no cross-campaign throughput comparison is meaningful (see `../limitations.md`). |
| `purpose` | What the experiment tested. |
| `measurement_date` | Date where documented (`2026-12-01`, `2026-12-04`, `2026-12-05`, `2026-12-07`, `2026-12-08/13`); empty where not recorded. |
| `hardware` | Reference platform label (see `../hardware-and-software.md`). All campaigns ran on the same physical platform; era differences are software/model, not hardware. |
| `engine_version` | Engine + build stamp for the record's era. |
| `model` | Model family + pack identifier at category level. |
| `quantization` | Expert/dense/KV precision as recorded. |
| `gpu_placement` | Single GPU / dual peer / dual layer-split / two independent instances, with expert placement where recorded. |
| `workload` | Fixture or task class (opaque fixture names are workload-conditional labels). |
| `context_length` | Configured/exercised context where recorded. |
| `sample_count` | Repetitions recorded (e.g. `2-pass ABBA`, `single-pass`, `1 per cell`). Never invented. |
| `verification_class` | One of the seven classifications below. |
| `limitations` | Record-level caveats (travel with every claim). |
| `reproduction_limitation` | What blocks exact re-runs (launch args not recorded, harness binaries in engine repo, etc.). |
| `source_ref` | Sanitized artifact reference (campaign-relative directory/file). Full private paths are held in the private audit record only. |

## measurements.csv columns

| Column | Meaning |
|---|---|
| `measurement_id` | Unique row id (`M001`…). Stable; docs and charts reference these. |
| `evidence_id` | Source record (FK to evidence-index.csv). |
| `campaign` | Copied from the evidence record (denormalized for single-file validation). |
| `metric` | Machine-readable metric name (e.g. `decode_tps_struct`, `prefill_seconds`, `kv_bytes_per_token`). |
| `value` | Numeric value at recorded precision. Multi-valued records are split into one row per value; range records use `value_min`/`value_max` columns instead. Exception: a count-style unit may carry a compact non-numeric score string in one row; the validator allowlist `NONNUMERIC_UNITS` currently contains only `unit tests / solved` (the sole unit with non-numeric scores in the data, e.g. `18/18, 3/3`). The other count-style units (`codes (of 3)`, `tasks (of 18)`, `tasks (of 12)`) carry numeric values. |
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
| `verification_level` | How the value was confirmed: `direct-open` (source artifact opened), `scout-cited` (cited by the study's independent scout pass — an independent verification reader; confirmed citations appear in `source_ref`), `scout-cited+spot` (scout-cited plus a direct spot-check of the same artifact), `recomputed` (audit recomputation), `derived-arithmetic` (computed from recorded values). |
| `measurement_date` | Date where documented. |
| `source_ref` | Sanitized artifact reference. |
| `limitations` | Value-level caveats. |
| `derivation` | For `DERIVED` rows: the arithmetic (e.g. `899.7 + 791.6`). Typically empty for measured values; a measured row may carry a derivation note when it adds provenance context (e.g. an independent re-derivation). |

## Units (conventions carried from the study's limitations document)

| Unit | Convention |
|---|---|
| `tok/s` | Tokens per second, per the engine's recorded rate definition. Decode vs prefill vs aggregate are distinct metrics — never mix. |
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

- `evidence-index.csv` is the **complete sanitized inventory** — one row per
  source evidence record (95 at this integration: `RC1-Rnn`/`RC1-Snn` study
  rows, `CMP7-nnn` engine/pack comparison, `NGC-nnn` next-gen comparison).
  It is the traceability key for every claim, quantitative or not.
- `measurements.csv` is the **quantitative subset** — one row per individual
  measured or derived value (156 rows). Each row references an `evidence_id`;
  those 156 rows reference 57 distinct evidence records. The other 38
  inventory records deliberately carry no measurement row. Their role is
  one of: qualitative findings; negative results; methodology/provenance
  records (identity hashes, build stamps, acceptance and re-derivation
  records); historical context (superseded or excluded figures, ladder /
  micro-sweep background); or quantitative records whose values are
  reflected in prose and/or a chart series rather than as a standalone row.
  They are retained for completeness and traceability; no measurement is
  manufactured to close the gap.
- `chart-data/` holds the **per-chart series**. Each row's `source` column
  carries provenance (model / engine / campaign-relative artifact path) and,
  for the campaign charts, the governing `evidence_id`(s); the rendered
  chart footers (`../charts/generate.py`) cite the evidence IDs behind each
  chart. A chart value corresponds to a `measurements.csv` row where one
  exists, and to an inventory record (via the footer / source reference)
  where the series is background ladder or micro-sweep data.

Net relationship: every chart value and every quantitative claim traces to
an `evidence_id`; a subset of those records (57 of 95 at this integration)
also carry explicit `measurements.csv` rows; the remainder are qualitative,
negative, provenance, or historical-context records — or quantitative
records reflected in prose/charts — that anchor the documentation without
a standalone numeric row.
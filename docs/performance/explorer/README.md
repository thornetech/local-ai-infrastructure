# Benchmark explorer

A self-contained interactive explorer over the approved benchmark dataset.
Every value it shows is generated deterministically from the canonical
sanitized CSVs; the quality gate byte-compares the generated page against
a fresh regeneration ([`explorer-fidelity`](../../../scripts/validate.py)).
No measurement is added, removed, or altered.

## What it is

- A single static `index.html` (HTML + CSS + vanilla JavaScript, data
  embedded inline, column-major encoding). **No backend, no accounts, no
  tracking, no analytics, no remote scripts, no runtime external
  dependencies.**
- Covers the **historical measured research** only: 4,497 measurement rows
  across every campaign era (DEC1, DEC4, DEC5, DEC7, DEC8, the v0.8.0-era
  campaigns `V080-SINGLE-GPU` / `DF2-DOMAIN-ADAPT` / `MGG-VS-QWEN4`, and
  the 2026-12-21 recovery-package integration), joined to their evidence
  records, plus the full 177-record evidence catalog (including the
  records that deliberately carry no measurement row).
  The pre-basalt NInfer-era rows live in historical-references.csv
  and are not embedded here. Synthetic fixture-runner output
  ([`bench/`](../../../bench/README.md)) is strictly separate and is
  **not** shown here.
- Results are identified by **model, quantization, engine, hardware, and
  workload** — campaign-era labels are a filterable provenance dimension,
  never the primary identifier.

## How to use it

Open the page directly; no web server required (the data is embedded, so
it works from a `file://` URL in an extracted archive):

```sh
# from an extracted repository/archive:
xdg-open docs/performance/explorer/index.html   # or open it in any browser
```

If a browser policy blocks local files, serve the directory (still no
backend logic — just static files):

```sh
python3 -m http.server -d docs/performance/explorer 8000
# then open http://127.0.0.1:8000/
```

### Filters

- **Primary dimensions** (sidebar): model family, exact model, model
  variant/pack, **weight quantization**, **KV-cache quantization** (kept
  as separate dimensions — never merged), inference engine, engine
  version, GPU model, GPU count, serving mode, GPU configuration
  (conservative buckets: single / dual / independent-instances /
  unspecified), metric, context depth (coarse), concurrency semantics,
  workload family.
- **Advanced dimensions** (collapsible): speculative decoding, drafter,
  calibration variant, architecture, configured power limit, P2P status,
  cache state, campaign era, measurement classification, evidence
  classification, disposition, measurement type, data class, GPU scope,
  pack provider, variant class, dense quantization, drafter quantization,
  max running requests, tuning configuration, context token accounting.
- **Behavior**: multi-select everywhere (OR within a dimension, AND
  across dimensions); searchable option lists with **dynamic facet
  counts** — each option's count is conditioned on every *other*
  active filter (plus the search query and numeric ranges), so a
  dimension's own selection never zeroes its options; the full
  dataset vocabulary stays visible, with zero-result options dimmed
  and marked `0`; a visible chip per active filter with one-click
  removal; reset all; live result counts.
- **Explicit unknown metadata**: every dimension offers an
  `(unrecorded)` option — rows are never silently hidden for missing
  metadata, and filtering on a missing value is a deliberate, visible
  choice. Numeric ranges (context tokens, concurrency, metric value)
  exclude non-numeric rows only while the range is active, and the
  status line reports exactly how many rows each active range excluded.
  Range rows (min–max records) match by interval intersection, never a
  midpoint.
- **Shareable URLs**: the complete filter/sort/view/selection state lives
  in the URL hash (`#s=<encoded JSON>`); browser back/forward navigate
  filter history. Deep links look like:
  `explorer/#s=%7B%22f%22%3A%7B%22campaign%22%3A%5B%22MGG-VS-QWEN4%22%5D%7D%7D`
  (the `f` object maps dimension id → selected values). Column
  visibility, page size, and theme persist locally (browser storage).

### Results table

- Clear column names; model and quantization visible by default;
  sortable columns with numeric-aware sorting (unrecorded numerics sort
  last); sticky header; configurable visible columns; pagination
  (25/50/100/250 rows per page); units displayed with every value;
  compact configuration summaries (model family + variant, weight/KV/
  dense quantization, engine version + spec).
- **Filtered CSV and JSON export** of the current view (both include the
  derived `gpu_classification` and `value_display` columns; empty string
  = unrecorded). Measurement references are copyable from the detail
  view.

### Measurement detail

Opening a row exposes the full record in sections: model identity
(family, exact name, variant/pack, architecture, parameters, provider,
calibration variant, drafter), quantization (weight / dense / KV-cache /
activation / drafter as **separate** dimensions, plus the recorded
free-text configuration), engine and serving configuration, hardware
(including GPU classification with its recorded source), workload and
token accounting (nominal target vs actual tokenized length vs output
tokens), the measurement itself (metric, value, unit, baseline,
comparison class, derivation, disposition), provenance (campaign era,
evidence id + purpose + class, verification class/level, data class,
experiment family, telemetry reference, sampling interval, source
reference), the GPU-telemetry scope note on power/energy rows, links to
the supporting case studies / findings / methodology / limitations /
corrections, related records (same evidence record, same experiment
family), and the row's limitations.

### Comparison (2–4 measurements)

- Select rows via the checkbox column or the detail view; a persistent
  tray holds the selection. The comparison view shows side-by-side
  configuration cards, the full material-conditions listing **before**
  any delta, per-row deltas against the first selected baseline, value
  bars (shared scale, exact recorded values only), and a field-by-field
  difference table.
- **Integrity typing** (every classification explains itself before any
  percentage is shown):
  - *Controlled configuration comparison* — same metric, unit, campaign,
    context, offered concurrency, workload family, and every essential
    condition; configuration differences are the intended variable.
    Refinement: when the only essential-condition difference is the GPU
    scope label and every row is single-GPU on the identical recorded
    GPU model and count, the scope is a placement label (one dedicated
    card per configuration), not a material difference.
  - *Context-scaling* / *Concurrency-scaling* comparisons — a valid
    scaling axis differs and nothing else does.
  - *Different-workload comparison (not controlled)*.
  - *Confounded comparison* — multiple material conditions differ, an
    essential condition is missing on one row, or a scaling axis
    co-varies with material configuration changes.
  - *Insufficient metadata* — three or more critical configuration
    fields are unrecorded on a selected row; deltas are indicative
    only.
  - *Historical reference comparison (cross-era side-by-side)* —
    selections span campaign eras: values and conditions are shown
    side-by-side; **no percentage delta or winner is ever computed**
    across eras.
  - *Incompatible* — different metrics or units: the comparison is
    refused with a reason. Missing measurements are treated as missing,
    never as zero; no ratio is ever computed between incompatible
    units, workloads, or ambiguous configurations.
- Percentage deltas are computed only for simple scalar values; ranges,
  compounds, and non-numeric values are shown raw. Campaign letters and
  eras are never spliced.

### Research paths

Curated entry points (Muse Glimmer vs Qwen4, dense vs MoE, Qwen4
quantization & model packs, engine-version progression, RadixArk vs
standard packs, DFlash2 fine-tuning & model soup, speculative decoding,
single vs dual GPU, independent instances vs expert splitting,
interactive single-user, high-concurrency serving, long-context
retrieval, coding & tool-use reliability, GPU power, whole-system AC
wall power, negative & rejected results). Each path states its research
question, its applied filters (and resulting URL), its evidence scope,
and its limitations; only paths supported by retained measurements are
exposed. The whole-system AC wall-power path links the curated datasets
and research category 16 — those rows are not measurement rows in this
explorer by design.

### Visuals

The Charts view renders a path's visual groups: every bar is an exact
recorded value with its unit, workload, context, evidence id, and era
labels; ranges render as range bars, never midpoints; no figure is
interpolated and no fundamentally different workloads are averaged
together.

## Verification labeling

Each row is labeled by its verification class: **Measured** (MEASURED),
**Derived** (DERIVED), **Historical** (HISTORICALLY DOCUMENTED), or
**Estimated** (ESTIMATED). The joined evidence record's own verification
class (including INDEPENDENTLY RE-DERIVED) is shown in the detail view.
The disposition column (pass / fail / rejected / not-promoted /
promoted / negative-result / control) surfaces evaluation outcomes;
`(unrecorded)` means the row's era did not record one.

## What it deliberately does not do

- **Does not infer a reliable GPU configuration.** `gpu_placement` is
  free-text and is "per-record"/"n/a" for many evidence records, so the
  GPU configuration filter buckets conservatively into single / dual /
  independent-instances / **unspecified** rather than being forced into
  single/dual. Raw placement is still surfaced in the detail view and is
  searchable.
- **No unguarded comparisons.** Incompatible measurements are never
  presented as a valid head-to-head (see the comparison section).
- **No synthetic data.** The explorer is the historical research view;
  the CPU-only fixture runner is a separate, clearly labeled surface.
- **No cross-era pooling.** Charts and comparisons never merge campaign
  eras into one figure.

## Scope reminders

- Power/energy rows are **GPU telemetry**, never whole-system wall power.
  The configured 600 W per-card limit is not consumption. Do not use
  these figures for PSU sizing, circuit loading, or UPS capacity. Full
  treatment: [`../power-and-efficiency.md`](../power-and-efficiency.md).
- Long-context quality evidence is **retrieval-only**; no million-token
  reasoning evaluation exists. Nominal context targets and actual
  tokenized prompt lengths are distinct fields (the 512K-target NIAH
  rows record 420,762 actual prompt tokens).
- No tensor-parallel, PCIe Gen5, multi-day replication, or cross-engine
  measurements exist on this platform; none are claimed. Wall power is a
  separate measurement boundary (whole-system AC input): continuous
  whole-system AC wall telemetry was recorded 2026-10-27 → 2026-12-17
  and published findings live in the Whole-system AC wall-power category.
  See [`../limitations.md`](../limitations.md).

## Regeneration and fidelity

```sh
python3 docs/performance/explorer/generate_explorer.py          # write index.html
python3 docs/performance/explorer/generate_explorer.py --check  # byte-compare; exit 1 on drift
```

The generator reads [`../data/measurements.csv`](../data/measurements.csv)
and [`../data/evidence-index.csv`](../data/evidence-index.csv), serializes
the records deterministically (rows sorted by `measurement_id`,
column-major JSON with sorted keys and fixed separators, no timestamps),
and injects them into the page. The gate's `explorer-fidelity` check runs
`--check` and asserts the embedded measurement count equals
`measurements.csv`; a negative control proves a tampered page is
rejected. Output is byte-identical across runs. The canonical dataset
itself is produced by
[`../data/integrate_recent_campaigns.py`](../data/integrate_recent_campaigns.py)
(deterministic, idempotent, `--check` byte-compares) from the campaign
JSON records plus the documented reconstruction rules in
[`../data/schema.md`](../data/schema.md).

## Accessibility, theming, and mobile

- Semantic landmarks, labeled form controls, `aria-live` result counts,
  keyboard-operable controls and row buttons, focus-visible outlines,
  Escape-to-close popovers and the detail drawer, and a table with
  scoped column headers.
- Light and dark themes (respecting `prefers-color-scheme` by default,
  toggle persisted); text colors meet WCAG AA contrast in both themes;
  verification/disposition badges are text-labeled (color is redundant).
- Responsive layout: the filter sidebar stacks above the content on
  narrow viewports, the table scrolls horizontally, and the comparison
  tray wraps.

## Hosting (GitHub Pages)

The page is fully static and self-contained. A dedicated workflow
([`.github/workflows/pages.yml`](../../../.github/workflows/pages.yml))
deploys an allowlisted two-file artifact to GitHub Pages: the generated
dashboard at the site root and this generated explorer under
`/explorer/`, inspected before publishing. Main branch only;
validation-gated on the full quality gate; least-privilege OIDC
deployment; no analytics, no external dependencies. Live explorer:
https://thornetech.github.io/local-ai-infrastructure/explorer/ . The
repository remains the authoritative data source: the page is
regenerated deterministically and byte-compared by the gate, never
hand-maintained, and no second dataset exists. Offline use is unaffected
(open the file directly; the data is embedded).

## Sanitization

The embedded fields come verbatim from the sanitized dataset CSVs
(campaign-era labels, relative source references). No study codenames,
private paths, host identifiers, or conversation content appear in the
page. The disclosure audit and the repository privacy scrub scan this
directory's tracked files.
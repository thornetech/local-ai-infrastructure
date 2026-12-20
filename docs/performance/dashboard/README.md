# Interactive benchmark dashboard

A chart-first, self-contained research dashboard over the canonical
benchmark dataset. Chart series and dataset counts are generated
deterministically from the canonical sanitized CSVs (`../data/`) or from
documented derivations over them; caveat prose quotes recorded figures
with their evidence IDs. The quality gate byte-compares the generated
page against a fresh regeneration
([`dashboard-fidelity`](../../../scripts/validate.py)). No measurement
is added, removed, or altered.

## What it is

- A single static `index.html` (HTML + CSS + vanilla JavaScript + native
  SVG charts, data embedded inline). **No backend, no accounts, no
  tracking, no analytics, no remote scripts, no CDN, no runtime external
  dependencies.**
- 46 visualization specs: 38 interactive charts (line, grouped/stacked
  bars, scatter, heatmap, range bands) and 8 table cards for evidence
  that is tabular by nature (single recorded cells, bundle evidence that
  must not be combined, documented absences).
- Sections: Overview, GPU scaling, Context scaling, Concurrent serving,
  Engine & model packs, Quantization, Speculative decoding, Power &
  efficiency, Whole-system AC power, Reliability & production, Recent
  campaigns (v0.8.0 → v0.10.0), Hardware & platform, Negative &
  inconclusive results, Methodology, Limitations, Downloads.
- Chart cards link their underlying records into the interactive
  explorer with a prefiltered deep link ("explore these records in the
  explorer").
- Per chart: the research question, exact-value tooltips (hover and
  tap), toggleable legend series, expand-to-fullscreen, CSV/SVG/PNG
  export, a shareable per-chart link (`#fig-<id>`), and an underlying
  table for tabular readers.
- Dark default theme, fully functional light mode, and system-preference
  support; the theme choice persists locally (no network).
- Mobile layout: the sidebar collapses to a disclosure menu; charts stay
  useful at phone widths; tables scroll inside their own containers.
- Cross-links (dataset explorer, dataset downloads, schema) resolve to
  the public repository and the Pages site by absolute URL: the deployed
  Pages artifact is exactly two files, and relative `../` paths would
  escape the project path. The offline artifact embeds the dashboard
  itself; the repository tree remains the source of the CSVs.

## Relationship to the dataset explorer

The [dataset explorer](../explorer/README.md) remains the full-dataset
surface: all 3,212 measurement rows across every campaign era,
multi-select research-path filters, GPU classification, configuration
filters, evidence and measurement-ID search, guarded typed comparisons
(2–4 measurements), and CSV/JSON export. The dashboard links to it directly
("Dataset explorer" in the navigation and the footer) and does not
re-implement or replace it. The two artifacts are independently
generated and independently byte-fidelity-gated; the Pages deployment
allowlist is exactly these two files.

## Regeneration and fidelity

```sh
python3 docs/performance/dashboard/generate_dashboard.py           # write index.html
python3 docs/performance/dashboard/generate_dashboard.py --check   # byte-compare; exit 1 on drift
```

The generator (`generate_dashboard.py`) reads the canonical CSVs and the
chart modules (`charts_core.py`, `charts_scaling.py`, `charts_load.py`,
`charts_power.py`, `charts_wholesystem.py`, `charts_tables.py`), computes
every chart series through documented selection predicates, embeds one
JSON payload (sorted keys, fixed separators, no timestamps), and injects
the template.
Output is byte-identical across runs; the gate's `dashboard-fidelity`
check runs `--check` and asserts the embedded measurement count equals
`measurements.csv`, with negative controls proving a tampered page or a
drifted chart module is rejected.

## Scope rules carried into every figure

- GPU power figures are **GPU telemetry scope**, never whole-system wall
  power. The configured 600 W per-card limit is not measured consumption.
  Sampled maxima are sampled peaks, not instantaneous
  electrical peaks. No electricity-cost, GPU-hour, or thermal-total
  figures are estimated or published.
- 1M-token quality evidence is **retrieval only**; no million-token
  reasoning evaluation exists.
- Expert splitting across GPUs is **not** tensor parallelism; no
  tensor-parallel measurements exist on this platform.
- Offered concurrency, active concurrency, engine slots, and independent
  server instances are distinct vocabularies and are never conflated.
- Campaigns are disjoint eras: cross-campaign throughput comparisons are
  invalid and are never made; series are labeled per campaign.
- Ranges render as ranges; midpoints are never manufactured; missing
  values are never silently zero-filled; medians of recorded repetitions
  state their per-cell n.

## Accessibility

- Semantic landmarks, labeled controls, visible keyboard focus, reduced-
  motion support, and chart `role="img"` descriptions with the question
  and unit in the accessible name.
- Information is not conveyed by color alone: series carry text names in
  legends and tooltips; verification and scope language is textual.
- The underlying table of every chart is the text alternative to the
  graphic.
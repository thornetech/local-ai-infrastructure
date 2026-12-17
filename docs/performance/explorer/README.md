# Benchmark explorer

A lightweight, self-contained interactive explorer over the approved
benchmark dataset. It is a **presentation layer only**: every value it shows
is generated deterministically from the canonical sanitized CSVs, and the
quality gate byte-compares the generated page against a fresh regeneration
([`explorer-fidelity`](../../../scripts/validate.py)). No benchmark value is
hand-maintained here, and no measurement is added, removed, or altered.

## What it is

- A single static `index.html` (HTML + CSS + vanilla JavaScript, data embedded
  inline). **No backend, no accounts, no tracking, no analytics, no remote
  scripts, no runtime external dependencies.**
- Covers the **historical measured research** only: 2,584 measurement rows
  across the five campaign generations (DEC1, DEC4, DEC5, DEC7, DEC8),
  joined to their 126 evidence records. The pre-basalt NInfer-era rows
  live in historical-references.csv and are not embedded here. Synthetic
  fixture-runner output
  ([`bench/`](../../../bench/README.md)) is strictly separate and is **not**
  shown here.

## How to use it

Open the page directly — no web server required (the data is embedded, so it
works from a `file://` URL in an extracted archive):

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

### Features

- **Filter** by campaign, verification class, measurement type (unit family),
  engine era, context depth (coarse grouping — the raw `context_length` value
  is always shown per row), GPU configuration (conservative buckets derived
  from `gpu_placement`: single / dual / independent-instances / unspecified,
  since most records are per-record/n-a), concurrency semantics
  (offered-slots / stream-window / n-a), plus a free-text search over
  measurement_id, evidence_id, metric, workload, model, GPU placement,
  engine, baseline, context_length, source reference, and limitations
  (plus quantization, campaign, unit, GPU classification, and evidence
  purpose).
  Seven deterministic preset buttons configure these filters and render
  labeled visual comparisons.
- **Research areas** navigation: eleven curated entry points (single vs dual
  RTX 5090, independent GPU instances, decode & prefill performance, context
  scaling to 1M tokens, engine & model-pack comparisons, quantization,
  speculative decoding, concurrent serving, GPU power in watts, reliability
  & production acceptance, negative & inconclusive results) — each applies
  a deterministic filter state to the same verified data and links the
  published research category.
- **Scale strip**: dataset scale (measurements, evidence records,
  repetitions, telemetry windows, historical references, categories —
  computed at generation time from the canonical CSVs, never hand-
  maintained) and the tested-hardware summary.
- **Empty states**: a zero-result filter combination renders an explicit
  message instead of a blank table.
- **Inspect** any measurement: value (with min/max where recorded), unit,
  context, workload, model, quantization, engine, GPU placement, baseline,
  sample count, verification class/level, evidence ID, source reference,
  limitations, and derivation.
- **Power & energy view**: a toggle isolates power (W) and energy (Wh, J/token)
  rows; each carries its GPU-telemetry scope note.
- **Guarded comparison**: select exactly two rows. A ratio is computed only
  when the two share the same metric, unit, and campaign; cross-campaign or
  cross-metric head-to-heads are refused with a reason. Valid pairs are
  labeled before any percentage is shown — controlled configuration,
  context-scaling, concurrency-scaling (a load-change comparison, never an
  equivalent-workload pair), different-workload (not controlled), or
  confounded (a scaling axis co-varying with material configuration changes,
  or essential conditions missing on one row) — with every material
  condition that differs listed first; percentage deltas are computed only
  for simple scalar values (range, compound, and non-numeric values are
  shown raw).
- **Download filtered CSV** of the current view, and **reset filters**.

### Verification labeling

Each row is labeled by its verification class: **Measured** (MEASURED),
**Derived** (DERIVED), **Historical** (HISTORICALLY DOCUMENTED), or
**Estimated** (ESTIMATED). The joined evidence record's own verification class
(including INDEPENDENTLY RE-DERIVED) is shown in the detail pane.

## What it deliberately does not do

- **Does not infer a reliable GPU configuration.** `gpu_placement` is free-text
  and is "per-record"/"n/a" for the majority of evidence records, so the GPU
  configuration filter is deliberately conservative: it buckets into single /
  dual / independent-instances / **unspecified** rather than being forced
  into single/dual (recovered arm rows carry their recorded configuration). Raw placement is
  still surfaced in the detail pane and is searchable.
- **No unguarded comparisons.** Incompatible measurements are never presented
  as a valid head-to-head (see the comparison guard above).
- **No synthetic data.** The explorer is the historical research view; the
  CPU-only fixture runner is a separate, clearly labeled synthetic surface.

## Scope reminders (travel with the data)

- Power/energy rows are **GPU telemetry** — never whole-system wall power. The
  configured 600 W per-card limit is not consumption. Do not use these figures
  for PSU sizing, circuit loading, or UPS capacity. Full treatment:
  [`../power-and-efficiency.md`](../power-and-efficiency.md).
- 1M-context quality evidence is **retrieval-only**; no million-token reasoning
  evaluation exists.
- No tensor-parallel, PCIe Gen5, multi-day replication, or cross-engine
  measurements exist on this platform; none are claimed. Wall power is a
  separate measurement boundary (whole-system AC input — inclusive of
  both GPUs, CPU, platform, cooling, and PSU conversion losses — distinct
  from the GPU-scoped telemetry this explorer surfaces): continuous
  whole-system AC wall telemetry was recorded 2026-10-27 → 2026-12-17 and
  published findings live in the Whole-system AC wall-power category. See
  [`../limitations.md`](../limitations.md).

## Regeneration and fidelity

```sh
python3 docs/performance/explorer/generate_explorer.py          # write index.html
python3 docs/performance/explorer/generate_explorer.py --check  # byte-compare; exit 1 on drift
```

The generator reads [`../data/measurements.csv`](../data/measurements.csv) and
[`../data/evidence-index.csv`](../data/evidence-index.csv), serializes the
records deterministically (rows sorted by `measurement_id`, JSON with sorted
keys and fixed separators, no timestamps), and injects them into the page. The
gate's `explorer-fidelity` check runs `--check` and asserts the embedded
measurement count equals `measurements.csv`; a negative control proves a
tampered page is rejected. Output is byte-identical across runs.

## Accessibility and mobile

- Semantic landmarks, labeled form controls, `aria-live` result count,
  keyboard-operable controls and row buttons, focus-visible outlines, and a
  table with scoped column headers.
- Text colors meet WCAG AA contrast on the page background; verification
  badges are text-labeled (color is redundant, not load-bearing).
- Responsive layout: filters stack and the table scrolls horizontally on
  phone-width viewports.

## Hosting (GitHub Pages)

The page is fully static and self-contained. A dedicated workflow
([`.github/workflows/pages.yml`](../../../.github/workflows/pages.yml))
deploys an allowlisted two-file artifact to GitHub Pages — the generated
dashboard at the site root and this generated explorer under
`/explorer/` — inspected before publishing (Phase 6L introduced the
deployment; Phase 6M reshaped the artifact into the two-file allowlist).
Main branch only; validation-gated on the full quality gate;
least-privilege OIDC deployment; no analytics, no external dependencies.
Live explorer:
https://thornetech.github.io/local-ai-infrastructure/explorer/ . The
repository remains the authoritative data source: the page is
regenerated deterministically and byte-compared by the gate, never
hand-maintained, and no second dataset exists. Offline use is unaffected
(open the file directly — the data is embedded).

## Sanitization

The embedded fields come verbatim from the sanitized dataset CSVs (campaign-era
labels, relative source references). No study codenames, private paths, host
identifiers, or conversation content appear in the page. The disclosure audit
scans this directory's tracked files.
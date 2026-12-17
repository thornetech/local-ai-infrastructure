#!/usr/bin/env python3
"""Deterministic generator for the benchmark explorer.

Reads the canonical approved dataset (../data/measurements.csv and
../data/evidence-index.csv) and writes a single self-contained index.html
with the data embedded inline, so the explorer works directly from an
extracted archive with no web server and no runtime external dependencies.

Design rules (mirroring ../charts/generate.py):
  - Python 3 standard library only; no network, no third-party imports.
  - Byte-identical output across runs: rows sorted by measurement_id, JSON
    serialized with sort_keys and fixed separators, no timestamps, no
    randomness, no locale-dependent formatting.
  - The browser data representation is DERIVED from the canonical CSVs; no
    benchmark value is hand-maintained here. The quality gate's
    explorer-fidelity check regenerates and byte-compares.
  - Sanitized provenance only: the embedded fields come verbatim from the
    sanitized dataset CSVs (campaign-era labels, relative source refs). No
    study codenames, private paths, or host identifiers are introduced.

Usage:
    python3 generate_explorer.py            # write index.html
    python3 generate_explorer.py --check    # regenerate to a temp dir and
                                            # byte-compare; exit 1 on drift
"""

import csv
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(HERE, "..", "data"))
OUT_PATH = os.path.join(HERE, "index.html")

# measurement.csv columns carried verbatim into the embedded record.
MEASUREMENT_FIELDS = [
    "measurement_id", "evidence_id", "campaign", "metric", "value",
    "value_min", "value_max", "unit", "workload", "context_length", "model",
    "quantization", "engine_version", "hardware", "baseline", "sample_count",
    "verification_class", "verification_level", "measurement_date",
    "source_ref", "limitations", "derivation",
    # Phase 6J additive columns (carried verbatim; empty on pre-6J rows).
    "data_class", "gpu_config", "gpu_scope", "concurrency",
    "concurrency_semantics", "spec_config", "cache_state", "stat_summary",
    "variability_sd", "comparison_class", "telemetry_ref",
    "sampling_interval_s", "experiment_id",
]


def load_records():
    """Return (rows, evidence_count, measurement_count) from the CSVs."""
    with open(os.path.join(DATA_DIR, "measurements.csv"),
              encoding="utf-8", newline="") as fh:
        measurements = list(csv.DictReader(fh))
    with open(os.path.join(DATA_DIR, "evidence-index.csv"),
              encoding="utf-8", newline="") as fh:
        evidence = {r["evidence_id"]: r for r in csv.DictReader(fh)}

    rows = []
    for m in sorted(measurements, key=lambda r: r["measurement_id"]):
        rec = {k: m.get(k, "") for k in MEASUREMENT_FIELDS}
        ev = evidence.get(m.get("evidence_id", ""), {})
        # Joined evidence metadata (gpu_placement is free-text; surfaced for
        # search/detail only, never used for a head-to-head filter).
        rec["gpu_placement"] = ev.get("gpu_placement", "")
        rec["evidence_purpose"] = ev.get("purpose", "")
        rec["evidence_vclass"] = ev.get("verification_class", "")
        rows.append(rec)
    return rows, len(evidence), len(measurements)


def load_stats():
    """Catalog counts for the explorer scale strip (deterministic reads of
    the canonical dataset CSVs — never hand-maintained numbers)."""
    def n_rows(name):
        with open(os.path.join(DATA_DIR, name), encoding="utf-8",
                  newline="") as fh:
            return sum(1 for _ in csv.DictReader(fh))
    cats = os.path.normpath(os.path.join(HERE, "..", "categories"))
    n_cat = len([f for f in os.listdir(cats)
                 if re.fullmatch(r"\d{2}-[a-z0-9-]+\.md", f)])
    return {"repetitions": n_rows("repetitions.csv"),
            "telemetry": n_rows("telemetry-summaries.csv"),
            "historical": n_rows("historical-references.csv"),
            "categories": n_cat}


GH_BASE = "https://github.com/thornetech/local-ai-infrastructure"


def scale_strip(stats, measurement_count, evidence_count):
    """Header scale/hardware strip — counts computed from the canonical
    dataset at generation time; hardware facts as documented in
    docs/hardware-reference.md and the repository README (no new data)."""
    def f(n):
        return f"{n:,}"
    return (
        '<strong>Dataset scale:</strong> '
        f'{f(measurement_count)} measurements · {f(evidence_count)} evidence '
        f'records · {f(stats["repetitions"])} repetition records · '
        f'{f(stats["telemetry"])} telemetry windows · '
        f'{f(stats["historical"])} historical references · '
        f'{f(stats["categories"])} research categories '
        '(the explorer embeds the measurement rows with joined '
        'evidence metadata; the remaining catalogs — including '
        'unreferenced evidence records — live in the repository '
        'dataset). '
        '<strong>Tested on:</strong> 2× NVIDIA GeForce RTX 5090 (31.84 GiB '
        'each, PCIe peer-to-peer, no NVLink) · Ubuntu 26.04.1 · kernel '
        '7.0.0-44-generic · NVIDIA driver 620.70.06 · CUDA 13.4 · basalt '
        'engine eras v0.6.0–v0.7.3 — '
        f'<a href="{GH_BASE}/blob/main/docs/hardware-reference.md">hardware '
        '&amp; software</a> · '
        f'<a href="{GH_BASE}/blob/main/docs/performance/data/schema.md">'
        'dataset &amp; schema</a>'
    )



WHOLE_SYSTEM_DATASETS = [
    "whole-system-idle.csv",
    "whole-system-matched-gpu-wall.csv",
    "whole-system-sustained.csv",
    "whole-system-peaks.csv",
    "whole-system-q4opt-efficiency.csv",
    "whole-system-energy-reconciliation.csv",
    "whole-system-gap-ledger.csv",
]


def whole_system_panel():
    """Deterministic inventory of the curated whole-system datasets."""
    gh = ("https://github.com/thornetech/local-ai-infrastructure/tree/main/"
          "docs/performance/data/")
    items = []
    for name in WHOLE_SYSTEM_DATASETS:
        with open(os.path.join(DATA_DIR, name), newline="",
                  encoding="utf-8") as fh:
            n = sum(1 for _ in csv.DictReader(fh))
        items.append(f"      <li><a href=\"{gh}{name}\">{name}</a> — {n} rows"
                     "</li>")
    return ("    <h3>Whole-system AC wall-power datasets</h3>\n"
            "    <p class=\"note\">Curated whole-system AC telemetry "
            "datasets (scope: AC power at the metered wall outlet; GPU-scope "
            "figures carry separate scope labels and are never merged):</p>\n"
            "    <ul class=\"note\">\n" + "\n".join(items) + "\n    </ul>")

def build_payload(rows, evidence_count, measurement_count, stats):
    data = {
        "meta": {
            "generated_from": ["data/measurements.csv",
                               "data/evidence-index.csv",
                               "data/repetitions.csv",
                               "data/telemetry-summaries.csv",
                               "data/historical-references.csv"],
            "measurement_count": measurement_count,
            "evidence_count": evidence_count,
            "repetition_count": stats["repetitions"],
            "telemetry_window_count": stats["telemetry"],
            "historical_reference_count": stats["historical"],
            "category_count": stats["categories"],
            "note": ("Derived deterministically from the canonical sanitized "
                     "dataset. Measured/derived/historically-documented/estimated "
                     "research only; synthetic fixture-runner output is "
                     "strictly separate (bench/) and is not part of this "
                     "explorer."),
        },
        "measurements": rows,
    }
    # sort_keys => stable byte output regardless of dict insertion order.
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"))
    # Neutralize any "</" so the payload can never close the script tag.
    return payload.replace("</", "<\\/")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Benchmark explorer — local-ai-infrastructure</title>
<style>
:root{
  --bg:#ffffff; --fg:#111827; --muted:#475569; --line:#e5e7eb;
  --panel:#f8fafc; --accent:#0072B2; --warn:#D55E00; --ok:#009E73;
  --badge-measured:#0072B2; --badge-derived:#6b7280;
  --badge-hist:#E69F00; --badge-est:#CC79A7;
}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  color:var(--fg);background:var(--bg);line-height:1.5;font-size:15px}
header{padding:1rem 1.25rem;border-bottom:1px solid var(--line)}
h1{font-size:1.3rem;margin:0 0 .25rem}
.sub{color:var(--muted);font-size:.9rem;margin:0}
.wrap{max-width:1200px;margin:0 auto;padding:0 1rem}
.controls{display:flex;flex-wrap:wrap;gap:.6rem;align-items:flex-end;
  padding:.9rem 1.25rem;background:var(--panel);border-bottom:1px solid var(--line)}
.field{display:flex;flex-direction:column;gap:.2rem}
.field label{font-size:.72rem;font-weight:600;color:var(--muted);
  text-transform:uppercase;letter-spacing:.03em}
select,input[type=search]{font:inherit;padding:.35rem .5rem;border:1px solid #cbd5e1;
  border-radius:6px;background:#fff;color:var(--fg);min-width:9rem}
input[type=search]{min-width:14rem}
button{font:inherit;padding:.4rem .7rem;border:1px solid #cbd5e1;border-radius:6px;
  background:#fff;color:var(--fg);cursor:pointer}
button:hover{border-color:var(--accent)}
button:focus-visible,select:focus-visible,input:focus-visible{
  outline:2px solid var(--accent);outline-offset:1px}
button.toggle[aria-pressed=true]{background:var(--accent);color:#fff;border-color:var(--accent)}
.status{padding:.6rem 1.25rem;color:var(--muted);font-size:.88rem}
.status strong{color:var(--fg)}
.tablewrap{overflow-x:auto;padding:0 1.25rem 1rem}
table{border-collapse:collapse;width:100%;font-size:.85rem}
th,td{text-align:left;padding:.4rem .55rem;border-bottom:1px solid var(--line);
  vertical-align:top;white-space:nowrap}
th{position:sticky;top:0;background:var(--panel);font-size:.72rem;
  text-transform:uppercase;letter-spacing:.03em;color:var(--muted);z-index:1}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr:hover td{background:#f1f5f9}
.badge{display:inline-block;padding:.05rem .4rem;border-radius:999px;
  font-size:.68rem;font-weight:700;color:#fff;white-space:nowrap}
.b-measured{background:var(--badge-measured)}
.b-derived{background:var(--badge-derived)}
/* Dark ink on the orange/pink fills: white text there measured below
   WCAG AA (≈2.3:1 / ≈3.1:1). Badge text is label-redundant but must
   still meet contrast; blue/gray fills keep white text (≥4.5:1). */
.b-hist{background:var(--badge-hist);color:#111827}
.b-est{background:var(--badge-est);color:#111827}
.rowbtn{font-size:.75rem;padding:.15rem .4rem;min-height:28px}
.cmp{width:1rem;height:1rem}
.detail,.comparebox{margin:0 1.25rem 1rem;border:1px solid var(--line);
  border-radius:8px;padding:.9rem 1rem;background:var(--panel)}
.detail h2,.comparebox h2{font-size:1rem;margin:0 0 .5rem}
.kv{display:grid;grid-template-columns:max-content 1fr;gap:.15rem .8rem;font-size:.85rem}
.kv dt{font-weight:600;color:var(--muted)}
.kv dd{margin:0;white-space:normal}
/* Darker warn ink for safety-critical scope text: vermillion #D55E00 on
   the panel measured ≈3.7:1, below AA. Chart/series fills keep the
   Okabe-Ito vermillion where they are label-redundant. */
.scope{font-size:.8rem;color:#9A3412;font-weight:600}
.ref{font-size:.78rem;color:var(--muted);word-break:break-word;white-space:normal}
footer{padding:1rem 1.25rem;border-top:1px solid var(--line);color:var(--muted);
  font-size:.8rem}
footer a{color:var(--accent)}
.note{margin:.3rem 0}
@media (max-width:600px){
  .controls{gap:.5rem}
  .field{flex:1 1 100%}
  select,input[type=search]{min-width:0;width:100%}
  th,td{padding:.35rem .4rem}
}
/* Overview panel, presets, and visual comparisons (presentation-only). */
.overview{padding:1rem 1.25rem;border-bottom:1px solid var(--line);background:#fff}
.overview h2{font-size:1.05rem;margin:0 0 .4rem}
.overview .note{max-width:72rem}
.preset-buttons{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.3rem}
button.preset{font-size:.82rem}
button.preset[aria-pressed=true]{background:var(--accent);color:#fff;border-color:var(--accent)}
#preset-desc{font-size:.85rem;color:var(--muted);margin:.4rem 0 0;max-width:72rem}
.visuals{margin:0 1.25rem 1rem;border:1px solid var(--line);border-radius:8px;
  padding:.9rem 1rem;background:var(--panel)}
.visuals h2{font-size:1rem;margin:0 0 .5rem}
.vgroup{margin:0 0 1rem}
.vgroup h3{font-size:.9rem;margin:0 0 .3rem}
.vmeta{font-size:.78rem;color:var(--muted);margin:.15rem 0;white-space:normal;
  word-break:break-word}
.vbars{list-style:none;margin:.4rem 0;padding:0}
.vrow{display:grid;grid-template-columns:minmax(12rem,28rem) 1fr;gap:.5rem;
  align-items:center;margin:.25rem 0}
.vlabel{font-size:.78rem;white-space:normal}
.vbar{position:relative;height:.85rem;background:#e2e8f0;border-radius:4px}
.vfill{position:absolute;top:0;bottom:0;background:var(--accent);border-radius:4px}
.vfill.vrange{background:#9A3412}
/* Comparison-type labels (comparison integrity). The text carries the
   meaning; color is redundant. All inks meet WCAG AA on white. */
.cmp-kind{display:inline-block;border:1.5px solid;border-radius:999px;
  padding:.15rem .6rem;font-size:.82rem;font-weight:700;margin:0 0 .4rem}
.cmp-kind-a{color:#0072B2;border-color:#0072B2}
.cmp-kind-b{color:#0F766E;border-color:#0F766E}
.cmp-kind-c{color:#9A3412;border-color:#9A3412}
.cmp-kind-d{color:#6D28D9;border-color:#6D28D9}
.cmp-kind-e{color:#B91C1C;border-color:#B91C1C}
.difflist{margin:.2rem 0 .5rem;padding-left:1.2rem;font-size:.82rem}
.difflist li{margin:.1rem 0;white-space:normal}
@media (max-width:600px){
  .vrow{grid-template-columns:1fr}
}
.scale{margin:.45rem 0 0;font-size:.86rem;color:var(--muted);line-height:1.55}
.scale strong{color:var(--fg)}
.docnav{margin:.6rem 0 0;font-size:.86rem;color:var(--muted);line-height:1.6}
.areas{margin:1rem 0 0}
.area-row{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center;margin:.4rem 0}
.areadoc{font-size:.84rem}
.emptystate{padding:1.4rem 1rem;color:var(--muted);text-align:center}
</style>
</head>
<body>
<header class="wrap">
  <h1>Benchmark explorer</h1>
  <p class="sub">Filter, inspect, and download the measured benchmark evidence
  for <code>local-ai-infrastructure</code>. Historical research data only —
  every row is a measured / derived / historically-documented / estimated record from the
  sanitized dataset; synthetic fixture output is separate and not shown here.</p>
  <p class="scale">__SCALE_STRIP__</p>
  __WS_PANEL__
</header>

<section class="overview" aria-labelledby="ov-title">
  <div class="wrap">
    <h2 id="ov-title">Research entry points</h2>
    <p class="note">Every row below is generated deterministically from the
    canonical sanitized dataset — measured, derived, and historically-documented
    research records across five campaign generations (DEC1–DEC8). The results
    table is the numeric source of truth; the preset visual bars are labeled
    relative comparisons of those same records, not new data. Background:
    <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/findings.md">findings</a> ·
    <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/methodology.md">methodology</a> ·
    <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/power-and-efficiency.md">power &amp; efficiency</a> ·
    <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/limitations.md">limitations</a>.</p>
    <p class="note"><strong>Does a second GPU help your workload?</strong> The
    Single-vs-dual and Power presets surface the recorded tradeoff: in the DEC5
    records, dual-peer configurations sped up cold prefill at ≥250K while
    single-stream decode did not improve at matched depths below 1M (at 1M the
    arms were near parity, struct favoring dual); the dual-vs-single power
    comparison (FlashNext ≈1.78× power for ≈1.82× throughput) is a DEC8 FC2
    within-family result, not a DEC5 one, and later DEC8 FlashNext dual records
    report decode gains under their own conditions and engine era. The DEC5 arms
    also moved expert-placement policy together with GPU count (findings.md F3:
    not a clean GPU-count experiment), and results are workload- and
    era-conditional. Nothing here is a hardware-purchase guarantee.</p>
    <p class="docnav"><strong>Documentation:</strong>
      <a href="https://github.com/thornetech/local-ai-infrastructure">repository</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/README.md">research index</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/methodology.md">methodology</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/hardware-reference.md">hardware &amp; software</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/data/schema.md">dataset &amp; schema</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/findings.md">findings</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/limitations.md">limitations</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/power-and-efficiency.md">power &amp; efficiency</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/tree/main/docs/performance/case-studies">case studies</a> ·
      <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/corrections.md">correction history</a>.</p>
    <nav class="areas" aria-labelledby="areas-title">
      <h2 id="areas-title">Research areas</h2>
      <p class="vmeta">Each area applies a deterministic filter state to the
      explorer below and links its published research category (opens on
      GitHub). The presets below add labeled visual comparisons for the main
      areas.</p>
      <div id="area-rows"></div>
    </nav>
    <div class="presets" role="group" aria-labelledby="ov-presets-label">
      <p class="vmeta" id="ov-presets-label">Presets — each sets the filter/search
      state deterministically and shows its visual comparisons (no randomness)</p>
      <div id="preset-buttons" class="preset-buttons"></div>
      <p id="preset-desc" class="note">Select a preset to configure the filters
      below, or filter manually.</p>
    </div>
  </div>
</section>

<div class="controls" role="search">
  <div class="field"><label for="f-campaign">Campaign</label>
    <select id="f-campaign"><option value="">All campaigns</option></select></div>
  <div class="field"><label for="f-vclass">Verification</label>
    <select id="f-vclass"><option value="">All classes</option></select></div>
  <div class="field"><label for="f-unit">Measurement type</label>
    <select id="f-unit"><option value="">All types</option></select></div>
  <div class="field"><label for="f-engine">Engine era</label>
    <select id="f-engine"><option value="">All eras</option></select></div>
  <div class="field"><label for="f-context">Context (coarse)</label>
    <select id="f-context"><option value="">All contexts</option></select></div>
  <div class="field"><label for="f-gpu">GPU configuration</label>
    <select id="f-gpu" title="Authoritative bucket: the measurement's own gpu_config where recorded (single / dual-peer / independent), else a conservative bucket from the evidence record's gpu_placement free-text. per-record / n-a / empty / ambiguous records are 'unspecified'; multi-configuration evidence does not over-claim; the workload text may describe a configuration more precisely (see the detail pane).">
      <option value="">All configurations</option>
      <option value="single">single</option>
      <option value="dual">dual</option>
      <option value="independent-instances">independent-instances</option>
      <option value="unspecified">unspecified</option>
    </select></div>
  <div class="field"><label for="f-concsem">Concurrency semantics</label>
    <select id="f-concsem"><option value="">All semantics</option></select></div>
  <div class="field"><label for="f-search">Search</label>
    <input type="search" id="f-search"
      placeholder="metric, workload, model, gpu, limitation, ref…"></div>
  <div class="field"><label for="f-power"></label>
    <button type="button" id="f-power" class="toggle" aria-pressed="false"
      title="Show only power (W) and energy (Wh, J/token) measurements">
      Power &amp; energy only</button></div>
  <div class="field"><label for="f-reset"></label>
    <button type="button" id="f-reset">Reset filters</button></div>
  <div class="field"><label for="f-csv"></label>
    <button type="button" id="f-csv">Download filtered CSV</button></div>
</div>

<p class="status" id="status" aria-live="polite"></p>

<section class="visuals" id="visuals" hidden aria-labelledby="visuals-title">
  <h2 id="visuals-title">Visual comparison (preset)</h2>
  <div id="visuals-body"></div>
</section>

<div class="comparebox" id="comparebox" hidden>
  <h2>Comparison</h2>
  <div id="compare-out"></div>
</div>

<div class="tablewrap">
  <table id="results" aria-label="Measured benchmark records — the numeric source of truth">
    <thead><tr>
      <th scope="col">cmp</th>
      <th scope="col">ID</th>
      <th scope="col">Campaign</th>
      <th scope="col">Metric</th>
      <th scope="col" class="num">Value</th>
      <th scope="col">Unit</th>
      <th scope="col">Context</th>
      <th scope="col">Workload</th>
      <th scope="col">Verification</th>
      <th scope="col">Detail</th>
    </tr></thead>
    <tbody id="tbody"></tbody>
  </table>
</div>

<div class="detail" id="detail" hidden>
  <h2 id="detail-title">Measurement detail</h2>
  <dl class="kv" id="detail-body"></dl>
  <p><button type="button" id="detail-close">Close</button></p>
</div>

<footer class="wrap">
  <p class="note"><strong>Provenance.</strong> Data is generated
  deterministically from <code>data/measurements.csv</code> and
  <code>data/evidence-index.csv</code> by
  <code>generate_explorer.py</code>; the quality gate byte-compares this file
  against a fresh regeneration. No benchmark value is hand-maintained here.</p>
  <p class="note"><strong>Comparison guard.</strong> Two rows can be compared
  only when they share the same metric, unit, and campaign; cross-campaign or
  cross-metric head-to-heads are refused with a reason. Valid pairs are typed
  before any percentage is shown: controlled configuration comparisons
  (configuration variables differ; every other checked condition matches),
  context-scaling comparisons (context differs), concurrency-scaling
  comparisons (offered concurrency differs — never an equivalent-workload
  pair), different-workload comparisons (not controlled), and confounded
  comparisons (multiple material conditions differ, or an essential condition
  is missing on one row) — with every material difference (context, offered
  concurrency, concurrency semantics, cache state, stat summary, sampling
  interval, GPU scope, GPU config, spec config, baseline, experiment,
  engine, campaign, quantization, model, hardware, samples, workload)
  listed before any delta. Percentage deltas are computed only for simple
  scalar values; range, compound, and non-numeric values are shown raw.
  This mirrors the dataset rule that campaign letters and eras must never be
  spliced.</p>
  <p class="note"><strong>Scope.</strong> Power/energy rows are GPU telemetry
  (never whole-system wall power); the 600 W figure elsewhere in the study is
  a configured limit, not consumption. See
  <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/power-and-efficiency.md">power-and-efficiency.md</a>.</p>
  <p class="note"><strong>Hosting.</strong> This is a static, self-contained
  page (no backend, no tracking, no analytics, no remote scripts). It is
  published via GitHub Pages from the main branch by
  <code>.github/workflows/pages.yml</code> (allowlisted single-file
  artifact, inspected before publishing; validation-gated):
  <a href="https://thornetech.github.io/local-ai-infrastructure/">thornetech.github.io/local-ai-infrastructure</a>.
  It can equally be opened directly from an extracted archive or served
  locally — the data is embedded, so offline use is unaffected.</p>
</footer>

<script type="application/json" id="explorer-data">__EXPLORER_DATA__</script>
<script>
"use strict";
(function(){
  var DATA = JSON.parse(document.getElementById("explorer-data").textContent);
  var ROWS = DATA.measurements;

  // --- presentation-layer bucketing (raw values are always displayed) ----
  function unitFamily(u){
    u=(u||"").trim();
    if(u==="tok/s")return "Throughput (tok/s)";
    if(u==="s"||u==="ms")return "Time / latency";
    if(u==="W")return "Power (W)";
    if(u==="Wh"||u==="J/token")return "Energy";
    if(u==="%"||u==="x")return "Delta / ratio";
    if(u==="GB/s")return "Bandwidth (GB/s)";
    if(u==="MiB"||u==="GiB"||u==="GB"||u==="B"||u==="B/token")return "Memory / size";
    return "Reliability / count";
  }
  function engineEra(v){
    v=(v||"").trim();
    var m=v.match(/(\d+)\.(\d+)\.(\d+)/);
    if(m)return m[1]+"."+m[2]+"."+m[3];
    if(/server-mode|stamps not recorded|service era|per-config|n\/a/i.test(v))return "unrecorded";
    return "other";
  }
  function contextBucket(c){
    c=(c||"").trim();
    if(c==="")return "(unspecified)";
    if(/\.\.|\/|-\d|\d-/.test(c))return "mixed / range";
    if(/mixed|window|stream|ladder/i.test(c))return "mixed / window";
    if(/^short/i.test(c))return "short";
    if(/1000000|1048576/.test(c))return "1M";
    if(/500000/.test(c))return "500K";
    if(/250000/.test(c))return "250K";
    if(/262144/.test(c))return "256K";
    if(/131072|128000/.test(c))return "128K";
    if(/32768/.test(c))return "32K";
    return "other";
  }
  function vclassBadge(c){
    var cls={"MEASURED":"b-measured","DERIVED":"b-derived",
      "HISTORICALLY DOCUMENTED":"b-hist","ESTIMATED":"b-est"}[c]||"b-derived";
    var label={"MEASURED":"Measured","DERIVED":"Derived",
      "HISTORICALLY DOCUMENTED":"Historical","ESTIMATED":"Estimated"}[c]||c;
    return '<span class="badge '+cls+'">'+label+"</span>";
  }
  function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(ch){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[ch];});}

  // --- EXT-H2: range-aware value formatting (exact strings; no midpoint) --
  function fmtValue(r){
    var v=String(r.value==null?"":r.value).trim();
    var mn=String(r.value_min==null?"":r.value_min).trim();
    var mx=String(r.value_max==null?"":r.value_max).trim();
    if(v!=="")return v;
    if(mn!==""&&mx!=="")return mn+"–"+mx;
    if(mn!=="")return "≥"+mn;
    if(mx!=="")return "≤"+mx;
    return "";
  }
  function fmtValueUnit(r){
    var s=fmtValue(r);
    if(s==="")return "";
    var u=String(r.unit==null?"":r.unit).trim();
    return u===""?s:s+" "+u;
  }
  function isRangeRow(r){
    return String(r.value==null?"":r.value).trim()===""&&
      (String(r.value_min==null?"":r.value_min).trim()!==""||
       String(r.value_max==null?"":r.value_max).trim()!=="");
  }
  // --- comparison guard: only simple scalar values may feed a % delta -----
  function isScalar(v){
    return /^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/.test(String(v==null?"":v).trim());
  }
  function ratioable(r){
    return String(r.value==null?"":r.value).trim()!==""&&isScalar(r.value)&&
      String(r.value_min==null?"":r.value_min).trim()===""&&
      String(r.value_max==null?"":r.value_max).trim()==="";
  }
  // --- GPU-configuration bucket (authoritative measurement-level config,
  // conservative evidence-level fallback) ----------------------------------
  // 6J.1 reconciliation: the measurement's own gpu_config is authoritative
  // wherever it is recorded (the 261 dual-peer rows sitting under
  // single-text evidence records were verified against the retained
  // sources; the four evidence descriptions were corrected to
  // multi-configuration text). Records without a measurement-level config
  // (baseline era) fall back to the evidence gpu_placement text, per the
  // schema convention. per-record / n-a / empty / ambiguous text buckets as
  // "unspecified"; text mentioning both single and dual/peer does not
  // over-claim.
  function gpuConfig(r){
    var m=String(r.gpu_config==null?"":r.gpu_config).trim().toLowerCase();
    if(m==="dual-peer"||m==="dual")return "dual";
    if(m.indexOf("layer-split")!==-1)return "dual"; // dual-GPU family; the raw recorded value keeps the split distinction
    if(m==="single")return "single";
    if(m.indexOf("independent")!==-1)return "independent-instances";
    var g=String(r.gpu_placement==null?"":r.gpu_placement).trim();
    var gl=g.toLowerCase();
    if(gl===""||gl==="n/a"||gl==="per-record"||
       gl.indexOf("not recorded")!==-1||gl.indexOf("unknown")!==-1)return "unspecified";
    if(gl.indexOf("independent")!==-1)return "independent-instances";
    var hasDual=/\bdual\b|\bpeer\b/.test(gl);
    var hasSingle=/\bsingle\b/.test(gl);
    if(hasDual&&hasSingle)return "unspecified";
    if(hasDual)return "dual";
    if(hasSingle)return "single";
    return "unspecified";
  }
  function gpuConfigSource(r){
    var m=String(r.gpu_config==null?"":r.gpu_config).trim();
    if(m===""||m.toLowerCase()==="n-a")return "evidence gpu_placement fallback";
    return "measurement gpu_config";
  }
  // --- workload family for comparison typing ------------------------------
  // Conservative normalization: strips parenthetical configuration suffixes,
  // config/candidate labels, spec-width/strategy tokens, bare context depths,
  // and filler words. Callers check metric/unit/campaign equality FIRST, so
  // this never merges across those. Raw workload strings are always shown.
  function workloadFamily(w){
    var s=String(w==null?"":w).toLowerCase();
    s=s.replace(/\([^)]*\)/g," ");
    s=s.replace(/\bshort-context\b/g," ");
    s=s.replace(/\bconfig\s+[a-z0-9.]+\b/g," ");
    s=s.replace(/\bcandidate\s+[a-z0-9]+\b/g," ");
    s=s.replace(/\bw[12]\b/g," ");
    s=s.replace(/\bspec\s+width\s+\d+\b/g," ");
    s=s.replace(/\b(dflash2|mtp|spec-\d+|plain)\b/g," ");
    s=s.replace(/\b\d+(\.\d+)?\s*(k|m)\b/g," ");
    s=s.replace(/\b\d+-token\b/g," ");
    s=s.replace(/\b(short|mixed|stream|window|ladder)\b/g," ");
    s=s.replace(/\b(at|in|on|of|for|with)\b/g," ");
    s=s.replace(/[,;:]+/g," ");
    s=s.replace(/\s+/g," ").trim();
    return s;
  }

  // --- populate filter options -------------------------------------------
  function fill(id,values){
    var sel=document.getElementById(id);
    values.forEach(function(v){
      var o=document.createElement("option");o.value=v;o.textContent=v;sel.appendChild(o);});
  }
  function uniq(arr){return Array.from(new Set(arr)).sort();}
  fill("f-campaign",uniq(ROWS.map(function(r){return r.campaign;})));
  fill("f-vclass",uniq(ROWS.map(function(r){return r.verification_class;})));
  fill("f-unit",uniq(ROWS.map(function(r){return unitFamily(r.unit);})));
  fill("f-engine",uniq(ROWS.map(function(r){return engineEra(r.engine_version);})));
  fill("f-context",uniq(ROWS.map(function(r){return contextBucket(r.context_length);})));
  fill("f-concsem",uniq(ROWS.map(function(r){return String(r.concurrency_semantics==null?"":r.concurrency_semantics).trim();}).filter(function(v){return v!=="";})));

  var els={
    campaign:document.getElementById("f-campaign"),
    vclass:document.getElementById("f-vclass"),
    unit:document.getElementById("f-unit"),
    engine:document.getElementById("f-engine"),
    context:document.getElementById("f-context"),
    gpu:document.getElementById("f-gpu"),
    concsem:document.getElementById("f-concsem"),
    search:document.getElementById("f-search"),
    power:document.getElementById("f-power"),
    tbody:document.getElementById("tbody"),
    status:document.getElementById("status")
  };
  var powerOn=false;
  var activePreset=null; // id of the active preset button (null = manual)
  var selected=[]; // measurement_ids chosen for comparison (max 2)
  var lastDetailTrigger=null; // row button that opened the detail pane (focus return)

  function filtered(){
    var q=els.search.value.trim().toLowerCase();
    return ROWS.filter(function(r){
      if(els.campaign.value&&r.campaign!==els.campaign.value)return false;
      if(els.vclass.value&&r.verification_class!==els.vclass.value)return false;
      if(els.unit.value&&unitFamily(r.unit)!==els.unit.value)return false;
      if(els.engine.value&&engineEra(r.engine_version)!==els.engine.value)return false;
      if(els.context.value&&contextBucket(r.context_length)!==els.context.value)return false;
      if(els.gpu.value&&gpuConfig(r)!==els.gpu.value)return false;
      if(els.concsem.value&&String(r.concurrency_semantics==null?"":r.concurrency_semantics).trim()!==els.concsem.value)return false;
      if(powerOn){
        var fam=unitFamily(r.unit);
        if(fam!=="Power (W)"&&fam!=="Energy")return false;
      }
      if(q){
        // Search also matches measurement_id and evidence_id (plus context).
        var hay=(r.measurement_id+" "+r.evidence_id+" "+r.metric+" "+r.workload+" "+
          r.model+" "+r.quantization+" "+r.engine_version+" "+r.baseline+" "+
          r.source_ref+" "+r.gpu_config+" "+r.gpu_placement+" "+gpuConfig(r)+" "+
          r.evidence_purpose+" "+r.campaign+" "+r.unit+" "+r.context_length+" "+
          r.limitations).toLowerCase();
        if(hay.indexOf(q)===-1)return false;
      }
      return true;
    });
  }

  function render(){
    var rows=filtered();
    if(rows.length===0){
      els.tbody.innerHTML='<tr><td colspan="10" class="emptystate">No measurements '+
        'match the current filters — adjust the filters or press Reset filters. '+
        'All '+ROWS.length+' rows remain in the dataset beneath any filter '+
        'combination.</td></tr>';
      els.status.innerHTML="<strong>0</strong> of "+ROWS.length+
        " measurements shown"+(powerOn?" (power &amp; energy filter on)":"")+
        (activePreset?(" (preset: "+esc(presetLabel(activePreset))+")"):"")+
        (activeArea?(" (area: "+esc(areaLabel(activeArea))+")"):"");
      return;
    }
    var html=rows.map(function(r){
      var checked=selected.indexOf(r.measurement_id)!==-1;
      return "<tr>"+
        '<td><input type="checkbox" class="cmp" data-id="'+esc(r.measurement_id)+'"'+
          (checked?" checked":"")+' aria-label="select '+esc(r.measurement_id)+' for comparison"></td>'+
        "<td>"+esc(r.measurement_id)+"</td>"+
        "<td>"+esc(r.campaign)+"</td>"+
        "<td>"+esc(r.metric)+"</td>"+
        '<td class="num"'+(isRangeRow(r)?' title="recorded as a min–max range; no single value"':"")+">"+esc(fmtValue(r))+"</td>"+
        "<td>"+esc(r.unit)+"</td>"+
        "<td>"+esc(r.context_length)+"</td>"+
        "<td>"+esc(r.workload)+"</td>"+
        "<td>"+vclassBadge(r.verification_class)+"</td>"+
        '<td><button type="button" class="rowbtn" data-id="'+esc(r.measurement_id)+'">view</button></td>'+
      "</tr>";
    }).join("");
    els.tbody.innerHTML=html;
    els.status.innerHTML="<strong>"+rows.length+"</strong> of "+ROWS.length+
      " measurements shown"+(powerOn?" (power &amp; energy filter on)":"")+
      (activePreset?(" (preset: "+esc(presetLabel(activePreset))+")"):"")+
      (activeArea?(" (area: "+esc(areaLabel(activeArea))+")"):"")+
      (selected.length?" · "+selected.length+" selected for comparison":"");
  }

  function showDetail(id){
    var r=ROWS.find(function(x){return x.measurement_id===id;});
    if(!r)return;
    document.getElementById("detail-title").textContent=
      "Measurement "+r.measurement_id+" — "+r.metric;
    var body=document.getElementById("detail-body");
    var fields=[
      ["Campaign",r.campaign],["Metric",r.metric],
      ["Value",fmtValueUnit(r)],
      ["Unit",r.unit],["Context",r.context_length],["Workload",r.workload],
      ["Model",r.model],["Quantization",r.quantization],
      ["Engine",r.engine_version],
      ["GPU classification",gpuConfig(r)+" — "+gpuConfigSource(r)],
      ["GPU placement",r.gpu_placement],
      ["Baseline",r.baseline],["Samples",r.sample_count],
      ["Verification",r.verification_class+" / "+r.verification_level],
      ["Evidence class",r.evidence_vclass],["Evidence purpose",r.evidence_purpose],
      ["Date",r.measurement_date],["Evidence ID",r.evidence_id],
      ["Source ref",r.source_ref],["Limitations",r.limitations],
      ["Derivation",r.derivation]
    ];
    if(String(r.value_min==null?"":r.value_min).trim()!==""||
       String(r.value_max==null?"":r.value_max).trim()!==""){
      fields.splice(3,0,["Recorded bounds",
        "min "+(String(r.value_min==null?"":r.value_min).trim()||"—")+
        " / max "+(String(r.value_max==null?"":r.value_max).trim()||"—")+
        (isRangeRow(r)?" — no single value recorded; the range is shown, never a midpoint":"")]);
    }
    // Phase 6J structured fields — surfaced only when present (never on
    // pre-6J rows, so the detail pane is not cluttered with empty fields).
    var sixj=[["Data class",r.data_class],["GPU config",r.gpu_config],
      ["GPU scope",r.gpu_scope],["Concurrency",r.concurrency],
      ["Concurrency semantics",r.concurrency_semantics],
      ["Spec config",r.spec_config],["Cache state",r.cache_state],
      ["Stat summary",r.stat_summary],["Variability (sd)",r.variability_sd],
      ["Comparison class",r.comparison_class],
      ["Sampling interval (s)",r.sampling_interval_s],
      ["Telemetry ref",r.telemetry_ref],["Experiment ID",r.experiment_id]];
    sixj.forEach(function(f){
      if(String(f[1]==null?"":f[1]).trim()!=="") fields.push(f);
    });
    body.innerHTML=fields.map(function(f){
      return "<dt>"+esc(f[0])+"</dt><dd>"+(f[0]==="Source ref"||f[0]==="Limitations"||f[0]==="Derivation"||f[0]==="Workload"?
        '<span class="ref">'+esc(f[1])+"</span>":esc(f[1]))+"</dd>";
    }).join("");
    if(unitFamily(r.unit)==="Power (W)"||unitFamily(r.unit)==="Energy"){
      body.innerHTML+='<dt>Scope</dt><dd><span class="scope">GPU telemetry — never whole-system wall power; the configured 600 W limit is not consumption.</span></dd>';
    }
    document.getElementById("detail").hidden=false;
    document.getElementById("detail-close").focus();
  }

  function num(v){var n=parseFloat(String(v).replace(/[^0-9.\-eE+]/g,""));return isFinite(n)?n:NaN;}
  function doCompare(){
    var out=document.getElementById("compare-out");
    var box=document.getElementById("comparebox");
    if(selected.length!==2){box.hidden=false;
      out.innerHTML='<p class="scope">Select exactly two measurements to compare (currently '+selected.length+").</p>";
      return;}
    var a=ROWS.find(function(x){return x.measurement_id===selected[0];});
    var b=ROWS.find(function(x){return x.measurement_id===selected[1];});
    box.hidden=false;
    function refuse(reason){out.innerHTML='<p class="scope">Comparison refused: '+esc(reason)+"</p>";}
    // Guard: incompatible pairs are refused before typing (existing behavior preserved).
    if(a.unit!==b.unit)return refuse("different units ("+a.unit+" vs "+b.unit+").");
    if(a.campaign!==b.campaign)return refuse("different campaigns ("+a.campaign+" vs "+b.campaign+") — cross-campaign comparisons are invalid.");
    if(a.metric!==b.metric)return refuse("different metrics ("+a.metric+" vs "+b.metric+").");
    // --- Material conditions (6J.1 F-2): normalized, classified BEFORE any
    // percentage delta. Semantic fields treat empty and n-a alike; every
    // other field compares verbatim — an empty-vs-recorded difference IS a
    // difference (a missing essential condition never implies controlled
    // equivalence).
    function cval(r,f,sem){
      var v=String(r[f]==null?"":r[f]).trim();
      if(sem&&(v===""||v.toLowerCase()==="n/a"))return "n-a";
      return v;
    }
    var axes=[["Context","context_length",false],
      ["Offered concurrency","concurrency",false]];
    var essential=[["Concurrency semantics","concurrency_semantics",true],
      ["Cache state","cache_state",true],["Stat summary","stat_summary",false],
      ["Sampling interval (s)","sampling_interval_s",false],
      ["GPU scope","gpu_scope",true]];
    var configVars=[["GPU config","gpu_config",false],
      ["Spec config","spec_config",false],["Baseline","baseline",false],
      ["Experiment","experiment_id",false],["Engine","engine_version",false],
      ["Quantization","quantization",false],["Model","model",false],
      ["Hardware","hardware",false],["Samples","sample_count",false]];
    function diffsFor(list){
      var out=[];
      list.forEach(function(f){
        var x=cval(a,f[1],f[2]),y=cval(b,f[1],f[2]);
        if(x!==y)out.push([f[0],x,y]);
      });
      return out;
    }
    var axisDiffs=diffsFor(axes);
    var essDiffs=diffsFor(essential);
    var cfgDiffs=diffsFor(configVars);
    // Material configuration variables (6J.2 F-2): a change here that
    // co-varies with a scaling axis defeats isolation of the axis effect
    // -> Confounded, with the changing conditions identified explicitly.
    // Provenance/identifier fields (experiment_id, baseline) stay in the
    // transparency listing but never trigger confounded classification.
    var MATERIAL_CFG=["gpu_config","spec_config","engine_version",
      "quantization","model","hardware","sample_count"];
    var matDiffs=[];
    configVars.forEach(function(f){
      if(MATERIAL_CFG.indexOf(f[1])<0)return;
      var x=cval(a,f[1],f[2]),y=cval(b,f[1],f[2]);
      if(x!==y)matDiffs.push([f[0],x,y]);
    });
    var famSame=workloadFamily(a.workload)===workloadFamily(b.workload);
    var ctxDiffers=axisDiffs.some(function(d){return d[0]==="Context";});
    var concDiffers=axisDiffs.some(function(d){return d[0]==="Offered concurrency";});
    var covary=(ctxDiffers||concDiffers)&&matDiffs.length>0;
    var kindLabel,kindCls,kindNote;
    if(!famSame){
      kindLabel="Different-workload comparison — NOT a controlled comparison";
      kindCls="cmp-kind cmp-kind-c";
      kindNote="The workload descriptions differ (both shown below); read any delta as indicative only, not as a controlled comparison."+(ctxDiffers||concDiffers?" Context/concurrency also differ — see the conditions list.":"");
    }else if(essDiffs.length>0||(ctxDiffers&&concDiffers)||covary){
      kindLabel="Confounded comparison — multiple material conditions differ";
      kindCls="cmp-kind cmp-kind-e";
      kindNote="More than one material condition differs (or an essential condition is missing on one row) — no single variable is isolated; read the delta as indicative only, not as a controlled comparison."+(covary?" The scaling axis co-varies with material configuration changes — "+matDiffs.map(function(d){return d[0]+': "'+(d[1]===""?"(unspecified)":d[1])+'" vs "'+(d[2]===""?"(unspecified)":d[2])+'"';}).join("; ")+" — so the change cannot be attributed to the axis alone.":"");
    }else if(concDiffers){
      kindLabel="Concurrency-scaling comparison — offered concurrency differs";
      kindCls="cmp-kind cmp-kind-d";
      kindNote="Same metric, unit, campaign, context, workload family, and every material configuration variable (GPU config, spec config, engine, quantization, model, hardware, samples); offered concurrency differs ("+(String(a.concurrency==null?"":a.concurrency).trim()||"(unspecified)")+" vs "+(String(b.concurrency==null?"":b.concurrency).trim()||"(unspecified)")+") — a LOAD-CHANGE comparison, never an equivalent-workload pair. Concurrency semantics: \""+(cval(a,"concurrency_semantics",true))+"\" vs \""+(cval(b,"concurrency_semantics",true))+"\".";
    }else if(ctxDiffers){
      kindLabel="Context-scaling comparison — context differs";
      kindCls="cmp-kind cmp-kind-b";
      kindNote="Same metric, unit, campaign, workload family, offered concurrency, and every material configuration variable (GPU config, spec config, engine, quantization, model, hardware, samples); context depths differ — a valid scaling comparison. Context values: "+(a.context_length||"(unspecified)")+" vs "+(b.context_length||"(unspecified)")+". Offered concurrency matches on both rows.";
    }else{
      kindLabel="Controlled configuration comparison — configuration is the intended variable";
      kindCls="cmp-kind cmp-kind-a";
      kindNote="Same metric, unit, campaign, context, offered concurrency, workload family, and every essential condition (semantics, cache state, stat summary, sampling interval, GPU scope). Differences listed below are configuration variables — the intended comparison variable.";
      if(cfgDiffs.length===0){
        kindNote+=" No checked condition differs — verify the two rows are distinct measurements before reading a delta.";
      }
    }
    // Material conditions that differ — listed BEFORE any percentage delta:
    // axes first, then essential conditions, then configuration variables,
    // then the raw workload strings.
    var diffs=[];
    function pushDiffs(list){
      list.forEach(function(d){
        diffs.push("<li>"+esc(d[0])+': "'+esc(d[1]===""?"(unspecified)":d[1])+
          '" vs "'+esc(d[2]===""?"(unspecified)":d[2])+'"</li>');});
    }
    pushDiffs(axisDiffs);
    pushDiffs(essDiffs);
    pushDiffs(cfgDiffs);
    if(String(a.workload==null?"":a.workload)!==String(b.workload==null?"":b.workload)){
      diffs.push("<li>Workload: \""+esc(a.workload)+"\" vs \""+esc(b.workload)+"\"</li>");
    }
    var diffHtml=diffs.length?
      '<p class="vmeta"><strong>Conditions that differ between the two rows</strong> (every material difference, listed before any delta — axes, essential conditions, then configuration variables; for a controlled configuration pair the configuration variables are the intended comparison, for scaling pairs the axis is the intended variable, and for confounded / different-workload pairs the comparison is NOT single-variable):</p><ul class="difflist">'+diffs.join("")+"</ul>":
      '<p class="vmeta">None of the checked conditions (context, offered concurrency, concurrency semantics, cache state, stat summary, sampling interval, GPU scope, GPU config, spec config, baseline, experiment, engine, quantization, model, hardware, samples, workload) differ.</p>';
    // Delta only for simple scalar values; range/compound/non-numeric → raw.
    function rawLine(r){
      return esc(r.measurement_id)+": "+esc(fmtValueUnit(r))+(isRangeRow(r)?" (min–max range)":"")+
        " · evidence "+esc(r.evidence_id);
    }
    var deltaHtml;
    if(ratioable(a)&&ratioable(b)){
      var na=num(a.value),nb=num(b.value);
      if(nb!==0){
        var d=na-nb,p=d/nb*100;
        deltaHtml="<p>"+esc(a.measurement_id)+" "+esc(fmtValue(a))+" vs "+esc(b.measurement_id)+" "+esc(fmtValue(b))+
          " "+esc(a.unit)+" — delta "+(d>=0?"+":"")+d.toFixed(2)+" ("+(p>=0?"+":"")+p.toFixed(1)+
          "%), "+esc(a.measurement_id)+" relative to "+esc(b.measurement_id)+".</p>";
      }else{
        deltaHtml='<p class="scope">No percentage computed — the baseline value is zero.</p><p class="ref">'+rawLine(a)+"<br>"+rawLine(b)+"</p>";
      }
    }else{
      deltaHtml='<p class="scope">No percentage computed — at least one value is a range, compound, or non-numeric. Raw values instead:</p><p class="ref">'+rawLine(a)+"<br>"+rawLine(b)+"</p>";
    }
    // Source references and limitations preserved for both rows.
    function refLine(r){
      return "<strong>"+esc(r.measurement_id)+"</strong>: "+esc(r.workload)+
        " · context "+esc(r.context_length||"(unspecified)")+
        " · evidence <strong>"+esc(r.evidence_id)+"</strong> · source: "+esc(r.source_ref)+
        (r.limitations?"; limitations: "+esc(r.limitations):"");
    }
    out.innerHTML='<p><span class="'+kindCls+'">'+esc(kindLabel)+"</span></p>"+
      '<p class="vmeta">'+esc(kindNote)+"</p>"+
      diffHtml+deltaHtml+
      '<p class="ref">'+refLine(a)+"<br>"+refLine(b)+"</p>";
  }


  // --- §4 presets: deterministic filter/search state + visual comparisons --
  // Key-pair groups are selected by deterministic predicates over the
  // embedded rows; every bar renders the exact recorded value(s) with unit
  // and evidence reference. No randomness; no hand-maintained benchmark
  // numbers. The results table remains the numeric source of truth.
  var PRESETS=[
    {id:"single-dual",label:"Single GPU vs dual GPU",
     desc:"DEC5 fixture-decode records: at short context the single-GPU int8 arm out-decoded both dual arms on all three fixtures, and at 1M the arms were near parity with mixed direction (findings.md F3 — topology and expert-placement policy moved together, so this is not a clean GPU-count experiment). The dual-vs-single power comparison (≈1.78× power for ≈1.82× throughput) is a DEC8 FC2 within-family result (see Power preset), not a DEC5 one. Workload- and era-conditional — not a hardware-purchase guarantee.",
     state:{campaign:"DEC5-QWEN4",unit:"Throughput (tok/s)",search:"fixture decode"},
     visuals:[
       {title:"conv decode, short context — three recorded configurations",
        note:"single-stream fixture decode; exact tok/s per configuration",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.unit==="tok/s"&&r.metric==="decode_tps_conv"&&r.context_length==="short"&&r.workload.indexOf("fixture decode")!==-1;}},
       {title:"struct decode, short context — three recorded configurations",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.unit==="tok/s"&&r.metric==="decode_tps_struct"&&r.context_length==="short"&&r.workload.indexOf("fixture decode")!==-1;}},
       {title:"prose decode, short context — three recorded configurations",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.unit==="tok/s"&&r.metric==="decode_tps_prose"&&r.context_length==="short"&&r.workload.indexOf("fixture decode")!==-1;}}
     ]},
    {id:"power",label:"Power consumption (watts)",
     desc:"Every recorded GPU-power row in unit W: scalar average/busy figures across DEC5/DEC8 plus the DEC5 single-GPU 1M min–max range (rendered as a range bar, never as a single value). GPU-telemetry scope — never whole-system wall power; the configured 600 W limit is not consumption.",
     state:{unit:"Power (W)"},
     visuals:[
       {title:"Recorded GPU power rows (unit W) — scalars and one min–max range",
        note:"GPU telemetry only; not whole-system wall power",
        match:function(r){return r.unit==="W";}}
     ]},
    {id:"context-scaling",label:"Context scaling",
     desc:"The DEC5 single-int8 context ladder: conv/struct/prose fixture decode from short through 32K, 250K, 500K to 1M. Selecting two rows of the same fixture at different contexts labels the comparison a context-scaling comparison (context differs).",
     state:{campaign:"DEC5-QWEN4",unit:"Throughput (tok/s)",search:"single-int8"},
     visuals:[
       {title:"conv decode — single-int8 ladder across contexts",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.metric==="decode_tps_conv"&&r.unit==="tok/s"&&r.workload.indexOf("single-int8")!==-1;}},
       {title:"struct decode — single-int8 ladder across contexts",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.metric==="decode_tps_struct"&&r.unit==="tok/s"&&r.workload.indexOf("single-int8")!==-1;}},
       {title:"prose decode — single-int8 ladder across contexts",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.metric==="decode_tps_prose"&&r.unit==="tok/s"&&r.workload.indexOf("single-int8")!==-1;}}
     ]},
    {id:"prefill-decode",label:"Prefill vs decode",
     desc:"DEC5 cold-prefill records (seconds; lower is better): dual-peer prefill ran 1.5–1.82× single at ≥250K per findings.md F3, while decode — the complementary phase (decode_tps_* metrics, Single-vs-dual preset) did not improve at matched depths below 1M in DEC5 (at 1M near parity, struct favoring dual). The two phases behave differently; neither figure transfers to the other.",
     state:{campaign:"DEC5-QWEN4",search:"cold prefill"},
     visuals:[
       {title:"Cold prefill seconds — single-int8 (lower is better)",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.metric==="prefill_seconds"&&r.workload.indexOf("single-int8")!==-1;}},
       {title:"Cold prefill seconds — dual-int8 (lower is better)",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.metric==="prefill_seconds"&&r.workload.indexOf("dual-int8")!==-1;}}
     ]},
    {id:"spec-decode",label:"Speculative decoding",
     desc:"Speculative-decoding records: DFlash2 spec-8 vs plain struct decode (DEC5 at 262144) and DEC4 spec-width probes. The dedicated speedup row (unit x) records the struct speedup; its acceptance instrumentation is engine-reported, not externally validated (findings.md F2).",
     state:{search:"spec"},
     visuals:[
       {title:"struct decode at 262144 — DFlash2 spec-8 vs plain (DEC5)",
        match:function(r){return r.campaign==="DEC5-QWEN4"&&r.metric==="decode_tps_struct"&&r.context_length==="262144"&&/spec-8|plain \(no spec\)/.test(r.workload);}},
       {title:"cold probe decode at 262144 — spec width 2 vs width 8 (DEC4)",
        match:function(r){return r.campaign==="DEC4-FLASHNEXT"&&r.metric==="decode_tps_conv"&&/spec width/.test(r.workload);}}
     ]},
    {id:"quantization",label:"Quantization",
     desc:"KV-precision records: the int8-vs-fp16 KV allocation pairs are controlled comparisons (same metric, campaign, context, and workload — findings.md F5), plus the fp16-KV decode/prefill variants and the calibrated-vs-DQ8 pack comparison. MXFP8-vs-NVFP4 delta rows (DEC8) are one search away ('mxfp8').",
     state:{search:"kv"},
     visuals:[
       {title:"KV bytes per token at full context — int8 vs fp16 (controlled pair)",
        match:function(r){return r.metric==="kv_bytes_per_token";}},
       {title:"KV bytes per slot — int8 vs fp16 (controlled pair)",
        match:function(r){return r.metric==="kv_slot_bytes_per_slot";}}
     ]},
    {id:"prod-reliability",label:"Production reliability",
     desc:"Score, task-count, and capacity records from the reliability/production-gate measurements: retrieval correctness, eval cells, identity checks, useful-tasks-per-hour, the Phase-1 tool-reliability score, and grid validity cells. Historical research records — not a production-service guarantee.",
     state:{unit:"Reliability / count"},
     visuals:[]}
  ];

  // --- §4b research areas (Phase 6L): deterministic filter states + links
  // to the published research categories. Areas configure the same filters
  // as presets (no new data paths); docs links open the category pages.
  var GH_CAT="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/categories/";
  var AREAS=[
    {id:"single-dual",label:"Single vs dual RTX 5090",
     state:{campaign:"DEC5-QWEN4",unit:"Throughput (tok/s)",search:"fixture decode"},
     docs:[["04 · single vs dual GPU","04-single-vs-dual-gpu.md"],["14 · P2P & PCIe","14-p2p-and-pcie.md"]]},
    {id:"independent",label:"Independent GPU instances",
     state:{gpu:"independent-instances"},
     docs:[["04 · single vs dual GPU","04-single-vs-dual-gpu.md"]]},
    {id:"decode-prefill",label:"Decode & prefill performance",
     state:{unit:"Throughput (tok/s)"},
     docs:[["02 · decode","02-decode-throughput.md"],["03 · prefill","03-prefill-throughput.md"]]},
    {id:"context",label:"Context scaling to 1M tokens",
     state:{campaign:"DEC5-QWEN4",unit:"Throughput (tok/s)",search:"single-int8"},
     docs:[["05 · context scaling","05-context-length-scaling.md"]]},
    {id:"engine-packs",label:"Engine & model-pack comparisons",
     state:{campaign:"DEC7-ENGINE-PACK"},
     docs:[["01 · engine comparisons","01-model-engine-comparisons.md"],["12 · upgrade regressions","12-engine-upgrade-regressions.md"]]},
    {id:"quantization",label:"Quantization",
     state:{search:"kv"},
     docs:[["06 · quantization","06-quantization.md"]]},
    {id:"spec",label:"Speculative decoding",
     state:{search:"spec"},
     docs:[["07 · speculative decoding","07-speculative-decoding.md"]]},
    {id:"concurrent",label:"Concurrent serving",
     state:{concsem:"offered-slots"},
     docs:[["08 · concurrent serving","08-concurrent-serving.md"]]},
    {id:"power",label:"GPU power (watts)",
     state:{unit:"Power (W)",power:true},
     docs:[["09 · GPU power","09-gpu-power-consumption.md"]]},
    {id:"reliability",label:"Counts, reliability & acceptance records",
     state:{unit:"Reliability / count"},
     docs:[["11 · quality & reliability","11-quality-and-reliability.md"]]},
    {id:"negative",label:"Variance-flagged probes",
     state:{search:"variance-flagged"},
     docs:[["15 · negative & inconclusive","15-negative-inconclusive.md"]]}
  ];
  var activeArea=null;
  function areaById(id){var f=null;AREAS.forEach(function(a){if(a.id===id)f=a;});return f;}
  function areaLabel(id){var a=areaById(id);return a?a.label:id;}
  function syncAreaButtons(){
    var host=document.getElementById("area-rows");
    if(!host)return;
    Array.prototype.forEach.call(host.querySelectorAll("button[data-area]"),function(b){
      b.setAttribute("aria-pressed",b.getAttribute("data-area")===activeArea?"true":"false");});
  }
  function applyArea(id){
    var a=areaById(id);
    if(!a)return;
    activeArea=id;
    clearPreset();
    var s=a.state||{};
    els.campaign.value=s.campaign||"";
    els.vclass.value=s.vclass||"";
    els.unit.value=s.unit||"";
    els.engine.value=s.engine||"";
    els.context.value=s.context||"";
    els.gpu.value=s.gpu||"";
    els.concsem.value=s.concsem||"";
    els.search.value=s.search||"";
    powerOn=!!s.power;
    els.power.setAttribute("aria-pressed",powerOn?"true":"false");
    selected=[];
    document.getElementById("comparebox").hidden=true;
    document.getElementById("detail").hidden=true;
    syncAreaButtons();
    render();
  }
  function presetById(id){
    var f=null;PRESETS.forEach(function(p){if(p.id===id)f=p;});return f;
  }
  function presetLabel(id){var p=presetById(id);return p?p.label:id;}
  function syncPresetButtons(){
    var host=document.getElementById("preset-buttons");
    Array.prototype.forEach.call(host.children,function(b){
      b.setAttribute("aria-pressed",
        b.getAttribute("data-preset")===activePreset?"true":"false");});
    var p=presetById(activePreset);
    document.getElementById("preset-desc").textContent=p?
      ("Preset — "+p.label+": "+p.desc):
      "Select a preset to configure the filters below, or filter manually.";
  }
  function clearPreset(){
    activePreset=null;
    document.getElementById("visuals").hidden=true;
    document.getElementById("visuals-body").innerHTML="";
    syncPresetButtons();
  }
  function matchRows(pred){
    return ROWS.filter(pred).sort(function(x,y){
      return x.measurement_id<y.measurement_id?-1:(x.measurement_id>y.measurement_id?1:0);});
  }
  function renderVisuals(p){
    var body=document.getElementById("visuals-body");
    var html=(p.visuals||[]).map(renderGroup).filter(function(s){return s!=="";}).join("");
    if(html===""){
      html='<p class="vmeta">No two rows in this view share a metric, so no bar comparison is drawn; the results table below remains the numeric source of truth.</p>';
    }
    body.innerHTML=html;
    document.getElementById("visuals").hidden=false;
  }
  function renderGroup(g){
    var rows=matchRows(g.match);
    if(rows.length<2)return "";
    var unit=rows[0].unit;
    var sameUnit=rows.every(function(r){return r.unit===unit;});
    var tops=rows.map(function(r){
      var v=String(r.value==null?"":r.value).trim();
      if(v!=="")return num(v);
      var mx=String(r.value_max==null?"":r.value_max).trim();
      if(mx!=="")return num(mx);
      var mn=String(r.value_min==null?"":r.value_min).trim();
      return mn!==""?num(mn):NaN;});
    var groupMax=Math.max.apply(null,tops.filter(function(n){return isFinite(n)&&n>0;}));
    if(!(groupMax>0))return "";
    var ctxs=uniq(rows.map(function(r){return String(r.context_length==null?"":r.context_length).trim();}));
    var showCtx=ctxs.length>1;
    var bars=rows.map(function(r){
      var v=String(r.value==null?"":r.value).trim();
      var mn=String(r.value_min==null?"":r.value_min).trim();
      var mx=String(r.value_max==null?"":r.value_max).trim();
      var bottom,top,isRange=false;
      if(v!==""&&isFinite(num(v))){bottom=0;top=num(v);}
      else if(mn!==""&&mx!==""){bottom=num(mn);top=num(mx);isRange=true;}
      else if(mn!==""){bottom=0;top=num(mn);isRange=true;}
      else if(mx!==""){bottom=0;top=num(mx);isRange=true;}
      else return "";
      if(!(isFinite(bottom)&&isFinite(top)))return "";
      var left=Math.max(0,bottom)/groupMax*100;
      var width=Math.max((top-bottom)/groupMax*100,0.75);
      var label=esc(r.measurement_id)+" · "+esc(r.workload)+
        (showCtx?" · context "+esc(r.context_length||"(unspecified)"):"")+
        " · <strong>"+esc(fmtValueUnit(r))+"</strong>"+(isRange?" (range)":"")+
        " · evidence <strong>"+esc(r.evidence_id)+"</strong>";
      return '<li class="vrow"><span class="vlabel">'+label+"</span>"+
        '<span class="vbar" aria-hidden="true"><span class="vfill'+(isRange?" vrange":"")+
        '" style="left:'+left.toFixed(2)+"%;width:"+width.toFixed(2)+'%"></span></span></li>';
    }).join("");
    // Configuration summary: conservative GPU bucket per row + verbatim placement.
    var byBucket={};
    rows.forEach(function(r){
      var b=gpuConfig(r);
      if(!byBucket[b])byBucket[b]=[];
      byBucket[b].push(r.measurement_id);});
    var cfgLine=Object.keys(byBucket).sort().map(function(b){
      return b+": "+byBucket[b].join(", ");}).join(" · ");
    var placements=uniq(rows.map(function(r){
      return String(r.gpu_placement==null?"":r.gpu_placement).trim()||"(none)";}));
    // Exact hardware/software context line (unique verbatim triples).
    var triples=uniq(rows.map(function(r){
      return r.hardware+" · engine "+r.engine_version+" · model "+r.model;}));
    var evIds=uniq(rows.map(function(r){return r.evidence_id;}));
    var srcs=uniq(rows.map(function(r){return r.source_ref;}));
    return '<div class="vgroup"><h3>'+esc(g.title)+"</h3>"+
      '<p class="vmeta"><strong>GPU configurations</strong> (authoritative bucket: measurement gpu_config where recorded, else the conservative evidence gpu_placement text): '+esc(cfgLine)+
      (byBucket.unspecified?";  \"unspecified\" = no measurement-level config and per-record / n-a / ambiguous / multi-configuration placement text":"")+
      " · <strong>placement text</strong>: "+esc(placements.join(" · "))+"</p>"+
      '<p class="vmeta"><strong>Hardware / software context</strong> (exact record strings): '+esc(triples.join("  |  "))+"</p>"+
      '<p class="vmeta"><strong>Evidence</strong>: '+esc(evIds.join(", "))+" · <strong>sources</strong>: "+esc(srcs.join(" · "))+"</p>"+
      '<ul class="vbars">'+bars+"</ul>"+
      '<p class="vmeta">Bar lengths share a 0-based scale within this group (group max '+esc(String(groupMax))+
      (sameUnit?" "+esc(unit):" (mixed units — see labels)")+")"+
      (g.note?";  "+esc(g.note):"")+
      ". The results table below is the numeric source of truth.</p></div>";
  }
  function applyPreset(id){
    var p=presetById(id);
    if(!p)return;
    activePreset=id;
    activeArea=null;syncAreaButtons();
    els.campaign.value=p.state.campaign||"";
    els.vclass.value=p.state.vclass||"";
    els.unit.value=p.state.unit||"";
    els.engine.value=p.state.engine||"";
    els.context.value=p.state.context||"";
    els.gpu.value=p.state.gpu||"";
    els.search.value=p.state.search||"";
    els.concsem.value=p.state.concsem||"";
    powerOn=!!p.state.power;
    els.power.setAttribute("aria-pressed",powerOn?"true":"false");
    selected=[];
    document.getElementById("comparebox").hidden=true;
    document.getElementById("detail").hidden=true;
    render();
    renderVisuals(p);
    syncPresetButtons();
  }
  // --- events -------------------------------------------------------------
  function manualFilterChange(){
    if(activePreset)clearPreset();
    if(activeArea){activeArea=null;syncAreaButtons();}
    render();
  }
  ["f-campaign","f-vclass","f-unit","f-engine","f-context","f-gpu",
   "f-concsem"].forEach(function(id){
    document.getElementById(id).addEventListener("change",manualFilterChange);});
  els.search.addEventListener("input",manualFilterChange);
  els.power.addEventListener("click",function(){
    powerOn=!powerOn;
    els.power.setAttribute("aria-pressed",powerOn?"true":"false");
    manualFilterChange();});
  var pbHost=document.getElementById("preset-buttons");
  PRESETS.forEach(function(p){
    var b=document.createElement("button");
    b.type="button";b.className="preset";
    b.setAttribute("data-preset",p.id);
    b.setAttribute("aria-pressed","false");
    b.textContent=p.label;
    b.addEventListener("click",function(){applyPreset(p.id);});
    pbHost.appendChild(b);
  });
  syncPresetButtons();
  var arHost=document.getElementById("area-rows");
  AREAS.forEach(function(a){
    var row=document.createElement("div");
    row.className="area-row";
    var b=document.createElement("button");
    b.type="button";b.className="preset";
    b.setAttribute("data-area",a.id);
    b.setAttribute("aria-pressed","false");
    b.textContent=a.label;
    b.addEventListener("click",function(){applyArea(a.id);});
    row.appendChild(b);
    (a.docs||[]).forEach(function(d){
      var l=document.createElement("a");
      l.className="areadoc";
      l.href=GH_CAT+d[1];
      l.textContent="category "+d[0];
      l.setAttribute("target","_blank");
      l.setAttribute("rel","noopener");
      row.appendChild(l);
    });
    arHost.appendChild(row);
  });
  syncAreaButtons();
  document.getElementById("f-reset").addEventListener("click",function(){
    els.campaign.value="";els.vclass.value="";els.unit.value="";
    els.engine.value="";els.context.value="";els.gpu.value="";
    els.concsem.value="";els.search.value="";
    activeArea=null;syncAreaButtons();
    powerOn=false;els.power.setAttribute("aria-pressed","false");
    selected=[];document.getElementById("comparebox").hidden=true;
    document.getElementById("detail").hidden=true;
    clearPreset();render();});
  document.getElementById("detail-close").addEventListener("click",function(){
    document.getElementById("detail").hidden=true;
    if(lastDetailTrigger){lastDetailTrigger.focus();lastDetailTrigger=null;}});
  els.tbody.addEventListener("click",function(e){
    var t=e.target;
    if(t.classList.contains("rowbtn")){lastDetailTrigger=t;showDetail(t.getAttribute("data-id"));return;}
    if(t.classList.contains("cmp")){
      var id=t.getAttribute("data-id");
      if(t.checked){if(selected.indexOf(id)===-1)selected.push(id);
        if(selected.length>2)selected.shift();}
      else{selected=selected.filter(function(x){return x!==id;});}
      doCompare();render();}
  });
  document.getElementById("f-csv").addEventListener("click",function(){
    var rows=filtered();
    var cols=Object.keys(ROWS[0]).concat(["gpu_classification","value_display"]);
    var lines=[cols.join(",")];
    rows.forEach(function(r){
      lines.push(cols.map(function(c){
        var v=(c==="gpu_classification")?gpuConfig(r):
          (c==="value_display")?fmtValueUnit(r):String(r[c]==null?"":r[c]);
        return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;}).join(","));
    });
    var blob=new Blob([lines.join("\n")+"\n"],{type:"text/csv"});
    var url=URL.createObjectURL(blob);
    var a=document.createElement("a");a.href=url;
    a.download="benchmark-explorer-filtered.csv";
    document.body.appendChild(a);a.click();document.body.removeChild(a);
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
  });

  render();
})();
</script>
</body>
</html>
"""


def build_html(rows, evidence_count, measurement_count, stats):
    payload = build_payload(rows, evidence_count, measurement_count, stats)
    return (TEMPLATE
            .replace("__EXPLORER_DATA__", payload)
            .replace("__SCALE_STRIP__",
                     scale_strip(stats, measurement_count, evidence_count))
            .replace("__WS_PANEL__", whole_system_panel()))


def main(argv):
    rows, evidence_count, measurement_count = load_records()
    stats = load_stats()
    html = build_html(rows, evidence_count, measurement_count, stats)
    if "--check" in argv:
        if not os.path.isfile(OUT_PATH):
            print(f"EXPLORER-FAIL: committed index.html missing at {OUT_PATH}")
            return 1
        with open(OUT_PATH, encoding="utf-8") as fh:
            committed = fh.read()
        if committed != html:
            # Write the regenerated form to a temp dir for inspection.
            tmpdir = tempfile.mkdtemp(prefix="explorer-check-")
            tmp_path = os.path.join(tmpdir, "index.html")
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(html)
            print("EXPLORER-FAIL: index.html is stale or hand-edited; "
                  "regenerated copy at " + tmp_path)
            print(f"  committed bytes={len(committed)} regenerated "
                  f"bytes={len(html)}")
            return 1
        print(f"EXPLORER-OK: index.html regenerates byte-identically "
              f"({len(html)} bytes; {measurement_count} measurements, "
              f"{evidence_count} evidence records)")
        return 0
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"Wrote {OUT_PATH} ({len(html)} bytes; {measurement_count} "
          f"measurements, {evidence_count} evidence records)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
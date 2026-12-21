#!/usr/bin/env python3
"""Deterministic generator for the interactive benchmark dashboard.

Reads the canonical sanitized CSVs (docs/performance/data/) and the
chart-module specs, computes every chart series and every dataset count via
documented selection predicates, embeds one JSON payload, and writes a
single self-contained index.html. Chart series and dataset counts derive
from the CSVs at generation time; caveat prose quotes recorded figures
with their evidence IDs (editorial summaries, labelled as such).

Usage:
    python3 generate_dashboard.py           # write index.html
    python3 generate_dashboard.py --check   # byte-compare; exit 1 on drift
"""

import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from dashlib import Ctx, fmt, pct_delta, csv_for  # noqa: E402

OUT_PATH = os.path.join(HERE, "index.html")
GH_BASE = "https://github.com/thornetech/local-ai-infrastructure"
GH_PERF = GH_BASE + "/blob/main/docs/performance"
PAGES_BASE = "https://thornetech.github.io/local-ai-infrastructure"
PAGES_EXPLORER = PAGES_BASE + "/explorer/"

import charts_core  # noqa: E402
import charts_scaling  # noqa: E402
import charts_load  # noqa: E402
import charts_power  # noqa: E402
import charts_tables  # noqa: E402
import charts_wholesystem  # noqa: E402
import charts_recent  # noqa: E402

MODULES = [charts_core, charts_scaling, charts_load, charts_power,
           charts_wholesystem, charts_recent, charts_tables]

SECTION_ORDER = [
    ("overview", "Overview"),
    ("gpu-scaling", "GPU scaling"),
    ("context-scaling", "Context scaling"),
    ("concurrency", "Concurrent serving"),
    ("engine-packs", "Engine & model packs"),
    ("quantization", "Quantization"),
    ("spec-decoding", "Speculative decoding"),
    ("power", "Power & efficiency"),
    ("whole-system", "Whole-system AC power"),
    ("reliability", "Reliability & production"),
    ("recent-campaigns", "Recent campaigns (v0.8.0 → v0.10.0)"),
    ("hardware", "Hardware & platform"),
    ("negative-results", "Negative & inconclusive"),
    ("methodology", "Methodology"),
    ("limitations", "Limitations"),
]

SECTION_LEDES = {
    "gpu-scaling": "Single GPU vs dual GPU, and independent instances: "
                   "prefill improves at long context, decode usually does "
                   "not, and independent instances scale differently again. "
                   "Every figure states the placement-policy confound and "
                   "the no-tensor-parallelism boundary.",
    "context-scaling": "From short fixtures to a one-million-token prompt on "
                       "a single 32 GiB card: decode and TTFT ladders, cold "
                       "vs warm cache behavior, and the VRAM budget with "
                       "its measured headroom.",
    "concurrency": "Offered concurrency, active concurrency, engine slots, "
                   "and independent instances are distinct quantities. The "
                   "DEC7/DEC8 grids are plotted per campaign and workload; "
                   "short benchmark windows are not read as sustained "
                   "serving capacity.",
    "engine-packs": "Engine-version and model-pack comparisons are "
                    "baseline-conditional and campaign-local. Simultaneous "
                    "configuration changes are labeled; eras are not "
                    "spliced.",
    "quantization": "Calibrated vs standard packs, DQ arms, KV precision: "
                    "measured tradeoffs with their confounds noted. "
                    "Incompatible model families are not combined into one "
                    "ranking.",
    "spec-decoding": "Speculative decoding is workload-conditional: large "
                     "gains on highly-draftable structured workloads, "
                     "conversational gains, and a width-2 collapse caused "
                     "by an engine auto-tuner split.",
    "power": "Every figure is GPU-telemetry scope. The configured per-card "
             "limit is not measured consumption, and sampled maxima are "
             "not instantaneous electrical peaks. Whole-system wall power "
             "is a separate measurement scope, published in the "
             "Whole-system AC power section with explicit scope labels.",
    "whole-system": "Whole-system AC power at the metered wall outlet: "
                    "idle, matched GPU-vs-wall windows, sustained runs vs "
                    "merged clusters, peaks and dual-scope workload "
                    "efficiency; AC and GPU scopes are not merged.",
    "reliability": "The production gate: useful completed work, tool-class "
                   "reliability, and the decision that rejected the fastest "
                   "configuration.",
    "hardware": "The reference platform and its non-stock configuration; "
                "measurements keep their campaign-era labels.",
    "negative-results": "Failures, nulls, rejected configurations, and one "
                        "undiagnosed platform fault.",
    "recent-campaigns": "The v0.8.0 → v0.10.0 era campaigns (Basalt "
                        "v0.8.0 single-GPU evaluation and RadixArk "
                        "isolation, DFlash2 domain adaptation and model "
                        "soup, Muse Glimmer vs Qwen4) from the same "
                        "canonical dataset. Single-run scope on every "
                        "figure; era-disjointness applies — these eras "
                        "are never spliced with DEC-era figures.",
}

# Chart -> explorer deep links: prefiltered explorer states (the URL-hash
# format is shared with the explorer generator; the dimension ids and
# preset ids are its filter vocabulary). Absent = no link.
EXPLORE_LINKS = {
    "decode-context": {"f": {"campaign": ["DEC5-QWEN4"],
                             "unitfam": ["Throughput (tok/s)"]}},
    "dual-delta": {"preset": "single-vs-dual"},
    "instances": {"f": {"gpuconfig": ["independent-instances"]}},
    "cold-prefill": {"f": {"campaign": ["DEC5-QWEN4"],
                           "unitfam": ["Time / latency"]}},
    "ttft-cache": {"f": {"campaign": ["DEC5-QWEN4"],
                         "unitfam": ["Time / latency"]}},
    "vram-capacity": {"f": {"campaign": ["DEC5-QWEN4"],
                            "unitfam": ["Memory / size"]}},
    "conc-aggregate": {"f": {"campaign": ["DEC7-ENGINE-PACK",
                                          "DEC8-NEXTGEN"],
                             "concsem": ["offered-slots"]}},
    "conc-per-request": {"f": {"campaign": ["DEC7-ENGINE-PACK",
                                            "DEC8-NEXTGEN"],
                               "concsem": ["offered-slots"]}},
    "engine-delta": {"f": {"campaign": ["DEC7-ENGINE-PACK"]}},
    "calib-deltas": {"preset": "radixark-vs-standard"},
    "kv-costs": {"f": {"kvq": ["fp16"]}},
    "dq-deltas": {"preset": "qwen4-packs"},
    "spec-width": {"preset": "spec-decoding"},
    "spec-accept": {"preset": "spec-decoding"},
    "spec-speedup": {"preset": "spec-decoding"},
    "power-averages": {"f": {"unitfam": ["Power (W)"]}},
    "fc2-split": {"f": {"unitfam": ["Power (W)"]}},
    "power-band": {"f": {"unitfam": ["Power (W)"]}},
    "gate-useful-per-hour": {"f": {"campaign": ["DEC8-NEXTGEN"],
                                   "unitfam": ["Reliability / count"]}},
    "gate-scores": {"f": {"campaign": ["DEC8-NEXTGEN"],
                          "unitfam": ["Reliability / count"]}},
    "stream-throughput": {"f": {"campaign": ["DEC8-NEXTGEN"],
                                "unitfam": ["Reliability / count"]}},
    "class-reliability": {"f": {"campaign": ["DEC8-NEXTGEN"],
                                "unitfam": ["Reliability / count"]}},
    "retrieval-1m": {"preset": "long-context-retrieval"},
    "mxfp8-bundle": {"f": {"weightq": ["mxfp8"]}},
    "v080-pack-matrix": {"f": {"campaign": ["V080-SINGLE-GPU"],
                               "metric": ["decode_tps_struct"]}},
    "v080-engine-delta": {"f": {"campaign": ["V080-SINGLE-GPU"]}},
    "mgg-concurrency": {"preset": "muse-vs-qwen4"},
    "mgg-niah": {"preset": "long-context-retrieval"},
    "df2-soup-pareto": {"preset": "dflash2-soup"},
    "v010-prose-stack": {"preset": "engine-progression"},
    "recent-reliability": {"preset": "coding-tool-reliability"},
}


def explore_href(state):
    if not state:
        return ""
    from urllib.parse import quote
    return PAGES_EXPLORER + "#s=" + quote(
        json.dumps(state, sort_keys=True, separators=(",", ":")),
        safe="")


def load_chart_specs(ctx):
    specs = []
    for mod in MODULES:
        specs.extend(mod.build(ctx))
    seen = set()
    for s in specs:
        if s["id"] in seen:
            raise ValueError(f"duplicate chart id: {s['id']}")
        seen.add(s["id"])
    order = {sid: i for i, (sid, _) in enumerate(SECTION_ORDER)}
    specs.sort(key=lambda s: (order.get(s["section"], 99), s["fig"]))
    # renumber figs per page order
    for i, s in enumerate(specs, 1):
        s["fig"] = i
    for s in specs:
        if s["id"] == "decode-context":
            s["section"] = "overview"
    for s in specs:
        s["csv"] = csv_for(s)
        href = explore_href(EXPLORE_LINKS.get(s["id"]))
        if href:
            s["explore"] = href
    return specs


def kpi_tiles(ctx, specs):
    n_meas = len(ctx.measurements)
    n_ev = len(ctx.evidence)
    n_rep = sum(1 for _ in csv.DictReader(
        open(os.path.join(ctx.root, "data/repetitions.csv"),
             encoding="utf-8", newline="")))
    n_tel = len(ctx.telemetry)
    n_hist = sum(1 for _ in csv.DictReader(
        open(os.path.join(ctx.root, "data/"
                          "historical-references.csv"),
             encoding="utf-8", newline="")))
    n_cat = len([f for f in os.listdir(
        os.path.join(ctx.root, "categories"))
        if f.endswith(".md") and not f.startswith("templates")
        and f[:2].isdigit()])
    inst = ctx.cd("chart09_instances.csv")
    agg = sum(float(r["decode_tps"]) for r in inst
              if r["config"].startswith("simultaneous"))
    iso = float(inst[0]["decode_tps"])
    ratio = agg / iso
    pwr = [float(r["value"]) for r in ctx.cd("power-comparisons.csv")]
    gate = [r for r in ctx.cd("production-gate.csv")
            if r["panel"] == "gate"]
    c_tool = next(r for r in gate if r["config"] == "C_tool")
    tiles = [
        (f"{n_meas:,}", "measurements", f"across {n_ev} evidence records · "
         f"{n_rep:,} repetition rows · {n_tel} telemetry windows"),
        (f"{ratio:.2f}×", "aggregate decode, two independent instances",
         "derived sum of per-instance rates · short-output 128K retrieval · "
         "not continuous batching"),
        (f"{min(pwr):,.0f}–{max(pwr):,.0f} W", "DEC8 campaign-average GPU "
         "power span", "GPU-telemetry scope · never whole-system wall power"),
        (f"{float(c_tool['value']):.3f} / {c_tool['threshold']}",
         "fastest candidate: measured / required reliability",
         "190/228 tool tasks · rejected at the production gate"),
    ]
    return tiles, n_cat, n_hist


def overview_html(ctx, specs, tiles, n_cat, n_hist, card):
    with open(os.path.join(ctx.root, "data/repetitions.csv"),
              encoding="utf-8", newline="") as fh:
        n_rep = sum(1 for _ in csv.DictReader(fh))
    first = {s["id"]: s for s in specs}
    figs = " · ".join(f"Fig. {first[i]['fig']}" for i in
                      ("decode-context", "power-averages",
                       "gate-useful-per-hour") if i in first)
    tile_html = "".join(
        f'<div class="kpi"><b>{v}</b><span class="kpi-l">{l}</span>'
        f'<span class="kpi-s">{s}</span></div>' for v, l, s in tiles)
    return f"""
<div class="hero">
  <div class="hero-text">
    <p class="kicker">Thorne Tech · benchmark research · December 2026</p>
    <h1>Local AI Inference Benchmarks</h1>
    <p class="lede">Measured decode and prefill throughput, GPU scaling to
    dual RTX 5090, one-million-token context, GPU power in watts, and
    production reliability. {len(ctx.measurements):,} measurements across
    {len(ctx.evidence)} evidence records; every figure traces to a cited
    artifact.</p>
    <p class="hw">Tested hardware: Dual NVIDIA GeForce RTX 5090 · AMD
    Threadripper PRO 5955WX · 128 GB DDR4 ECC quad-channel · PCIe Gen4 x16
    per GPU · patched and enabled PCIe P2P</p>
    <p class="hw">Reference architecture:
    <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/diagrams/reference-architecture.svg">topology diagram (SVG)</a>
    — one systemd serving lane per GPU, independent VRAM budgets.</p>
    <p class="scale">Dataset scale: {len(ctx.measurements):,} measurements ·
    {len(ctx.evidence)} evidence records · {n_rep:,} repetition records ·
    {len(ctx.telemetry)} telemetry windows · {n_hist} historical references ·
    {n_cat} research categories · {len(specs)} interactive visualizations.</p>
  </div>
</div>
<div class="kpis">{tile_html}</div>
{card}
<p class="findings-lede">Headline findings: full statements, evidence IDs,
and limitations are in the
<a href="{GH_PERF}/findings.md">findings record</a>. Each section carries
its own figures ({figs}).</p>
<div class="findings">
  <div class="finding"><h3>Production reliability beat peak throughput</h3>
  <p>The fastest configuration to reach the reliability gate was rejected at
  it: tool-class reliability below the 0.95 requirement with deterministic
  tool refusals. <a href="#fig-gate-useful-per-hour">Fig. {first['gate-useful-per-hour']['fig']}</a></p></div>
  <div class="finding"><h3>Dual-GPU expert splitting is a prefill-oriented
  PCIe tradeoff</h3>
  <p>Up to ~1.8× prefill at ≥250K context against decode regressions at
  matched depths below 1M; 12.6–74.7% of decode expert reads cross PCIe.
  Placement-policy confound noted; not tensor parallelism.
  <a href="#fig-decode-context">Fig. {first['decode-context']['fig']}</a></p></div>
  <div class="finding"><h3>1M-token context fits one 32 GiB card</h3>
  <p>Cold prefill ~11.5k tok/s with int8 KV at 12,189 B/token; peak VRAM
  31,358–31,418 MiB of 32,607 (3.6–3.8% headroom, measured). Quality at
  1M is retrieval only.
  <a href="#fig-vram-capacity">Fig. {first['vram-capacity']['fig']}</a></p></div>
  <div class="finding"><h3>Two independent instances scale past a single
  instance for the measured workload</h3>
  <p>1.93× aggregate decode on a short-output 128K retrieval task; not
  continuous batching or sustained long-form generation.</p></div>
  <div class="finding"><h3>Speculative decoding is workload-conditional</h3>
  <p>Up to 3.42× on highly-draftable structured prompts at 95.4%
  acceptance; 1.4–1.6× on conversational/prose fixtures; a width-2
  configuration collapsed into an engine auto-tuner split.
  <a href="#fig-spec-width">Fig. {first['spec-width']['fig']}</a></p></div>
  <div class="finding"><h3>Negative results and nulls</h3>
  <p>CPU worker scaling, CCD pinning and P2P head transport: measured nulls.
  One 7× throughput collapse remains undiagnosed and is recorded as such.
  <a href="#negative-results">Negative results</a></p></div>
</div>
"""


def methodology_html():
    return f"""
<p>Measurement rules, summarized; the full record is in
<a href="{GH_PERF}/methodology.md">methodology.md</a>.</p>
<ul class="rules">
  <li>Measurement classes are kept distinct: MEASURED, INDEPENDENTLY
  RE-DERIVED, HISTORICALLY DOCUMENTED, DERIVED, ESTIMATED, UNVERIFIED,
  EXCLUDED; classes are not merged.</li>
  <li>ABBA ordering and pass repetition for comparative runs;
  single-pass observations are labeled single-pass.</li>
  <li>Warm-path "tokens per second over total prompt" is a cache artifact
  and is not published as throughput; TTFT + reuse % only.</li>
  <li>Derived values carry their arithmetic and denominator; percentage
  denominators are measured values, not estimates.</li>
  <li>No confidence intervals are computed from insufficient sampling; no
  repeat counts are invented; missing measurements are not fabricated;
  ranges are not reduced to midpoints.</li>
  <li>Campaigns are disjoint eras: cross-campaign throughput comparisons
  are invalid and are not made.</li>
  <li>Chart series trace to canonical CSV rows or documented deterministic
  derivations; the dashboard embeds no hand-maintained dataset.</li>
</ul>
"""


def limitations_html():
    return f"""
<p>Limitations are stated per figure; the consolidated
record is in <a href="{GH_PERF}/limitations.md">limitations.md</a>
and the correction history in
<a href="{GH_PERF}/corrections.md">corrections.md</a>.</p>
<ul class="rules">
  <li>Single-host, campaign-era, engine-specific evidence; a worked example,
  not a recommendation, and no claim that any configuration is
  universally optimal.</li>
  <li>DEC5 ran a single night with a single boot window; DEC8 spans
  2026-12-08→13; no multi-day replication exists in any era.</li>
  <li>Opaque fixture workloads: "struct" is highly draftable; speedup
  ceilings are workload-conditional.</li>
  <li>GPU telemetry is not whole-system wall power; no whole-system
  electricity-cost, GPU-hour, or thermal-total figures are claimed. The
  GPU-scoped illustrative operating-cost tables in the power chapter
  remain clearly labelled illustrative.</li>
  <li>1M-token quality evidence is retrieval-only (n=9); no million-token
  reasoning evaluation exists.</li>
  <li>No tensor-parallel, PCIe Gen5, or cross-engine head-to-head
  measurements exist on this platform; none are claimed.</li>
  <li>The dual-GPU study is placement-policy-confounded; expert splitting
  is not tensor parallelism.</li>
  <li>One 7× throughput collapse is UNRESOLVED; diagnostics contain no
  fault evidence and no causal claim is made.</li>
</ul>
"""


def build_sections(ctx, specs):
    by_section = {}
    for s in specs:
        by_section.setdefault(s["section"], []).append(s)
    out = []
    for sid, label in SECTION_ORDER:
        if sid == "overview":
            continue
        cards = "".join(chart_card_html(s) for s in by_section.get(sid, []))
        extra = charts_tables.extra(ctx).get(sid, "")
        lede = SECTION_LEDES.get(sid, "")
        lede_html = f'<p class="lede">{lede}</p>' if lede else ""
        body_html = ""
        if sid == "methodology":
            body_html = methodology_html()
        elif sid == "limitations":
            body_html = limitations_html()
        out.append(f"""
<section id="{sid}" aria-labelledby="h-{sid}">
  <h2 id="h-{sid}">{label}</h2>
  {lede_html}
  {body_html}
  {cards}
  {extra}
</section>""")
    return "".join(out)




def chart_card_html(s):
    caveats = "".join(f"<li>{c}</li>" for c in s.get("caveats", []))
    note = f'<p class="note">{s["note"]}</p>' if s.get("note") else ""
    tbl = ""
    if s.get("table"):
        t = s["table"]
        head = "".join(f"<th scope=\"col\">{c}</th>" for c in t["columns"])
        body = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>"
                       for row in t["rows"])
        tbl = (f'<details class="tbl"><summary>Underlying table '
               f'({len(t["rows"])} rows)</summary><div class="tbl-scroll">'
               f'<table><thead><tr>{head}</tr></thead><tbody>{body}'
               f'</tbody></table></div></details>')
    src = " · ".join(s.get("sources", []))
    exp = (f' · <a href="{s["explore"]}" target="_blank" rel="noopener">'
           "explore these records in the explorer</a>") \
        if s.get("explore") else ""
    if s.get("type") == "table":
        return f"""
<article class="card chart-card" id="fig-{s['id']}" data-chart="{s['id']}">
  <header class="card-head">
    <span class="fig-no">Fig. {s['fig']}</span>
    <h3>{s['title']}</h3>
    <span class="card-tools">
      <button type="button" data-act="link" aria-label="Copy shareable link">link</button>
    </span>
  </header>
  <p class="q">{s['question']}</p>
  {note}
  {f'<ul class="caveats">{caveats}</ul>' if caveats else ''}
  <p class="src">Sources: {src} · <a href="#fig-{s['id']}">share</a>{exp}</p>
  <div class="tbl-scroll" style="margin-top:6px"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>
</article>"""
    return f"""
<article class="card chart-card" id="fig-{s['id']}" data-chart="{s['id']}">
  <header class="card-head">
    <span class="fig-no">Fig. {s['fig']}</span>
    <h3>{s['title']}</h3>
    <span class="card-tools">
      <button type="button" data-act="expand" aria-label="Expand {s['title']}">expand</button>
      <button type="button" data-act="csv" aria-label="Download series CSV">CSV</button>
      <button type="button" data-act="svg" aria-label="Download SVG">SVG</button>
      <button type="button" data-act="png" aria-label="Download PNG">PNG</button>
      <button type="button" data-act="link" aria-label="Copy shareable link">link</button>
    </span>
  </header>
  <p class="q">{s['question']}</p>
  <div class="chart-mount" data-chart="{s['id']}" role="img"
     aria-label="{s['title']}. {s['question']} Unit: {s.get('unit', '')}"></div>
  <div class="legend"></div>
  {note}
  {f'<ul class="caveats">{caveats}</ul>' if caveats else ''}
  <p class="src">Sources: {src} · <a href="#fig-{s['id']}">share</a>{exp}</p>
  {tbl}
</article>"""


TEMPLATE = r"""<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Local AI Inference Benchmarks — interactive research dashboard</title>
<meta name="description" content="Interactive chart-first dashboard for the dual RTX 5090 local AI inference benchmark research: GPU scaling, context scaling, concurrency, power, reliability, and the full dataset explorer.">
<style>
%%CSS%%
</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <button type="button" id="nav-toggle" aria-expanded="false"
    aria-controls="sidebar">menu</button>
  <span class="brand">local-ai-inference-benchmarks</span>
  <span class="top-links">
    <a href="%%GH%%/blob/main/docs/performance/">research index</a>
    <a href="%%GH%%">GitHub</a>
    <a href="%%PAGES_EXPLORER%%">dataset explorer</a>
    <button type="button" id="theme-toggle">light mode</button>
  </span>
</header>
<div class="layout">
<nav id="sidebar" aria-label="Dashboard sections">
  <div class="side-brand">bench.dashboard</div>
  <div class="side-tag">dual RTX 5090 · 2026-12 research</div>
  %%NAV%%
  <div class="side-foot">Static single-file build · no backend · no
  analytics · offline-capable</div>
</nav>
<main id="main" tabindex="-1">
%%OVERVIEW%%
%%SECTIONS%%
<section id="downloads" aria-labelledby="h-downloads">
  <h2 id="h-downloads">Downloads &amp; underlying data</h2>
  <p class="lede">The canonical sanitized dataset and every chart series are
  downloadable; the full explorer preserves all measurement rows with
  guarded comparison.</p>
  <div class="cards">
  %%DOWNLOADS%%
  </div>
</section>
</main>
<footer class="foot">
  <p>Generated deterministically from the canonical sanitized CSVs by
  <code>docs/performance/dashboard/generate_dashboard.py</code>; the
  quality gate byte-compares this artifact against a fresh regeneration.
  GPU telemetry is never whole-system wall power; the configured per-card
  limit is not consumption. No tensor-parallel, Gen5, or cross-engine
  claims exist on this platform. 1M-token quality is retrieval-only.</p>
  <p><a href="%%GH%%">Repository</a> ·
  <a href="%%GH_PERF%%/">Research track</a> ·
  <a href="%%PAGES_EXPLORER%%">Interactive dataset explorer</a></p>
</footer>
</div>
<div id="tooltip" role="status" aria-live="polite"></div>
<div id="modal-root"></div>
<div id="sr-status" class="visually-hidden" role="status"
  aria-live="polite"></div>
<script id="payload" type="application/json">%%PAYLOAD%%</script>
<script>
%%JS%%
</script>
</body>
</html>
"""

CSS = r"""
/* Palette keys: single source of truth; kept in sync with PALETTE_VAR in
   the JS below and the color-key set in scripts/validate.py
   (dashboard-fidelity). Deliberate gate duplication, cross-referenced. */
:root{
--bg:#0e1114;--panel:#151a1f;--panel2:#10151a;--line:#242b33;--ink:#e6e9ec;
--dim:#9aa4ad;--dim2:#7d8790;--acc:#3fb959;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
--c-conv:#58a6ff;--c-struct:#bc8cff;--c-prose:#3fb959;
--c-fn:#39c5cf;--c-fc1:#d29922;--c-q4opt:#f778ba;
--c-kv8:#3fb959;--c-kv16:#f85149;
--c-dflash:#39c5cf;--c-mtp:#d29922;--c-plain:#8b949e;
--c-gpu0:#58a6ff;--c-gpu1:#d29922;
--c-base:#3fb959;--c-cand:#f85149;--c-neutral:#8b949e;--c-limit:#8b949e;
--c-single:#58a6ff;--c-dual:#d29922;
--c-muse:#79c0ff;--c-qwen4:#e3b341;--c-radixark:#39c5cf;--c-official:#bc8cff;--c-soup:#f778ba;
--grid:#20262d;
}
html[data-theme="light"]{
--bg:#f6f4ef;--panel:#fdfcf9;--panel2:#efece4;--line:#d8d3c8;--ink:#1c1e22;
--dim:#5c6167;--dim2:#6b7076;--acc:#1a7f37;
--c-conv:#0969da;--c-struct:#8250df;--c-prose:#1a7f37;
--c-fn:#1b7c83;--c-fc1:#9a6700;--c-q4opt:#bf3989;
--c-kv8:#1a7f37;--c-kv16:#cf222e;
--c-dflash:#1b7c83;--c-mtp:#9a6700;--c-plain:#5c6167;
--c-gpu0:#0969da;--c-gpu1:#9a6700;
--c-base:#1a7f37;--c-cand:#cf222e;--c-neutral:#5c6167;--c-limit:#5c6167;
--c-single:#0969da;--c-dual:#9a6700;
--c-muse:#0969da;--c-qwen4:#9a6700;--c-radixark:#1b7c83;--c-official:#8250df;--c-soup:#bf3989;
--grid:#e3ded2;
}
*{box-sizing:border-box;margin:0}
html{scroll-behavior:smooth}
@media (prefers-reduced-motion: reduce){html{scroll-behavior:auto}}
body{background:var(--bg);color:var(--ink);
font:14px/1.55 system-ui,"Segoe UI",Roboto,sans-serif}
.skip{position:absolute;left:-9999px}
.skip:focus{left:8px;top:8px;z-index:99;background:var(--panel);
padding:8px 12px;border:1px solid var(--line)}
.top{display:flex;gap:14px;align-items:center;padding:8px 16px;
background:var(--panel2);border-bottom:1px solid var(--line);
position:sticky;top:0;z-index:40;flex-wrap:wrap}
.brand{font-family:var(--mono);font-weight:700;color:var(--acc);
letter-spacing:.3px;font-size:13px}
.top-links{margin-left:auto;display:flex;gap:12px;align-items:center;
flex-wrap:wrap}
.top-links a{color:var(--dim);text-decoration:none;font-size:12.5px;
display:inline-block;padding:4px 2px}
.top-links a:hover{color:var(--ink)}
#nav-toggle{display:none;background:none;border:1px solid var(--line);
color:var(--ink);font:12px var(--mono);padding:4px 10px;border-radius:4px}
#theme-toggle{background:none;border:1px solid var(--line);color:var(--dim);
font:12px var(--mono);padding:4px 10px;border-radius:4px;cursor:pointer}
#theme-toggle:hover{color:var(--ink)}
.layout{display:grid;grid-template-columns:216px minmax(0,1fr)}
#sidebar{border-right:1px solid var(--line);padding:14px 10px;
position:sticky;top:41px;height:calc(100vh - 41px);overflow:auto}
.side-brand{font-family:var(--mono);color:var(--acc);font-weight:700;
font-size:12.5px}
.side-tag{color:var(--dim2);font-size:11px;margin:2px 0 12px}
#sidebar a{display:block;color:var(--dim);text-decoration:none;
padding:5px 8px;border-radius:4px;font-size:12.5px}
#sidebar a:hover{color:var(--ink);background:var(--panel)}
#sidebar a.ext::after{content:" ↗";color:var(--dim2)}
.side-foot{margin-top:14px;color:var(--dim2);font-size:10.5px;
line-height:1.5;border-top:1px solid var(--line);padding-top:10px}
main{padding:20px 22px 40px;min-width:0;max-width:1280px}
.hero{padding:8px 0 4px}
.kicker{font:11px var(--mono);letter-spacing:.16em;text-transform:uppercase;
color:var(--acc)}
.hero h1{font-size:30px;line-height:1.12;letter-spacing:-.4px;margin:8px 0}
.lede{color:var(--dim);max-width:92ch}
.hw{font-family:var(--mono);font-size:12px;color:var(--acc);margin-top:10px;
line-height:1.7}
.scale{color:var(--dim2);font-size:12px;margin-top:8px;max-width:110ch}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;
margin:16px 0 6px}
.kpi{background:var(--panel);border:1px solid var(--line);padding:10px 12px}
.kpi b{display:block;font-family:var(--mono);font-size:20px;
white-space:nowrap}
.kpi-l{display:block;font-size:12px;margin-top:2px}
.kpi-s{display:block;font-size:11px;color:var(--dim2);margin-top:4px;
line-height:1.45}
.findings-lede{color:var(--dim);margin:14px 0 8px;font-size:13px}
.findings{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;
margin-bottom:8px}
.finding{background:var(--panel);border:1px solid var(--line);
padding:10px 12px}
.finding h3{font-size:13px;margin-bottom:4px}
.finding p{font-size:12px;color:var(--dim);line-height:1.5}
.finding a{color:var(--acc)}
section{margin:26px 0 34px;scroll-margin-top:60px}
section h2{font-size:20px;letter-spacing:-.2px;margin-bottom:6px;
border-bottom:1px solid var(--line);padding-bottom:6px}
section .lede{margin-bottom:14px;font-size:13px}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.card{background:var(--panel);border:1px solid var(--line);padding:12px 14px;
min-width:0}
.chart-card{scroll-margin-top:60px}
.chart-card.hl{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc)}
.card-head{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.fig-no{font-family:var(--mono);font-size:11px;color:var(--acc)}
.card-head h3{font-size:14px;font-weight:600;flex:1 1 auto}
.card-tools{display:flex;gap:6px}
.card-tools button{background:none;border:1px solid var(--line);
color:var(--dim2);font:10.5px var(--mono);padding:3px 9px;border-radius:4px;
cursor:pointer;min-height:24px}
.card-tools button:hover{color:var(--ink);border-color:var(--dim2)}
.q{color:var(--dim);font-size:12px;margin:4px 0 8px}
.chart-mount svg{width:100%;height:auto;display:block}
.legend{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.legend button{display:inline-flex;align-items:center;gap:6px;background:none;
border:1px solid var(--line);border-radius:999px;color:var(--dim);
font:11px var(--mono);padding:2px 9px;cursor:pointer;min-height:24px}
.legend button[aria-pressed="false"]{opacity:.7;text-decoration:line-through}
.legend .sw{width:10px;height:3px;display:inline-block}
.note{font-size:11.5px;color:var(--dim2);margin-top:8px}
.caveats{margin:8px 0 0 16px;font-size:12px;color:var(--dim);
line-height:1.5}
.src{font-size:11px;color:var(--dim2);margin-top:8px;font-family:var(--mono)}
.src a{color:var(--acc)}
.tbl{margin-top:8px}
.tbl summary{cursor:pointer;font:11.5px var(--mono);color:var(--dim);
padding:6px 0}
.tbl-scroll{overflow-x:auto;margin-top:6px;border:1px solid var(--line)}
.tbl table{border-collapse:collapse;font:11.5px var(--mono);width:100%}
.tbl th,.tbl td{border-bottom:1px solid var(--line);padding:4px 8px;
text-align:left;white-space:nowrap}
.tbl th{color:var(--dim);font-weight:600}
.rules{margin:8px 0 0 18px;font-size:13px;color:var(--dim);line-height:1.6}
.rules li{margin-bottom:6px}
#tooltip{position:fixed;z-index:60;pointer-events:none;background:var(--panel2);
border:1px solid var(--line);padding:6px 9px;font:11.5px var(--mono);
color:var(--ink);max-width:340px;display:none;box-shadow:0 4px 14px #0008}
#modal-root .overlay{position:fixed;inset:0;background:#000a;z-index:70;
display:flex;align-items:center;justify-content:center;padding:18px}
#modal-root .modal{background:var(--panel);border:1px solid var(--line);
max-width:1200px;width:100%;max-height:92vh;overflow:auto;padding:16px 18px}
.foot{border-top:1px solid var(--line);margin-top:30px;padding-top:14px;
color:var(--dim2);font-size:12px;line-height:1.6}
.foot a{color:var(--acc)}
.foot code{font-family:var(--mono);overflow-wrap:anywhere}
button:focus-visible,a:focus-visible,summary:focus-visible{
outline:2px solid var(--acc);outline-offset:2px}
.visually-hidden{position:absolute;width:1px;height:1px;margin:-1px;
padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
@media (max-width:1100px){
.layout{grid-template-columns:1fr}
#sidebar{display:none;position:static;height:auto;border-right:none;
border-bottom:1px solid var(--line)}
#sidebar.open{display:block}
#nav-toggle{display:inline-block}
.cards{grid-template-columns:1fr}
.kpis{grid-template-columns:repeat(2,1fr)}
.findings{grid-template-columns:1fr}
.hero h1{font-size:24px}
.hero{padding:6px 0 0}
.kpis{margin:10px 0 4px}
.kpi b{font-size:17px}
}
@media (max-width:600px){
.top-links{display:none}
.scale{display:none}
.hero{padding:2px 0 0}
.hero h1{font-size:21px}
.kpis{gap:8px;margin:8px 0 2px}
.kpi{padding:8px 10px}
.kpi b{font-size:16px}
 #overview{display:flex;flex-direction:column}
 #overview .hero{order:1}
 #overview .chart-card{order:2}
 #overview .kpis{order:3}
 #overview .findings-lede{order:4}
 #overview .findings{order:5}
}
@media (prefers-reduced-motion: reduce){*{transition:none!important}}
"""

JS = r"""
"use strict";
const DATA = JSON.parse(document.getElementById("payload").textContent);
const PALETTE_VAR = {conv:"--c-conv",struct:"--c-struct",prose:"--c-prose",
fn:"--c-fn",fc1:"--c-fc1",q4opt:"--c-q4opt",kv8:"--c-kv8",kv16:"--c-kv16",
dflash:"--c-dflash",mtp:"--c-mtp",plain:"--c-plain",gpu0:"--c-gpu0",
gpu1:"--c-gpu1",base:"--c-base",cand:"--c-cand",neutral:"--c-neutral",
single:"--c-single",dual:"--c-dual",muse:"--c-muse",qwen4:"--c-qwen4",
radixark:"--c-radixark",official:"--c-official",soup:"--c-soup",
limit:"--c-limit"};
function color(key){
  const v = getComputedStyle(document.documentElement)
    .getPropertyValue(PALETTE_VAR[key] || "--c-neutral").trim();
  return v || "#8b949e";
}
const byId = {};
DATA.charts.forEach(c => byId[c.id] = c);

/* ---------- svg helpers ---------- */
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs, parent){
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function niceMax(v){
  if (v <= 0) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  const n = v / p;
  const m = n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10;
  return m * p;
}
function fmtV(v){
  if (v === null || v === undefined) return "—";
  const a = Math.abs(v);
  if (a >= 1000) return v.toLocaleString("en-US", {maximumFractionDigits: 0});
  if (a >= 10) return (Math.round(v * 10) / 10).toString();
  if (a >= 1) return (Math.round(v * 100) / 100).toString();
  return (Math.round(v * 1000) / 1000).toString();
}

/* ---------- tooltip ---------- */
const tip = document.getElementById("tooltip");
function showTip(html, x, y){
  tip.innerHTML = html;
  tip.style.display = "block";
  const r = tip.getBoundingClientRect();
  let lx = x + 14, ly = y + 12;
  if (lx + r.width > window.innerWidth - 8) lx = x - r.width - 12;
  if (ly + r.height > window.innerHeight - 8) ly = y - r.height - 12;
  tip.style.left = lx + "px"; tip.style.top = ly + "px";
}
function hideTip(){ tip.style.display = "none"; }
function bindTip(node, html){
  node.addEventListener("pointerenter", e => showTip(html(), e.clientX, e.clientY));
  node.addEventListener("pointermove", e => showTip(html(), e.clientX, e.clientY));
  node.addEventListener("pointerleave", hideTip);
  node.addEventListener("click", e => showTip(html(), e.clientX, e.clientY));
}

/* ---------- chart renderers ---------- */
function renderLine(spec, svg, W, H){
  const padL = 58, padT = 16, padB = 34;
  const padR = Math.max(14, Math.ceil(
    Math.max(...(spec.x.ticks || [""]).map(t => String(t).length)) * 3.4)) + 6;
  const iw = W - padL - padR, ih = H - padT - padB;
  const ticks = spec.x.ticks;
  const logY = spec.y.type === "log";
  let vals = [];
  spec.series.forEach(s => s.points.forEach(p => vals.push(p[1])));
  let ymax = niceMax(Math.max(...vals) * 1.06);
  let ymin = logY ? Math.max(0.01, Math.min(...vals) / 1.6) : 0;
  const X = i => padL + iw * (ticks.length === 1 ? .5 : i / (ticks.length - 1));
  const Y = v => {
    if (logY){
      const lv = Math.log10(Math.max(v, 1e-4));
      const lo = Math.log10(ymin), hi = Math.log10(ymax);
      return padT + ih * (1 - (lv - lo) / (hi - lo));
    }
    return padT + ih * (1 - (v - ymin) / (ymax - ymin));
  };
  const gTicks = logY ? [ymin, ymin * 10, ymax] : [0, .25, .5, .75, 1].map(f => ymin + (ymax - ymin) * f);
  gTicks.forEach(v => {
    el("line", {x1: padL, y1: Y(v), x2: W - padR, y2: Y(v),
      stroke: "var(--grid)", "stroke-width": 1}, svg);
    el("text", {x: padL - 7, y: Y(v) + 4, "text-anchor": "end",
      fill: "var(--dim2)", "font-size": 10, "font-family": "var(--mono)"}, svg)
      .textContent = fmtV(v);
  });
  (spec.thresholds || []).forEach(t => {
    el("line", {x1: padL, y1: Y(t.value), x2: W - padR, y2: Y(t.value),
      stroke: "var(--c-cand)", "stroke-width": 1.4, "stroke-dasharray": "5 3"}, svg);
    el("text", {x: W - padR - 4, y: Y(t.value) - 4, "text-anchor": "end",
      fill: "var(--dim2)", "font-size": 9.5, "font-family": "var(--mono)"}, svg)
      .textContent = t.label;
  });
  ticks.forEach((t, i) => {
    el("text", {x: X(i), y: H - padB + 16, "text-anchor": "middle",
      fill: "var(--dim2)", "font-size": 10, "font-family": "var(--mono)"}, svg)
      .textContent = t;
  });
  el("text", {x: 4, y: 10, "text-anchor": "start", fill: "var(--dim2)",
    "font-size": 10, "font-family": "var(--mono)"}, svg)
    .textContent = spec.y.label;
  spec.series.forEach(s => {
    if (s.hidden) return;
    const col = color(s.color_key);
    const pts = s.points.map(p => [X(p[0]), Y(p[1])]);
    el("polyline", {points: pts.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" "),
      fill: "none", stroke: col, "stroke-width": 2,
      "stroke-dasharray": typeof s.dash === "string" ? s.dash
        : (s.dash ? "6 4" : "none"),
      "data-series": s.name}, svg);
    pts.forEach((p, i) => {
      const c = el("circle", {cx: p[0], cy: p[1], r: 3.2, fill: col,
        "data-series": s.name}, svg);
      bindTip(c, () => `<b>${s.name}</b><br>${ticks[s.points[i][0]]} · ${fmtV(s.points[i][1])} ${spec.unit}`);
    });
  });
}
function wrapTrunc(s, maxChars, maxLines){
  const out = [];
  let cur = "";
  for (const w of String(s).split(/\s+/)){
    const next = cur ? cur + " " + w : w;
    if (next.length > maxChars && cur){
      out.push(cur); cur = w;
      if (out.length === maxLines) break;
    } else cur = next;
  }
  if (out.length < maxLines && cur) out.push(cur);
  if (out.length === maxLines && out.join(" ").length < String(s).length){
    out[maxLines - 1] = out[maxLines - 1].slice(0, Math.max(0, maxChars - 1)) + "…";
  }
  return out;
}
function trunc(s, n){
  s = String(s);
  return s.length > n ? s.slice(0, Math.max(0, n - 1)) + "…" : s;
}
function renderHbar(spec, svg, W, H){
  const items = spec.items.filter(i => !i.hidden);
  const narrow = W < 560;
  let padL, padR, rowh, topPad;
  if (narrow){
    padL = 10; padR = 78; rowh = 62; topPad = 46;
  } else {
    padL = Math.min(320, Math.max(150, ...items.map(i => i.label.length * 7.6)) + 16);
    padR = 86; rowh = spec.rowsH || 40; topPad = 0;
  }
  const h = rowh * items.length + 12 + topPad;
  svg.setAttribute("viewBox", `0 0 ${W} ${h}`);
  let vmax = spec.x_max || niceMax(Math.max(...items.map(i => i.max || i.value)) * 1.12);
  const iw = Math.max(40, W - padL - padR);
  (spec.thresholds || []).forEach((t, ti) => {
    const x = padL + iw * (t.value / vmax);
    el("line", {x1: x, y1: 4, x2: x, y2: h - 8, stroke: t.style === "limit" ? "var(--c-neutral)" : "var(--c-cand)",
      "stroke-width": 1.4, "stroke-dasharray": t.style === "limit" ? "2 3" : "5 3"}, svg);
    if (narrow){
      const maxC = Math.max(8, Math.floor((W - 8) / 5.4));
      const lines = wrapTrunc(t.label, maxC, 2);
      const ax = Math.max(2, Math.min(x + 4, W - 4 - maxC * 5.4));
      lines.forEach((ln, li) =>
        el("text", {x: ax, y: 10 + ti * 22 + li * 11, fill: "var(--dim2)",
          "font-size": 9, "font-family": "var(--mono)"}, svg)
          .textContent = ln);
    } else {
      const est = t.label.length * 5.4;
      const near = x + 4 + est > W - 4;
      el("text", {x: near ? x - 4 : x + 4, y: 12 + ti * 12,
        "text-anchor": near ? "end" : "start", fill: "var(--dim2)",
        "font-size": 9.5, "font-family": "var(--mono)"}, svg)
        .textContent = t.label;
    }
  });
  items.forEach((it, k) => {
    const y = 6 + topPad + k * rowh;
    const hasRange = it.min !== undefined && it.max !== undefined && it.min !== it.max;
    const col = color(it.color_key || "neutral");
    const vt = hasRange ? `${fmtV(it.min)}–${fmtV(it.max)}` : fmtV(it.value);
    const unitTxt = vt + (spec.unit ? " " + spec.unit : "");
    const bar = (bx, by, bw, bh, fill, op) =>
      el("rect", {x: bx, y: by, width: Math.max(1, bw), height: bh, rx: 2,
        fill: fill, opacity: op === undefined ? 1 : op}, svg);
    if (narrow){
      const maxChars = Math.max(8, Math.floor((W - 24) / 6.4));
      const lines = wrapTrunc(it.label, maxChars, 2);
      lines.forEach((ln, li) =>
        el("text", {x: padL, y: y + 12 + li * 12, fill: "var(--ink)",
          "font-size": 11, "font-family": "var(--mono)"}, svg).textContent = ln);
      const subY = y + 12 + lines.length * 12;
      if (it.sub){
        const sc = Math.max(8, Math.floor((W - 24) / 5.2));
        el("text", {x: padL, y: subY, fill: "var(--dim2)", "font-size": 9,
          "font-family": "var(--mono)"}, svg).textContent = trunc(it.sub, sc);
      }
      const barY = subY + 6, barH = 14;
      if (hasRange){
        const x0 = padL + iw * (it.min / vmax), x1 = padL + iw * (it.max / vmax);
        bar(x0, barY, Math.max(2, x1 - x0), barH, col, .8);
        el("line", {x1: x0, y1: barY - 3, x2: x0, y2: barY + barH + 3, stroke: col, "stroke-width": 2}, svg);
        el("line", {x1: x1, y1: barY - 3, x2: x1, y2: barY + barH + 3, stroke: col, "stroke-width": 2}, svg);
      } else if (it.segments){
        let acc = 0;
        it.segments.forEach(seg => {
          bar(padL + iw * (acc / vmax), barY, iw * (seg.value / vmax), barH,
              color(seg.color_key || "neutral"));
          acc += seg.value;
        });
      } else {
        bar(padL, barY, iw * (it.value / vmax), barH, col);
      }
      el("text", {x: W - 6, y: barY + barH - 3, "text-anchor": "end", fill: "var(--ink)",
        "font-size": 11, "font-weight": 700, "font-family": "var(--mono)"}, svg)
        .textContent = unitTxt;
      bindTip(svg.lastChild, () =>
        `<b>${it.label}</b><br>${vt} ${spec.unit}${it.sub ? "<br>" + it.sub : ""}`);
      return;
    }
    const maxChars = Math.max(8, Math.floor((padL - 20) / 6.9));
    el("text", {x: padL - 8, y: y + 7 + (rowh - 24) / 2 + 4, "text-anchor": "end",
      fill: "var(--ink)", "font-size": 11.5, "font-family": "var(--mono)"}, svg)
      .textContent = trunc(it.label, maxChars);
    if (hasRange){
      const x0 = padL + iw * (it.min / vmax), x1 = padL + iw * (it.max / vmax);
      bar(x0, y + 7, Math.max(2, x1 - x0), rowh - 24, col, .8);
      el("line", {x1: x0, y1: y + 4, x2: x0, y2: y + rowh - 14, stroke: col, "stroke-width": 2}, svg);
      el("line", {x1: x1, y1: y + 4, x2: x1, y2: y + rowh - 14, stroke: col, "stroke-width": 2}, svg);
    } else if (it.segments){
      let acc = 0;
      it.segments.forEach(seg => {
        bar(padL + iw * (acc / vmax), y + 7, iw * (seg.value / vmax), rowh - 24,
            color(seg.color_key || "neutral"));
        acc += seg.value;
      });
    } else {
      bar(padL, y + 7, iw * (it.value / vmax), rowh - 24, col);
    }
    const vx = (hasRange ? padL + iw * (it.max / vmax) : padL + iw * (it.value / vmax)) + 8;
    el("text", {x: vx, y: y + 7 + (rowh - 24) / 2 + 4, fill: "var(--ink)",
      "font-size": 11.5, "font-weight": 700, "font-family": "var(--mono)"}, svg)
      .textContent = unitTxt;
    const maxSub = Math.floor((W - padL - 100) / 5.2);
    if (it.sub) el("text", {x: padL, y: y + rowh - 3, fill: "var(--dim2)",
      "font-size": 9, "font-family": "var(--mono)"}, svg)
      .textContent = trunc(it.sub, maxSub);
    bindTip(svg.lastChild, () =>
      `<b>${it.label}</b><br>${vt} ${spec.unit}${it.sub ? "<br>" + it.sub : ""}`);
  });
}
function renderVbar(spec, svg, W, H){
  const padL = 54, padR = 10, padT = 16, padB = 34;
  const iw = W - padL - padR, ih = H - padT - padB;
  const ticks = spec.x.ticks;
  const vis = spec.series.filter(s => !s.hidden);
  const allV = vis.flatMap(s => s.values).filter(v => v !== null && v !== undefined);
  const pos = Math.max(0, ...allV);
  const neg = Math.min(0, ...allV);
  const vmin = neg < 0 ? -niceMax(-neg * 1.08) : 0;
  const vmax = pos > 0 ? niceMax(pos * 1.08) : niceMax(-neg * 0.2);
  const gw = iw / ticks.length, bw = Math.min(34, gw / (vis.length + 0.6));
  const Y = v => padT + ih * (1 - (v - vmin) / (vmax - vmin));
  const y0 = Y(0);
  [0, .5, 1].forEach(f => {
    const v = vmin + (vmax - vmin) * f;
    el("line", {x1: padL, y1: Y(v), x2: W - padR, y2: Y(v),
      stroke: Math.abs(v) < 1e-9 ? "var(--dim2)" : "var(--grid)"}, svg);
    el("text", {x: padL - 6, y: Y(v) + 4, "text-anchor": "end",
      fill: "var(--dim2)", "font-size": 10, "font-family": "var(--mono)"}, svg)
      .textContent = fmtV(v);
  });
  ticks.forEach((t, i) => {
    el("text", {x: padL + gw * i + gw / 2, y: H - padB + 16, "text-anchor": "middle",
      fill: "var(--dim2)", "font-size": 10, "font-family": "var(--mono)"}, svg)
      .textContent = t;
    vis.forEach((s, j) => {
      const v = s.values[i];
      if (v === null || v === undefined) return;
      const x = padL + gw * i + gw / 2 - (vis.length * bw) / 2 + j * bw;
      const yTop = Math.min(Y(v), y0);
      const r = el("rect", {x: x, y: yTop, width: bw - 2,
        height: Math.max(0.5, Math.abs(Y(v) - y0)),
        fill: color(s.color_key), rx: 1.5}, svg);
      bindTip(r, () => `<b>${s.name}</b><br>${t} · ${fmtV(v)} ${spec.unit}`);
    });
  });
  el("text", {x: 4, y: 10, "text-anchor": "start", fill: "var(--dim2)",
    "font-size": 10, "font-family": "var(--mono)"}, svg)
    .textContent = spec.y.label;
}
function renderScatter(spec, svg, W, H){
  const padL = 58, padR = 14, padT = 12, padB = 40;
  const iw = W - padL - padR, ih = H - padT - padB;
  const xs = spec.points.map(p => p.x), ys = spec.points.map(p => p.y);
  const xmax = niceMax(Math.max(...xs) * 1.08), ymax = niceMax(Math.max(...ys) * 1.08);
  const X = v => padL + iw * (v / xmax), Y = v => padT + ih * (1 - v / ymax);
  [0, .5, 1].forEach(f => {
    el("line", {x1: padL, y1: Y(ymax * f), x2: W - padR, y2: Y(ymax * f), stroke: "var(--grid)"}, svg);
    el("text", {x: padL - 6, y: Y(ymax * f) + 4, "text-anchor": "end", fill: "var(--dim2)",
      "font-size": 10, "font-family": "var(--mono)"}, svg).textContent = fmtV(ymax * f);
  });
  [0, xmax].forEach(v => el("text", {x: X(v) + (v === 0 ? 2 : -2),
    y: H - padB + 16, "text-anchor": v === 0 ? "start" : "end",
    fill: "var(--dim2)", "font-size": 10,
    "font-family": "var(--mono)"}, svg).textContent = fmtV(v));
  spec.points.forEach(p => {
    const c = el("circle", {cx: X(p.x), cy: Y(p.y), r: 5, fill: color(p.color_key || "neutral")}, svg);
    bindTip(c, () => `<b>${p.label}</b><br>${spec.x.label}: ${fmtV(p.x)} · ${spec.y.label}: ${fmtV(p.y)} ${spec.unit}`);
    el("text", {x: X(p.x) + 8, y: Y(p.y) - 6, fill: "var(--dim)", "font-size": 10,
      "font-family": "var(--mono)"}, svg).textContent = p.label;
  });
  el("text", {x: W - padR, y: H - 6, "text-anchor": "end", fill: "var(--dim2)",
    "font-size": 10, "font-family": "var(--mono)"}, svg).textContent = spec.x.label;
}
function renderHeat(spec, svg, W, H){
  const padL = 120, padT = 26, cw = 64, ch = 30;
  const h = padT + spec.y.ticks.length * ch + 8;
  svg.setAttribute("viewBox", `0 0 ${padL + spec.x.ticks.length * cw + 10} ${h}`);
  spec.x.ticks.forEach((t, i) => el("text", {x: padL + i * cw + cw / 2, y: padT - 8,
    "text-anchor": "middle", fill: "var(--dim2)", "font-size": 9.5,
    "font-family": "var(--mono)"}, svg).textContent = t);
  spec.y.ticks.forEach((t, j) => el("text", {x: padL - 8, y: padT + j * ch + ch / 2 + 4,
    "text-anchor": "end", fill: "var(--ink)", "font-size": 10,
    "font-family": "var(--mono)"}, svg).textContent = t);
  (spec.cells || []).forEach(c => {
    const i = spec.x.ticks.indexOf(c.x), j = spec.y.ticks.indexOf(c.y);
    if (i < 0 || j < 0) return;
    let fill = "var(--panel2)";
    if (c.value !== null && c.value !== undefined){
      const a = Math.min(1, Math.abs(c.value) / Math.max(
        1, ...(spec.cells || []).map(x => Math.abs(x.value || 0))));
      fill = c.value >= 0 ? `rgba(63,185,89,${.15 + a * .75})` : `rgba(248,81,73,${.15 + a * .75})`;
    }
    const r = el("rect", {x: padL + i * cw + 1, y: padT + j * ch + 1, width: cw - 2,
      height: ch - 2, fill: fill, stroke: "var(--line)", rx: 2}, svg);
    el("text", {x: padL + i * cw + cw / 2, y: padT + j * ch + ch / 2 + 4,
      "text-anchor": "middle", fill: "var(--ink)", "font-size": 10,
      "font-family": "var(--mono)"}, svg)
      .textContent = (c.value === null || c.value === undefined) ? "—" : fmtV(c.value);
    bindTip(r, () => `<b>${c.y} × ${c.x}</b><br>${fmtV(c.value)} ${spec.unit}${c.label ? "<br>" + c.label : ""}`);
  });
}
function renderChart(spec, mount){
  mount.innerHTML = "";
  const W = Math.max(320, mount.clientWidth || 760);
  let H = 340;
  const svg = el("svg", {viewBox: `0 0 ${W} ${H}`, "aria-hidden": "true",
    focusable: "false"});
  if (spec.type === "line") renderLine(spec, svg, W, H);
  else if (spec.type === "hbar") renderHbar(spec, svg, W, H);
  else if (spec.type === "vbar") renderVbar(spec, svg, W, H);
  else if (spec.type === "scatter") renderScatter(spec, svg, W, H);
  else if (spec.type === "heat") renderHeat(spec, svg, W, H);
  mount.appendChild(svg);
  renderLegend(spec, mount.closest(".chart-card"));
}
function renderLegend(spec, card){
  const box = card.querySelector(".legend");
  if (!box) return;
  const NAMES = {fn: "FlashNext", fc1: "FC1 stream", q4opt: "q4opt",
    gpu0: "GPU0", gpu1: "GPU1", base: "baseline", cand: "candidate",
    neutral: "other", kv8: "KV int8", kv16: "KV fp16", conv: "conv",
    struct: "struct", prose: "prose", single: "single-GPU", dual: "dual-GPU",
    dflash: "DFlash2", mtp: "MTP", plain: "plain", limit: "limit"};
  const keysOf = x => [x.color_key || "neutral"].concat(
    (x.segments || []).map(s => s.color_key || "neutral"));
  box.innerHTML = "";
  const items = [];
  if (spec.type === "line" || spec.type === "vbar")
    spec.series.forEach((s, i) => items.push({name: s.name, key: s.color_key,
      dash: s.dash, idx: i, kind: "series"}));
  if (spec.type === "hbar"){
    const keys = {};
    spec.items.forEach(it => keysOf(it).forEach(k => {
      if (!keys[k]) keys[k] = 0; keys[k]++;
    }));
    Object.keys(keys).forEach(k => items.push({
      name: NAMES[k] || k, key: k, kind: "itemcolor",
      pressed: spec.items.some(x => !x.hidden && keysOf(x).includes(k))}));
  }
  if (!items.length) return;
  items.forEach(it => {
    const b = document.createElement("button");
    b.type = "button";
    const pressed = it.kind === "series"
      ? !spec.series.find(s => s.name === it.name && s.hidden)
      : it.pressed;
    b.setAttribute("aria-pressed", pressed ? "true" : "false");
    b.dataset.legendName = it.name;
    b.innerHTML = `<span class="sw" style="background:${color(it.key)};${it.dash ? "background-image:repeating-linear-gradient(90deg,#0000 0 3px,var(--bg) 3px 5px)" : ""}"></span>${it.name}`;
    b.addEventListener("click", () => {
      if (it.kind === "series"){
        const s = spec.series.find(x => x.name === it.name);
        s.hidden = !s.hidden;
      } else {
        const nowHidden = b.getAttribute("aria-pressed") === "true";
        spec.items.forEach(x => {
          if (keysOf(x).includes(it.key)) x.hidden = nowHidden;
        });
      }
      rerender(card);
      const nb = card.querySelector(
        `.legend [data-legend-name="${CSS.escape(it.name)}"]`);
      if (nb) nb.focus();
    });
    box.appendChild(b);
  });
}
function rerender(card){
  const spec = byId[card.dataset.chart];
  const mount = card.querySelector(".chart-mount");
  renderChart(spec, mount);
}
let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    rendered.forEach(id => {
      const card = document.getElementById("fig-" + id);
      if (card) rerender(card);
    });
  }, 200);
});

/* ---------- lazy init ---------- */
const rendered = new Set();
const io = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (!e.isIntersecting) return;
    const id = e.target.dataset.chart;
    if (!rendered.has(id)){ rendered.add(id); renderChart(byId[id], e.target); }
    io.unobserve(e.target);
  });
}, {rootMargin: "300px 0px"});
document.querySelectorAll(".chart-mount[data-chart]").forEach(m => {
  if (byId[m.dataset.chart]) io.observe(m);
});

/* ---------- card tools ---------- */
function download(name, text, mime){
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], {type: mime || "text/plain"}));
  a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
function svgSource(card){
  const svg = card.querySelector(".chart-mount svg");
  const clone = svg.cloneNode(true);
  const cs = getComputedStyle(document.documentElement);
  clone.querySelectorAll("*").forEach(n => {
    ["fill", "stroke", "font-family"].forEach(a => {
      const v = n.getAttribute(a);
      if (v && v.indexOf("var(") === 0){
        const name = v.slice(4, -1).trim();
        n.setAttribute(a, cs.getPropertyValue(name).trim() || "#888888");
      }
    });
  });
  const st = document.createElementNS(NS, "style");
  st.textContent = "text{font-family:ui-monospace,Menlo,monospace}";
  clone.insertBefore(st, clone.firstChild);
  return '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(clone);
}
document.querySelectorAll(".card-tools").forEach(tools => {
  const card = tools.closest(".chart-card");
  const spec = byId[card.dataset.chart];
  tools.addEventListener("click", e => {
    const act = e.target.dataset.act;
    if (!act) return;
    if (act === "csv") download(spec.id + "-series.csv", spec.csv, "text/csv");
    else if (act === "svg") download(spec.id + ".svg", svgSource(card), "image/svg+xml");
    else if (act === "png"){
      try {
        const svg = card.querySelector(".chart-mount svg");
        const vb = svg.viewBox.baseVal;
        const img = new Image();
        img.onload = () => {
          const c = document.createElement("canvas");
          c.width = vb.width * 2; c.height = vb.height * 2;
          const ctx = c.getContext("2d");
          ctx.fillStyle = getComputedStyle(document.body).backgroundColor;
          ctx.fillRect(0, 0, c.width, c.height);
          ctx.drawImage(img, 0, 0, c.width, c.height);
          c.toBlob(b => download(spec.id + ".png", b, "image/png"));
        };
        img.src = "data:image/svg+xml;base64," + btoa(unescape(encodeURIComponent(svgSource(card))));
      } catch (err){ /* PNG unsupported here; SVG/CSV remain */ }
    } else if (act === "link"){
      const url = location.href.split("#")[0] + "#fig-" + spec.id;
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => flash(tools, "copied"));
      else flash(tools, url);
    } else if (act === "expand") openModal(card, spec);
  });
});
function flash(node, msg){
  const b = node.querySelector('[data-act="link"]');
  const old = b.textContent; b.textContent = msg;
  const sr = document.getElementById("sr-status");
  if (sr) sr.textContent = msg === "copied"
    ? "Share link copied to clipboard." : msg;
  setTimeout(() => { b.textContent = old; if (sr) sr.textContent = ""; }, 1500);
}

/* ---------- modal ---------- */
let modalTrigger = null;
function modalEsc(e){ if (e.key === "Escape"){ e.preventDefault(); closeModal(); } }
function modalTab(e){
  if (e.key !== "Tab") return;
  const m = document.querySelector("#modal-root .modal");
  if (!m) return;
  const f = m.querySelectorAll("button, a[href], [tabindex]");
  if (!f.length) return;
  const first = f[0], last = f[f.length - 1];
  if (e.shiftKey && document.activeElement === first){
    e.preventDefault(); last.focus();
  } else if (!e.shiftKey && document.activeElement === last){
    e.preventDefault(); first.focus();
  }
}
function closeModal(){
  const root = document.getElementById("modal-root");
  if (!root.firstChild) return;
  const specId = root.dataset.spec;
  root.innerHTML = "";
  delete root.dataset.spec;
  document.removeEventListener("keydown", modalEsc, true);
  document.removeEventListener("keydown", modalTab, true);
  document.body.style.overflow = "";
  if (specId && byId[specId]){
    const card = document.getElementById("fig-" + specId);
    if (card) rerender(card);
  }
  if (modalTrigger && document.contains(modalTrigger)) modalTrigger.focus();
  modalTrigger = null;
}
function openModal(card, spec){
  modalTrigger = card.querySelector("[data-act='expand']");
  const root = document.getElementById("modal-root");
  root.innerHTML = "";
  root.dataset.spec = spec.id;
  const ov = document.createElement("div");
  ov.className = "overlay";
  const m = document.createElement("div");
  m.className = "modal";
  m.setAttribute("role", "dialog");
  m.setAttribute("aria-modal", "true");
  m.setAttribute("aria-label", spec.title);
  const close = document.createElement("button");
  close.type = "button"; close.textContent = "close (esc)";
  close.style.cssFloat = "right";
  close.style.minHeight = "24px";
  close.addEventListener("click", closeModal);
  m.appendChild(close);
  const clone = card.cloneNode(true);
  const tools = clone.querySelector(".card-tools");
  if (tools) tools.remove();
  const srcA = clone.querySelector(".src a");
  if (srcA) srcA.remove();
  m.appendChild(clone);
  ov.appendChild(m);
  root.appendChild(ov);
  ov.addEventListener("click", e => { if (e.target === ov) closeModal(); });
  document.addEventListener("keydown", modalEsc, true);
  document.addEventListener("keydown", modalTab, true);
  document.body.style.overflow = "hidden";
  close.focus();
  const mount = clone.querySelector(".chart-mount");
  renderChart(byId[spec.id], mount);
}

/* ---------- hash routing ---------- */
function applyHash(){
  const h = decodeURIComponent(location.hash.replace(/^#/, ""));
  let figId = null;
  if (h.startsWith("fig/")) figId = h.slice(4);
  else if (h.startsWith("fig-")) figId = h.slice(4);
  if (figId){
    const card = document.getElementById("fig-" + figId);
    if (card){
      card.scrollIntoView({behavior: "instant", block: "start"});
      [400, 1000, 1800].forEach(ms => setTimeout(
        () => card.scrollIntoView({behavior: "instant", block: "start"}), ms));
      document.querySelectorAll(".chart-card.hl").forEach(c => c.classList.remove("hl"));
      card.classList.add("hl");
      setTimeout(() => card.classList.remove("hl"), 2500);
      const m = card.querySelector(".chart-mount");
      if (!rendered.has(figId)){ rendered.add(figId); renderChart(byId[figId], m); }
    }
  }
}
window.addEventListener("hashchange", applyHash);
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener("click", e => {
    const href = a.getAttribute("href");
    if (href === "#") return;
    let id = href.slice(1);
    if (id.startsWith("fig/")) id = "fig-" + id.slice(4);
    const target = document.getElementById(id);
    if (!target) return;
    e.preventDefault();
    history.pushState(null, "", href);
    const mounts = [...document.querySelectorAll(".chart-mount[data-chart]")];
    for (const m of mounts){
      if (target.contains(m)) break;
      const mid = m.dataset.chart;
      if (!rendered.has(mid)){
        rendered.add(mid);
        renderChart(byId[mid], m);
      }
    }
    target.scrollIntoView({behavior: "instant", block: "start"});
    [400, 1000, 1800].forEach(ms => setTimeout(
      () => target.scrollIntoView({behavior: "instant", block: "start"}), ms));
  });
});

/* ---------- theme ---------- */
const root = document.documentElement;
function setTheme(t){
  root.setAttribute("data-theme", t);
  const tt = document.getElementById("theme-toggle");
  tt.textContent = t === "dark" ? "light mode" : "dark mode";
  tt.setAttribute("aria-label",
    "Theme: switch to " + (t === "dark" ? "light" : "dark") + " mode");
  try {
    localStorage.setItem("lai-theme", t);
    localStorage.setItem("dashboard-theme", t);
    localStorage.setItem("explorer-theme", t);
  } catch (e){}
  document.querySelectorAll(".chart-mount svg").forEach(() => {});
  rendered.forEach(id => {
    const card = document.getElementById("fig-" + id);
    if (card) rerender(card);
  });
}
document.getElementById("theme-toggle").addEventListener("click", () =>
  setTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark"));
function readStoredTheme(){
  try {
    return localStorage.getItem("lai-theme") ||
           localStorage.getItem("dashboard-theme") ||
           localStorage.getItem("explorer-theme");
  } catch (e){ return null; }
}
function preferredTheme(){
  return matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
}
(function initTheme(){
  let t = readStoredTheme();
  if (!t) t = preferredTheme();
  setTheme(t);
})();

/* ---------- mobile nav ---------- */
const navToggle = document.getElementById("nav-toggle");
const sidebar = document.getElementById("sidebar");
function closeNav(){
  sidebar.classList.remove("open");
  navToggle.setAttribute("aria-expanded", "false");
}
navToggle.addEventListener("click", () => {
  const open = sidebar.classList.toggle("open");
  navToggle.setAttribute("aria-expanded", open ? "true" : "false");
  if (open){
    const first = sidebar.querySelector("a");
    if (first) first.focus();
  }
});
sidebar.addEventListener("click", e => {
  if (e.target.closest("a")) closeNav();
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && sidebar.classList.contains("open")){
    closeNav();
    navToggle.focus();
  }
});

applyHash();
"""


def build_payload(ctx, specs):
    data = {
        "meta": {
            "generated_from": ["data/measurements.csv",
                               "data/evidence-index.csv",
                               "data/repetitions.csv",
                               "data/telemetry-summaries.csv",
                               "data/historical-references.csv",
                               "data/chart-data/*.csv"],
            "measurement_count": len(ctx.measurements),
            "evidence_count": len(ctx.evidence),
            "chart_count": len(specs),
            "note": ("Derived deterministically from the canonical sanitized "
                     "dataset. Measured/derived/historically-documented/"
                     "estimated research only; synthetic fixture-runner "
                     "output is strictly separate (bench/) and is not part "
                     "of this dashboard."),
        },
        "charts": specs,
    }
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"))
    return payload.replace("</", "<\\/")


def nav_html():
    links = []
    for sid, label in SECTION_ORDER:
        links.append(f'<a href="#{sid}">{label}</a>')
    links.append(f'<a class="ext" href="{GH_BASE}">GitHub</a>')
    links.append(f'<a class="ext" href="{GH_PERF}/">Research index</a>')
    links.append(f'<a class="ext" href="{PAGES_EXPLORER}">Dataset explorer</a>')
    links.append('<a href="#downloads">Downloads</a>')
    return "\n".join(links)


def downloads_html(ctx):
    def n_rows(name):
        with open(os.path.join(ctx.root, "data", name), encoding="utf-8",
                  newline="") as fh:
            return sum(1 for _ in csv.DictReader(fh))

    def n_chart_data():
        cd = os.path.join(ctx.root, "data", "chart-data")
        return len([n for n in os.listdir(cd) if n.endswith(".csv")])
    items = [
        ("measurements.csv",
         f"All {len(ctx.measurements):,} measurement rows (canonical dataset)",
         f"{GH_BASE}/blob/main/docs/performance/data/measurements.csv"),
        ("evidence-index.csv",
         f"{len(ctx.evidence)} evidence records (traceability key)",
         f"{GH_BASE}/blob/main/docs/performance/data/evidence-index.csv"),
        ("repetitions.csv",
         f"{n_rows('repetitions.csv'):,} per-repetition records (DEC7 grid)",
         f"{GH_BASE}/blob/main/docs/performance/data/repetitions.csv"),
        ("telemetry-summaries.csv",
         f"{len(ctx.telemetry)} GPU telemetry window summaries",
         f"{GH_BASE}/blob/main/docs/performance/data/"
         "telemetry-summaries.csv"),
        ("historical-references.csv",
         f"{n_rows('historical-references.csv'):,} pre-basalt historical "
         "references",
         f"{GH_BASE}/blob/main/docs/performance/data/"
         "historical-references.csv"),
        ("chart-data/",
         f"{n_chart_data()} chart-series CSVs with per-row provenance",
         f"{GH_BASE}/tree/main/docs/performance/data/chart-data"),
        ("schema.md", "Dataset schema, units, derivation rules",
         f"{GH_PERF}/data/schema.md"),
    ]
    out = []
    for name, desc, href in items:
        out.append(f'<div class="card"><h3>{name}</h3><p class="q">{desc}</p>'
                   f'<p class="src"><a href="{href}">download / view</a></p></div>')
    return "".join(out)


def build_html(ctx):
    specs = load_chart_specs(ctx)
    tiles, n_cat, n_hist = kpi_tiles(ctx, specs)
    html = (TEMPLATE
            .replace("%%CSS%%", CSS)
            .replace("%%JS%%", JS)
            .replace("%%PAYLOAD%%", build_payload(ctx, specs))
            .replace("%%NAV%%", nav_html())
            .replace("%%OVERVIEW%%", '<section id="overview" '
                     'aria-labelledby="h-overview">'
                     '<h2 id="h-overview" class="visually-hidden">'
                     'Overview</h2>'
                     + overview_html(
                         ctx, specs, tiles, n_cat, n_hist,
                         chart_card_html(next(s for s in specs
                                              if s["id"] == "decode-context")))
                     + '</section>')
            .replace("%%SECTIONS%%", build_sections(ctx, specs))
            .replace("%%DOWNLOADS%%", downloads_html(ctx))
            .replace("%%GH_PERF%%", GH_PERF)
            .replace("%%PAGES_EXPLORER%%", PAGES_EXPLORER)
            .replace("%%GH%%", GH_BASE))
    return html, len(specs)


def main(argv):
    check = "--check" in argv
    ctx = Ctx()
    html, n_specs = build_html(ctx)
    if check:
        if not os.path.exists(OUT_PATH):
            print("RESULT dashboard-fidelity FAIL -- no index.html to compare")
            return 1
        with open(OUT_PATH, encoding="utf-8") as fh:
            cur = fh.read()
        if cur != html:
            print("RESULT dashboard-fidelity FAIL -- generated page differs "
                  "from committed index.html")
            return 1
        print(f"RESULT dashboard-fidelity PASS -- byte-identical "
              f"({len(html):,} chars, {n_specs} charts)")
        return 0
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"wrote {OUT_PATH}: {len(html):,} chars, {n_specs} charts")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
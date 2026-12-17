# Charts — regenerated benchmark-evidence SVGs

Every chart in this directory is generated deterministically from the
committed dataset CSVs in [`../data/chart-data/`](../data/chart-data/) by
[`generate.py`](generate.py) (Python 3 standard library only; no network,
no third-party imports). Values, annotations, and footers come from the
CSVs or from arithmetic shown on the chart face.

## The charts

| File | Shows | Data source | Evidence |
|---|---|---|---|
| `decode-context.svg` | Decode tok/s by context depth (short→1M) × GPU config, three workload panels (conv/struct/prose); annotates the 32K dual first-request warm-up artifact and the 1M dual-fp16 re-run (earlier dir 152/188/158, expert-cache hit collapse) | `chart01_decode_context.csv` | RC1-R01..R05 |
| `cold-prefill.svg` | Cold-prefill seconds by context depth × config (bars from zero); annotates 32K dual first-request effects | `chart02_cold_prefill.csv` | RC1-R17/R18/R19 |
| `spec-decode-short.svg` | Short-context decode tok/s, workload × drafter (plain/MTP/DFlash2), ±sd whiskers (2 passes); acceptance % and draft length above spec bars; struct 3.42× plain (derived) | `chart03_spec_short.csv` | RC1-R13/R14/R15 |
| `workload-context.svg` | Two rows of small multiples per workload: A = decode tok/s, B = draft acceptance %, DFlash2 vs MTP across depths; annotates the non-monotonic struct gap +62%/+67%/+65%/+73% (derived) | `chart04_workload_context.csv` | RC1-R05..R12 |
| `quantization.svg` | A = calibration ABBA arms (standard vs calibrated) decode tok/s with acceptance annotations; B = signed % deltas (DQ6→DQ8; KV int8→fp16) with the arithmetic shown | `chart05_calibration.csv` + `chart06_quant_deltas.csv` | RC1-R25/R26/R27 |
| `cold-warm-ttft.svg` | Cold vs warm prefill seconds by depth on a labeled LOG scale; reuse % annotations; prominent cache-artifact rule (warm-path t/s over total prompt is never throughput) | `chart07_cold_warm.csv` | RC1-R17 |
| `vram-peak.svg` | Peak VRAM points by context (pp-only / decode / serve-sample markers+colors) vs the recorded 32,607 MiB capacity line; headroom 1,189–1,249 MiB at 1M | `chart08_vram_peak.csv` | RC1-R23 |
| `instance-scaling.svg` | Isolated 878.0 vs simultaneous GPU0 899.7 / GPU1 791.6 tok/s; aggregate 1,691.3 as a distinct DERIVED-sum bar; per-instance deltas +2.5%/−9.8%; batching scope text | `chart09_instances.csv` | RC1-R20 |
| `spec-width.svg` | Spec width 2/4/6/8 × workload (2-run means, derived, DEC4 campaign); width-2 group in vermillion with the collapse annotation (vs width 8: conv −38% / struct −53% / prose −31%; study headline −40%; GDN-split trap) | `chart10a_spec_width.csv` | RC1-R32 |
| `pcie-expert-reads.svg` | Horizontal min–max range bars per configuration family + overall; axis = % of decode expert reads crossing PCIe; placement-policy confound note | `pcie-expert-reads.csv` | RC1-R10 (corrected per C7) |
| `concurrency-window.svg` | Journal-verified 94 s window: one bar per completion (54 marks, colored by instance-a/instance-b, length = decode duration) + stats side panel (tokens, aggregates, reuse, TTFT, overlap pairs) with provenance labels | `chart12_realworld_requests.csv` + `chart13_realworld_stats.csv` | F10 (findings.md) |
| `gpu-power.svg` | Sampled GPU power band 535–572 W vs the dashed configured 600 W limit (a configured limit, not measured consumption); 62 °C peak note; GPU-telemetry-only scope label | `gpu-power.csv` | RC1-S07 |
| `engine-version.svg` | v0.7.0 (config B) conv decode delta vs the 0.6.2-dev baseline A by context (short −10.1% / 32K −29.6% / 250K −17.3%), vermillion regression bars from a zero baseline; decode-only + v0.7.1-recovery notes (DEC7 campaign) | `engine-version.csv` | CMP7-004 |
| `production-gate.svg` | Stream useful tasks/hour by q4opt config (A 2810.0 / B 2363.0 / C 3089.2 / D 1983.4 / CAND 2183.4); C (fastest, vermillion) annotated as REJECTED at the 0.95 tool-reliability gate (0.833, 190/228) (DEC8 campaign) | `production-gate.csv` | NGC-008 / NGC-009 |
| `power-comparisons.svg` | Grouped bars of average GPU power (watts) by measurement family: FlashNext FC2 single 364.0 (GPU1) vs dual 647.0 (GPU0+1 combined; ≈1.78× power for ≈1.82× throughput; campaign record quotes 1.77×/1.82×); FC1 Qwen4 NVFP4 567.6 vs MXFP8 471.4; q4opt baseline A 529.4 vs v0.7.3 C 554.2. Families grouped, not ranked; GPU-telemetry scope; no whole-system wall-power figures | `power-comparisons.csv` | NGC-026 / NGC-014 / NGC-015 / NGC-007 |
| `ws-matched.svg` | Time-weighted AC wall power vs combined GPU board power on common-support windows; two short dual-int8 windows retain negative residuals (30 s wall vs 15 s GPU cadence aliasing); windows under 60 s classified unavailable and omitted | `ws-matched-gpu-wall.csv` | whole-system AC correlation track |
| `ws-sustained.svg` | Log scale per threshold: longest unbroken qualifying run (inter-sample gap <=45 s) vs longest 300 s merged cluster; at >=1400 W the longest unbroken run is 15 s | `ws-sustained-thresholds.csv` | whole-system AC correlation track |
| `ws-q4opt.svg` | Wh per task by stream: gross whole-system AC (attempted / successful denominators) vs the published GPU-board net figure; the two scopes are reported separately | `ws-q4opt-efficiency.csv` | NGC-013/NGC-026 + AC track |
| `ws-idle.svg` | Quantiles of qualified idle 2-hour windows plus the single non-overlapping bare-VRAM window (indicative only); share of the record span supported by stored samples | `ws-idle-coverage.csv` | whole-system AC correlation track |

`chart08_kv_accounting.csv`, `chart10b_null_results.csv`, and
`chart11_synthetic.csv` are not charted here; they are presented as tables
in the documentation track (chart08 backs case study 3's KV table).
`chart11_synthetic.csv` records a synthetic request burst — synthetic
inputs, journal-measured outputs; the "synthetic" in its name denotes the
workload, not the measurement class (the measured track contains no
synthetic measurements; see [`bench/README.md`](../../../bench/README.md)
boundary rules).

## Regeneration

```
python3 docs/performance/charts/generate.py
```

rewrites every chart SVG in this directory from `../data/chart-data/`. Paths are
resolved relative to the script file, so it runs from any working directory.

```
python3 docs/performance/charts/generate.py --check
```

regenerates into a temp directory, byte-compares every file against the
committed SVGs, and runs the geometry self-checks; it exits 1 on any mismatch
or self-check failure. The quality gate wires this into CI.

To add a chart: write one `chart_<name>()` function returning a finished SVG
string and append one `("<name>.svg", chart_<name>)` entry to `CHARTS`. No
other scaffolding is required.

## Determinism

Output is byte-identical across runs: explicit fixed-decimal float formatting,
sorted iteration for every dict/set-derived order, no timestamps, no
randomness, no locale-dependent formatting. Two consecutive `generate.py`
runs produce `diff`-identical files; `--check` enforces this against the
committed set.

## Sanitization

Generated strings carry sanitized provenance only: instance-a/instance-b lane
labels, campaign-era labels, and `data/chart-data/` source references. No
study codenames, no private paths, no individual/host identifiers, and no
conversation content appear in titles, footers, annotations, or metadata.
The disclosure audit scans the rendered SVG text.

## Accessibility

Every SVG declares `role="img"` with `aria-labelledby` pointing at a `<title>`
(chart title) and a `<desc>` (alternative description covering what is
plotted, the key takeaway, and the scope caveat). No `<script>`,
external references, or event attributes. Colors: the five series colors
are Okabe-Ito colorblind-safe palette members (blue #0072B2, orange
#E69F00, green #009E73, vermillion #D55E00, pink #CC79A7); #6b7280 gray
and #e5e7eb grid are added neutrals (not Okabe-Ito members). Semantic
roles (blue = baseline/reference, orange = first alternative, green =
improved/calibrated, vermillion = regression/rejected/collapse, pink =
second variant, gray = neutral / DERIVED-sum): vermillion marks the
chart's subject of regression or rejection — in `production-gate.svg`
only the gate-rejected candidate carries it, because the other rejected
configurations were rejected for different reasons and render neutral.
All text colors (#111827, #374151, #475569) measure ≥ 4.5:1 contrast on
the white plot background (17.74:1 / 10.31:1 / 7.58:1); series fills are
label-redundant rather than contrast-bearing (every bar carries a value
label; lanes/families/configs are text-labeled), so fills below 3:1 on
white never encode alone. Geometry self-checks in `generate.py` verify
text stays inside the viewBox and its panel, that no two texts in a
panel overlap by more than the check's 2 px tolerance, and that plotted
coordinates stay inside plot areas.

Color roles are per-comparison, not per-drafter or per-config. Examples:
`quantization.svg` panel B draws its two negative comparisons in group
colors (orange = DQ6→DQ8, pink = KV int8→fp16) and its alt text describes
exactly that; `workload-context.svg` shows DFlash2 as the subject (blue)
while `spec-decode-short.svg` shows it as the second variant (pink) with
plain as the baseline. Each chart's `<desc>` states the encoding it uses.

## Rendering on narrow viewports

Charts are linked from the documentation track; the README entry point
embeds the architecture diagram, decode-context.svg, and production-gate.svg,
and GitHub scales an embedded SVG to the content column. On phone-width viewports
the body text of dense multi-panel charts becomes small — tapping the
image opens the full-resolution SVG.
Single-panel charts and the architecture diagram
keep their headlines legible at phone width. The generator does not
reflow for mobile: one deterministic asset set; dense multi-panel charts are
best read at desktop width.
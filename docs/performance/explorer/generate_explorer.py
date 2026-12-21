#!/usr/bin/env python3
"""Deterministic generator for the benchmark explorer.

Reads the canonical approved dataset (../data/measurements.csv,
../data/evidence-index.csv, and the related catalogs) and writes a single
self-contained index.html with the data embedded inline, so the explorer
works directly from an extracted archive with no web server and no
runtime external dependencies.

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

Payload encoding (2026-12-20 redesign): column-major. `fields` lists the
row keys once; `measurements` is a list of positionally aligned value
arrays (empty string = unrecorded). This keeps the embedded dataset small
without dropping a single canonical field; `meta` carries the catalog
counts. The evidence catalog is embedded separately so evidence records
without measurement rows remain discoverable.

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
    # Structured additive columns (carried verbatim; empty where not recorded).
    "data_class", "gpu_config", "gpu_scope", "concurrency",
    "concurrency_semantics", "spec_config", "cache_state", "stat_summary",
    "variability_sd", "comparison_class", "telemetry_ref",
    "sampling_interval_s", "experiment_id",
    # 2026-12-20 research-integrity extension (additive; schema.md
    # documents each column and the reconstruction rules for historical
    # rows; empty = unrecorded, surfaced explicitly, never hidden).
    "model_family", "model_exact", "model_variant", "architecture",
    "total_params_b", "active_params_b", "variant_class", "pack_provider",
    "calibration_variant", "drafter_model",
    "weight_quant", "dense_quant", "kv_quant", "activation_quant",
    "drafter_quant",
    "engine_build", "serving_mode", "max_running_requests", "batch_config",
    "spec_method", "spec_width", "spec_depth", "tuning_config",
    "gpu_model", "gpu_count", "vram_capacity_mib", "pcie_config",
    "p2p_status", "power_limit_w", "hardware_tuning",
    "context_nominal", "context_actual_tokens", "output_tokens",
    "disposition",
]

# Evidence fields embedded per row (joined; free-text placement is
# surfaced for search/detail only, never used for a head-to-head filter).
JOIN_FIELDS = ["gpu_placement", "evidence_purpose", "evidence_vclass"]

# Evidence-catalog fields embedded for every evidence record (including
# the records that deliberately carry no measurement row).
EVIDENCE_FIELDS = [
    "evidence_id", "campaign", "purpose", "measurement_date",
    "engine_version", "model", "quantization", "gpu_placement", "workload",
    "context_length", "sample_count", "verification_class", "limitations",
    "reproduction_limitation", "source_ref",
]


def load_records():
    """Return (rows, evidence_catalog, evidence_count, measurement_count)."""
    with open(os.path.join(DATA_DIR, "measurements.csv"),
              encoding="utf-8", newline="") as fh:
        measurements = list(csv.DictReader(fh))
    with open(os.path.join(DATA_DIR, "evidence-index.csv"),
              encoding="utf-8", newline="") as fh:
        evidence = {r["evidence_id"]: r for r in csv.DictReader(fh)}

    fields = MEASUREMENT_FIELDS + JOIN_FIELDS
    rows = []
    for m in sorted(measurements, key=lambda r: r["measurement_id"]):
        ev = evidence.get(m.get("evidence_id", ""), {})
        row = [str(m.get(k, "") or "") for k in MEASUREMENT_FIELDS]
        row.append(ev.get("gpu_placement", ""))
        row.append(ev.get("purpose", ""))
        row.append(ev.get("verification_class", ""))
        rows.append(row)

    catalog = []
    for eid in sorted(evidence):
        e = evidence[eid]
        catalog.append([str(e.get(k, "") or "") for k in EVIDENCE_FIELDS])
    return rows, fields, catalog, len(evidence), len(measurements)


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
        '(the explorer embeds the measurement rows with joined evidence '
        'metadata plus the full evidence catalog; the remaining catalogs '
        'live in the repository dataset). '
        '<strong>Tested on:</strong> 2× NVIDIA GeForce RTX 5090 (31.84 GiB '
        'each, PCIe peer-to-peer, no NVLink) · Ubuntu 26.04.1 · kernel '
        '7.0.0-44-generic · NVIDIA driver 620.70.06 · CUDA 13.4 · basalt '
        'engine eras v0.6.0–v0.10.0 — '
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
        items.append(f'      <li><a href="{gh}{name}">{name}</a>: {n} rows'
                     "</li>")
    return ('<div class="wrap ws-panel">\n'
            '<details>\n'
            '<summary>Whole-system AC wall-power datasets</summary>\n'
            '<p class="note">Curated whole-system AC telemetry datasets '
            '(scope: AC power at the metered wall outlet; GPU-scope figures '
            'carry separate scope labels and are never merged):</p>\n'
            '<ul class="note">\n' + "\n".join(items) + '\n</ul>\n'
            '</details>\n'
            '</div>')


def build_payload(rows, fields, catalog, evidence_count,
                  measurement_count, stats):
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
            "note": ("Derived deterministically from the canonical "
                     "sanitized dataset (column-major encoding; empty "
                     "string = unrecorded). Measured/derived/historically-"
                     "documented/estimated research only; synthetic "
                     "fixture-runner output is strictly separate (bench/) "
                     "and is not part of this explorer."),
        },
        "fields": fields,
        "measurements": rows,
        "evidence_fields": EVIDENCE_FIELDS,
        "evidence": catalog,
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
  --panel:#f8fafc; --panel2:#f1f5f9; --accent:#0072B2; --accent-ink:#ffffff;
  --warn:#9A3412; --ok:#009E73; --hover:#f1f5f9; --shadow:0 4px 16px rgba(15,23,42,.12);
  --badge-measured:#0072B2; --badge-derived:#6b7280;
  --badge-hist:#E69F00; --badge-est:#CC79A7;
  --chip-bg:#e0f0fa; --chip-line:#b7dcf0;
}
[data-theme=dark]{
  --bg:#0d1117; --fg:#e6edf3; --muted:#9ca3af; --line:#30363d;
  --panel:#161b22; --panel2:#1c2129; --accent:#58a6ff; --accent-ink:#0d1117;
  --warn:#f0883e; --ok:#3fb950; --hover:#1c2129; --shadow:0 4px 16px rgba(0,0,0,.5);
  --badge-measured:#388bfd; --badge-derived:#8b949e;
  --badge-hist:#d29922; --badge-est:#bc8cff;
  --chip-bg:#12263a; --chip-line:#1f4468;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  color:var(--fg);background:var(--bg);line-height:1.5;font-size:14px}
code,.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.92em}
a{color:var(--accent)}
a:focus-visible,button:focus-visible,select:focus-visible,input:focus-visible,
[tabindex]:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.wrap{max-width:1600px;margin:0 auto;padding:0 1rem}
.sr-only{position:absolute;width:1px;height:1px;margin:-1px;padding:0;
  overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}

/* ---------- header ---------- */
header{border-bottom:1px solid var(--line);background:var(--panel);
  position:sticky;top:0;z-index:40}
.hd{display:flex;flex-wrap:wrap;gap:.5rem 1rem;align-items:center;
  padding:.6rem 0}
.hd h1{font-size:1.05rem;margin:0;letter-spacing:-.01em}
.hd .sub{color:var(--muted);font-size:.8rem;margin:0;flex:1 1 20rem}
.hd-links{display:flex;gap:.75rem;flex-wrap:wrap;font-size:.8rem}
.theme-btn{margin-left:auto}
.scale{margin:0 0 .55rem;font-size:.78rem;color:var(--muted);line-height:1.5}
.scale strong{color:var(--fg)}
  .scope{margin:0 0 .5rem}
  .scope summary{font-size:.78rem;color:var(--muted);cursor:pointer}
  .scope .scale{margin:.4rem 0 .25rem}
  .scope-note{margin:0;font-size:.75rem;color:var(--muted);line-height:1.5}

/* ---------- toolbar ---------- */
.toolbar{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;
  padding:.55rem 0;border-top:1px solid var(--line)}
.searchbox{flex:1 1 16rem;min-width:12rem;position:relative}
.searchbox input{width:100%;font:inherit;padding:.42rem .6rem .42rem 1.9rem;
  border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg)}
.searchbox::before{content:"⌕";position:absolute;left:.55rem;top:50%;
  transform:translateY(-52%);color:var(--muted);font-size:1rem}
.viewtabs{display:flex;border:1px solid var(--line);border-radius:8px;overflow:hidden}
.viewtabs button{border:0;border-radius:0;background:var(--bg);color:var(--muted);
  padding:.42rem .8rem;font-size:.82rem}
.viewtabs button[aria-pressed=true]{background:var(--accent);color:var(--accent-ink);font-weight:600}
.btn{font:inherit;padding:.42rem .75rem;border:1px solid var(--line);border-radius:8px;
  background:var(--bg);color:var(--fg);cursor:pointer;font-size:.82rem}
.btn:hover{border-color:var(--accent)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:600}
.btn:disabled{opacity:.45;cursor:default}

/* ---------- layout ---------- */
.layout{display:grid;grid-template-columns:290px minmax(0,1fr);gap:0;
  align-items:start}
@media (max-width:1000px){.layout{grid-template-columns:1fr}}

/* ---------- sidebar / filters ---------- */
aside{border-right:1px solid var(--line);padding:.8rem .9rem 2rem;
  position:sticky;top:96px;max-height:calc(100vh - 96px);overflow-y:auto}
@media (max-width:1000px){aside{position:static;max-height:none;border-right:0;
  border-bottom:1px solid var(--line)}}
aside h2{font-size:.8rem;text-transform:uppercase;letter-spacing:.05em;
  color:var(--muted);margin:.2rem 0 .5rem}
.fgroup{margin:0 0 .55rem}
.fgroup>label,.fgroup>.glabel{display:block;font-size:.72rem;font-weight:600;
  color:var(--muted);text-transform:uppercase;letter-spacing:.03em;margin:0 0 .2rem}
details.adv{border:1px solid var(--line);border-radius:8px;margin:.6rem 0;
  background:var(--panel)}
details.adv>summary{cursor:pointer;padding:.5rem .7rem;font-size:.8rem;
  font-weight:600;color:var(--muted);list-style:none}
details.adv>summary::-webkit-details-marker{display:none}
details.adv>summary::before{content:"▸ ";font-size:.75rem}
details.adv[open]>summary::before{content:"▾ "}
details.adv .inner{padding:0 .7rem .7rem}
.range-row{display:flex;gap:.35rem;align-items:center}
.range-row input{width:100%;min-width:0;font:inherit;font-size:.8rem;
  padding:.3rem .45rem;border:1px solid var(--line);border-radius:6px;
  background:var(--bg);color:var(--fg)}
.range-row span{color:var(--muted);font-size:.78rem}

/* multi-select dropdown */
.ms{position:relative}
.ms>button{width:100%;display:flex;justify-content:space-between;gap:.4rem;
  align-items:center;font:inherit;font-size:.82rem;padding:.38rem .55rem;
  border:1px solid var(--line);border-radius:8px;background:var(--bg);
  color:var(--fg);cursor:pointer;text-align:left}
.ms>button .cnt{color:var(--accent);font-weight:700}
.ms>button .caret{color:var(--muted);font-size:.7rem}
.ms-pop{position:absolute;z-index:60;left:0;right:0;margin-top:.25rem;
  background:var(--bg);border:1px solid var(--line);border-radius:8px;
  box-shadow:var(--shadow);display:none;max-height:17rem;flex-direction:column}
.ms.open .ms-pop{display:flex}
.ms-pop input{margin:.45rem;font:inherit;font-size:.8rem;padding:.32rem .5rem;
  border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--fg)}
.ms-list{overflow-y:auto;padding:0 .45rem .45rem}
.ms-list label{display:flex;gap:.45rem;align-items:baseline;padding:.18rem .25rem;
  font-size:.8rem;cursor:pointer;border-radius:4px;white-space:nowrap}
.ms-list label:hover{background:var(--hover)}
.ms-list input[type=checkbox]{accent-color:var(--accent)}
.ms-list .n{color:var(--muted);font-size:.72rem;margin-left:auto}
.ms-list .hide{display:none}
  .ms-list label.zero{opacity:.42}
  .ms-list label.zero .n{font-style:italic}
.ms-actions{display:flex;gap:.4rem;padding:.3rem .45rem;border-top:1px solid var(--line)}
.ms-actions button{font-size:.72rem;padding:.15rem .45rem}

/* ---------- main column ---------- */
main{padding:.8rem .9rem 3rem;min-width:0}
.chips{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center;margin:0 0 .6rem}
.chip{display:inline-flex;gap:.35rem;align-items:center;background:var(--chip-bg);
  border:1px solid var(--chip-line);border-radius:999px;padding:.12rem .3rem .12rem .6rem;
  font-size:.76rem}
.chip b{font-weight:600}
.chip button{border:0;background:transparent;color:var(--muted);cursor:pointer;
  font-size:.85rem;line-height:1;padding:.1rem .3rem;border-radius:999px}
.chip button:hover{color:var(--warn)}
.status{color:var(--muted);font-size:.84rem;margin:0 0 .5rem}
.status strong{color:var(--fg)}
.status .excl{color:var(--warn)}

/* ---------- table ---------- */
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px}
table{border-collapse:separate;border-spacing:0;width:100%;font-size:.8rem}
th,td{text-align:left;padding:.4rem .55rem;border-bottom:1px solid var(--line);
  vertical-align:top;white-space:nowrap}
thead th{position:sticky;top:0;background:var(--panel);font-size:.68rem;
  text-transform:uppercase;letter-spacing:.03em;color:var(--muted);z-index:5;
  border-bottom:1px solid var(--line)}
th button{all:unset;cursor:pointer;display:inline-flex;gap:.25rem;align-items:center;
  font:inherit;color:inherit;text-transform:inherit;letter-spacing:inherit}
th button:hover{color:var(--accent)}
th .arrow{font-size:.65rem}
tbody tr:hover td{background:var(--hover)}
tbody tr.sel td{background:var(--chip-bg)}
td.num{text-align:right;font-variant-numeric:tabular-nums;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
td.num.pos{color:var(--ok)} td.num.neg{color:var(--warn)}
.cfg{white-space:normal;min-width:11rem;max-width:20rem}
.cfg .l1{font-weight:600}
.cfg .l2{color:var(--muted);font-size:.74rem;white-space:normal}
.badge{display:inline-block;padding:.05rem .4rem;border-radius:999px;
  font-size:.66rem;font-weight:700;color:#fff;white-space:nowrap}
.b-measured{background:var(--badge-measured)}
.b-derived{background:var(--badge-derived)}
.b-hist{background:var(--badge-hist);color:#111827}
.b-est{background:var(--badge-est);color:#111827}
.b-fail{background:#B91C1C}
.b-pass{background:var(--ok);color:#04110d}
.b-na{background:var(--panel2);color:var(--muted);border:1px solid var(--line)}
.rowbtn{font-size:.72rem;padding:.15rem .45rem;min-height:26px}
.cmp{width:.95rem;height:.95rem;accent-color:var(--accent)}
.pager{display:flex;gap:.5rem;align-items:center;justify-content:flex-end;
  padding:.5rem .2rem;font-size:.8rem;color:var(--muted);flex-wrap:wrap}
.pager select{font:inherit;font-size:.78rem;padding:.2rem .3rem;border-radius:6px;
  border:1px solid var(--line);background:var(--bg);color:var(--fg)}
.emptystate{padding:2rem 1rem;color:var(--muted);text-align:center;white-space:normal}
.emptystate b{color:var(--fg)}

/* ---------- columns popover ---------- */
.colpop{position:relative}
.colpop .ms-pop{left:auto;right:0;min-width:15rem}

/* ---------- presets / paths ---------- */
.paths{margin:0 0 .9rem}
  .paths summary{font-size:.95rem;font-weight:600;cursor:pointer;margin:0 0 .35rem}
  .paths summary:hover{color:var(--accent)}
.paths .note{font-size:.78rem;color:var(--muted);margin:.15rem 0 .5rem;max-width:80rem}
.path-grid{display:flex;flex-wrap:wrap;gap:.4rem}
.path-btn{font:inherit;font-size:.78rem;padding:.32rem .6rem;border:1px solid var(--line);
  border-radius:999px;background:var(--bg);color:var(--fg);cursor:pointer}
.path-btn:hover{border-color:var(--accent)}
.path-btn[aria-pressed=true]{background:var(--accent);border-color:var(--accent);
  color:var(--accent-ink);font-weight:600}
#path-desc{border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:8px;background:var(--panel);padding:.6rem .8rem;margin:.6rem 0 0;
  font-size:.82rem;white-space:normal}
#path-desc h3{margin:0 0 .3rem;font-size:.88rem}
#path-desc .pl{margin:.25rem 0;color:var(--muted)}

/* ---------- featured paths / platform strip / quantization note ---------- */
.featured{display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;margin:0 0 .6rem}
.featured-label{font-size:.78rem;font-weight:600;color:var(--muted)}
.platform-strip{margin:0 0 .7rem;font-size:.78rem;color:var(--muted);line-height:1.5}
.quant-note{font-size:.72rem;color:var(--muted);margin:.3rem 0 .5rem;max-width:80rem}
.quant-note a{color:var(--accent)}
#path-desc .pl b{color:var(--fg)}

/* ---------- detail drawer ---------- */
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(560px,100vw);z-index:80;
  background:var(--bg);border-left:1px solid var(--line);box-shadow:var(--shadow);
  transform:translateX(102%);transition:transform .18s ease;overflow-y:auto;
  padding:1rem 1.1rem 2rem}
.drawer.open{transform:translateX(0)}
.drawer h2{font-size:1rem;margin:0 0 .2rem}
.drawer .dsub{color:var(--muted);font-size:.8rem;margin:0 0 .7rem}
.dsec{margin:0 0 .8rem}
.dsec h3{font-size:.72rem;text-transform:uppercase;letter-spacing:.05em;
  color:var(--muted);margin:0 0 .3rem;border-bottom:1px solid var(--line);padding-bottom:.2rem}
.kv{display:grid;grid-template-columns:max-content 1fr;gap:.18rem .8rem;font-size:.8rem}
.kv dt{font-weight:600;color:var(--muted);white-space:nowrap}
.kv dd{margin:0;white-space:normal;word-break:break-word}
.scope{font-size:.78rem;color:var(--warn);font-weight:600}
.ref{font-size:.76rem;color:var(--muted);word-break:break-word;white-space:normal}
.d-actions{display:flex;gap:.4rem;flex-wrap:wrap;margin:.4rem 0 .8rem}
.related{list-style:none;margin:.2rem 0;padding:0;font-size:.78rem}
.related li{padding:.15rem 0;border-bottom:1px dotted var(--line);white-space:normal}
.drawer-close{position:sticky;top:0;float:right}

/* ---------- comparison tray + view ---------- */
.tray{position:fixed;left:0;right:0;bottom:0;z-index:70;background:var(--panel);
  border-top:1px solid var(--line);box-shadow:0 -4px 16px rgba(15,23,42,.10);
  padding:.5rem .9rem;display:none;gap:.5rem;align-items:center;flex-wrap:wrap}
.tray.show{display:flex}
.tray .t-chips{display:flex;gap:.35rem;flex-wrap:wrap;flex:1}
.cmpbox{border:1px solid var(--line);border-radius:10px;background:var(--panel);
  padding:.9rem 1rem;margin:0 0 1rem}
.cmpbox h2{font-size:1rem;margin:0 0 .5rem}
.cmp-kind{display:inline-block;border:1.5px solid;border-radius:999px;
  padding:.15rem .6rem;font-size:.8rem;font-weight:700;margin:0 0 .4rem}
.cmp-kind-a{color:#0072B2;border-color:#0072B2}
.cmp-kind-b{color:#0F766E;border-color:#0F766E}
.cmp-kind-c{color:#9A3412;border-color:#9A3412}
.cmp-kind-d{color:#6D28D9;border-color:#6D28D9}
.cmp-kind-e{color:#B91C1C;border-color:#B91C1C}
.cmp-kind-f{color:#475569;border-color:#475569}
[data-theme=dark] .cmp-kind-a{color:#58a6ff;border-color:#58a6ff}
[data-theme=dark] .cmp-kind-b{color:#39d2c0;border-color:#39d2c0}
[data-theme=dark] .cmp-kind-c{color:#f0883e;border-color:#f0883e}
[data-theme=dark] .cmp-kind-d{color:#bc8cff;border-color:#bc8cff}
[data-theme=dark] .cmp-kind-e{color:#f85149;border-color:#f85149}
[data-theme=dark] .cmp-kind-f{color:#9ca3af;border-color:#9ca3af}
.cmp-cards{display:grid;gap:.6rem;margin:.5rem 0;
  grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.cmp-card{border:1px solid var(--line);border-radius:8px;background:var(--bg);
  padding:.6rem .7rem;font-size:.78rem}
.cmp-card h3{margin:0 0 .3rem;font-size:.82rem}
.cmp-card .l2{color:var(--muted)}
.cmp-table th{position:static}
.cmp-table td.diff{background:var(--chip-bg)}
.difflist{margin:.2rem 0 .5rem;padding-left:1.2rem;font-size:.8rem}
.difflist li{margin:.1rem 0;white-space:normal}
.cmp-charts{margin-top:.7rem}
.vbars{list-style:none;margin:.4rem 0;padding:0}
.vrow{display:grid;grid-template-columns:minmax(10rem,26rem) 1fr;gap:.5rem;
  align-items:center;margin:.25rem 0}
.vlabel{font-size:.76rem;white-space:normal}
.vbar{position:relative;height:.85rem;background:var(--panel2);border-radius:4px}
.vfill{position:absolute;top:0;bottom:0;background:var(--accent);border-radius:4px}
.vfill.vrange{background:var(--warn)}
@media (max-width:600px){.vrow{grid-template-columns:1fr}}

/* ---------- misc ---------- */
.visuals{border:1px solid var(--line);border-radius:10px;background:var(--panel);
  padding:.8rem .9rem;margin:0 0 1rem}
.visuals h2{font-size:.95rem;margin:0 0 .4rem}
.vgroup{margin:0 0 .9rem}
.vgroup h3{font-size:.84rem;margin:0 0 .25rem}
.vmeta{font-size:.76rem;color:var(--muted);margin:.15rem 0;white-space:normal;
  word-break:break-word}
footer{padding:1rem 1.25rem;border-top:1px solid var(--line);color:var(--muted);
  font-size:.78rem}
footer a{color:var(--accent)}
.note{margin:.3rem 0}
.ws-panel{margin:.6rem auto;font-size:.8rem}
.ws-panel details{border:1px solid var(--line);border-radius:8px;background:var(--panel);
  padding:.4rem .8rem}
.ws-panel summary{cursor:pointer;color:var(--muted)}
.ws-panel ul{columns:2;column-gap:2rem}
@media (max-width:700px){.ws-panel ul{columns:1}}
.toast{position:fixed;bottom:4.2rem;left:50%;transform:translateX(-50%);z-index:99;
  background:var(--fg);color:var(--bg);padding:.4rem .9rem;border-radius:8px;
  font-size:.8rem;opacity:0;transition:opacity .2s;pointer-events:none}
.toast.show{opacity:.95}
</style>
</head>
<body>
<header>
  <div class="wrap">
    <div class="hd">
      <h1>Benchmark explorer</h1>
      <p class="sub">Filter, inspect, compare, and download the measured
      benchmark evidence for <code>local-ai-infrastructure</code>.
      Historical research data only.</p>
      <nav class="hd-links" aria-label="Repository documentation">
        <a href="https://github.com/thornetech/local-ai-infrastructure">repository</a>
        <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/README.md">research index</a>
        <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/methodology.md">methodology</a>
        <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/findings.md">findings</a>
        <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/case-studies">case studies</a>
        <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/corrections.md">corrections</a>
      </nav>
      <button type="button" class="btn theme-btn" id="theme-toggle"
        aria-label="Toggle light and dark theme">Dark</button>
    </div>
    <details class="scope">
      <summary>Dataset scale, scope &amp; hardware</summary>
      <p class="scale">__SCALE_STRIP__</p>
      <p class="scope-note">Every row is a measured / derived /
      historically-documented / estimated record from the sanitized
      dataset; synthetic fixture output is separate and not shown here.
      Results are identified by model, quantization, engine, and workload —
      not by internal campaign codes.</p>
    </details>
    <div class="toolbar" role="search">
      <div class="searchbox">
        <input type="search" id="f-search" autocomplete="off"
          placeholder="Search metric, workload, model, quantization, engine, evidence, source ref, limitations…">
      </div>
      <div class="viewtabs" role="group" aria-label="View">
        <button type="button" data-view="table" aria-pressed="true">Table</button>
        <button type="button" data-view="charts" aria-pressed="false">Charts</button>
        <button type="button" data-view="compare" aria-pressed="false">Compare</button>
      </div>
      <div class="colpop ms" id="cols-wrap">
        <button type="button" id="cols-btn" aria-haspopup="true" aria-expanded="false">
          Columns <span class="caret">▾</span></button>
        <div class="ms-pop">
          <div class="ms-list" id="cols-list"></div>
          <div class="ms-actions">
            <button type="button" class="btn" id="cols-default">Default set</button>
          </div>
        </div>
      </div>
      <button type="button" class="btn" id="f-csv">Export CSV</button>
      <button type="button" class="btn" id="f-json">Export JSON</button>
      <button type="button" class="btn" id="f-reset">Reset all</button>
    </div>
  </div>
</header>

<div class="wrap">
<div class="layout">
<aside aria-label="Filters">
  <h2>Filters</h2>
  <div id="filter-groups"></div>
  <details class="adv" id="adv-filters">
    <summary>Advanced filters</summary>
    <div class="inner" id="adv-filter-groups"></div>
  </details>
  <h2>Numeric ranges</h2>
  <div class="fgroup"><span class="glabel" id="lbl-ctx">Context length (tokens)</span>
    <div class="range-row">
      <input type="number" id="r-ctx-min" aria-labelledby="lbl-ctx" placeholder="min" step="any" min="0">
      <span>–</span>
      <input type="number" id="r-ctx-max" aria-labelledby="lbl-ctx" placeholder="max" step="any" min="0">
    </div></div>
  <div class="fgroup"><span class="glabel" id="lbl-conc">Concurrency (requests)</span>
    <div class="range-row">
      <input type="number" id="r-conc-min" aria-labelledby="lbl-conc" placeholder="min" step="1" min="0">
      <input type="number" id="r-conc-max" aria-labelledby="lbl-conc" placeholder="max" step="1" min="0">
    </div></div>
  <div class="fgroup"><span class="glabel" id="lbl-val">Metric value</span>
    <div class="range-row">
      <input type="number" id="r-val-min" aria-labelledby="lbl-val" placeholder="min" step="any">
      <span>–</span>
      <input type="number" id="r-val-max" aria-labelledby="lbl-val" placeholder="max" step="any">
    </div>
    <p class="note" style="font-size:.72rem;color:var(--muted)">Range rows
    (min–max records) match when their recorded interval intersects the
    range; never a midpoint.</p></div>
</aside>

<main>
  <p class="platform-strip">Reference platform (historical, single-host):
  2× RTX 5090 32 GiB · AMD Threadripper PRO 5955WX · 128 GB DDR4 ECC
  quad-channel · PCIe Gen4 x16 per GPU · no NVLink · patched PCIe P2P.</p>
  <details class="paths" id="paths-fold">
    <summary id="paths-title">Research paths</summary>
    <p class="note">Curated entry points over the same verified data: each
    path states its research question, applies a deterministic filter
    state (shareable via the URL), and lists its evidence scope and
    limitations. Only paths supported by retained measurements are exposed.
    Manual filtering clears the active path; the fold opens automatically
    while a path is active.</p>
    <div class="path-grid" id="path-buttons" role="group" aria-labelledby="paths-title"></div>
    <div id="path-desc" hidden></div>
  </details>

  <div class="featured" id="featured-paths" role="group"
    aria-label="Featured research paths">
    <span class="featured-label">Featured paths:</span>
  </div>

  <div class="chips" id="chips" aria-live="polite"></div>
  <p class="status" id="status" aria-live="polite"></p>

  <section id="view-table" aria-label="Measurement table">
    <p class="note quant-note">Quantization column: weight precision on the
    first line; the second line labels the separate recorded dimensions —
    KV-cache precision and dense-layer form — never merged with weight
    precision (<a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/data/schema.md">schema</a>).</p>
    <div class="tablewrap">
      <table id="results" aria-label="Measured benchmark records — the numeric source of truth">
        <thead><tr id="thead-row"></tr></thead>
        <tbody id="tbody"></tbody>
      </table>
    </div>
    <div class="pager">
      <label for="page-size">Rows per page</label>
      <select id="page-size">
        <option>25</option><option selected>50</option>
        <option>100</option><option>250</option>
      </select>
      <button type="button" class="btn" id="page-prev">← Prev</button>
      <span id="page-info"></span>
      <button type="button" class="btn" id="page-next">Next →</button>
    </div>
  </section>

  <section class="visuals" id="view-charts" hidden aria-labelledby="charts-title">
    <h2 id="charts-title">Visual comparison</h2>
    <div id="charts-body"></div>
  </section>

  <section class="cmpbox" id="view-compare" hidden aria-labelledby="compare-title">
    <h2 id="compare-title">Comparison</h2>
    <div id="compare-out"></div>
  </section>
</main>
</div>
</div>
__WS_PANEL__

<div class="tray" id="tray" role="region" aria-label="Comparison selection">
  <strong style="font-size:.8rem">Compare (2–4):</strong>
  <div class="t-chips" id="tray-chips"></div>
  <button type="button" class="btn primary" id="tray-compare">Compare selected</button>
  <button type="button" class="btn" id="tray-clear">Clear</button>
</div>

<div class="drawer" id="drawer" role="dialog" aria-modal="false"
     aria-labelledby="detail-title" hidden>
  <button type="button" class="btn drawer-close" id="detail-close">Close ✕</button>
  <h2 id="detail-title">Measurement detail</h2>
  <p class="dsub" id="detail-sub"></p>
  <div class="d-actions">
    <button type="button" class="btn" id="detail-copy">Copy reference</button>
    <button type="button" class="btn" id="detail-compare">Add to comparison</button>
  </div>
  <div id="detail-body"></div>
</div>

<div class="toast" id="toast" role="status" aria-live="polite"></div>

<footer class="wrap">
  <p class="note"><strong>Provenance.</strong> Data is generated
  deterministically from <code>data/measurements.csv</code> and
  <code>data/evidence-index.csv</code> by
  <code>generate_explorer.py</code>; the quality gate byte-compares this file
  against a fresh regeneration. No benchmark value is hand-maintained here.
  Empty metadata is shown as “(unrecorded)” and can be filtered explicitly —
  rows are never hidden for missing metadata unless you filter on a
  dimension whose value they lack.</p>
  <p class="note"><strong>Comparison guard.</strong> Measurements can be
  compared only when they share the same metric and unit; other pairs are
  refused with a reason. Same-campaign pairs are typed before any percentage
  is shown: controlled configuration, context-scaling, concurrency-scaling (a
  load change, not an equivalent-workload pair), different-workload
  (not controlled), or confounded (several material conditions differ, or
  one is missing). Cross-campaign pairs are shown side-by-side as
  historical reference only — never as a percentage delta or a winner.
  Every material difference is listed before any delta. Percentage deltas
  are computed only for simple scalar values; ranges, compounds, and
  non-numeric values are shown raw. Campaign letters and eras are never
  spliced.</p>
  <p class="note"><strong>Scope.</strong> Power/energy rows are GPU telemetry
  (never whole-system wall power); the 600 W figure elsewhere in the study
  is a configured limit, not consumption. See
  <a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/power-and-efficiency.md">power-and-efficiency.md</a>.
  Long-context quality evidence is retrieval-only; no million-token
  reasoning evaluation exists. Nominal context targets and actual tokenized
  prompt lengths are distinct and labeled per row.</p>
  <p class="note"><strong>Hosting.</strong> This is a static, self-contained
  page (no backend, no tracking, no analytics, no remote scripts). It is
  published via GitHub Pages from the main branch by
  <code>.github/workflows/pages.yml</code> (allowlisted two-file artifact,
  inspected before publishing; validation-gated):
  <a href="https://thornetech.github.io/local-ai-infrastructure/explorer/">thornetech.github.io/local-ai-infrastructure/explorer</a>.
  It can equally be opened directly from an extracted archive or served
  locally; the data is embedded, so offline use is unaffected. Filter state
  lives in the URL hash (shareable; browser back/forward works).</p>
</footer>

<script type="application/json" id="explorer-data">__EXPLORER_DATA__</script>
<script>
"use strict";
(function(){
  var DATA;
  try{
    DATA=JSON.parse(document.getElementById("explorer-data").textContent);
  }catch(err){
    document.getElementById("tbody").innerHTML=
      '<tr><td class="emptystate"><b>Explorer data failed to parse.</b> '+
      'The embedded dataset is corrupt; regenerate index.html with '+
      'generate_explorer.py (the quality gate byte-compares it).</td></tr>';
    return;
  }
  var FIELDS=DATA.fields;
  var ROWS=DATA.measurements.map(function(arr){
    var o={};for(var i=0;i<FIELDS.length;i++){o[FIELDS[i]]=arr[i];}return o;});
  var EVFIELDS=DATA.evidence_fields||[];
  var EVIDENCE=(DATA.evidence||[]).map(function(arr){
    var o={};for(var i=0;i<EVFIELDS.length;i++){o[EVFIELDS[i]]=arr[i];}return o;});
  var ROW_BY_ID={};ROWS.forEach(function(r){ROW_BY_ID[r.measurement_id]=r;});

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
  function engineFamily(v){
    v=(v||"").toLowerCase();
    if(v.indexOf("unresolved")!==-1)return "unresolved (basalt-or-vLLM era; C34)";
    if(v.indexOf("basalt")!==-1)return "basalt";
    return "unrecorded";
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
    if(/524288|512/.test(c))return "512K";
    if(/262144|256/.test(c))return "256K";
    if(/131072|128000|128/.test(c))return "128K";
    if(/65536|64/.test(c))return "64K";
    if(/32768|32/.test(c))return "32K";
    if(/16384|16/.test(c))return "16K";
    return "other";
  }
  function vclassBadge(c){
    var cls={"MEASURED":"b-measured","DERIVED":"b-derived",
      "HISTORICALLY DOCUMENTED":"b-hist","ESTIMATED":"b-est"}[c]||"b-derived";
    var label={"MEASURED":"Measured","DERIVED":"Derived",
      "HISTORICALLY DOCUMENTED":"Historical","ESTIMATED":"Estimated"}[c]||c;
    return '<span class="badge '+cls+'">'+esc(label)+"</span>";
  }
  function dispBadge(d){
    d=(d||"").trim();
    if(d==="")return '<span class="badge b-na">(unrecorded)</span>';
    var cls={pass:"b-pass",fail:"b-fail",rejected:"b-fail",
      "not-promoted":"b-fail","negative-result":"b-fail",
      promoted:"b-pass",control:"b-na"}[d]||"b-na";
    return '<span class="badge '+cls+'">'+esc(d)+"</span>";
  }
  function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(ch){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[ch];});}
  function unrec(v){v=String(v==null?"":v).trim();return v===""?"(unrecorded)":v;}

  // --- Range-aware value formatting (exact strings; no midpoint) ---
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
  // The measurement's own gpu_config is authoritative wherever it is
  // recorded. Records without a measurement-level config fall back to the
  // evidence gpu_placement text, per the schema convention. per-record /
  // n-a / empty / ambiguous text buckets as "unspecified"; text mentioning
  // both single and dual/peer does not over-claim.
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
  // --- workload family for filters and comparison typing ------------------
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
  // Workload TYPE family (task-class dimension): deterministic keyword
  // rules over the raw workload + metric text; the raw strings stay
  // authoritative and searchable.
  function workloadType(r){
    var s=((r.workload||"")+" "+(r.metric||"")).toLowerCase();
    if(/needle|niah|retrieval|passcode/.test(s))return "retrieval";
    if(/tool[- ]probe|tool_call|tools_call|gate-serve|acceptance|probe/.test(s))return "tool-use / acceptance";
    if(/vision|image|infographic/.test(s))return "vision";
    if(/coding|code_|math|logic|json|exact|eval_task|task suite|16-task/.test(s))return "coding / reasoning tasks";
    if(/concurrency|c=\d|sweep/.test(s))return "concurrency";
    if(/niah/.test(s))return "retrieval";
    if(/conv|struct|prose/.test(s)&&(r.unit||"")==="tok/s")return "fixture decode / prefill";
    if(/telemetry|power|temp|vram|utilization|clock/.test(s))return "telemetry";
    if(/training|capture|loss|identity|soup|interpolation/.test(s))return "training / losslessness";
    if(/prefill/.test(s))return "prefill";
    if(/conversion|verify|pack/.test(s))return "conversion / identity";
    return "other / unclassified";
  }
  function specSummary(r){
    var m=(r.spec_method||"").trim();
    var w=(r.spec_width||"").trim();
    if(m===""&&!(r.spec_config||"").trim())return "";
    if(m==="")return (r.spec_config||"").trim();
    return m+(w?" spec-"+w:"");
  }

  // --- filter dimensions --------------------------------------------------
  // Each dimension: id, label, primary flag, and a value(r) derivation.
  // "(unrecorded)" is an explicit selectable bucket wherever a field can
  // be empty — filters never silently hide rows for missing metadata.
  var UNREC="(unrecorded)";
  function fieldDim(id,label,primary,field){
    return {id:id,label:label,primary:primary,
      value:function(r){var v=String(r[field]||"").trim();return v||UNREC;}};
  }
  var DIMENSIONS=[
    // primary
    fieldDim("family","Model family",true,"model_family"),
    fieldDim("model","Exact model",true,"model_exact"),
    fieldDim("variant","Model variant / pack",true,"model_variant"),
    fieldDim("weightq","Weight quantization",true,"weight_quant"),
    fieldDim("kvq","KV-cache quantization",true,"kv_quant"),
    {id:"engine",label:"Inference engine",primary:true,
      value:function(r){return engineFamily(r.engine_version);}},
    {id:"enginever",label:"Engine version",primary:true,
      value:function(r){return engineEra(r.engine_version);}},
    fieldDim("gpumodel","GPU model",true,"gpu_model"),
    fieldDim("gpucount","GPU count",true,"gpu_count"),
    fieldDim("serving","Serving mode",true,"serving_mode"),
    {id:"gpuconfig",label:"GPU configuration",primary:true,static:true,
      value:function(r){return gpuConfig(r);},
      // Closed schema-documented bucket vocabulary; the static option
      // markup below keeps the historical option-value contract.
      options:['<label><input type="checkbox" value="single">single</label>',
               '<label><input type="checkbox" value="dual">dual (peer / layer-split)</label>',
               '<label><input type="checkbox" value="independent-instances">independent-instances</label>',
               '<label><input type="checkbox" value="unspecified">unspecified (conservative bucket)</label>']},
    fieldDim("metric","Metric",true,"metric"),
    {id:"ctx",label:"Context depth (coarse)",primary:true,
      value:function(r){return contextBucket(r.context_length);}},
    fieldDim("concsem","Concurrency semantics",true,"concurrency_semantics"),
    {id:"workload",label:"Workload family",primary:true,
      value:function(r){var f=workloadType(r);return f||UNREC;}},
    // advanced
    {id:"spec",label:"Speculative decoding",primary:false,
      value:function(r){var m=String(r.spec_method||"").trim();
        if(m)return m;
        if(String(r.spec_config||"").trim())return "config recorded";
        return UNREC;}},
    fieldDim("drafter","Drafter",false,"drafter_model"),
    fieldDim("calibration","Calibration variant",false,"calibration_variant"),
    fieldDim("architecture","Architecture",false,"architecture"),
    fieldDim("powerlimit","Power limit (configured)",false,"power_limit_w"),
    fieldDim("p2p","P2P status",false,"p2p_status"),
    fieldDim("cache","Cache state",false,"cache_state"),
    fieldDim("campaign","Campaign era",false,"campaign"),
    fieldDim("vclass","Measurement classification",false,"verification_class"),
    fieldDim("evclass","Evidence classification",false,"evidence_vclass"),
    fieldDim("disposition","Disposition",false,"disposition"),
    {id:"unitfam",label:"Measurement type",primary:false,
      value:function(r){return unitFamily(r.unit);}},
    fieldDim("dataclass","Data class",false,"data_class"),
    fieldDim("gpuscope","GPU scope",false,"gpu_scope"),
    fieldDim("provider","Pack provider",false,"pack_provider"),
    fieldDim("variantclass","Variant class",false,"variant_class"),
    fieldDim("denseq","Dense quantization",false,"dense_quant"),
    fieldDim("drafterq","Drafter quantization",false,"drafter_quant"),
    fieldDim("maxrun","Max running requests",false,"max_running_requests"),
    {id:"tuning",label:"Tuning configuration",primary:false,
      value:function(r){return String(r.tuning_config||"").trim()?"recorded":UNREC;}},
    {id:"ctxnum",label:"Context token accounting",primary:false,
      value:function(r){
        if(String(r.context_actual_tokens||"").trim()!=="")
          return "actual tokens recorded";
        if(String(r.context_nominal||"").trim()!=="")
          return "nominal target only";
        return UNREC;}}
  ];
  var DIM_BY_ID={};DIMENSIONS.forEach(function(d){DIM_BY_ID[d.id]=d;});
  // Option universe per dimension: every value observed across the full
  // dataset (so facet-filtered options with zero results stay visible
  // and countable); static dimensions use their declared list.
  var DIM_UNIVERSE={};
  DIMENSIONS.forEach(function(d){
    if(d.static){
      DIM_UNIVERSE[d.id]=d.options.map(function(o){
        var m=o.match(/value="([^"]+)"/);return m?m[1]:"";});
    }else{
      var s={};ROWS.forEach(function(r){s[d.value(r)]=1;});
      DIM_UNIVERSE[d.id]=Object.keys(s).sort();
    }
  });

  // --- state ----------------------------------------------------------------
  var state={
    f:{},            // dimId -> array of selected values
    ranges:{ctx:[null,null],conc:[null,null],val:[null,null]},
    q:"",
    sort:null,       // [colId, "asc"|"desc"]
    page:1,
    pageSize:50,
    view:"table",
    preset:null,
    cmp:[],          // measurement ids (max 4)
    detail:null,
    columns:null     // visible column ids (null = defaults)
  };
  var UNDEF=UNREC; // alias used in option markup

  // --- multi-select filter component --------------------------------------
  function buildMs(dim,host){
    var wrap=document.createElement("div");
    wrap.className="ms fgroup";
    wrap.id="ms-"+dim.id;
    var btn=document.createElement("button");
    btn.type="button";
    btn.setAttribute("aria-haspopup","true");
    btn.setAttribute("aria-expanded","false");
    btn.id="msbtn-"+dim.id;
    btn.innerHTML='<span class="lbl">'+esc(dim.label)+'</span>'+
      '<span><span class="cnt"></span> <span class="caret">▾</span></span>';
    var pop=document.createElement("div");
    pop.className="ms-pop";
    var search=document.createElement("input");
    search.type="search";
    search.placeholder="Search "+dim.label.toLowerCase()+"…";
    search.setAttribute("aria-label","Search "+dim.label+" options");
    var list=document.createElement("div");
    list.className="ms-list";
    var actions=document.createElement("div");
    actions.className="ms-actions";
    var clr=document.createElement("button");
    clr.type="button";clr.className="btn";clr.textContent="Clear this filter";
    clr.addEventListener("click",function(){
      state.f[dim.id]=[];syncMs(dim);manualChange();});
    actions.appendChild(clr);
    pop.appendChild(search);pop.appendChild(list);pop.appendChild(actions);
    wrap.appendChild(btn);wrap.appendChild(pop);
    host.appendChild(wrap);

    // Facet counts: conditioned on every OTHER active filter (plus the
    // search query and numeric ranges) — a dimension never zeroes its
    // own options. The option universe is the full dataset vocabulary,
    // so options excluded by other filters stay visible with a zero
    // count instead of disappearing.
    function counts(){
      var c={};
      ROWS.forEach(function(r){
        if(!facetBasePasses(r,dim.id))return;
        var v=dim.value(r);
        c[v]=(c[v]||0)+1;});
      return c;
    }
    function optLabel(v,n,checked){
      return '<label'+(n===0?' class="zero" title="0 rows under the '+
        'other active filters"':"")+'><input type="checkbox" value="'+
        esc(v)+'"'+(checked?" checked":"")+'>'+esc(v)+
        '<span class="n">'+n+"</span></label>";
    }
    function renderList(){
      var c=counts();
      var vals=DIM_UNIVERSE[dim.id];
      if(dim.static){
        // Closed vocabulary: render the static option markup, ordered by
        // the dimension's declared list, with live counts appended.
        list.innerHTML=dim.options.map(function(o){
          var m=o.match(/value="([^"]+)"/);
          var v=m?m[1]:"";
          var n=c[v]||0;
          var checked=(state.f[dim.id]||[]).indexOf(v)!==-1;
          var out=o.replace("</label>",
            '<span class="n">'+n+"</span></label>").replace(
            '<input type="checkbox"',
            '<input type="checkbox"'+(checked?" checked":""));
          if(n===0)out=out.replace("<label>",
            '<label class="zero" title="0 rows under the other active filters">');
          return out;
        }).join("");
      }else{
        list.innerHTML=vals.map(function(v){
          var n=c[v]||0;
          var checked=(state.f[dim.id]||[]).indexOf(v)!==-1;
          return optLabel(v,n,checked);
        }).join("");
      }
      Array.prototype.forEach.call(list.querySelectorAll("input[type=checkbox]"),
        function(cb){
          cb.addEventListener("change",function(){
            var v=cb.value;
            var sel=state.f[dim.id]||[];
            if(cb.checked){if(sel.indexOf(v)===-1)sel.push(v);}
            else{sel=sel.filter(function(x){return x!==v;});}
            state.f[dim.id]=sel;
            manualChange();
          });
        });
    }
    function syncBtn(){
      var sel=state.f[dim.id]||[];
      btn.querySelector(".cnt").textContent=sel.length?String(sel.length):"";
      btn.querySelector(".lbl").textContent=
        sel.length?dim.label+" ("+sel.length+")":dim.label;
    }
    search.addEventListener("input",function(){
      var q=search.value.trim().toLowerCase();
      Array.prototype.forEach.call(list.querySelectorAll("label"),function(l){
        l.classList.toggle("hide",q!==""&&
          l.textContent.toLowerCase().indexOf(q)===-1);});
    });
    btn.addEventListener("click",function(e){
      e.stopPropagation();
      var open=wrap.classList.toggle("open");
      btn.setAttribute("aria-expanded",open?"true":"false");
      if(open){renderList();syncBtn();search.focus();}
    });
    document.addEventListener("click",function(e){
      if(!wrap.contains(e.target)){
        wrap.classList.remove("open");
        btn.setAttribute("aria-expanded","false");
      }});
    wrap.addEventListener("keydown",function(e){
      if(e.key==="Escape"){wrap.classList.remove("open");
        btn.setAttribute("aria-expanded","false");btn.focus();}
    });
    return {sync:function(){syncBtn();renderListIfOpen(dim,renderList);}};
  }
  function renderListIfOpen(dim,fn){
    var wrap=document.getElementById("ms-"+dim.id);
    if(wrap&&wrap.classList.contains("open"))fn();
  }
  var MS_COMPONENTS={};
  function buildFilters(){
    var prim=document.getElementById("filter-groups");
    var adv=document.getElementById("adv-filter-groups");
    DIMENSIONS.forEach(function(d){
      var comp=buildMs(d,d.primary?prim:adv);
      MS_COMPONENTS[d.id]=comp;
    });
  }

  // --- numeric parsing for ranges ------------------------------------------
  function ctxNumber(c){
    c=String(c||"").trim();
    if(c==="")return null;
    var m=c.match(/(\d+(?:\.\d+)?)\s*([KkMm])?/);
    if(!m)return null;
    var n=parseFloat(m[1]);
    if(!isFinite(n))return null;
    if(m[2])n*= (m[2].toUpperCase()==="K"?1e3:1e6);
    return n;
  }
  function rowNumber(r){
    var v=String(r.value==null?"":r.value).trim();
    if(v!==""&&isScalar(v))return [parseFloat(v),parseFloat(v)];
    var mn=String(r.value_min==null?"":r.value_min).trim();
    var mx=String(r.value_max==null?"":r.value_max).trim();
    if(mn!==""&&mx!==""&&isScalar(mn)&&isScalar(mx))
      return [parseFloat(mn),parseFloat(mx)];
    if(mn!==""&&isScalar(mn))return [parseFloat(mn),Infinity];
    if(mx!==""&&isScalar(mx))return [-Infinity,parseFloat(mx)];
    return null;
  }
  function concNumber(r){
    var c=String(r.concurrency==null?"":r.concurrency).trim();
    return c!==""&&/^\d+$/.test(c)?parseInt(c,10):null;
  }

  // --- filtering (OR within a dimension, AND across dimensions) -----------
  var lastExcluded={ctx:0,conc:0,val:0};
  // Range evaluation shared by the result filter and the facet-count
  // base: the first range that excludes the row, or null. Rows without
  // a parseable number are excluded by an active range (counted for
  // the status line), never treated as zero.
  function rangeExclusion(r){
    var rc=state.ranges.ctx, rn=state.ranges.conc, rv=state.ranges.val;
    if(rc[0]!==null||rc[1]!==null){
      var n=ctxNumber(r.context_length);
      if(n===null)return "ctx";
      if(rc[0]!==null&&n<rc[0])return "ctx";
      if(rc[1]!==null&&n>rc[1])return "ctx";
    }
    if(rn[0]!==null||rn[1]!==null){
      var c=concNumber(r);
      if(c===null)return "conc";
      if(rn[0]!==null&&c<rn[0])return "conc";
      if(rn[1]!==null&&c>rn[1])return "conc";
    }
    if(rv[0]!==null||rv[1]!==null){
      var iv=rowNumber(r);
      if(iv===null)return "val";
      if(rv[0]!==null&&iv[1]<rv[0])return "val";
      if(rv[1]!==null&&iv[0]>rv[1])return "val";
    }
    return null;
  }
  function queryOk(r){
    var q=state.q.trim().toLowerCase();
    return !q||searchHay(r).indexOf(q)!==-1;
  }
  function matchesDims(r){
    for(var id in state.f){
      var sel=state.f[id];
      if(!sel||!sel.length)continue;
      var dim=DIM_BY_ID[id];
      if(!dim)continue;
      if(sel.indexOf(dim.value(r))===-1)return false;
    }
    return true;
  }
  function searchHay(r){
    return (r.measurement_id+" "+r.evidence_id+" "+r.metric+" "+r.workload+" "+
      r.model+" "+r.quantization+" "+r.engine_version+" "+r.baseline+" "+
      r.source_ref+" "+r.gpu_config+" "+r.gpu_placement+" "+gpuConfig(r)+" "+
      r.evidence_purpose+" "+r.campaign+" "+r.unit+" "+r.context_length+" "+
      r.limitations+" "+(r.derivation||"")+" "+(r.model_family||"")+" "+
      (r.model_variant||"")+" "+(r.weight_quant||"")+" "+(r.kv_quant||"")+" "+
      (r.drafter_model||"")+" "+(r.disposition||"")+" "+
      (r.context_nominal||"")+" "+(r.tuning_config||"")+" "+
      (r.serving_mode||"")+" "+(r.spec_method||"")+" "+
      (r.model_exact||"")+" "+(r.variant_class||"")).toLowerCase();
  }
  // Facet-count base: every active constraint EXCEPT the dimension being
  // counted (a dimension's own multi-select never zeroes its options,
  // preserving OR-within-dimension semantics), plus the search query and
  // the numeric ranges. Single source of truth for the option counts.
  function facetBasePasses(r,excludeId){
    for(var id in state.f){
      if(id===excludeId)continue;
      var sel=state.f[id];
      if(!sel||!sel.length)continue;
      var dim=DIM_BY_ID[id];
      if(!dim)continue;
      if(sel.indexOf(dim.value(r))===-1)return false;
    }
    return rangeExclusion(r)===null&&queryOk(r);
  }
  function filtered(){
    lastExcluded={ctx:0,conc:0,val:0};
    return ROWS.filter(function(r){
      if(!matchesDims(r))return false;
      var ex=rangeExclusion(r);
      if(ex){lastExcluded[ex]++;return false;}
      return queryOk(r);
    });
  }

  // --- columns -------------------------------------------------------------
  var COLUMNS=[
    {id:"cmp",label:"",always:true},
    {id:"id",label:"ID"},
    {id:"model",label:"Model",def:true},
    {id:"quant",label:"Quantization",def:true},
    {id:"engine",label:"Engine",def:true},
    {id:"metric",label:"Metric",def:true},
    {id:"value",label:"Value",def:true,numeric:true},
    {id:"context",label:"Context",def:true,numeric:true},
    {id:"conc",label:"Concurrency",def:true,numeric:true},
    {id:"workload",label:"Workload",def:true},
    {id:"vclass",label:"Verification",def:true},
    {id:"disp",label:"Disposition",def:true},
    {id:"campaign",label:"Campaign era"},
    {id:"date",label:"Date"},
    {id:"evidence",label:"Evidence"},
    {id:"detail",label:"",always:true}
  ];
  function visibleColumns(){
    var sel=state.columns;
    return COLUMNS.filter(function(c){
      if(c.always)return true;
      if(!sel)return !!c.def;
      return sel.indexOf(c.id)!==-1;});
  }
  function colCell(r,col){
    switch(col.id){
      case "cmp":return '<td><input type="checkbox" class="cmp" data-id="'+
        esc(r.measurement_id)+'"'+
        (state.cmp.indexOf(r.measurement_id)!==-1?" checked":"")+
        ' aria-label="select '+esc(r.measurement_id)+' for comparison"></td>';
      case "id":return '<td><code>'+esc(r.measurement_id)+"</code></td>";
      case "model":{
        var fam=r.model_family||r.model||"";
        var v2=(r.model_variant||"")+(r.architecture?" · "+r.architecture:"");
        return '<td class="cfg"><div class="l1">'+esc(unrec(fam))+
          '</div><div class="l2">'+esc(v2||"")+"</div></td>";}
      case "quant":{
        var w=r.weight_quant||"";
        var kv=r.kv_quant||"";
        var l2=[kv?("KV-cache: "+kv):"",
                r.dense_quant?("dense form: "+r.dense_quant):"",
                r.drafter_quant?("drafter: "+r.drafter_quant):""]
          .filter(Boolean).join(" · ");
        var l1=w||(l2?"(weight precision unrecorded)":"(unrecorded)");
        var title=String(r.quantization||"").trim();
        return '<td class="cfg"'+(title?' title="recorded: '+esc(title)+'"':"")+
          '><div class="l1">'+esc(l1)+'</div><div class="l2">'+esc(l2)+
          "</div></td>";}
      case "engine":{
        var ev=engineEra(r.engine_version);
        var sp=specSummary(r);
        return '<td class="cfg"><div class="l1">'+esc(ev)+
          '</div><div class="l2">'+esc(sp||"")+"</div></td>";}
      case "metric":return "<td><code>"+esc(r.metric)+"</code></td>";
      case "value":{
        var t=isRangeRow(r)?' title="recorded as a min–max range; no single value"':"";
        return '<td class="num"'+t+">"+esc(fmtValueUnit(r))+"</td>";}
      case "context":{
        var extra=r.context_actual_tokens?
          '<div class="l2">actual '+esc(Number(r.context_actual_tokens).toLocaleString("en-US"))+" tok</div>":
          (r.context_nominal?'<div class="l2">nominal target</div>':"");
        return '<td class="cfg"><div class="l1">'+esc(unrec(r.context_length))+
          "</div>"+extra+"</td>";}
      case "conc":{
        var sem=r.concurrency_semantics?
          '<div class="l2">'+esc(r.concurrency_semantics)+"</div>":"";
        return '<td class="cfg"><div class="l1">'+esc(unrec(r.concurrency))+
          "</div>"+sem+"</td>";}
      case "workload":
        return '<td class="cfg" title="'+esc(r.workload)+'"><div class="l1">'+
          esc(r.workload||"(unrecorded)")+"</div></td>";
      case "vclass":return "<td>"+vclassBadge(r.verification_class)+"</td>";
      case "disp":return "<td>"+dispBadge(r.disposition)+"</td>";
      case "campaign":return "<td>"+esc(r.campaign)+"</td>";
      case "date":return "<td>"+esc(unrec(r.measurement_date))+"</td>";
      case "evidence":return '<td><code>'+esc(r.evidence_id)+"</code></td>";
      case "detail":return '<td><button type="button" class="btn rowbtn" data-id="'+
        esc(r.measurement_id)+'">view</button></td>';
    }
    return "<td></td>";
  }
  function sortVal(r,colId){
    switch(colId){
      case "value":{var iv=rowNumber(r);return iv?iv[0]:null;}
      case "context":return ctxNumber(r.context_length);
      case "conc":return concNumber(r);
      case "model":return r.model_family||r.model||"";
      case "quant":return r.weight_quant||"";
      case "engine":return engineEra(r.engine_version);
      case "date":return r.measurement_date||"";
      case "id":return r.measurement_id||"";
      default:return null;
    }
  }
  function sortRows(rows){
    if(!state.sort)return rows;
    var colId=state.sort[0], dir=state.sort[1]==="desc"?-1:1;
    var col=COLUMNS.filter(function(c){return c.id===colId;})[0];
    var numeric=col&&col.numeric;
    return rows.slice().sort(function(a,b){
      var av, bv;
      if(numeric){
        av=sortVal(a,colId);bv=sortVal(b,colId);
        if(av===null&&bv===null)return 0;
        if(av===null)return 1;   // unrecorded numeric sorts last, ascending
        if(bv===null)return -1;
        return (av-bv)*dir;
      }
      av=String(sortVal(a,colId)||"");bv=String(sortVal(b,colId)||"");
      if(av===bv){
        av=a.measurement_id;bv=b.measurement_id;}
      return av.localeCompare(bv)*dir;
    });
  }

  // --- rendering -----------------------------------------------------------
  function renderHead(){
    var cols=visibleColumns();
    var tr=document.getElementById("thead-row");
    tr.innerHTML=cols.map(function(c){
      if(c.always&&c.id==="cmp")return '<th scope="col" class="sr-only">Compare</th>';
      var arrow="";
      if(state.sort&&state.sort[0]===c.id)
        arrow='<span class="arrow">'+(state.sort[1]==="asc"?"▲":"▼")+"</span>";
      return '<th scope="col"><button type="button" data-col="'+c.id+
        '" title="Sort by '+esc(c.label)+'">'+esc(c.label)+" "+arrow+"</button></th>";
    }).join("");
  }
  function renderChips(){
    var host=document.getElementById("chips");
    var chips=[];
    DIMENSIONS.forEach(function(d){
      (state.f[d.id]||[]).forEach(function(v){
        chips.push([d.label+": "+v,"f",d.id,v]);});
    });
    ["ctx","conc","val"].forEach(function(k){
      var r=state.ranges[k];
      if(r[0]!==null||r[1]!==null){
        var lbl={ctx:"Context ≥/≤",conc:"Concurrency ≥/≤",val:"Value ≥/≤"}[k];
        chips.push([lbl+" "+(r[0]===null?"−∞":r[0])+" … "+(r[1]===null?"∞":r[1]),"r",k,""]);
      }
    });
    if(state.q.trim())chips.push(['Search: "'+state.q.trim+'"',"q","",""]);
    host.innerHTML=chips.length?chips.map(function(c,i){
      return '<span class="chip"><b>'+esc(c[0])+'</b>'+
        '<button type="button" data-kind="'+c[1]+'" data-id="'+esc(c[2])+
        '" data-val="'+esc(c[3])+'" aria-label="remove filter '+esc(c[0])+
        '">✕</button></span>';}).join("")+
      '<button type="button" class="btn" id="chip-reset">Reset all</button>':
      "";
    var rb=document.getElementById("chip-reset");
    if(rb)rb.addEventListener("click",resetAll);
    Array.prototype.forEach.call(host.querySelectorAll(".chip button[data-kind]"),
      function(b){
        b.addEventListener("click",function(){
          var kind=b.getAttribute("data-kind"),
              id=b.getAttribute("data-id"),
              val=b.getAttribute("data-val");
          if(kind==="f"){
            state.f[id]=(state.f[id]||[]).filter(function(x){return x!==val;});
            if(!state.f[id].length)delete state.f[id];
          }else if(kind==="r"){
            state.ranges[id]=[null,null];
          }else if(kind==="q"){
            state.q="";
          }
          manualChange();});
      });
  }
  function renderStatus(n,total){
    var s=document.getElementById("status");
    var parts=["<strong>"+n.toLocaleString("en-US")+"</strong> of "+
      total.toLocaleString("en-US")+" measurements shown"];
    var ex=[];
    if(lastExcluded.ctx)ex.push(lastExcluded.ctx+" rows without a numeric context");
    if(lastExcluded.conc)ex.push(lastExcluded.conc+" rows without a concurrency count");
    if(lastExcluded.val)ex.push(lastExcluded.val+" rows without a numeric value");
    if(ex.length)parts.push('<span class="excl">(excluded by an active numeric range: '+
      ex.join("; ")+")</span>");
    if(state.preset)parts.push("(path: "+esc(presetLabel(state.preset))+")");
    if(state.cmp.length)parts.push(state.cmp.length+" selected for comparison");
    s.innerHTML=parts.join(" · ");
  }
  function render(){
    var rows=sortRows(filtered());
    var total=ROWS.length;
    renderChips();
    renderStatus(rows.length,total);
    renderHead();
    var cols=visibleColumns();
    var tbody=document.getElementById("tbody");
    if(rows.length===0){
      tbody.innerHTML='<tr><td colspan="'+cols.length+
        '" class="emptystate"><b>No measurements match the current filters.</b><br>'+
        "All "+total.toLocaleString("en-US")+" rows remain in the dataset beneath any filter combination. "+
        "Rows with unrecorded metadata are selectable via the “(unrecorded)” option in each filter; "+
        "numeric ranges exclude non-numeric rows only while the range is active. "+
        'Press <b>Reset all</b> to recover the complete dataset.</td></tr></tr>';
      document.getElementById("page-info").textContent="";
      return;
    }
    var pages=Math.max(1,Math.ceil(rows.length/state.pageSize));
    if(state.page>pages)state.page=pages;
    if(state.page<1)state.page=1;
    var start=(state.page-1)*state.pageSize;
    var slice=rows.slice(start,start+state.pageSize);
    tbody.innerHTML=slice.map(function(r){
      var sel=state.cmp.indexOf(r.measurement_id)!==-1;
      return "<tr"+(sel?' class="sel"':"")+">"+
        cols.map(function(c){return colCell(r,c);}).join("")+"</tr>";
    }).join("");
    document.getElementById("page-info").textContent=
      "Page "+state.page+" of "+pages+" · rows "+(start+1)+"–"+(start+slice.length);
    document.getElementById("page-prev").disabled=state.page<=1;
    document.getElementById("page-next").disabled=state.page>=pages;
  }

  // --- detail drawer -------------------------------------------------------
  var GH_PERF="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/";
  var CAMPAIGN_DOCS={
    "V080-SINGLE-GPU":[["Basalt v0.8.0 single-GPU report","basalt-v0.8.0-single-gpu.md"]],
    "DF2-DOMAIN-ADAPT":[["DFlash2 domain adaptation + model soup case study","case-studies/dflash2-domain-adaptation.md"]],
    "MGG-VS-QWEN4":[["Muse Glimmer vs Qwen4 case study","case-studies/muse-glimmer-vs-qwen4.md"]],
    "DEC1-HISTORICAL":[["Findings (F8: historical reference)","findings.md"],
                       ["Corrections (C34: attribution UNRESOLVED)","corrections.md"]],
    "DEC4-FLASHNEXT":[["Findings (F2/F9)","findings.md"],
                      ["Negative results","negative-results.md"]],
    "DEC5-QWEN4":[["Findings (F1–F7, F10)","findings.md"],
                  ["Case studies","case-studies"]],
    "DEC7-ENGINE-PACK":[["Production-gate case study","case-studies/production-gate-case-study.md"],
                        ["Findings (later campaigns)","findings.md"]],
    "DEC8-NEXTGEN":[["Production-gate case study","case-studies/production-gate-case-study.md"],
                    ["Findings (later campaigns)","findings.md"]],
    "NINFER-ERA":[["Research inventory","inventory.md"]]
  };
  function refLink(ref){
    ref=String(ref||"").trim();
    if(ref==="")return "";
    if(ref.indexOf("data/")===0){
      var path=ref.split("#")[0];
      return '<a href="https://github.com/thornetech/local-ai-infrastructure/blob/main/docs/performance/'+
        esc(path)+'">source artifact</a> <span class="ref">('+esc(ref)+")</span>";
    }
    return '<span class="ref">'+esc(ref)+"</span>";
  }
  var lastDetailTrigger=null;
  function showDetail(id){
    var r=ROW_BY_ID[id];
    if(!r)return;
    document.getElementById("detail-title").textContent=
      "Measurement "+r.measurement_id+" — "+r.metric;
    document.getElementById("detail-sub").textContent=
      fmtValueUnit(r)+" · "+unrec(r.workload)+" · "+unrec(r.measurement_date);
    var body=document.getElementById("detail-body");
    function sec(title,rows){
      var inner=rows.filter(function(f){
        return f[1]!==undefined&&f[1]!==null&&String(f[1]).trim()!=="";})
        .map(function(f){
          var cls=(f[2]==="ref")?' class="ref"':(f[2]==="raw"?"": "");
          return "<dt>"+esc(f[0])+"</dt><dd"+cls+">"+
            (f[3]==="html"?f[1]:esc(f[1]))+"</dd>";}).join("");
      if(!inner)return "";
      return '<div class="dsec"><h3>'+esc(title)+'</h3><dl class="kv">'+
        inner+"</dl></div>";
    }
    var powerNote="";
    if(unitFamily(r.unit)==="Power (W)"||unitFamily(r.unit)==="Energy"){
      powerNote='<div class="dsec"><h3>Scope</h3><p class="scope">GPU telemetry — never whole-system wall power; the configured 600 W limit is not consumption.</p></div>';
    }
    var identity=sec("Model identity",[
      ["Family",r.model_family],["Exact model",r.model_exact],
      ["Variant / pack",r.model_variant],["Recorded model text",r.model,"ref"],
      ["Architecture",r.architecture],
      ["Total params (B)",r.total_params_b],
      ["Active params (B)",r.active_params_b],
      ["Variant class",r.variant_class],["Pack provider",r.pack_provider],
      ["Calibration variant",r.calibration_variant],
      ["Drafter model",r.drafter_model]]);
    var quant=sec("Quantization (separate dimensions)",[
      ["Weight quantization",r.weight_quant],
      ["Dense quantization",r.dense_quant],
      ["KV-cache quantization",r.kv_quant],
      ["Activation precision",r.activation_quant?r.activation_quant:"(unrecorded)"],
      ["Drafter quantization",r.drafter_quant],
      ["Recorded configuration",r.quantization,"ref"]]);
    var engine=sec("Engine and serving",[
      ["Engine version",r.engine_version],["Engine build",r.engine_build],
      ["Serving mode",r.serving_mode],
      ["Max running requests",r.max_running_requests],
      ["Batch configuration",r.batch_config?r.batch_config:"(unrecorded — engine-internal batch windows are not recorded configuration)"],
      ["Speculative method",r.spec_method],
      ["Spec width / depth",
        (r.spec_width||r.spec_depth)?
          ("width "+(r.spec_width||"—")+" / depth "+(r.spec_depth||"—")):""],
      ["Spec configuration",r.spec_config],
      ["Tuning configuration",r.tuning_config,"ref"]]);
    var hardware=sec("Hardware",[
      ["GPU model",r.gpu_model],["GPU count",r.gpu_count],
      ["VRAM capacity (MiB)",r.vram_capacity_mib],
      ["PCIe",r.pcie_config],["P2P status",r.p2p_status],
      ["Power limit (W, configured)",r.power_limit_w],
      ["Hardware tuning",r.hardware_tuning],
      ["GPU classification",gpuConfig(r)+" — "+gpuConfigSource(r)],
      ["GPU placement (evidence text)",r.gpu_placement,"ref"],
      ["Hardware label",r.hardware,"ref"]]);
    var workload=sec("Workload and token accounting",[
      ["Workload (recorded)",r.workload,"raw"],
      ["Workload family",workloadType(r)],
      ["Context (recorded)",r.context_length],
      ["Context nominal target",r.context_nominal],
      ["Context actual tokens",r.context_actual_tokens],
      ["Output tokens",r.output_tokens],
      ["Concurrency",r.concurrency],
      ["Concurrency semantics",r.concurrency_semantics],
      ["Cache state",r.cache_state],
      ["Repetitions / samples",r.sample_count],
      ["Statistical summary",r.stat_summary],
      ["Variability (sd)",r.variability_sd]]);
    var measurement=sec("Measurement",[
      ["Metric",r.metric],["Value",fmtValueUnit(r)],
      ["Unit",r.unit],["Baseline",r.baseline,"ref"],
      ["Comparison class",r.comparison_class],
      ["Derivation",r.derivation,"ref"],
      ["Disposition",r.disposition]]);
    var prov=sec("Provenance",[
      ["Campaign era",r.campaign],["Evidence ID",r.evidence_id],
      ["Evidence class",r.evidence_vclass],
      ["Evidence purpose",r.evidence_purpose,"ref"],
      ["Measurement date",r.measurement_date],
      ["Verification",r.verification_class+" / "+r.verification_level],
      ["Data class",r.data_class],
      ["Experiment family",r.experiment_id],
      ["Telemetry ref",r.telemetry_ref],
      ["Sampling interval (s)",r.sampling_interval_s],
      ["Source ref",'<span class="ref">'+esc(r.source_ref)+"</span>","html"]]);
    var docs=(CAMPAIGN_DOCS[r.campaign]||[]).map(function(d){
      var href=d[1].indexOf("/")===0?GH_PERF+d[1]:GH_PERF+d[1];
      return '<a href="'+esc(href)+'" target="_blank" rel="noopener">'+esc(d[0])+"</a>";}).join(" · ");
    var docsHtml='<div class="dsec"><h3>Supporting documents</h3><p class="ref">'+
      (docs||"—")+' · <a href="'+GH_PERF+'methodology.md" target="_blank" rel="noopener">methodology</a> · '+
      '<a href="'+GH_PERF+'limitations.md" target="_blank" rel="noopener">limitations</a> · '+
      '<a href="'+GH_PERF+'corrections.md" target="_blank" rel="noopener">corrections</a></p></div>';
    var relSame=ROWS.filter(function(x){
      return x.evidence_id===r.evidence_id&&x.measurement_id!==r.measurement_id;});
    var relExp=r.experiment_id?ROWS.filter(function(x){
      return x.experiment_id===r.experiment_id&&x.evidence_id!==r.evidence_id&&
        x.measurement_id!==r.measurement_id;}):[];
    function relList(list,cap){
      return list.slice(0,cap).map(function(x){
        return '<li><button type="button" class="btn rowbtn" data-goto="'+
          esc(x.measurement_id)+'">'+esc(x.measurement_id)+"</button> "+
          esc(x.metric)+" — "+esc(fmtValueUnit(x))+" · "+esc(unrec(x.workload))+
          "</li>";}).join("");
    }
    var related='<div class="dsec"><h3>Related records</h3>'+
      (relSame.length?'<p class="ref" style="margin:.2rem 0">Same evidence record ('+
        esc(r.evidence_id)+"):</p><ul class=\"related\">"+relList(relSame,12)+"</ul>":"")+
      (relExp.length?'<p class="ref" style="margin:.2rem 0">Same experiment family ('+
        esc(r.experiment_id)+"):</p><ul class=\"related\">"+relList(relExp,8)+"</ul>":"")+
      (!relSame.length&&!relExp.length?'<p class="ref">No related records.</p>':"")+
      "</div>";
    body.innerHTML=identity+quant+engine+hardware+workload+measurement+
      prov+powerNote+docsHtml+related+
      '<div class="dsec"><h3>Limitations</h3><p class="ref">'+
      esc(r.limitations||"(none recorded)")+"</p></div>";
    var drawer=document.getElementById("drawer");
    drawer.hidden=false;drawer.classList.add("open");
    state.detail=id;
    document.getElementById("detail-close").focus();
  }
  function closeDetail(){
    var drawer=document.getElementById("drawer");
    drawer.classList.remove("open");drawer.hidden=true;
    state.detail=null;
    if(lastDetailTrigger){lastDetailTrigger.focus();lastDetailTrigger=null;}
  }
  function referenceString(r){
    return r.measurement_id+" · "+r.metric+" = "+fmtValueUnit(r)+
      " · "+unrec(r.model_variant||r.model)+" · "+unrec(r.engine_version)+
      " · evidence "+r.evidence_id+" · "+(r.source_ref||"")+
      " · local-ai-infrastructure benchmark dataset (docs/performance/data/measurements.csv)";
  }
  function copyText(t,okMsg){
    function done(){toast(okMsg||"Copied to clipboard");}
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(t).then(done,function(){fallback();});
    }else{fallback();}
    function fallback(){
      var ta=document.createElement("textarea");
      ta.value=t;ta.style.position="fixed";ta.style.opacity="0";
      document.body.appendChild(ta);ta.select();
      try{document.execCommand("copy");done();}
      catch(e){toast("Copy failed — select the reference text manually");}
      document.body.removeChild(ta);
    }
  }
  var toastTimer=null;
  function toast(msg){
    var t=document.getElementById("toast");
    t.textContent=msg;t.classList.add("show");
    if(toastTimer)clearTimeout(toastTimer);
    toastTimer=setTimeout(function(){t.classList.remove("show");},2200);
  }

  // --- comparison tray ------------------------------------------------------
  function toggleCompare(id,checked){
    if(checked){
      if(state.cmp.indexOf(id)===-1){
        if(state.cmp.length>=4){toast("Comparison holds 2–4 measurements — clear one first");render();return;}
        state.cmp.push(id);}
    }else{
      state.cmp=state.cmp.filter(function(x){return x!==id;});
    }
    renderTray();render();writeHash();
  }
  function renderTray(){
    var tray=document.getElementById("tray");
    var chips=document.getElementById("tray-chips");
    tray.classList.toggle("show",state.cmp.length>0);
    chips.innerHTML=state.cmp.map(function(id){
      var r=ROW_BY_ID[id];
      if(!r)return "";
      return '<span class="chip"><b>'+esc(id)+"</b> "+esc(r.metric)+" "+
        esc(fmtValueUnit(r))+'<button type="button" data-unsel="'+esc(id)+
        '" aria-label="remove '+esc(id)+' from comparison">✕</button></span>';
    }).join("");
    Array.prototype.forEach.call(chips.querySelectorAll("button[data-unsel]"),
      function(b){b.addEventListener("click",function(){
        toggleCompare(b.getAttribute("data-unsel"),false);});});
    document.getElementById("tray-compare").disabled=state.cmp.length<2;
  }

  // --- comparison view: 2–4 measurements, integrity-typed -----------------
  // Contract (6J.1, preserved by the 2026-12-20 redesign): the GPU
  // classification precedence, the material-conditions listing BEFORE any
  // delta, the five same-campaign typing labels, and the scalar-only
  // percentage guard are invariant. The redesign adds the cross-era
  // historical-reference class, the insufficient-metadata class, and the
  // explicit incompatible refusal; deltas between incompatible units,
  // different metrics, or different campaigns are never computed.
  var MATERIAL_CFG=["gpu_config","spec_config","engine_version",
    "quantization","model","hardware","sample_count","model_variant",
    "weight_quant","kv_quant","spec_method","drafter_model",
    "serving_mode","max_running_requests"];
  function cval(r,f,sem){
    var v=String(r[f]==null?"":r[f]).trim();
    if(sem&&(v===""||v.toLowerCase()==="n/a"))return "n-a";
    return v;
  }
  function distinctVals(sel,f,sem){
    var set={};
    sel.forEach(function(r){set[cval(r,f,sem)]=1;});
    return Object.keys(set);
  }
  function insufficientFields(sel){
    var out=[];
    sel.forEach(function(r){
      var missing=[];
      if(gpuConfig(r)==="unspecified")missing.push("GPU configuration (measurement gpu_config absent; evidence text per-record/ambiguous)");
      if(!String(r.quantization||"").trim())missing.push("quantization");
      if(!String(r.engine_version||"").trim())missing.push("engine_version");
      if(!String(r.spec_config||"").trim()&&!String(r.spec_method||"").trim())missing.push("spec_config");
      if(!String(r.concurrency_semantics||"").trim())missing.push("concurrency_semantics");
      if(!String(r.cache_state||"").trim())missing.push("cache_state");
      // Threshold: a row is "insufficient" only when THREE OR MORE of
      // the six critical configuration fields are unrecorded/unspecified
      // — a single unrecorded field is surfaced in the detail view but
      // does not by itself block controlled typing.
      if(missing.length>=3)out.push([r.measurement_id,missing]);
    });
    return out;
  }
  function doCompare(){
    var out=document.getElementById("compare-out");
    var sel=state.cmp.map(function(id){return ROW_BY_ID[id];})
      .filter(Boolean);
    if(sel.length<2){
      out.innerHTML='<p class="scope">Select two to four measurements to compare (currently '+
        sel.length+"). Use the checkbox in each row, or “Add to comparison” in a detail view.</p>";
      return;}
    function refuse(kindLabel,reason){
      out.innerHTML='<p><span class="cmp-kind cmp-kind-e">'+esc(kindLabel)+
        "</span></p><p class=\"scope\">Comparison refused: "+esc(reason)+
        "</p><p class=\"ref\">Missing or incompatible measurements are treated as missing — never as zero, never as a ratio.</p>";
    }
    // Guard: incompatible selections are refused BEFORE any typing.
    var unitList=distinctVals(sel,"unit",false);
    if(unitList.length>1){
      refuse("Incompatible",
        "different units ("+unitList.join(" vs ")+"). A ratio between different units is never computed.");
      return;}
    var metricList=distinctVals(sel,"metric",false);
    if(metricList.length>1){
      refuse("Incompatible",
        "different metrics ("+metricList.join(" vs ")+").");
      return;}
    var campList=distinctVals(sel,"campaign",false);
    var crossCampaign=campList.length>1;

    // Side-by-side configuration cards.
    var cards='<div class="cmp-cards">'+sel.map(function(r){
      return '<div class="cmp-card"><h3><code>'+esc(r.measurement_id)+
        "</code> "+esc(fmtValueUnit(r))+"</h3>"+
        '<div class="l1">'+esc(unrec(r.model_family||r.model))+"</div>"+
        '<div class="l2">'+esc(unrec(r.model_variant))+(r.architecture?" · "+esc(r.architecture):"")+"</div>"+
        '<div class="l2">'+esc(quantSummary(r))+"</div>"+
        '<div class="l2">'+esc(engineEra(r.engine_version))+(specSummary(r)?" · "+esc(specSummary(r)):"")+"</div>"+
        '<div class="l2">'+esc(gpuConfig(r))+" · "+esc(unrec(r.gpu_scope))+"</div>"+
        '<div class="l2">'+esc(unrec(r.workload))+"</div>"+
        '<div class="l2">context '+esc(unrec(r.context_length))+
          (r.context_actual_tokens?" (actual "+esc(r.context_actual_tokens)+" tok)":"")+
          " · conc "+esc(unrec(r.concurrency))+"</div>"+
        '<div class="l2">'+esc(r.campaign)+" · "+esc(unrec(r.measurement_date))+
          " · evidence "+esc(r.evidence_id)+"</div></div>";}).join("")+"</div>";

    // Material conditions that differ — listed BEFORE any percentage delta.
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
      ["Hardware","hardware",false],["Samples","sample_count",false],
      ["Model variant","model_variant",false],
      ["Weight quantization","weight_quant",false],
      ["KV-cache quantization","kv_quant",false],
      ["Spec method","spec_method",false],
      ["Drafter","drafter_model",false],
      ["Serving mode","serving_mode",false],
      ["Max running requests","max_running_requests",false]];
    function diffFields(list){
      var res=[];
      list.forEach(function(f){
        var d=distinctVals(sel,f[1],f[2]);
        if(d.length>1)res.push([f[0],d]);});
      return res;
    }
    var axisDiffs=diffFields(axes);
    var essDiffs=diffFields(essential);
    var cfgDiffs=diffFields(configVars);
    var matDiffs=cfgDiffs.filter(function(d){
      var field={ "GPU config":"gpu_config","Spec config":"spec_config",
        "Baseline":"baseline","Experiment":"experiment_id",
        "Engine":"engine_version","Quantization":"quantization",
        "Model":"model","Hardware":"hardware","Samples":"sample_count",
        "Model variant":"model_variant",
        "Weight quantization":"weight_quant",
        "KV-cache quantization":"kv_quant","Spec method":"spec_method",
        "Drafter":"drafter_model","Serving mode":"serving_mode",
        "Max running requests":"max_running_requests"}[d[0]];
      return MATERIAL_CFG.indexOf(field)>=0;});
    var famSame=distinctVals(sel.map(function(r){
        return {workload:r.workload};}),"workload",false).length===1&&
      sel.every(function(r){return workloadFamily(r.workload)===workloadFamily(sel[0].workload);});
    var ctxDiffers=axisDiffs.some(function(d){return d[0]==="Context";});
    var concDiffers=axisDiffs.some(function(d){return d[0]==="Offered concurrency";});
    var covary=(ctxDiffers||concDiffers)&&matDiffs.length>0;
    var insuff=insufficientFields(sel);
    // Refinement (documented in explorer/README.md): when the ONLY
    // essential-condition difference is the GPU scope label AND every
    // selected row is single-GPU on the identical recorded GPU model
    // and count, the scope label is a placement label (e.g. one
    // dedicated card per configuration in a simultaneous session),
    // not a material condition difference; it moves to the
    // configuration listing with an explicit note.
    var scopeOnly=essDiffs.length===1&&essDiffs[0][0]==="GPU scope"&&
      sel.every(function(r){return gpuConfig(r)==="single";})&&
      distinctVals(sel,"gpu_model",false).length===1&&
      distinctVals(sel,"gpu_count",false).length===1&&
      String(sel[0].gpu_model||"").trim()!=="";
    if(scopeOnly){
      essDiffs=[];
      cfgDiffs=cfgDiffs.concat([
        ["GPU scope (placement label — identical single-GPU platform)",
         distinctVals(sel,"gpu_scope",false)]]);
    }
    var kindLabel,kindCls,kindNote;
    if(crossCampaign){
      kindLabel="Historical reference comparison (cross-era side-by-side)";
      kindCls="cmp-kind cmp-kind-f";
      kindNote="The selected measurements come from different campaign eras ("+
        campList.join(", ")+"). Campaigns are disjoint eras: this side-by-side shows the recorded values and their conditions, and NO percentage delta or winner is computed — cross-campaign ratios are invalid.";
    }else if(!famSame){
      kindLabel="Different-workload comparison (not controlled)";
      kindCls="cmp-kind cmp-kind-c";
      kindNote="The workload descriptions differ (all shown below); read any delta as indicative only, not as a controlled comparison."+(ctxDiffers||concDiffers?" Context/concurrency also differ; see the conditions list.":"");
    }else if(essDiffs.length>0||(ctxDiffers&&concDiffers)||covary){
      kindLabel="Confounded comparison — multiple material conditions differ";
      kindCls="cmp-kind cmp-kind-e";
      kindNote="More than one material condition differs, or an essential condition is missing on one row; no single variable is isolated, so read the delta as indicative only."+(covary?" The scaling axis co-varies with material configuration changes ("+matDiffs.map(function(d){return d[0]+": "+d[1].map(function(x){return '"'+(x===""?"(unspecified)":x)+'"';}).join(" / ");}).join("; ")+"), so the change cannot be attributed to the axis alone.":"");
    }else if(concDiffers){
      kindLabel="Concurrency-scaling comparison — offered concurrency differs";
      kindCls="cmp-kind cmp-kind-d";
      kindNote="Same metric, unit, campaign, context, workload family, and every material configuration variable; only offered concurrency differs ("+
        distinctVals(sel,"concurrency",false).map(function(x){return x||"(unspecified)";}).join(" vs ")+
        "), a load-change comparison and not an equivalent-workload pair. Concurrency semantics: \""+
        distinctVals(sel,"concurrency_semantics",true).join("\" vs \"")+"\".";
    }else if(ctxDiffers){
      kindLabel="Context-scaling comparison — context differs";
      kindCls="cmp-kind cmp-kind-b";
      kindNote="Same metric, unit, campaign, workload family, offered concurrency, and every material configuration variable; context depths differ, a valid scaling comparison. Context values: "+
        distinctVals(sel,"context_length",false).map(function(x){return x||"(unspecified)";}).join(" vs ")+".";
    }else if(insuff.length>0){
      kindLabel="Insufficient metadata — configuration not fully recorded";
      kindCls="cmp-kind cmp-kind-f";
      kindNote="No configuration axis is deliberately isolated: the selected rows leave material configuration fields unrecorded, so equivalence cannot be established. Unrecorded fields: "+
        insuff.map(function(x){return x[0]+": "+x[1].join(", ");}).join(" | ")+
        ". Any difference shown is indicative only.";
    }else{
      kindLabel="Controlled configuration comparison — configuration is the intended variable";
      kindCls="cmp-kind cmp-kind-a";
      kindNote="Same metric, unit, campaign, context, offered concurrency, workload family, and every essential condition. Differences listed below are configuration variables: the intended comparison variable.";
      if(cfgDiffs.length===0){
        kindNote+=" No checked condition differs; verify the selected rows are distinct measurements before reading a delta.";
      }
    }
    var diffs=[];
    function pushDiffs(list){
      list.forEach(function(d){
        diffs.push("<li>"+esc(d[0])+": "+d[1].map(function(x){
          return '"'+esc(x===""?"(unspecified)":x)+'"';}).join(" / ")+"</li>");});
    }
    pushDiffs(axisDiffs);
    pushDiffs(essDiffs);
    pushDiffs(cfgDiffs);
    var workloads=distinctVals(sel,"workload",false);
    if(workloads.length>1){
      diffs.push("<li>Workload: "+workloads.map(function(x){
        return '"'+esc(x)+'"';}).join(" / ")+"</li>");
    }
    var diffHtml=diffs.length?
      '<p class="vmeta"><strong>Conditions that differ across the selected rows</strong> (every material difference, listed before any delta; for scaling types the scaling axis is the intended variable, for controlled configuration pairs the configuration variables are):</p><ul class="difflist">'+diffs.join("")+"</ul>":
      '<p class="vmeta">None of the checked conditions differ.</p>';
    // Delta only for simple scalar values, same campaign, same metric+unit.
    function rawLine(r){
      return esc(r.measurement_id)+": "+esc(fmtValueUnit(r))+(isRangeRow(r)?" (min–max range)":"")+
        " · evidence "+esc(r.evidence_id);
    }
    var deltaHtml;
    if(crossCampaign){
      deltaHtml='<p class="scope">No percentage computed: the selections span different campaign eras ('+
        campList.join(", ")+"); cross-campaign ratios are invalid. Raw values:</p><p class=\"ref\">"+
        sel.map(rawLine).join("<br>")+"</p>";
    }else if(sel.every(ratioable)){
      var base=sel[0];
      var nb=num(base.value);
      var rowsHtml=sel.map(function(r){
        var na=num(r.value);
        if(r===base)return "<li>"+esc(r.measurement_id)+" "+esc(fmtValue(r))+
          " — baseline (reference)</li>";
        if(nb===0)return "<li>"+esc(r.measurement_id)+" "+esc(fmtValue(r))+" — no percentage computed: the baseline value is zero.</li>";
        var d=na-nb,p=d/nb*100;
        return "<li>"+esc(r.measurement_id)+" "+esc(fmtValue(r))+" "+esc(base.unit)+
          " — delta vs "+esc(base.measurement_id)+" "+(d>=0?"+":"")+d.toFixed(2)+
          " ("+(p>=0?"+":"")+p.toFixed(1)+"%)</li>";}).join("");
      deltaHtml='<p><strong>'+esc(base.measurement_id)+" is the baseline</strong> (first selected row).</p><ul class=\"difflist\">"+rowsHtml+"</ul>"+
        (kindLabel.indexOf("Insufficient")===0?'<p class="scope">Indicative only: material configuration is not fully recorded on every row.</p>':"");
    }else{
      deltaHtml='<p class="scope">No percentage computed: at least one value is a range, compound, or non-numeric. Raw values instead:</p><p class="ref">'+
        sel.map(rawLine).join("<br>")+"</p>";
    }
    // Bars when every value is a comparable scalar.
    var barsHtml="";
    if(sel.every(ratioable)&&!crossCampaign){
      var tops=sel.map(function(r){return num(r.value);});
      var gmax=Math.max.apply(null,tops.filter(function(n){return isFinite(n)&&n>0;}));
      if(gmax>0){
        barsHtml='<div class="cmp-charts"><p class="vmeta"><strong>Recorded values</strong> (shared 0-based scale, group max '+
          esc(String(gmax))+" "+esc(sel[0].unit)+"):</p><ul class=\"vbars\">"+
          sel.map(function(r){
            var n=num(r.value);
            if(!isFinite(n)||n<0)return "";
            var left=0,width=Math.max(n/gmax*100,0.75);
            return '<li class="vrow"><span class="vlabel"><code>'+esc(r.measurement_id)+
              "</code> · "+esc(unrec(r.model_variant||r.model))+" · "+esc(unrec(r.workload))+
              " · <strong>"+esc(fmtValueUnit(r))+"</strong></span>"+
              '<span class="vbar" aria-hidden="true"><span class="vfill" style="left:'+
              left.toFixed(2)+"%;width:"+width.toFixed(2)+'%"></span></span></li>';}).join("")+
          "</ul></div>";
      }
    }
    // Field-by-field difference table.
    var tableFields=[["Model",function(r){return r.model_family||r.model;}],
      ["Variant",function(r){return r.model_variant;}],
      ["Weight quant",function(r){return r.weight_quant;}],
      ["KV quant",function(r){return r.kv_quant;}],
      ["Engine",function(r){return r.engine_version;}],
      ["Build",function(r){return r.engine_build;}],
      ["Spec",function(r){return specSummary(r)||r.spec_config;}],
      ["GPU config",function(r){return gpuConfig(r);}],
      ["GPU scope",function(r){return r.gpu_scope;}],
      ["Serving",function(r){return r.serving_mode;}],
      ["Max running",function(r){return r.max_running_requests;}],
      ["Context",function(r){return r.context_length;}],
      ["Actual ctx tok",function(r){return r.context_actual_tokens;}],
      ["Concurrency",function(r){return r.concurrency;}],
      ["Conc semantics",function(r){return r.concurrency_semantics;}],
      ["Cache",function(r){return r.cache_state;}],
      ["Workload",function(r){return r.workload;}],
      ["Samples",function(r){return r.sample_count;}],
      ["Stat",function(r){return r.stat_summary;}],
      ["Disposition",function(r){return r.disposition;}],
      ["Date",function(r){return r.measurement_date;}],
      ["Campaign",function(r){return r.campaign;}],
      ["Evidence",function(r){return r.evidence_id;}],
      ["Experiment",function(r){return r.experiment_id;}],
      ["Value",function(r){return fmtValueUnit(r);}]];
    var tbl='<div class="tablewrap" style="margin-top:.6rem"><table class="cmp-table"><thead><tr><th>Field</th>'+
      sel.map(function(r){return "<th><code>"+esc(r.measurement_id)+"</code></th>";}).join("")+
      "</tr></thead><tbody>"+tableFields.map(function(f){
        var vals=sel.map(function(r){return String(f[1](r)||"").trim();});
        var differs=new Set(vals).size>1;
        return "<tr><th scope=\"row\">"+esc(f[0])+"</th>"+
          vals.map(function(v){
            return '<td class="'+(differs?"diff":"")+'">'+esc(v||"—")+"</td>";}).join("")+
          "</tr>";}).join("")+"</tbody></table></div>";
    var refLines=sel.map(function(r){
      return "<strong>"+esc(r.measurement_id)+"</strong>: "+esc(r.workload)+
        " · context "+esc(r.context_length||"(unspecified)")+
        (r.context_actual_tokens?" (actual "+esc(r.context_actual_tokens)+" tokens)":"")+
        " · evidence <strong>"+esc(r.evidence_id)+"</strong> · source: "+esc(r.source_ref)+
        (r.limitations?"; limitations: "+esc(r.limitations):"");}).join("<br>");
    out.innerHTML='<p><span class="'+kindCls+'">'+esc(kindLabel)+"</span></p>"+
      '<p class="vmeta">'+esc(kindNote)+"</p>"+cards+diffHtml+deltaHtml+
      barsHtml+tbl+
      '<p class="ref" style="margin-top:.6rem">'+refLines+"</p>";
  }

  // --- exports -------------------------------------------------------------
  function csvEscape(v){
    v=String(v==null?"":v);
    return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;
  }
  function exportCsv(){
    var rows=filtered();
    var cols=FIELDS.concat(["gpu_classification","value_display"]);
    var lines=[cols.join(",")];
    rows.forEach(function(r){
      lines.push(cols.map(function(c){
        var v=(c==="gpu_classification")?gpuConfig(r):
          (c==="value_display")?fmtValueUnit(r):String(r[c]==null?"":r[c]);
        return csvEscape(v);}).join(","));
    });
    downloadBlob(lines.join("\n")+"\n","text/csv",
      "benchmark-explorer-filtered.csv");
    toast("Exported "+rows.length+" rows (CSV)");
  }
  function exportJson(){
    var rows=filtered().map(function(r){
      var o={};
      FIELDS.forEach(function(f){o[f]=r[f];});
      o.gpu_classification=gpuConfig(r);
      o.value_display=fmtValueUnit(r);
      return o;});
    downloadBlob(JSON.stringify({
      exported_from:"benchmark explorer (local-ai-infrastructure)",
      encoding:"canonical dataset rows; empty string = unrecorded",
      row_count:rows.length,rows:rows},null,1),
      "application/json","benchmark-explorer-filtered.json");
    toast("Exported "+rows.length+" rows (JSON)");
  }
  function downloadBlob(content,mime,name){
    var blob=new Blob([content],{type:mime});
    var url=URL.createObjectURL(blob);
    var a=document.createElement("a");a.href=url;
    a.download=name;
    document.body.appendChild(a);a.click();document.body.removeChild(a);
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
  }

  function num(v){
    var n=parseFloat(String(v).replace(/[^0-9.\-eE+]/g,""));
    return isFinite(n)?n:NaN;}

  // --- research paths (presets): deterministic filter states over the same
  // verified rows. Only paths supported by retained measurements are
  // exposed; each states its question, scope, and limitations. -------------
  var PRESETS=[
    {id:"muse-vs-qwen4",label:"Muse Glimmer vs Qwen4",
     question:"How do the dense 30B Muse Glimmer 1.5 (NVFP4 QAT release) and the MoE Qwen4-35B-A3B (official NVFP4 / soup_a050) compare on the same engine (basalt v0.10.0): single-user speed, concurrency, long-context retrieval, a deterministic task suite, and tool/vision probes?",
     state:{f:{campaign:["MGG-VS-QWEN4"]}},
     scope:"2026-12-20 campaign; single RTX 5090 per model; the deep-eval session ran both models simultaneously, one dedicated card each. Matched concurrency exists ONLY at c=1 and c=4 (Qwen4 was configured --max-running 4); Muse is demonstrated to c=64 (configured --max-running 64). The Qwen4 v0.10.0 stock/soup baseline values live under the DFlash2 campaign (DF2-005, measured 2026-12-19) — this path does not duplicate them.",
     limits:"No comparative high-concurrency winner is declared: demonstrated capability ≠ comparative superiority, and a configured server limit ≠ an architectural ceiling. The 16-task suite is small and deterministic (not a reliability gate). NIAH is retrieval-only. The upstream 400 W reference comparison is uncontrolled (corrections C35). No Qwen4 tool-probe result exists for this campaign (C38). All campaign measurements are single-run (no repetition variance); the arm A telemetry window is filtered to the bench window (a records-gap incident did not affect the completed arm A results).",
     visuals:[
       {title:"Matched concurrency (c=1, c=4) — the only levels tested for both models",
        note:"aggregate tok/s; Qwen4 ahead at both matched levels",
        match:function(r){return r.campaign==="MGG-VS-QWEN4"&&r.metric==="aggregate_tps"&&["1","4"].indexOf(String(r.concurrency||"").trim())!==-1;}},
       {title:"Muse demonstrated capability (c=1…64, configured --max-running 64)",
        note:"Qwen4 cells above c=4 are UNTESTED, not zero",
        match:function(r){return r.campaign==="MGG-VS-QWEN4"&&r.metric==="aggregate_tps"&&String(r.model_family||"").indexOf("Muse")===0;}},
       {title:"Needle-in-a-haystack retrieval wall time (nominal target vs actual tokens in the detail view)",
        match:function(r){return r.campaign==="MGG-VS-QWEN4"&&r.metric==="niah_retrieval_wall_s";}},
       {title:"Deterministic 16-task suite wall time per model",
        match:function(r){return r.campaign==="MGG-VS-QWEN4"&&r.metric==="eval_task_wall_s";}}]},
    {id:"dense-vs-moe",label:"Dense vs MoE inference",
     question:"Where does a dense 30B model differ from a 35B-A3B mixture-of-experts (3B active) on the same engine generation — decode/prefill speed, VRAM footprint, and task outcomes?",
     state:{f:{model_family:["Muse-Glimmer-1.5-30B","Qwen4-35B-A3B"]},r:{ctx:[null,null]}},
     scope:"Cross-era side-by-side browse: the matched head-to-head is the Muse-vs-Qwen4 campaign (2026-12-20); Qwen4 rows from earlier eras (DEC5/DEC7/DEC8, v0.8.0) are included for architecture context.",
     limits:"Era-disjointness applies: figures from different campaign eras are reference context, never a controlled comparison; the explorer's comparison view refuses cross-campaign deltas.",
     visuals:[
       {title:"Fixture decode tok/s by model family (recorded values; eras labeled per row)",
        match:function(r){return r.metric&&r.metric.indexOf("decode_tps")===0&&(String(r.model_family||"").indexOf("Muse")===0||String(r.model_family||"").indexOf("Qwen4")===0);}}]},
    {id:"qwen4-packs",label:"Qwen4 quantization & model packs",
     question:"Discover every Qwen4-35B-A3B pack and quantization study: weight quantization (NVFP4 / MXFP8 / DQ8), KV-cache precision (int8 / fp16 / nvfp4), dense forms (Q6_K / int8-row), and pack lineage (RadixArk calibrated, engine-author official, standard, model soup, re-conversion, section transplants).",
     state:{f:{model_family:["Qwen4-35B-A3B"]}},
     scope:"All retained Qwen4 rows across eras (DEC5/DEC7/DEC8, v0.8.0, DFlash2/soup, Muse-comparison baselines), filterable by the separate weight and KV-cache quantization dimensions.",
     limits:"Weight quantization and KV-cache quantization are separate dimensions and never merged; packs are NOT interchangeable where material differences exist (calibration variant, layout, drafter form); the standard pack's conversion provenance is unrecorded; cross-era figures are reference context only.",
     visuals:[
       {title:"Fixture decode tok/s grouped by pack variant",
        match:function(r){return String(r.model_family||"").indexOf("Qwen4")===0&&r.metric&&r.metric.indexOf("decode_tps")===0;}}]},
    {id:"engine-progression",label:"Basalt engine version progression",
     question:"What did the engine alone change across v0.7.1 → v0.8.0 → v0.10.0 at a fixed pack and drafter, and what did the v0.10.0 + soup_a050 stack add?",
     state:{f:{campaign:["V080-SINGLE-GPU","DF2-DOMAIN-ADAPT"]}},
     scope:"v0.8.0 campaign (engine-only delta vs the v0.7.1 controls at the RadixArk NVFP4 pack; 4-pack × 2-drafter matrix; lossless tuning nulls; gates) + DFlash2 campaign's v0.10.0 verification window. The DEC-era engine comparisons (0.6.x → 0.7.x) live in the DEC7/DEC8 campaigns and the engine & model-pack research category.",
     limits:"Single-run figures; engine deltas are at fixed pack/drafter (other comparisons stack layout/weights changes — the end-to-end gains are labeled stacked, not controlled); acceptance is engine-reported.",
     visuals:[
       {title:"Engine-only delta rows (v0.7.1 control → v0.8.0, fixed pack/drafter)",
        match:function(r){return r.campaign==="V080-SINGLE-GPU"&&String(r.metric||"").indexOf("delta_vs_v071")!==-1;}},
       {title:"v0.10.0 verification decode (stock vs soup_a050)",
        match:function(r){return r.campaign==="DF2-DOMAIN-ADAPT"&&r.experiment_id==="DF2-V010"&&r.metric&&r.metric.indexOf("decode_tps")===0;}}]},
    {id:"radixark-vs-standard",label:"RadixArk vs standard packs",
     question:"How did the calibrated RadixArk NVFP4 pack compare with the standard NVFP4 pack (DEC5 ABBA design), and what did the v0.8.0-era layout research (re-conversion, section transplants) establish about pack speed vs reliability?",
     state:{f:{variant:["radixark-nvfp4-d8766aa8","standard-nvfp4"]}},
     scope:"DEC5 ABBA ×2 comparisons (calibrated +12.2% conv, struct +0.9%, prose +2.5%; workload-conditional) plus the v080 re-conversion and 7-of-7 isolation evidence under the V080 campaign.",
     limits:"The standard pack's conversion provenance is unrecorded (hash pinned by audit recomputation only); acceptance is engine-reported; the 7-of-7 campaign is a NO-WINNER negative result — nothing was promoted; layout speed findings do not transfer reliability (gate protocol).",
     visuals:[
       {title:"Conv/struct/prose fixture decode by pack variant",
        match:function(r){return r.metric&&r.metric.indexOf("decode_tps")===0;}}]},
    {id:"dflash2-soup",label:"DFlash2 fine-tuning & model soup",
     question:"Can domain-adapted speculative drafter fine-tuning plus weight-space model soup improve lossless decode on agentic workloads — and what failed on the way?",
     state:{f:{campaign:["DF2-DOMAIN-ADAPT"]}},
     scope:"2026-12-18→19 campaign: Phase-1 smoke, Phase-2 full training (NEGATIVE: warm-start forgetting), lower-LR sweep, soup Pareto frontier (soup_a025/a050/a075), v0.10.0 verification and soup_a050 promotion.",
     limits:"Phase 2 was not promoted (regressions −16.7/−14.5/−37.4% conv/prose/struct); held-out samples are small (n=12/28/68); single-repetition fixtures; end-to-end gains stack engine+layout+drafter changes (not controlled); every spliced checkpoint passed the 5/5 byte-identical identity gate.",
     visuals:[
       {title:"Soup Pareto: held-out end_of_user T=0.6 tok/s by model",
        match:function(r){return r.campaign==="DF2-DOMAIN-ADAPT"&&r.metric==="heldout_tps_end_of_user_t06";}},
       {title:"Phase-2 regression deltas (negative result, vs stock)",
        match:function(r){return String(r.metric||"").indexOf("regression_vs_stock")!==-1;}},
       {title:"Losslessness identity gates (5/5 byte-identical)",
        match:function(r){return r.metric==="identity_exact_matches";}}]},
    {id:"spec-decoding",label:"Speculative decoding on/off",
     question:"What does speculative decoding actually buy per workload — DFlash2 vs MTP vs plain vs none, at what acceptance, and where does it collapse?",
     state:{f:{spec:["dflash2","mtp","plain","none"]}},
     scope:"All rows with a recorded speculative-decoding configuration across eras (DEC4 width probes, DEC5 drafter arms, DEC7/DEC8 spec rows, v0.8.0 matrix, Muse arms).",
     limits:"Acceptance is engine-reported, not externally validated; gains are workload-conditional (struct ≠ conv ≠ prose); the DEC4 width-2 collapse (−31…−53% per workload; study headline −40%) is a negative result — width is not monotonic; Muse arm C (spec 0) is the no-drafter control.",
     visuals:[
       {title:"Struct fixture decode by speculative configuration",
        match:function(r){return r.metric==="decode_tps_struct";}}]},
    {id:"single-vs-dual",label:"Single GPU vs dual GPU",
     question:"When does a second RTX 5090 help: shared-model expert placement vs independent instances — and what does it cost on PCIe Gen4 x16 without NVLink?",
     state:{f:{gpuconfig:["single","dual"]}},
     scope:"Single and dual-peer / dual-layer-split rows across eras (DEC5 ladder, DEC7/DEC8 FC2, v0.8.0 single-GPU campaign as the single-GPU reference).",
     limits:"The DEC5 dual arms moved GPU count AND expert-placement policy together (findings F3: not a clean GPU-count experiment); dual-GPU decode regressed 10.8–32.8% at matched depths below 1M on the shipped peer ladder; prefill improved up to ~1.8× at ≥250K; expert splitting is NOT tensor parallelism — no tensor-parallel measurements exist on this platform.",
     visuals:[
       {title:"Fixture decode tok/s: single vs dual buckets (eras labeled per row)",
        match:function(r){return r.metric&&r.metric.indexOf("decode_tps")===0;}}]},
    {id:"independent-vs-split",label:"Independent instances vs expert splitting",
     question:"For independent concurrent requests, does one server per GPU beat one shared model split across GPUs?",
     state:{f:{gpuconfig:["independent-instances","dual"]}},
     scope:"The DEC5 independent-instance records (1.93× aggregate on short-output 128K retrieval: 899.7 + 791.6 = 1,691.3 vs 878.0 tok/s) beside the dual-peer expert-split records.",
     limits:"The 1.93× figure is a DERIVED sum of per-instance decode-phase rates, NOT a wall-time ratio, NOT continuous batching (one request per server), NOT sustained long-form generation; the baseline is the SAME model on ONE instance — it does not establish superiority over a larger model, tensor parallelism, or a model split across GPUs; capacity beyond two instances was never exercised.",
     visuals:[
       {title:"Instance-scaling records (isolated baseline vs simultaneous pair vs aggregate)",
        match:function(r){return String(r.metric||"").indexOf("instance")!==-1||String(r.metric||"").indexOf("aggregate_decode")!==-1;}}]},
    {id:"interactive-single-user",label:"Interactive single-user performance",
     question:"What decode/prefill speed and VRAM does a single user get on one card, per pack and engine version?",
     state:{f:{serving:["bench"],gpucount:["1"]}},
     scope:"All benchmark-harness rows on a single GPU (basalt-bench matrices, tuning sweeps, Muse arms, v0.10.0 verification).",
     limits:"Bench-harness figures are single-request measurements, not served multi-user concurrency; single-run variance applies; acceptance is engine-reported.",
     visuals:[
       {title:"Fixture decode tok/s by engine version and pack",
        match:function(r){return r.metric&&r.metric.indexOf("decode_tps")===0;}}]},
    {id:"high-concurrency",label:"High-concurrency serving",
     question:"How does offered concurrency affect aggregate throughput, and what are the configured ceilings versus measured capacity?",
     state:{r:{conc:[8,null]}},
     scope:"Rows with a recorded concurrency of 8 or more: DEC7/DEC8 concurrency-grid and stream windows, the Muse c=8…64 sweep, and journal-verified windows.",
     limits:"Configured server limits (--max-running) are ceilings on offered load, not architectural limits and not measured capacity; short benchmark windows are not sustained serving capacity; Qwen4 concurrency above 4 was never tested in the Muse campaign; observed concurrency ≠ configured capacity.",
     visuals:[
       {title:"Aggregate tok/s at concurrency ≥ 8",
        match:function(r){return r.metric==="aggregate_tps"||String(r.metric||"").indexOf("aggregate")!==-1;}}]},
    {id:"long-context-retrieval",label:"Long-context retrieval",
     question:"What retrieval quality and latency exist at long context — and what are the nominal targets versus the ACTUAL tokenized prompt lengths?",
     state:{f:{workload:["retrieval"]}},
     scope:"NIAH passcode-retrieval rows (Muse/Qwen4 deep eval) plus the DEC5 1M-context retrieval evidence (3 embedded codes at 128K/500K/1M, n=9 deterministic samples).",
     limits:"RETRIEVAL ONLY — no million-token reasoning evaluation exists; the 512K NIAH target contains 420,762 actual prompt tokens (nominal target ≠ tokenized length, recorded per row); the 1M DEC5 evidence uses synthetic fixtures; Qwen4 512K was not run in the Muse campaign.",
     visuals:[
       {title:"Retrieval wall time by target and model",
        match:function(r){return r.metric==="niah_retrieval_wall_s"||String(r.metric||"").indexOf("retrieval")!==-1;}}]},
    {id:"coding-tool-reliability",label:"Coding & tool-use reliability",
     question:"What do the tool-probe, acceptance, and deterministic task suites show about tool-using reliability — and which failures are harness-related versus model-related?",
     state:{f:{workload:["tool-use / acceptance","coding / reasoning tasks"]}},
     scope:"Tool-probe suites (P1–P7), production acceptance suites (14 functional checks + the expected-fail identity pin), the deterministic 16-task suites, and the DEC8 production-gate records (228 tool tasks / 855 overall).",
     limits:"Suite sizes differ and are NEVER interchangeable: 7 fixed probes are not a statistical sample; the 16-task suite is small and deterministic; the production gate (0.833 vs ≥0.95) is a production gate for its workload class, not proof of general reliability; harness-related failures (case-sensitive lookups, keyword lists) are distinguished from model-artifact concerns (markup leaks, refusals) per row.",
     visuals:[
       {title:"Suite results by configuration (passed counts per suite unit)",
        match:function(r){return String(r.unit||"").indexOf("(of ")!==-1;}}]},
    {id:"gpu-power",label:"GPU power & efficiency",
     question:"What GPU power do the recorded configurations draw, and how does it relate to configured limits and throughput?",
     state:{f:{unitfam:["Power (W)"]}},
     scope:"Every recorded GPU-power row (unit W) across eras: DEC5 1M bands, DEC8 campaign averages, v0.8.0 matrix peaks/averages, Muse arm windows.",
     limits:"GPU telemetry scope on every row — never whole-system wall power; sampled peaks may transiently exceed the configured limit; the 600 W per-card figure is a CONFIGURED limit, not consumption; no efficiency claim is made from throughput alone; window averages depend on the recorded sampling intervals (era-verified).",
     visuals:[
       {title:"Recorded GPU power rows (W)",
        match:function(r){return r.unit==="W";}}]},
    {id:"wall-power",label:"Whole-system AC wall power",
     question:"What does the whole system draw at the wall — idle, matched GPU-vs-wall windows, sustained runs, peaks, and per-task AC energy?",
     state:null,
     scope:"The whole-system AC wall-power track is published as curated datasets (seven CSVs, linked in the panel below) and research category 16 — not as measurement rows in this explorer. Continuous AC telemetry was recorded 2026-10-27 → 2026-12-17 (99.878% of the span supported); benchmark harnesses did not natively log wall telemetry, so wall correlation is retrospective.",
     limits:"AC input at the metered outlet is a separate measurement boundary from GPU telemetry; the two scopes are never merged; figures are not for PSU sizing, circuit loading, or UPS capacity.",
     visuals:[]},
    {id:"negative-results",label:"Negative & rejected results",
     question:"Which configurations failed, were rejected, or produced null results — and what remains open?",
     state:{f:{disposition:["fail","rejected","not-promoted","negative-result"]}},
     scope:"Every row carrying a recorded negative disposition across eras: gate failures, not-promoted checkpoints, no-winner isolation campaigns, regressions, and nulls.",
     limits:"The DEC-era negative catalog (width-2 collapse, CCD pinning null, P2P head-transport null, CPU-worker null, the undiagnosed 7× collapse, FC2 batch-identity failures) is documented in negative-results.md and research category 15 — most DEC-era rows predate the disposition column and are unrecorded there, not absent from the research.",
     visuals:[
       {title:"Recorded negative dispositions",
        match:function(r){return ["fail","rejected","not-promoted","negative-result"].indexOf(String(r.disposition||"").trim())!==-1;}}]}
  ];
  function presetById(id){
    var f=null;PRESETS.forEach(function(p){if(p.id===id)f=p;});return f;}
  function presetLabel(id){var p=presetById(id);return p?p.label:id;}
  // Apply a path's deterministic filter state to `state` (no UI sync).
  function applyPresetState(p){
    state.f={};
    if(p.state){
      Object.keys(p.state.f||{}).forEach(function(k){
        state.f[k]=p.state.f[k].slice();});
      ["ctx","conc","val"].forEach(function(k){
        var v=(p.state.r||{})[k];
        state.ranges[k]=v?[v[0],v[1]]:[null,null];});
      state.q=p.state.q||"";
    }else{
      ["ctx","conc","val"].forEach(function(k){state.ranges[k]=[null,null];});
      state.q="";
    }
    state.page=1;
  }
  function applyPreset(id){
    var p=presetById(id);
    if(!p)return;
    state.preset=id;
    applyPresetState(p);
    syncFilterInputs();
    renderPathDesc();
    manualChange(true);
  }
  function clearPreset(){
    if(!state.preset)return;
    state.preset=null;
    renderPathDesc();
    syncPathButtons();
  }
  function renderPathDesc(){
    var host=document.getElementById("path-desc");
    var p=presetById(state.preset);
    syncPathButtons();
    if(!p){host.hidden=true;host.innerHTML="";return;}
    host.hidden=false;
    var fold=document.getElementById("paths-fold");if(fold)fold.open=true;
    var n=p.state?filtered().length:null;
    var visuals=(p.visuals||[]).length;
    host.innerHTML="<h3>"+esc(p.label)+"</h3>"+
      '<p class="pl"><b>Research question:</b> '+esc(p.question)+"</p>"+
      '<p class="pl"><b>Applied filters:</b> '+
        (p.state?"the dimension selections and numeric ranges shown in the sidebar (also in the URL — shareable)":"no row filters — this path links the curated whole-system datasets and research category 16")+"</p>"+
      '<p class="pl"><b>Evidence scope:</b> '+esc(p.scope)+"</p>"+
      '<p class="pl"><b>Limitations:</b> '+esc(p.limits)+"</p>"+
      (p.state?'<p class="pl"><b>Available results:</b> '+
        (n===null?"":n.toLocaleString("en-US")+" measurements match") +
        (visuals?" · "+visuals+" visual group"+(visuals>1?"s":"")+" in the Charts view":"")+".</p>":"");
  }
  function syncPathButtons(){
    var host=document.getElementById("path-buttons");
    Array.prototype.forEach.call(
      document.querySelectorAll(
        "#path-buttons .path-btn,#featured-paths .path-btn"),
      function(b){b.setAttribute("aria-pressed",
        b.getAttribute("data-preset")===state.preset?"true":"false");});
  }
  var FEATURED_PATHS=["muse-vs-qwen4","single-vs-dual","qwen4-packs","gpu-power"];
  function makePathButton(p){
    var b=document.createElement("button");
    b.type="button";b.className="path-btn";
    b.setAttribute("data-preset",p.id);
    b.setAttribute("aria-pressed","false");
    b.textContent=p.label;
    b.addEventListener("click",function(){
      if(state.preset===p.id){clearPreset();manualChange(true);}
      else{applyPreset(p.id);}});
    return b;
  }
  function buildPaths(){
    var host=document.getElementById("path-buttons");
    PRESETS.forEach(function(p){host.appendChild(makePathButton(p));});
    var feat=document.getElementById("featured-paths");
    if(feat)FEATURED_PATHS.forEach(function(id){
      var p=presetById(id);if(p)feat.appendChild(makePathButton(p));});
  }
  // --- charts view ----------------------------------------------------------
  function matchRows(pred){
    return ROWS.filter(pred).sort(function(x,y){
      return x.measurement_id<y.measurement_id?-1:(x.measurement_id>y.measurement_id?1:0);});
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
      var label=esc(r.measurement_id)+" · "+esc(unrec(r.model_variant||r.model))+
        " · "+esc(r.workload)+
        (showCtx?" · context "+esc(r.context_length||"(unspecified)"):"")+
        " · <strong>"+esc(fmtValueUnit(r))+"</strong>"+(isRange?" (range)":"")+
        " · evidence <strong>"+esc(r.evidence_id)+"</strong>";
      return '<li class="vrow"><span class="vlabel">'+label+"</span>"+
        '<span class="vbar" aria-hidden="true"><span class="vfill'+(isRange?" vrange":"")+
        '" style="left:'+left.toFixed(2)+"%;width:"+width.toFixed(2)+'%"></span></span></li>';
    }).join("");
    var evIds=uniq(rows.map(function(r){return r.evidence_id;}));
    var camps=uniq(rows.map(function(r){return r.campaign;}));
    return '<div class="vgroup"><h3>'+esc(g.title)+"</h3>"+
      '<p class="vmeta"><strong>Eras:</strong> '+esc(camps.join(", "))+
      " · <strong>Evidence</strong>: "+esc(evIds.join(", "))+
      (g.note?";  "+esc(g.note):"")+"</p>"+
      '<ul class="vbars">'+bars+"</ul>"+
      '<p class="vmeta">Bar lengths share a 0-based scale within this group (group max '+
      esc(String(groupMax))+(sameUnit?" "+esc(unit):" (mixed units — see labels)")+")"+
      ". Every bar renders the exact recorded value with its unit and evidence reference; ranges render as range bars, never midpoints.</p></div>";
  }
  function uniq(arr){return Array.from(new Set(arr)).sort();}
  function renderCharts(){
    var body=document.getElementById("charts-body");
    var p=presetById(state.preset);
    var html="";
    if(p){
      html=(p.visuals||[]).map(renderGroup).filter(function(s){return s!=="";}).join("");
      if(html===""){
        html='<p class="vmeta">This path has no visual groups — read its description above and use the table view.</p>';}
    }else if(state.cmp.length>=2){
      html='<p class="vmeta">Selection of '+state.cmp.length+
        " measurements — open the <b>Compare</b> view for side-by-side cards, the guarded delta, and value bars.</p>";
    }else{
      html='<p class="vmeta">No active research path. Select a path above to render its visual groups, or select 2–4 rows for the comparison view. Charts render only exact recorded values — no interpolated or averaged-across-workloads figures are drawn.</p>';
    }
    body.innerHTML=html;
  }

  // --- filter input syncing -------------------------------------------------
  function syncFilterInputs(){
    DIMENSIONS.forEach(function(d){
      var comp=MS_COMPONENTS[d.id];
      if(comp)comp.sync();});
    var map={ctx:"r-ctx",conc:"r-conc",val:"r-val"};
    Object.keys(map).forEach(function(k){
      var r=state.ranges[k];
      document.getElementById(map[k]+"-min").value=
        r[0]===null?"":r[0];
      document.getElementById(map[k]+"-max").value=
        r[1]===null?"":r[1];
    });
    document.getElementById("f-search").value=state.q;
  }
  function manualChange(fromPreset){
    if(!fromPreset&&state.preset){
      state.preset=null;
    }
    renderPathDesc();
    state.page=1;
    render();
    if(state.view==="charts")renderCharts();
    writeHash();
  }
  function resetAll(){
    state.f={};
    state.ranges={ctx:[null,null],conc:[null,null],val:[null,null]};
    state.q="";
    state.sort=null;
    state.page=1;
    state.preset=null;
    state.cmp=[];
    document.getElementById("compare-out").innerHTML="";
    state.view="table";
    closeDetail();
    syncFilterInputs();
    renderTray();
    setView("table");
    manualChange(true);
    toast("Filters reset — complete dataset recovered");
  }

  // --- URL state (shareable hash; browser back/forward) --------------------
  var hashGuard=false;
  function stateToHash(){
    var o={};
    var f={};
    Object.keys(state.f).forEach(function(k){
      if(state.f[k]&&state.f[k].length)f[k]=state.f[k];});
    if(Object.keys(f).length)o.f=f;
    var r={};
    ["ctx","conc","val"].forEach(function(k){
      var v=state.ranges[k];
      if(v[0]!==null||v[1]!==null)r[k]=[v[0],v[1]];});
    if(Object.keys(r).length)o.r=r;
    if(state.q.trim())o.q=state.q.trim();
    if(state.sort)o.sort=state.sort;
    if(state.view!=="table")o.view=state.view;
    if(state.preset)o.preset=state.preset;
    if(state.cmp.length)o.cmp=state.cmp;
    if(Object.keys(o).length===0)return "";
    return "#s="+encodeURIComponent(JSON.stringify(o));
  }
  function writeHash(){
    hashGuard=true;
    var h=stateToHash();
    if(h!==location.hash){
      if(h===""){
        history.replaceState(null,"",location.pathname+location.search);
      }else{
        location.hash=h;
      }
    }
    hashGuard=false;
  }
  function applyHashFromLocation(){
    var h=location.hash||"";
    if(h.indexOf("#s=")!==0)return false;
    var o;
    try{o=JSON.parse(decodeURIComponent(h.slice(3)));}
    catch(e){return false;}
    state.f={};
    Object.keys(o.f||{}).forEach(function(k){
      if(DIM_BY_ID[k])state.f[k]=(o.f[k]||[]).slice();});
    state.ranges={ctx:[null,null],conc:[null,null],val:[null,null]};
    ["ctx","conc","val"].forEach(function(k){
      var v=(o.r||{})[k];
      if(v)state.ranges[k]=[v[0],v[1]];});
    state.q=o.q||"";
    state.sort=o.sort||null;
    var hp=(o.preset&&presetById(o.preset))?o.preset:null;
    state.preset=hp;
    if(hp)applyPresetState(presetById(hp));
    state.cmp=(o.cmp||[]).filter(function(id){return !!ROW_BY_ID[id];}).slice(0,4);
    var view=o.view||"table";
    state.page=1;
    syncFilterInputs();
    renderTray();
    renderPathDesc();
    setView(view,true);
    return true;
  }
  window.addEventListener("hashchange",function(){
    if(hashGuard)return;
    if(applyHashFromLocation()){render();}
  });

  // --- views ----------------------------------------------------------------
  function setView(v,noHash){
    state.view=v;
    document.getElementById("view-table").hidden=v!=="table";
    document.getElementById("view-charts").hidden=v!=="charts";
    document.getElementById("view-compare").hidden=v!=="compare";
    Array.prototype.forEach.call(
      document.querySelectorAll(".viewtabs button"),function(b){
        b.setAttribute("aria-pressed",
          b.getAttribute("data-view")===v?"true":"false");});
    if(v==="charts")renderCharts();
    if(v==="compare")doCompare();
    if(!noHash)writeHash();
  }

  // --- theme ----------------------------------------------------------------
  function readStoredTheme(){
    try{return localStorage.getItem("lai-theme")||
      localStorage.getItem("dashboard-theme")||
      localStorage.getItem("explorer-theme");}catch(e){return null;}
  }
  function preferredTheme(){
    return (window.matchMedia&&
      window.matchMedia("(prefers-color-scheme: light)").matches)
      ?"light":"dark";}
  function quantSummary(r){
    var parts=[];
    if(r.weight_quant)parts.push("weight: "+r.weight_quant);
    if(r.kv_quant)parts.push("KV-cache: "+r.kv_quant);
    if(r.dense_quant)parts.push("dense form: "+r.dense_quant);
    if(r.drafter_quant)parts.push("drafter: "+r.drafter_quant);
    return parts.length?parts.join(" · "):"(unrecorded)";
  }
  function applyTheme(t){
    document.documentElement.setAttribute("data-theme",t);
    var b=document.getElementById("theme-toggle");
    b.textContent=t==="dark"?"Light":"Dark";
    try{localStorage.setItem("lai-theme",t);
        localStorage.setItem("dashboard-theme",t);
        localStorage.setItem("explorer-theme",t);}catch(e){}
  }

  // --- column configuration --------------------------------------------------
  function buildCols(){
    var list=document.getElementById("cols-list");
    list.innerHTML=COLUMNS.filter(function(c){return !c.always;}).map(function(c){
      var on=state.columns?state.columns.indexOf(c.id)!==-1:!!c.def;
      return '<label><input type="checkbox" data-col="'+c.id+'"'+
        (on?" checked":"")+">"+esc(c.label)+"</label>";}).join("");
    Array.prototype.forEach.call(list.querySelectorAll("input[type=checkbox]"),
      function(cb){
        cb.addEventListener("change",function(){
          var sel=[];
          Array.prototype.forEach.call(list.querySelectorAll("input[type=checkbox]"),
            function(x){if(x.checked)sel.push(x.getAttribute("data-col"));});
          state.columns=sel;
          try{localStorage.setItem("explorer-columns",JSON.stringify(sel));}
          catch(e){}
          render();});
      });
  }

  // --- events -----------------------------------------------------------------
  function wireEvents(){
    var searchTimer=null;
    document.getElementById("f-search").addEventListener("input",function(e){
      if(searchTimer)clearTimeout(searchTimer);
      searchTimer=setTimeout(function(){
        state.q=e.target.value;manualChange();},350);});
    document.getElementById("thead-row").addEventListener("click",function(e){
      var b=e.target.closest("button[data-col]");
      if(!b)return;
      var col=b.getAttribute("data-col");
      if(state.sort&&state.sort[0]===col){
        state.sort=state.sort[1]==="asc"?[col,"desc"]:[col,"asc"];
      }else{state.sort=[col,"asc"];}
      render();writeHash();});
    document.getElementById("page-prev").addEventListener("click",function(){
      state.page--;render();});
    document.getElementById("page-next").addEventListener("click",function(){
      state.page++;render();});
    document.getElementById("page-size").addEventListener("change",function(e){
      state.pageSize=parseInt(e.target.value,10)||50;
      try{localStorage.setItem("explorer-page-size",String(state.pageSize));}
      catch(err){}
      state.page=1;render();});
    Array.prototype.forEach.call(
      document.querySelectorAll(".viewtabs button"),function(b){
        b.addEventListener("click",function(){
          setView(b.getAttribute("data-view"));});});
    document.getElementById("f-reset").addEventListener("click",resetAll);
    document.getElementById("f-csv").addEventListener("click",exportCsv);
    document.getElementById("f-json").addEventListener("click",exportJson);
    document.getElementById("tray-compare").addEventListener("click",function(){
      setView("compare");});
    document.getElementById("tray-clear").addEventListener("click",function(){
      state.cmp=[];renderTray();render();writeHash();});
    document.getElementById("detail-close").addEventListener("click",closeDetail);
    document.getElementById("detail-copy").addEventListener("click",function(){
      if(state.detail)copyText(referenceString(ROW_BY_ID[state.detail]),
        "Measurement reference copied");});
    document.getElementById("detail-compare").addEventListener("click",function(){
      if(state.detail){
        toggleCompare(state.detail,true);
        toast(state.detail+" added to comparison");}});
    document.getElementById("detail-body").addEventListener("click",function(e){
      var b=e.target.closest("button[data-goto]");
      if(b)showDetail(b.getAttribute("data-goto"));});
    document.getElementById("tbody").addEventListener("click",function(e){
      var t=e.target;
      if(t.classList.contains("rowbtn")){
        lastDetailTrigger=t;
        showDetail(t.getAttribute("data-id"));return;}
      if(t.classList.contains("cmp")){
        toggleCompare(t.getAttribute("data-id"),t.checked);}});
    document.addEventListener("keydown",function(e){
      if(e.key==="Escape"&&!document.getElementById("drawer").hidden){
        closeDetail();}});
    var colsWrap=document.getElementById("cols-wrap");
    var colsBtn=document.getElementById("cols-btn");
    colsBtn.addEventListener("click",function(e){
      e.stopPropagation();
      var open=colsWrap.classList.toggle("open");
      colsBtn.setAttribute("aria-expanded",open?"true":"false");});
    document.addEventListener("click",function(e){
      if(!colsWrap.contains(e.target)){
        colsWrap.classList.remove("open");
        colsBtn.setAttribute("aria-expanded","false");}});
    document.getElementById("cols-default").addEventListener("click",function(){
      state.columns=null;
      try{localStorage.removeItem("explorer-columns");}catch(e){}
      buildCols();render();});
    document.getElementById("theme-toggle").addEventListener("click",function(){
      var cur=document.documentElement.getAttribute("data-theme")==="dark"
        ?"dark":"light";
      applyTheme(cur==="dark"?"light":"dark");});
    // Range inputs.
    [["r-ctx","ctx"],["r-conc","conc"],["r-val","val"]].forEach(function(pair){
      ["min","max"].forEach(function(which){
        document.getElementById(pair[0]+"-"+which).addEventListener("input",
          function(e){
            var v=e.target.value.trim();
            var n=v===""?null:parseFloat(v);
            state.ranges[pair[1]][which==="min"?0:1]=
              (n===null||!isFinite(n))?null:n;
            manualChange();});});});
  }

  // --- init -------------------------------------------------------------------
  buildFilters();
  buildPaths();
  buildCols();
  try{
    var sc=localStorage.getItem("explorer-columns");
    if(sc)state.columns=JSON.parse(sc);
    var sp=localStorage.getItem("explorer-page-size");
    if(sp){
      state.pageSize=parseInt(sp,10)||50;
      document.getElementById("page-size").value=String(state.pageSize);}
    applyTheme(readStoredTheme()||preferredTheme());
  }catch(e){
    applyTheme(preferredTheme());}
  wireEvents();
  var restored=applyHashFromLocation();
  render();
  renderTray();
  syncPathButtons();
  renderPathDesc();
  if(!restored&&state.view!=="table")setView(state.view,true);
})();
</script>
</body>
</html>
"""


def build_html(rows, fields, catalog, evidence_count, measurement_count,
              stats):
    payload = build_payload(rows, fields, catalog, evidence_count,
                            measurement_count, stats)
    return (TEMPLATE
            .replace("__EXPLORER_DATA__", payload)
            .replace("__SCALE_STRIP__",
                     scale_strip(stats, measurement_count, evidence_count))
            .replace("__WS_PANEL__", whole_system_panel()))


def main(argv):
    check = "--check" in argv
    rows, fields, catalog, evidence_count, measurement_count = load_records()
    stats = load_stats()
    html = build_html(rows, fields, catalog, evidence_count,
                      measurement_count, stats)
    if "--check" in argv:
        if not os.path.isfile(OUT_PATH):
            print(f"EXPLORER-FAIL: committed index.html missing at {OUT_PATH}")
            return 1
        with open(OUT_PATH, encoding="utf-8") as fh:
            committed = fh.read()
        if committed != html:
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
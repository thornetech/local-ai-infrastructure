#!/usr/bin/env python3
"""Whole-system AC wall-power chart specs (dashboard module).

Provenance route (hard rule: no hardcoded display numbers): every value is
read from the curated whole-system datasets in ../data/whole-system-*.csv
via the module-local readers below; caveat prose quotes recorded figures
with their dataset provenance. Measurement scopes are labelled on every
spec: AC wall = whole-system power at the metered wall outlet; GPU =
per-card board telemetry; the two scopes are never merged.
"""

import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, os.pardir, "data"))


def _rows(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _f(v):
    return float(v)


def ws_idle(ctx):
    rows = _rows("whole-system-idle.csv")
    items = []
    for r in rows:
        items.append({
            "label": f"{r['population']} · {r['basis']}",
            "value": _f(r["median_tw_w"]),
            "color_key": "base" if "bare" not in r["population"]
            else "neutral",
            "sub": (f"median of {r['n_windows']} windows · quietest "
                    f"{r['quietest_tw_w']} W · {r['measurement_scope']}"),
        })
    return {
        "id": "ws-idle", "section": "whole-system", "fig": 1,
        "title": "Whole-system idle power (qualified 2-hour windows)",
        "question": "What does the whole workstation draw from the AC wall "
                    "when idle, and how was idle qualified?",
        "type": "hbar", "unit": "W",
        "items": items,
        "caveats": [
            "Qualification: at least 7,080 s supported, max below 250 W, "
            "GPU utilization below 10%, VRAM coverage at least 50% on "
            "both GPUs.",
            "Bare-VRAM evidence is a single non-overlapping window "
            "(133.26 W) - indicative only, never an equivalence claim.",
            "Scope: whole-system AC power at the metered wall outlet; "
            "passive surge-strip circuitry unmeasured, not assumed zero.",
        ],
        "sources": ["whole-system-idle.csv"],
        "interactions": {},
        "table": {
            "columns": ["dataset", "rows", "scope"],
            "rows": [
                ["whole-system-idle.csv", str(len(rows)),
                 "AC wall, metered outlet"],
                ["whole-system-matched-gpu-wall.csv",
                 str(len(_rows("whole-system-matched-gpu-wall.csv"))),
                 "AC wall vs GPU board, common support"],
                ["whole-system-sustained.csv",
                 str(len(_rows("whole-system-sustained.csv"))),
                 "AC wall, unbroken runs vs clusters"],
                ["whole-system-peaks.csv",
                 str(len(_rows("whole-system-peaks.csv"))),
                 "AC wall, sampled maxima"],
                ["whole-system-q4opt-efficiency.csv",
                 str(len(_rows("whole-system-q4opt-efficiency.csv"))),
                 "AC wall gross vs published GPU net"],
                ["whole-system-energy-reconciliation.csv",
                 str(len(_rows("whole-system-energy-reconciliation.csv"))),
                 "AC wall integration vs meter counter"],
                ["whole-system-gap-ledger.csv",
                 str(len(_rows("whole-system-gap-ledger.csv"))),
                 "AC wall record support ledger"],
            ],
        },
    }


def ws_matched(ctx):
    rows = [r for r in _rows("whole-system-matched-gpu-wall.csv")
            if r["classification"] == "matched" and r["wall_tw_w"]
            and r["gpu_combined_tw_w"]]
    colors = {"DEC5-QWEN4": "conv", "DEC7-ENGINE-PACK": "struct",
              "DEC8-NEXTGEN": "prose"}
    points = []
    for r in rows:
        neg = r["residual_w"] and float(r["residual_w"]) < 0
        points.append({
            "x": _f(r["gpu_combined_tw_w"]), "y": _f(r["wall_tw_w"]),
            "label": f"{r['campaign']} {r['artifact_ref'].split("/")[-1]}"
                     + (f" (residual {float(r['residual_w']):+.1f} W retained)"
                        if neg else ""),
            "color_key": "limit" if neg else colors.get(r["campaign"], "neutral"),
        })
    return {
        "id": "ws-matched", "section": "whole-system", "fig": 2,
        "title": "AC wall power vs combined GPU board power (matched windows)",
        "question": "How does whole-system AC wall power compare with "
                    "combined GPU board telemetry over common-support "
                    "campaign windows?",
        "type": "scatter", "unit": "W",
        "points": points,
        "x": {"label": "combined GPU board power (W)"},
        "y": {"label": "AC wall power (W)"},
        "caveats": [
            "Common-support windows only; 10 windows under 60 s are "
            "classified unavailable (blank derived columns) and omitted.",
            "Two short dual-int8 windows retain negative residuals "
            "(-56.40 / -117.07 W): 30 s wall-source vs 15 s GPU cadence "
            "aliasing - retained, not removed.",
            "Residual watts are the unattributed whole-platform remainder "
            "(CPU, RAM, motherboard, storage, cooling, PSU conversion "
            "losses, passive surge strip, sampling asynchrony) - never CPU "
            "power; scopes are never merged.",
        ],
        "sources": ["whole-system-matched-gpu-wall.csv"],
        "table": {
            "columns": ["campaign", "window", "wall tw W", "combined GPU W",
                        "residual W", "classification"],
            "rows": [[r["campaign"], r["artifact_ref"].split("/")[-1],
                      r["wall_tw_w"],
                      r["gpu_combined_tw_w"], r["residual_w"],
                      r["classification"]] for r in rows],
        },
        "interactions": {},
    }


def ws_sustained(ctx):
    rows = _rows("whole-system-sustained.csv")
    rows = [r for r in rows if r["kind"] == "threshold_summary"]
    ticks = [f">= {r['threshold_w']} W" for r in rows]
    run = [round(_f(r["longest_run_span_s"]) / 3600.0, 2) for r in rows]
    clu = [round(_f(r["longest_merged_cluster_span_s"]) / 3600.0, 2)
           for r in rows]
    return {
        "id": "ws-sustained", "section": "whole-system", "fig": 3,
        "title": "Sustained load: unbroken runs vs merged clusters",
        "question": "How long does high power actually last unbroken, versus "
                    "the merged-cluster span?",
        "type": "vbar", "unit": "h",
        "x": {"label": "threshold", "ticks": ticks},
        "series": [
            {"name": "longest unbroken run", "values": run,
             "color_key": "base"},
            {"name": "longest merged cluster (not uninterrupted)",
             "values": clu, "color_key": "neutral"},
        ],
        "caveats": [
            "Run = unbroken qualifying samples (inter-sample gap ≤45 s, "
            "reset on any below-threshold sample); cluster = 300 s merged "
            "span, never uninterrupted operation.",
            ">=1400 W: longest unbroken run 15 s (two samples - one 30 s "
            "meter update scraped twice): peaks, never sustained.",
            "Sampled maxima (30 s source / 15 s scrape) are not "
            "instantaneous sub-second electrical transients.",
        ],
        "sources": ["whole-system-sustained.csv"],
        "table": {
            "columns": ["threshold", "longest run s", "run samples",
                        "merged cluster s"],
            "rows": [[r["threshold_w"], r["longest_run_span_s"],
                      r["longest_run_samples"],
                      r["longest_merged_cluster_span_s"]] for r in rows],
        },
        "interactions": {},
    }


def ws_q4opt(ctx):
    rows = _rows("whole-system-q4opt-efficiency.csv")
    ticks = [f"stream {r['stream']}" for r in rows]
    series = [
        {"name": "AC gross / attempted task",
         "values": [_f(r["wh_per_attempted_task"]) for r in rows],
         "color_key": "base"},
        {"name": "AC gross / successful task",
         "values": [_f(r["wh_per_successful_task"]) for r in rows],
         "color_key": "q4opt"},
        {"name": "published GPU net / successful task",
         "values": [_f(r["published_gpu_scope_net_wh_per_successful_task"])
                    for r in rows],
         "color_key": "neutral"},
    ]
    return {
        "id": "ws-q4opt", "section": "whole-system", "fig": 4,
        "title": "DEC8 q4opt efficiency: gross AC vs published GPU-scope net",
        "question": "What does one q4opt task cost at the wall, and how does "
                    "that compare with the published GPU-scoped net figure?",
        "type": "vbar", "unit": "Wh/task",
        "x": {"label": "stream", "ticks": ticks},
        "series": series,
        "caveats": [
            "AC figures: gross whole-system power at the metered outlet, "
            "clamped step integration over [first_completion, "
            "last_completion); attempted and successful denominators kept "
            "separate.",
            "Grey series: published GPU-board integration (net, idle floor "
            "subtracted) - a different measurement scope; never compared "
            "across scopes; no estimated AC idle floor is subtracted.",
        ],
        "sources": ["whole-system-q4opt-efficiency.csv",
                    "NGC-013 / NGC-026 (published GPU-scope)"],
        "table": {
            "columns": ["stream", "span s", "attempted", "successful",
                        "Wh/attempted", "Wh/successful",
                        "published GPU net Wh/successful"],
            "rows": [[r["stream"], r["span_s"], r["attempted_tasks"],
                      r["successful_tasks"], r["wh_per_attempted_task"],
                      r["wh_per_successful_task"],
                      r["published_gpu_scope_net_wh_per_successful_task"]]
                     for r in rows],
        },
        "interactions": {},
    }


MODULE_SPECS = [ws_idle, ws_matched, ws_sustained, ws_q4opt]


def build(ctx):
    return [fn(ctx) for fn in MODULE_SPECS]
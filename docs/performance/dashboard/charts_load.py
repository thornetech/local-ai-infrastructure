#!/usr/bin/env python3
"""Load, engine-pack, quantization, and speculative-decoding chart module.

Phase 6M dashboard. Every displayed value is read from the canonical CSVs
through Ctx; derived values use documented arithmetic only (dashlib.pct_delta
or an explicit formula stated in the spec note). Medians across recorded
repetitions state the per-cell n in caveats and cell labels. Campaigns are
never spliced, families are never ranked against each other, and offered
concurrency, active concurrency, and instance counts stay distinct.
"""

import statistics

from dashlib import fmt, pct_delta

CONC_TICKS = ["1", "2", "4", "8"]
CAMPAIGNS = [
    ("DEC7-ENGINE-PACK", "DEC7", "single", ["short", "32k", "64k"]),
    ("DEC8-NEXTGEN", "DEC8", "dual", ["short", "32k"]),
]
WORKLOADS = ["conv", "struct", "prose"]
CONTEXT_ORDER = ["short", "32768", "250000", "500000", "1000000"]
DEC7_PACK = "NVFP4 experts + Q6_K dense"
PREFILL_COLOR_KEYS = ["base", "cand", "struct", "fc1"]


def build(ctx):
    return [
        conc_aggregate(ctx),
        conc_per_request(ctx),
        conc_ttft(ctx),
        engine_delta(ctx),
        engine_grid(ctx),
        prefill_engine(ctx),
        calib_deltas(ctx),
        kv_costs(ctx),
        dq_deltas(ctx),
        spec_width(ctx),
        spec_accept(ctx),
        spec_speedup(ctx),
    ]


# ---------- helpers ----------

def _ctx_label(context):
    if context == "short":
        return "short"
    thousands = int(context) // 1000
    return "1M" if thousands == 1000 else f"{thousands}K"


def _nrange(values):
    lo, hi = min(values), max(values)
    return str(lo) if lo == hi else f"{lo}–{hi}"


def _cell_stats(values):
    return {
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
        "n": len(values),
    }


def _conc_cells(ctx, metric):
    """Recorded rows per (campaign, workload, offered concurrency).

    Scoped to the campaigns this chart declares (the CAMPAIGNS list:
    DEC7/DEC8). Campaigns are disjoint eras — rows from any other
    campaign (e.g. the 2026-12-20 Muse-vs-Qwen4 sweep) never pool into
    these cells or appear in the underlying table, even when they carry
    the same metric and concurrency semantics."""
    camps = {c for c, _, _, _ in CAMPAIGNS}
    cells = {}
    for row in ctx.mrows(metric=metric):
        if row["campaign"] not in camps:
            continue
        conc = row["concurrency"]
        if conc == "":
            continue
        key = (row["campaign"], row["workload"], conc)
        cells.setdefault(key, []).append(ctx.num(row))
    return {key: _cell_stats(values) for key, values in cells.items()}


def _conc_table(stats, median_label):
    def sort_key(key):
        campaign, workload, conc = key
        ci = next((i for i, (c, _, _, _) in enumerate(CAMPAIGNS) if c == campaign), 99)
        wi = next((i for ws in (w for _, _, _, w in CAMPAIGNS)
                   for i, w in enumerate(ws) if w == workload), 99)
        return (ci, wi, int(conc))

    rows = []
    for key in sorted(stats, key=sort_key):
        campaign, workload, conc = key
        st = stats[key]
        rows.append([campaign, workload, conc, str(st["n"]),
                     fmt(st["median"]), fmt(st["min"]), fmt(st["max"])])
    return {
        "columns": ["campaign", "workload", "offered concurrency",
                    "recorded rows (n)", median_label, "min", "max"],
        "rows": rows,
    }


def _conc_n_caveat(stats):
    def ns(campaign, ticks_only):
        return [st["n"] for (c, _, conc), st in stats.items()
                if c == campaign and (not ticks_only or conc in CONC_TICKS)]

    dec7 = _nrange(ns("DEC7-ENGINE-PACK", True))
    dec8_tick = _nrange(ns("DEC8-NEXTGEN", True))
    dec8_all = _nrange(ns("DEC8-NEXTGEN", False))
    return (f"Per-cell recorded rows: DEC7 {dec7}, DEC8 {dec8_tick} on the "
            f"shared tick set, DEC8 {dec8_all} including conc-3 cells. Each "
            f"row is itself a median summary (recorded stat_summary with "
            f"sample_count such as \"median-of-2 reps\"), stratified by "
            f"engine version and pack within the campaign; the cell median "
            f"pools those strata. Raw per-repetition rows for the DEC7 grid "
            f"live in repetitions.csv.")


# ---------- concurrency ----------

def _conc_line_spec(ctx, metric, cid, fig, title, question, y_label, unit,
                    median_label, extra_caveats):
    stats = _conc_cells(ctx, metric)
    series = []
    for campaign, label, color_key, workloads in CAMPAIGNS:
        for workload in workloads:
            points = []
            for xi, conc in enumerate(CONC_TICKS):
                st = stats.get((campaign, workload, conc))
                if st is not None:
                    points.append([xi, st["median"]])
            series.append({"name": f"{label} · {workload}",
                           "color_key": color_key,
                           "dash": {"short": False, "32k": "6 4",
                                    "64k": "2 3 6 3"}.get(workload, False),
                           "points": points})
    caveats = [
        "Offered concurrency is offered-slots semantics (concurrency_semantics "
        "column): distinct from active slots, engine slots, and instance counts.",
        "Campaigns are never spliced: DEC7 and DEC8 form separate series over "
        "separate engine, pack, and model stacks.",
        "Cells pool each campaign's recorded sub-variants (DEC7: three engine "
        "versions and two packs; DEC8: multiple engine builds and models, "
        "single- and dual-peer GPU rows), so each median is a campaign-level "
        "summary rather than a config-isolated estimate.",
        "DEC8 conc-3 cells are not on the shared tick set: excluded from the "
        "lines, present in the table.",
        _conc_n_caveat(stats),
    ] + extra_caveats
    return {
        "id": cid, "section": "concurrency", "fig": fig, "title": title,
        "question": question, "type": "line", "unit": unit,
        "x": {"label": "offered concurrency", "type": "categorical",
              "ticks": CONC_TICKS},
        "y": {"label": y_label, "type": "linear"},
        "series": series,
        "caveats": caveats,
        "sources": ["measurements.csv (DEC7-ENGINE-PACK, DEC8-NEXTGEN; "
                    "offered-slots concurrency rows)"],
        "interactions": {"legend": True},
        "table": _conc_table(stats, median_label),
        "note": "Cell values are medians of the recorded median-summary rows "
                "(stratified by engine version and pack) for that campaign, "
                "workload, and offered-concurrency cell.",
    }


def conc_aggregate(ctx):
    return _conc_line_spec(
        ctx, "aggregate_tps", "conc-aggregate", 1,
        "Offered concurrency vs aggregate decode throughput",
        "How does aggregate decode throughput respond to offered concurrency "
        "within each campaign?",
        "aggregate decode tok/s", "tok/s", "median tok/s",
        ["Short benchmark windows are never sustained serving capacity."])


def conc_per_request(ctx):
    return _conc_line_spec(
        ctx, "per_request_tps", "conc-per-request", 2,
        "Offered concurrency vs per-request decode throughput",
        "How does per-request decode throughput trade off against offered "
        "concurrency?",
        "per-request decode tok/s", "tok/s", "median tok/s",
        ["Non-monotonic dips across the concurrency grids are recorded "
         "behavior, not interpolation."])


def conc_ttft(ctx):
    return _conc_line_spec(
        ctx, "ttft_s", "conc-ttft", 3,
        "Offered concurrency vs time to first token",
        "How does time to first token grow with offered concurrency?",
        "time to first token (s)", "s", "median s",
        ["DEC8 conc-3 cells exist but are not on the shared tick set: they "
         "are excluded from this chart and present in the table."])


# ---------- engine packs ----------

def engine_delta(ctx):
    rows = ctx.cd("engine-version.csv")
    contexts = ["short", "32768", "250000"]
    col = "conv_decode_delta_vs_a_pct"

    def values(prefix):
        out = []
        for context in contexts:
            match = [r for r in rows
                     if r["config"].startswith(prefix) and r["context"] == context]
            out.append(float(match[0][col]) if match else None)
        return out

    series = [
        {"name": "B (v0.7.0)", "color_key": "cand", "values": values("B")},
        {"name": "C (v0.7.1)", "color_key": "base", "values": values("C")},
    ]
    table = {
        "columns": ["config", "engine", "context", f"decode Δ vs A ({col})",
                    "note", "source"],
        "rows": [[r["config"], r["engine"], r["context"], r[col], r["note"],
                  r["source"]]
                 for r in rows if r["config"].startswith(("B", "C"))],
    }
    return {
        "id": "engine-delta", "section": "engine-packs", "fig": 4,
        "title": "Engine-version decode deltas vs the 0.6.2-dev baseline",
        "question": "What do engine v0.7.0 and v0.7.1 change in decode "
                    "throughput relative to the baseline?",
        "type": "vbar", "unit": "%",
        "x": {"label": "context", "ticks": ["short", "32K", "250K"]},
        "y": {"label": "decode Δ vs baseline A (%)"},
        "series": series,
        "caveats": [
            "The v0.7.0 long-prompt tail-loss defect marks B long-context "
            "outputs unsuitable for useful-work comparisons.",
            "v0.7.1 recovers to within ±5% of the baseline at short context.",
            "Where the grid changes engine and pack together the two are "
            "labeled jointly: DEC7 records v0.7.1 under both the NVFP4+Q6_K "
            "pack and the FP8 HC / int8 dense / IQ4_NL n-gram pack, so C "
            "deltas are not engine-only attributions.",
            "C (v0.7.1) has a recorded delta only at short in "
            "engine-version.csv; the 32K and 250K cells are absent (null), "
            "not zero.",
        ],
        "sources": ["engine-version.csv", "CMP7-004"],
        "table": table,
        "note": "Decode-only deltas vs the 0.6.2-dev baseline; comparisons "
                "are baseline-conditional (baseline = 0.6.2-dev + RadixArk "
                "NVFP4).",
    }


def engine_grid(ctx):
    """DEC7 decode_tps grid: engine version by context, conv fixture.

    The populated config x context grid exists (v0.7.0 has no recorded conv
    decode rows at 500K or 1M; those cells are omitted). Restricted to the
    NVFP4+Q6_K pack, the only pack present under all three engines.
    """
    rows = [r for r in ctx.mrows_fn(
        lambda r: r["campaign"] == "DEC7-ENGINE-PACK"
        and r["metric"] == "decode_tps"
        and r["workload"] == "conv"
        and r["quantization"] == DEC7_PACK
        and r["experiment_id"] != "DEC7-TPM-P2")]
    grouped = {}
    for r in rows:
        grouped.setdefault((r["engine_version"], r["context_length"]),
                           []).append(ctx.num(r))
    engines = sorted({e for e, _ in grouped})
    contexts = [c for c in CONTEXT_ORDER
                if any((e, c) in grouped for e in engines)]

    def short_engine(engine):
        return engine.split(" @ ")[0].replace("basalt ", "")

    cells, table_rows, ns = [], [], []
    for engine in engines:
        for context in contexts:
            values = grouped.get((engine, context))
            if not values:
                continue
            st = _cell_stats(values)
            ns.append(st["n"])
            cells.append({
                "x": _ctx_label(context), "y": short_engine(engine),
                "value": st["median"],
                "label": f"median of {st['n']} recorded rows "
                         f"(min {fmt(st['min'])} / max {fmt(st['max'])} tok/s)",
            })
            table_rows.append([short_engine(engine), _ctx_label(context),
                               fmt(st["median"]), str(st["n"]),
                               fmt(st["min"]), fmt(st["max"])])
    return {
        "id": "engine-grid", "section": "engine-packs", "fig": 5,
        "title": "DEC7 decode-throughput grid: engine version by context (conv)",
        "question": "How does median decode throughput move across engine "
                    "versions and context depths for the conv fixture?",
        "type": "heat", "unit": "tok/s",
        "x": {"ticks": [_ctx_label(c) for c in contexts]},
        "y": {"ticks": [short_engine(e) for e in engines]},
        "cells": cells,
        "caveats": [
            "conv fixture only; struct and prose grids follow the same "
            "coverage pattern within the same campaign rows.",
            "NVFP4 experts + Q6_K dense pack only — the only pack present "
            "under all three engines; v0.7.1 rows under the FP8 HC / int8 "
            "dense / IQ4_NL n-gram pack are excluded because engine and pack "
            "moved together.",
            f"Cell values are medians of recorded decode_tps rows; per-cell "
            f"n = {_nrange(ns)} recorded rows, shown in each cell label. "
            f"n=1 pass-2 bias-check rows (experiment_id DEC7-TPM-P2) are "
            f"excluded: the recorded cell statistic is the 3-rep median "
            f"(methodology §12.5), and the CMP7-004 deltas in the engine "
            f"delta chart derive from those.",
            "v0.7.0 has no recorded conv decode rows at 500K or 1M; those "
            "cells are omitted, not zero.",
            "DEC7 era only; single GPU; drafter=dflash2 spec=8.",
        ],
        "sources": ["measurements.csv (DEC7-ENGINE-PACK decode_tps, conv, "
                    "NVFP4 pack)"],
        "table": {
            "columns": ["engine", "context", "median decode tok/s",
                        "recorded rows (n)", "min tok/s", "max tok/s"],
            "rows": table_rows,
        },
        "note": "Cell values are medians of the recorded decode_tps rows for "
                "that engine and context cell.",
    }


def prefill_engine(ctx):
    rows = [r for r in ctx.mrows_fn(
        lambda r: r["campaign"] == "DEC7-ENGINE-PACK"
        and r["metric"] == "prefill_tps")]
    grouped = {}
    for r in rows:
        grouped.setdefault((r["engine_version"], r["quantization"],
                            r["context_length"]), []).append(ctx.num(r))
    combos = sorted({(e, q) for e, q, _ in grouped})
    contexts = [c for c in CONTEXT_ORDER
                if any((e, q, c) in grouped for e, q in combos)]

    series, table_rows, ns = [], [], []
    for i, (engine, pack) in enumerate(combos):
        points = []
        for xi, context in enumerate(contexts):
            values = grouped.get((engine, pack, context))
            if not values:
                continue
            st = _cell_stats(values)
            ns.append(st["n"])
            points.append([xi, st["median"]])
            table_rows.append([engine, pack, _ctx_label(context),
                               fmt(st["median"]), str(st["n"]),
                               fmt(st["min"]), fmt(st["max"])])
        series.append({"name": f"{engine} · {pack}",
                       "color_key": PREFILL_COLOR_KEYS[i], "dash": False,
                       "points": points})
    return {
        "id": "prefill-engine", "section": "engine-packs", "fig": 6,
        "title": "Prefill throughput by engine and pack",
        "question": "How does prefill throughput differ across the DEC7 "
                    "engine and pack configurations?",
        "type": "line", "unit": "tok/s",
        "x": {"label": "context", "type": "categorical",
              "ticks": [_ctx_label(c) for c in contexts]},
        "y": {"label": "prefill tok/s", "type": "linear"},
        "series": series,
        "caveats": [
            "DEC7 era only; prefill and decode regressions are distinct — B "
            "(v0.7.0) prefill at 32K was faster while decode regressed.",
            f"Values are medians of recorded prefill_tps rows per engine and "
            f"pack, pooled across the conv/struct/prose fixtures "
            f"(per-cell n = {_nrange(ns)} rows, shown in the table).",
            "Series are engine and pack pairs: v0.7.1 appears under two packs "
            "because engine and pack moved together in this campaign.",
            "v0.7.0 prefill is recorded only at 32K and 250K; its line is "
            "absent at every other context.",
            "Some rows are pass-2 bias checks per the sample_count column; "
            "all recorded rows enter the medians.",
        ],
        "sources": ["measurements.csv (DEC7-ENGINE-PACK prefill_tps)"],
        "interactions": {"legend": True},
        "table": {
            "columns": ["engine", "pack", "context", "median tok/s",
                        "recorded rows (n)", "min tok/s", "max tok/s"],
            "rows": table_rows,
        },
        "note": "Cell values are medians of the recorded prefill_tps rows, "
                "pooled across workloads.",
    }


# ---------- quantization ----------

def calib_deltas(ctx):
    rows = ctx.cd("chart05_calibration.csv")
    std = {r["workload"]: r for r in rows if r["arm"].startswith("standard")}
    cal = {r["workload"]: r for r in rows if r["arm"].startswith("calibrated")}
    items, deltas = [], {}
    for workload in WORKLOADS:
        delta = pct_delta(float(cal[workload]["decode_tps"]),
                          float(std[workload]["decode_tps"]))
        deltas[workload] = delta
        items.append({
            "label": workload, "value": round(delta, 2),
            "color_key": workload,
            "sub": f"accept {std[workload]['accept_pct']} → "
                   f"{cal[workload]['accept_pct']}%, draft len "
                   f"{std[workload]['draft_len']} → "
                   f"{cal[workload]['draft_len']}",
        })
    return {
        "id": "calib-deltas", "section": "quantization", "fig": 7,
        "title": "Calibrated vs standard NVFP4 pack: decode gain",
        "question": "What does the calibrated RadixArk pack change in decode "
                    "throughput per workload?",
        "type": "hbar", "unit": "%",
        "items": items,
        "caveats": [
            "ABBA x2 run design: two recorded runs per arm, interleaved "
            "across calibration-020752 run-1 through run-4.",
            "Standard-pack conversion provenance is unrecorded; the standard "
            "arm hash is pinned by audit recomputation only.",
            f"Workload-conditional gain: conv {deltas['conv']:+.1f}%, struct "
            f"{deltas['struct']:+.1f}%, prose {deltas['prose']:+.1f}% — the "
            f"calibrated pack does not lift every workload equally.",
        ],
        "sources": ["chart05_calibration.csv", "RC1-R25"],
        "table": {
            "columns": ["workload", "standard tok/s", "calibrated tok/s",
                        "gain %", "standard accept %", "calibrated accept %",
                        "source"],
            "rows": [[w, std[w]["decode_tps"], cal[w]["decode_tps"],
                      f"{deltas[w]:+.2f}", std[w]["accept_pct"],
                      cal[w]["accept_pct"], std[w]["source"]]
                     for w in WORKLOADS],
        },
        "note": "gain % = (calibrated − standard) / |standard| × 100 "
                "(dashlib.pct_delta); positive = calibrated pack faster.",
    }


def kv_costs(ctx):
    rows = [r for r in ctx.cd("chart06_quant_deltas.csv")
            if r["comparison"].startswith("KV int8 -> fp16")]
    items, accept_notes = [], []
    for workload in WORKLOADS:
        match = [r for r in rows if r["workload"] == workload]
        if not match:
            continue
        r = match[0]
        base, variant = float(r["baseline_tps"]), float(r["variant_tps"])
        slowdown = (base - variant) / base * 100.0
        items.append({"label": workload, "value": round(slowdown, 2),
                      "color_key": "kv16"})
        accept_notes.append(f"{workload} {r['baseline_accept']} → "
                            f"{r['variant_accept']}%")
    return {
        "id": "kv-costs", "section": "quantization", "fig": 8,
        "title": "KV int8 → fp16: decode slowdown",
        "question": "What does the fp16 KV cache cost in decode throughput?",
        "type": "hbar", "unit": "%",
        "items": items,
        "caveats": [
            "Confound: the fp16 runs' engine auto-sizing also shifted the RAM "
            "complement and lending policy; the KV-bytes effect is not "
            "isolated.",
            "Acceptance drops under fp16 at every recorded workload: "
            + ", ".join(accept_notes) + ".",
        ],
        "sources": ["chart06_quant_deltas.csv", "measurements.csv M085"],
        "table": {
            "columns": ["workload", "int8 baseline tok/s", "fp16 variant tok/s",
                        "slowdown %", "int8 accept %", "fp16 accept %",
                        "source"],
            "rows": [[r["workload"], r["baseline_tps"], r["variant_tps"],
                      f"{(float(r['baseline_tps']) - float(r['variant_tps'])) / float(r['baseline_tps']) * 100.0:+.2f}",
                      r["baseline_accept"], r["variant_accept"], r["source"]]
                     for r in rows],
        },
        "note": "slowdown % = (int8 baseline − fp16 variant) / |int8 "
                "baseline| × 100; positive = fp16 slower.",
    }


def dq_deltas(ctx):
    rows = [r for r in ctx.cd("chart06_quant_deltas.csv")
            if r["comparison"].startswith("DQ6 -> DQ8")]
    by_workload = {r["workload"]: r for r in rows}
    values = [round(pct_delta(float(by_workload[w]["variant_tps"]),
                              float(by_workload[w]["baseline_tps"])), 2)
              for w in WORKLOADS if w in by_workload]
    return {
        "id": "dq-deltas", "section": "quantization", "fig": 9,
        "title": "DQ6 → DQ8 dense: decode delta",
        "question": "What does the DQ8 dense pack change in decode "
                    "throughput?",
        "type": "vbar", "unit": "%",
        "x": {"label": "workload", "ticks": WORKLOADS},
        "y": {"label": "DQ6 → DQ8 decode Δ (%)"},
        "series": [{"name": "DQ8 vs DQ6", "color_key": "neutral",
                    "values": values}],
        "caveats": [
            "DQ8 raises model load by +324 MiB (Q8_0 dense vs Q6_K dense).",
            "conv generated-length instability between passes (1084 then 1005 "
            "tokens): sampled-decoding variance; per-token rates are "
            "comparable but output sets differ.",
            "Acceptance drops are a distribution-change signal, not a quality "
            "score.",
            "ABBA x2 run design (dq8-022017): two recorded runs per arm.",
        ],
        "sources": ["chart06_quant_deltas.csv", "measurements.csv M084 / RC1-R26"],
        "table": {
            "columns": ["workload", "DQ6 baseline tok/s", "DQ8 variant tok/s",
                        "Δ %", "DQ6 accept %", "DQ8 accept %", "source"],
            "rows": [[w, by_workload[w]["baseline_tps"],
                      by_workload[w]["variant_tps"],
                      f"{pct_delta(float(by_workload[w]['variant_tps']), float(by_workload[w]['baseline_tps'])):+.2f}",
                      by_workload[w]["baseline_accept"],
                      by_workload[w]["variant_accept"],
                      by_workload[w]["source"]]
                     for w in WORKLOADS if w in by_workload],
        },
        "note": "Δ% = (DQ8 variant − DQ6 baseline) / |DQ6 baseline| × 100 "
                "(dashlib.pct_delta); negative = DQ8 slower. Rendered as a "
                "vbar because the hbar renderer does not support negative "
                "values.",
    }


# ---------- speculative decoding ----------

def spec_width(ctx):
    rows = sorted(ctx.cd("chart10a_spec_width.csv"),
                  key=lambda r: int(r["width"]))
    ticks = [r["width"] for r in rows]
    by_width = {int(r["width"]): r for r in rows}
    series = [{"name": w, "color_key": w,
               "values": [float(by_width[int(t)][w + "_tps"]) for t in ticks]}
              for w in WORKLOADS]
    w2, w8 = by_width[min(by_width)], by_width[max(by_width)]
    collapse = {w: pct_delta(float(w2[w + "_tps"]), float(w8[w + "_tps"]))
                for w in WORKLOADS}
    peaks = {}
    for w in WORKLOADS:
        best = max(by_width, key=lambda k: float(by_width[k][w + "_tps"]))
        peaks.setdefault(best, []).append(w)
    peak_text = "; ".join(
        f"{' and '.join(ws)} {'peaks' if len(ws) == 1 else 'peak'} at width {k}"
        for k, ws in sorted(peaks.items()))
    return {
        "id": "spec-width", "section": "spec-decoding", "fig": 10,
        "title": "Speculative-decode width vs throughput",
        "question": "How does draft width trade off against decode throughput "
                    "per workload?",
        "type": "vbar", "unit": "tok/s",
        "x": {"label": "spec width", "ticks": ticks},
        "y": {"label": "decode tok/s (2-run means)"},
        "series": series,
        "caveats": [
            f"Width-2 collapse vs width 8: conv {collapse['conv']:+.0f}%, "
            f"struct {collapse['struct']:+.0f}%, prose {collapse['prose']:+.0f}% "
            f"(study headline: −40% vs the width-8 anchor).",
            "The engine auto-tuner chose a GDN-mixer split at T=2 windows "
            "(~12.5 ms/window staging), a trap specific to width 2.",
            f"Spec width is NOT monotonic: {peak_text}.",
            "DEC4 FlashNext era; 400-token cold probes (prefill+decode mixed, "
            "not steady-state).",
        ],
        "sources": ["chart10a_spec_width.csv",
                    "measurements.csv DEC4-FLASHNEXT (RC1-R32)"],
        "table": {
            "columns": ["width", "conv tok/s", "struct tok/s", "prose tok/s",
                        "note", "source"],
            "rows": [[r["width"], r["conv_tps"], r["struct_tps"],
                      r["prose_tps"], r["note"], r["source"]] for r in rows],
        },
        "note": "2-run means derived from recorded raw runs; the source "
                "column records the raw per-run values behind each mean.",
    }


def spec_accept(ctx):
    rows = [r for r in ctx.cd("chart04_workload_context.csv")
            if r["workload"] == "struct"]
    contexts = sorted({int(r["context"]) for r in rows})
    by = {(r["drafter"], int(r["context"])): r for r in rows}
    series, ranges = [], {}
    for drafter, color_key in (("dflash2", "dflash"), ("mtp", "mtp")):
        accs = [float(by[(drafter, c)]["accept_pct"])
                for c in contexts if (drafter, c) in by]
        ranges[drafter] = (min(accs), max(accs))
        series.append({
            "name": drafter, "color_key": color_key, "dash": False,
            "points": [[i, float(by[(drafter, c)]["accept_pct"])]
                       for i, c in enumerate(contexts)
                       if (drafter, c) in by],
        })
    return {
        "id": "spec-accept", "section": "spec-decoding", "fig": 11,
        "title": "Draft acceptance by context: dflash2 vs MTP (struct)",
        "question": "How does draft acceptance hold across context depths for "
                    "the two drafters?",
        "type": "line", "unit": "%",
        "x": {"label": "context", "type": "categorical",
              "ticks": [_ctx_label(str(c)) for c in contexts]},
        "y": {"label": "draft acceptance %", "type": "linear"},
        "series": series,
        "caveats": [
            "Acceptance instrumentation is engine-reported, not externally "
            "validated.",
            f"struct acceptance across recorded contexts: dflash2 "
            f"{ranges['dflash2'][0]}–{ranges['dflash2'][1]}% vs mtp "
            f"{ranges['mtp'][0]}–{ranges['mtp'][1]}%.",
        ],
        "sources": ["chart04_workload_context.csv"],
        "interactions": {"legend": True},
        "table": {
            "columns": ["context", "drafter", "decode tok/s", "accept %",
                        "source"],
            "rows": [[r["context"], r["drafter"], r["decode_tps"],
                      r["accept_pct"], r["source"]]
                     for r in sorted(rows,
                                     key=lambda r: (int(r["context"]),
                                                    r["drafter"]))],
        },
        "note": "",
    }


def spec_speedup(ctx):
    rows = ctx.cd("chart03_spec_short.csv")
    plain = {r["workload"]: r for r in rows if r["drafter"].startswith("plain")}
    dflash = {r["workload"]: r for r in rows
              if r["drafter"].startswith("DFlash2")}
    items, speedups = [], {}
    for workload in WORKLOADS:
        if workload not in plain or workload not in dflash:
            continue
        speedup = (float(dflash[workload]["decode_tps"])
                   / float(plain[workload]["decode_tps"]))
        speedups[workload] = speedup
        sub = ""
        if dflash[workload]["accept_pct"]:
            sub = (f"DFlash2 accept {dflash[workload]['accept_pct']}%, draft "
                   f"len {dflash[workload]['draft_len']}")
        items.append({"label": workload, "value": round(speedup, 2),
                      "color_key": workload, "sub": sub})
    others = [speedups[w] for w in ("conv", "prose") if w in speedups]
    return {
        "id": "spec-speedup", "section": "spec-decoding", "fig": 12,
        "title": "Speculative-decode speedup vs plain (short)",
        "question": "What decode speedup does DFlash2 spec-8 deliver over the "
                    "plain baseline?",
        "type": "hbar", "unit": "x",
        "items": items,
        "caveats": [
            f"Workload-conditional ceiling: struct {speedups['struct']:.2f}x "
            f"is a highly-draftable fixture ceiling, not a general decode rate.",
            f"conv and prose land at {min(others):.1f}–{max(others):.1f}x.",
        ],
        "sources": ["chart03_spec_short.csv"],
        "table": {
            "columns": ["workload", "plain tok/s", "DFlash2 tok/s",
                        "speedup x", "DFlash2 accept %", "draft len",
                        "source"],
            "rows": [[w, plain[w]["decode_tps"], dflash[w]["decode_tps"],
                      f"{speedups[w]:.2f}", dflash[w]["accept_pct"] or "—",
                      dflash[w]["draft_len"] or "—", dflash[w]["source"]]
                     for w in WORKLOADS
                     if w in plain and w in dflash],
        },
        "note": "speedup = decode_tps(DFlash2 spec-8) / decode_tps(plain), "
                "per workload; plain rows record no acceptance.",
    }

#!/usr/bin/env python3
"""Power, telemetry-scope, and stream-throughput chart specs (Phase 6M).

Provenance routes (hard rule: chart values are not hardcoded; every
displayed number is read from a canonical CSV via ctx or derived by the
arithmetic stated in the spec note; caveat prose quotes recorded figures
with their evidence IDs):

- fc2-split (power-comparisons.csv): the 364.0/647.0 arm averages are the
  ``value`` field of the family=flashnext single/dual rows. The per-card
  split 473.7 (GPU0) / 173.3 (GPU1) is parsed with an explicit regex from
  the dual row's ``note`` field ("FlashNext dual (D) = 473.7 (GPU0) +
  173.3 (GPU1)"); the fallback route parses the M123 ``baseline`` field
  ("dual (D) GPU0+1: 473.7 + 173.3 W"). The re-verification arithmetic
  (473.70+173.26=646.96) is parsed from the M155 ``derivation`` field, with
  the single-row ``note`` as fallback. If no route yields the split
  numerically, the dual item renders as a single bar with the split quoted
  in ``sub`` (downgrade; reported in the hand-off).
- power-band (gpu-power.csv): sampled band min/max and configured limit are
  the value_min/value_max of the unit=W rows (ctx.bounds).
- telemetry-windows (telemetry-summaries.csv): gpu=0 rows are charted
  (window-avg and sampled max); gpu=1 controller-idle rows appear in the
  table only.
- perf-vs-watts: x from power-comparisons.csv ``value``; y — FC2 single
  parsed from its campaign-record ``note`` ("938.9 useful/h"), FC2 dual from
  the flashnext_dual_useful_per_hour measurement row, q4opt A/C from
  production-gate.csv useful_per_hour rows.
- j-per-token: the three energy_j_per_completion_token rows, chained by
  decreasing value (A -> C -> D per the CMP7-003 purpose). Config letters
  are parsed from each row's ``workload`` field; the M1526 intermediate
  carries no letter and is attributed to config C via its model+engine
  signature matching the CMP7-002 config-C TTFT row (M146: "config C
  (v0.7.1 + RadixArk NVFP4)"), consistent with the recorded chain
  "A -> C -> D".
- stream-throughput / class-reliability: table cards. REC8-007 rows carry
  recorded stream tags but no recoverable five-configuration naming (CAND
  has no REC8-007 row; the two same-tag windows share no naming field), and
  two distinct rows carry the 92.6 tool-class rate, so no single
  production-confirmation stream is traceable via recorded fields.
  Dispositions are stated in the spec notes.
"""

import re

from dashlib import fmt, pct_delta


def build(ctx):
    """Return the power/telemetry/stream chart specs for this module."""
    return [
        fc2_split(ctx),           # fig 1 — power
        power_band(ctx),          # fig 2 — power
        telemetry_windows(ctx),   # fig 3 — power
        perf_vs_watts(ctx),       # fig 4 — power
        stream_throughput(ctx),   # fig 5 — reliability
        j_per_token(ctx),         # fig 6 — power
        class_reliability(ctx),   # fig 7 — reliability
    ]


def _limit_w(ctx):
    """Configured GPU power limit (W) from gpu-power.csv; None if absent."""
    for r in ctx.cd("gpu-power.csv"):
        if r["unit"] == "W" and r["quantity"].startswith("configured"):
            lo, _ = ctx.bounds(r)
            return lo
    return None


def _tag(row):
    """Recorded stream tag from a limitations field, e.g. '(tag a-stream)'."""
    m = re.search(r"\(tag ([a-z0-9-]+)\)", row["limitations"])
    return m.group(1) if m else "—"


def _sampling_interval_s(ctx, rows=None):
    """Observed sampling interval string from the selected rows."""
    for r in (rows if rows is not None else ctx.telemetry):
        if r.get("sampling_interval_s"):
            return r["sampling_interval_s"]
    return None


def fc2_split(ctx):
    """FC2 FlashNext power split — single vs dual, GPU-telemetry scope."""
    rows = [r for r in ctx.cd("power-comparisons.csv")
            if r["family"] == "flashnext"]
    single = next(r for r in rows if r["config"] == "single")
    dual = next(r for r in rows if r["config"] == "dual")
    sv, dv = ctx.num(single), ctx.num(dual)
    limit = _limit_w(ctx)

    # Per-card split: primary route = dual-row note; fallback = M123 field.
    split = None
    m = re.search(r"=\s*([\d.]+)\s*\(GPU0\)\s*\+\s*([\d.]+)\s*\(GPU1\)",
                  dual["note"])
    if m:
        split = (float(m.group(1)), float(m.group(2)))
    else:
        m = re.search(r":\s*([\d.]+)\s*\+\s*([\d.]+)\s*W",
                      ctx.mid("M123")["baseline"])
        if m:
            split = (float(m.group(1)), float(m.group(2)))

    # Re-verification arithmetic: M155 derivation first, single-row note next.
    rev = None
    m = re.search(r"([\d.]+)\+([\d.]+)=([\d.]+)", ctx.mid("M155")["derivation"])
    if not m:
        m = re.search(r"([\d.]+)\+([\d.]+)=([\d.]+)", single["note"])
    if m:
        rev = (m.group(1), m.group(2), m.group(3))

    sub_single = f'window {single["window"]} · {single["method"]}'
    sub_dual = f'window {dual["window"]} · {dual["method"]}'
    if rev:
        sub_dual += f' · re-verified {rev[0]}+{rev[1]}={rev[2]} W'
    dual_item = {"label": "FlashNext dual (GPU0+1)", "value": dv,
                 "color_key": "neutral", "sub": sub_dual}
    if split:
        dual_item["segments"] = [
            {"value": split[0], "color_key": "gpu0"},
            {"value": split[1], "color_key": "gpu1"},
        ]
    else:
        dual_item["sub"] = (sub_dual +
                            " · per-card split not recoverable from CSV text")
    items = [{"label": "FlashNext single (GPU1)", "value": sv,
              "color_key": "fn", "sub": sub_single}, dual_item]

    # Note: documented arithmetic — power ratio and throughput ratio.
    sh = re.search(r"([\d.]+) useful/h", single["note"])
    dh = re.search(r"([\d.]+) useful/h", dual["note"])
    q = re.search(r"quotes ([\d.]+)x/([\d.]+)x", dual["note"])
    pr = dv / sv
    if sh and dh:
        tr = float(dh.group(1)) / float(sh.group(1))
        note = (f"dual draws ~{pr:.2f}x single power "
                f"({dual['value']}/{single['value']}={pr:.4f}) "
                f"for ~{tr:.2f}x throughput ({dh.group(1)}/{sh.group(1)})")
        if q:
            note += (f"; campaign record quotes {q.group(1)}x/"
                     f"{q.group(2)}x (truncation)")
    else:
        note = (f"dual draws ~{pr:.2f}x single power "
                f"({dual['value']}/{single['value']}={pr:.4f})")

    caveats = [
        "Every bar is GPU-telemetry scope (GPU1, or GPU0+1 combined for the "
        "dual arm) — never whole-system wall power.",
        "Do not use these figures for PSU sizing, circuit loading, or UPS "
        "capacity.",
    ]
    thresholds = ([{"value": limit,
                    "label": f"{fmt(limit)} W configured per-card LIMIT — "
                             "not consumption", "style": "limit"}]
                  if limit is not None else [])
    table = {
        "columns": ["family", "config", "avg W", "scope", "window", "method",
                    "note", "source"],
        "rows": [[r["family"], r["config"], r["value"], r["scope"],
                  r["window"], r["method"], r["note"], r["source"]]
                 for r in rows],
    }
    return {
        "id": "fc2-split", "section": "power", "fig": 1,
        "title": "FC2 FlashNext power split — single vs dual (GPU telemetry)",
        "question": "How much GPU power did the FlashNext single and dual "
                    "arms draw, and how does the dual arm split across cards?",
        "type": "hbar", "unit": "W",
        "items": items,
        "thresholds": thresholds,
        "caveats": caveats,
        "sources": ["NGC-007", "NGC-015", "power-comparisons.csv",
                    "measurements M123/M155 (split and re-verification)"],
        "interactions": {},
        "table": table,
        "note": note,
    }


def power_band(ctx):
    """Sampled GPU power band vs configured limit (single-GPU 1M decode)."""
    rows = [r for r in ctx.cd("gpu-power.csv") if r["unit"] == "W"]
    items = []
    band = None
    limit = None
    for r in rows:
        lo, hi = ctx.bounds(r)
        if r["quantity"].startswith("configured"):
            limit = lo
            items.append({"label": "Configured GPU power limit (per card)",
                          "value": lo,
                          "color_key": "limit",
                          "sub": f"{r['quantity']} — a LIMIT, never measured "
                                 f"consumption · {r['source']}"})
        else:
            band = (lo, hi)
            items.append({"label": "Sampled band, single-GPU 1M decode",
                          "value": None,
                          "min": lo, "max": hi, "color_key": "fc1",
                          "sub": f"{r['quantity']} · GPU-telemetry scope · "
                                 f"{r['source']}"})
    caveats = [
        "Sampled maxima are sampled peaks over ~1 s intervals, not "
        "instantaneous electrical peaks.",
    ]
    if band and limit is not None:
        caveats.append(
            f"The sampled band (max {fmt(band[1])} W) stays below the "
            f"configured {fmt(limit)} W limit during recorded heavy runs; "
            "sustained throttling is not evidenced.")
    caveats.append(
        "No clock/voltage fields exist in DEC5 telemetry (documented gap; "
        "DEC7/DEC8 retain SM-clock fields).")
    caveats.append(
        "GPU-telemetry scope only — never whole-system wall power; "
        "whole-system AC wall telemetry (2026-10-27 → 2026-12-17) is "
        "published in the Whole-system AC wall-power section.")
    table = {
        "columns": ["quantity", "min", "max", "unit", "scope note",
                    "source"],
        "rows": [[r["quantity"], r["value_min"], r["value_max"], r["unit"],
                  r["scope_note"], r["source"]] for r in rows],
    }
    return {
        "id": "power-band", "section": "power", "fig": 2,
        "title": "Sampled GPU power band vs configured limit — single-GPU "
                 "1M decode",
        "question": "How much GPU power was sampled during single-GPU 1M "
                    "decode runs, and how does the band sit under the "
                    "configured limit?",
        "type": "hbar", "unit": "W",
        "items": items,
        "caveats": caveats,
        "sources": ["RC1-S07", "gpu-power.csv"],
        "interactions": {},
        "table": table,
    }


def telemetry_windows(ctx):
    """DEC7 telemetry windows — GPU0 window-avg vs sampled max (W)."""
    tel7 = [r for r in ctx.telemetry
            if r["campaign"] == "DEC7-ENGINE-PACK"]
    g0 = [r for r in tel7 if r["gpu"] == "0"]
    g1 = [r for r in tel7 if r["gpu"] == "1"]
    ticks = []
    for r in g0:
        m = re.search(r"config (\S+)", r["window_label"])
        ticks.append(m.group(1) if m else r["telemetry_id"])
    series = [
        {"name": "window-avg W", "color_key": "base",
         "values": [float(r["avg_w"]) for r in g0]},
        {"name": "sampled max W", "color_key": "cand",
         "values": [float(r["max_w"]) for r in g0]},
    ]
    limit = _limit_w(ctx)
    caveats = [
        "GPU-telemetry scope on every bar — never whole-system wall power.",
    ]
    if limit is not None and g0:
        above = [r for r in g0 if float(r["max_w"]) > limit]
        if above:
            lo_r = min(above, key=lambda r: float(r["max_w"]))
            hi_r = max(above, key=lambda r: float(r["max_w"]))
            caveats.append(
                f"Sampled maxima above the {fmt(limit)} W configured limit "
                f"({lo_r['max_w']}–{hi_r['max_w']} W across {len(above)} of "
                f"{len(g0)} windows) sit a few watts above nominal and are "
                "flagged unresolved, not reconciled.")
    if g1:
        lo_r = min(g1, key=lambda r: float(r["avg_w"]))
        hi_r = max(g1, key=lambda r: float(r["avg_w"]))
        caveats.append(
            f"GPU1 controller-idle rows (avg {lo_r['avg_w']}–{hi_r['avg_w']} "
            "W) are a distinct scope and appear in the table only.")
    si = _sampling_interval_s(ctx, tel7)
    if si:
        caveats.append(
            f"Observed sampling interval is {si} s — the '1 Hz' label in "
            "DEC7 records was the configured interval, not the observed one "
            "(correction C33).")
    table = {
        "columns": ["telemetry id", "gpu", "window label", "samples",
                    "sampling interval s", "avg W", "max W", "temp max C",
                    "verification"],
        "rows": [[r["telemetry_id"], r["gpu"], r["window_label"],
                  r["samples"], r["sampling_interval_s"],
                  r["avg_w"] or "—", r["max_w"] or "—",
                  r["temp_max_c"] or "—", r["verification_class"]]
                 for r in tel7],
    }
    return {
        "id": "telemetry-windows", "section": "power", "fig": 3,
        "title": "DEC7 telemetry windows — GPU0 window-avg vs sampled max",
        "question": "How much GPU0 power did each DEC7 configuration window "
                    "draw, and how did sampled maxima compare with the "
                    "configured limit?",
        "type": "vbar", "unit": "W",
        "x": {"label": "DEC7 configuration window (GPU0)", "ticks": ticks},
        "y": {"label": "GPU0 power (W)"},
        "series": series,
        "caveats": caveats,
        "sources": ["RECT-001", "telemetry-summaries.csv"],
        "interactions": {},
        "table": table,
    }


def perf_vs_watts(ctx):
    """Defined-metric records — average GPU watts vs useful tasks/hour."""
    pc = ctx.cd("power-comparisons.csv")
    fn_single = next(r for r in pc if r["family"] == "flashnext"
                     and r["config"] == "single")
    fn_dual = next(r for r in pc if r["family"] == "flashnext"
                   and r["config"] == "dual")
    q4a = next(r for r in pc if r["family"] == "q4opt"
               and r["config"] == "prod_baseline")
    q4c = next(r for r in pc if r["family"] == "q4opt"
               and r["config"] == "v073_nvfp4")
    gate = [r for r in ctx.cd("production-gate.csv")
            if r["panel"] == "useful_per_hour"]
    gA = next(r for r in gate if r["config"] == "A")
    gC = next(r for r in gate if r["config"] == "C")

    # y values: FC2 single parsed from its campaign-record note; FC2 dual
    # from the flashnext_dual_useful_per_hour measurement row.
    sh = re.search(r"([\d.]+) useful/h", fn_single["note"])
    dual_rows = ctx.mrows(metric="flashnext_dual_useful_per_hour")
    dh = dual_rows[0]["value"] if dual_rows else None
    if dh is None:
        m = re.search(r"([\d.]+) useful/h", fn_dual["note"])
        dh = m.group(1) if m else None

    records = []
    if sh:
        records.append(("FC2 single", fn_single["value"], sh.group(1), "fn",
                        "power-comparisons.csv (campaign-record-quoted W)",
                        "power-comparisons.csv note"))
    if dh:
        records.append(("FC2 dual", fn_dual["value"], dh, "fn",
                        "power-comparisons.csv",
                        "measurements flashnext_dual_useful_per_hour"))
    records.append(("q4opt A", q4a["value"], gA["value"], "q4opt",
                    "power-comparisons.csv", "production-gate.csv (NGC-008)"))
    records.append(("q4opt C", q4c["value"], gC["value"], "q4opt",
                    "power-comparisons.csv", "production-gate.csv (NGC-008)"))
    points = [{"x": float(x), "y": float(y), "label": label,
               "color_key": color}
              for label, x, y, color, _, _ in records]
    table = {
        "columns": ["record", "avg GPU W", "useful tasks/h", "W source",
                    "throughput source"],
        "rows": [[label, x, y, wsrc, tsrc]
                 for label, x, y, _, wsrc, tsrc in records],
    }
    note = ("x: power-comparisons.csv value (GPU-telemetry averages). "
            "y: FC2 single — parsed from its campaign-record note; FC2 dual "
            "— flashnext_dual_useful_per_hour measurement; q4opt A/C — "
            f"production-gate.csv ({gA['value']} / {gC['value']} useful/h). "
            "Four defined-metric records; no ratio or benchmark is implied "
            "(power-and-efficiency.md §3).")
    caveats = [
        "Four defined-metric records only — no trend, fit, or ratio between "
        "points is supported by this chart.",
        "Within-family reading only: FC2 and q4opt points are never ranked "
        "against one another.",
        "A reliable perf-per-watt benchmark suite does not exist; the absence "
        "is documented (power-and-efficiency.md §3: no idle-power denominator, "
        "no whole-system numerator, no per-configuration attribution).",
        "GPU-telemetry scope on every point — never whole-system wall power.",
    ]
    return {
        "id": "perf-vs-watts", "section": "power", "fig": 4,
        "title": "Defined-metric records — average GPU watts vs useful "
                 "tasks/hour",
        "question": "How do average GPU watts relate to useful throughput "
                    "across the four defined-metric records?",
        "type": "scatter", "unit": "useful/h",
        "x": {"label": "average GPU watts (GPU telemetry)"},
        "y": {"label": "useful tasks/hour"},
        "points": points,
        "caveats": caveats,
        "sources": ["NGC-015", "NGC-007", "NGC-026", "NGC-008",
                    "power-comparisons.csv", "production-gate.csv"],
        "interactions": {},
        "table": table,
        "note": note,
    }


def stream_throughput(ctx):
    """DEC8 mixed-tool stream windows — recorded absolutes (table card)."""
    rows = [r for r in ctx.mrows(evidence_id="REC8-007")
            if r["metric"] in ("useful_tasks_per_hour",
                               "raw_tasks_per_hour")]
    gate = [r for r in ctx.cd("production-gate.csv")
            if r["panel"] == "useful_per_hour"]
    cand = next((r for r in gate if r["config"] == "CAND"), None)
    ev = ctx.ev("REC8-007")
    span_m = re.search(r"(\d+-\d+s) mixed-tool windows",
                       ev.get("limitations", ""))
    span = span_m.group(1) if span_m else "mixed-tool"
    table = {
        "columns": ["measurement", "stream tag (recorded)", "concurrency",
                    "gpu config", "gpu scope", "metric", "value", "unit",
                    "evidence", "recorded limitations"],
        "rows": [[r["measurement_id"], _tag(r), r["concurrency"],
                  r["gpu_config"] or "—", r["gpu_scope"] or "—", r["metric"],
                  r["value"], r["unit"], r["evidence_id"],
                  r["limitations"][:160]] for r in rows],
    }
    cand_txt = (f"CAND ({cand['value']} useful/h in production-gate.csv) "
                "has no REC8-007 row" if cand
                else "CAND has no REC8-007 row")
    note = ("Table card disposition: a configuration-axis vbar would require "
            "naming configurations the rows do not carry. REC8-007 attributes "
            "rows only via recorded fields — the limitations stream tag "
            "(a/b/c/d), concurrency, gpu_config, and gpu_scope — and no "
            f"recorded field names five configurations: {cand_txt}, and the "
            "c/d-stream rows carrying FC2 strict batch-identity failure flags "
            "are recorded as exploratory (NGC-016). The table lists every "
            "row with its recorded fields.")
    caveats = [
        f"The {span} mixed-tool windows are a production acceptance gate, "
        "not sustained capacity.",
        "Useful and raw task counting differ; the two metrics are never "
        "interchanged.",
    ]
    return {
        "id": "stream-throughput", "section": "reliability", "fig": 5,
        "title": "DEC8 mixed-tool stream windows — recorded absolutes "
                 "(table)",
        "question": "What did the DEC8 mixed-tool stream windows produce, "
                    "and can the rows be attributed to named configurations?",
        "type": "table", "unit": "",
        "caveats": caveats,
        "sources": ["REC8-007", "production-gate.csv",
                    f"measurements {rows[0]['measurement_id']}"
                    f"–{rows[-1]['measurement_id']}"],
        "table": table,
        "note": note,
    }


def j_per_token(ctx):
    """Energy per completion token — recorded 1M-context chain (J/token)."""
    rows = ctx.mrows(metric="energy_j_per_completion_token")
    rows.sort(key=lambda r: -ctx.num(r))  # chain A -> C -> D: decreasing

    def letter(row):
        m = re.search(r"config ([A-Z])", row["workload"])
        if m:
            return m.group(1)
        # No letter in workload: attribute via model+engine signature against
        # CMP7-002 rows whose workload records a config letter.
        for ref in ctx.mrows(evidence_id="CMP7-002"):
            m2 = re.search(r"config ([A-Z])", ref["workload"])
            if (m2 and ref["engine_version"] == row["engine_version"]
                    and ref["model"] in row["model"]):
                return m2.group(1)
        return None

    colors = {"A": "base", "C": "cand", "D": "neutral"}
    items = []
    for r in rows:
        L = letter(r)
        items.append({"label": f"config {L}" if L
                        else "recorded chain intermediate",
                      "value": ctx.num(r),
                      "color_key": colors.get(L, "neutral"),
                      "sub": f'{r["sample_count"]} · '
                             f'{r["verification_class"]}'})

    a_row = next((r for r in rows if letter(r) == "A"), rows[0])
    d_row = next((r for r in rows if letter(r) == "D"), rows[-1])
    mid_row = next((r for r in rows if letter(r) == "C"), rows[1])
    def_m = re.search(r"metric verbatim: '([^']+)'", a_row["limitations"])
    definition = def_m.group(1) if def_m else None
    purpose = ctx.ev("CMP7-003").get("purpose", "")
    note_parts = ["Items ordered by the recorded chain A -> C -> D "
                  "(decreasing J/token)."]
    if definition:
        note_parts.append(
            f"Recorded metric definition: '{definition}' "
            f"({a_row['measurement_id']} limitations verbatim).")
    if purpose:
        note_parts.append(f"CMP7-003 purpose: '{purpose}'.")
    note_parts.append(
        "Numerator = window-avg GPU0 power x full request wall "
        "(prefill+decode); denominator = completion_tokens (generated only); "
        "1M-context cells; GPU-telemetry scope. Config-C attribution for the "
        "intermediate: its model+engine signature matches the CMP7-002 "
        "config-C TTFT row (M146), consistent with the recorded chain.")
    note = " ".join(note_parts)

    caveats = []
    delta = pct_delta(ctx.num(d_row), ctx.num(a_row))
    caveats.append(
        f"Prefill-dominated 1M window — the {delta:+.1f}% A→D chain must NOT "
        "be read as decode energy efficiency; it primarily reflects D's "
        "faster 1M prefill (recorded).")
    corr_m = re.search(r"corroborates within \+/-([\d.]+)%",
                       mid_row["limitations"])
    if corr_m:
        caveats.append(
            f"The intermediate {mid_row['value']} J/token is a "
            "historically-documented campaign record: computation script not "
            f"retained; a 2026-12-15 reconstruction corroborates within "
            f"±{corr_m.group(1)}% (recorded limitations).")
    else:
        caveats.append(
            f"The intermediate {mid_row['value']} J/token is a "
            "historically-documented campaign record (computation script not "
            "retained).")
    si = _sampling_interval_s(ctx)
    if si:
        caveats.append(
            f"Observed sampling interval {si} s — the '1 Hz' source-method "
            "label was the configured interval, not the observed one "
            "(correction C33).")
    cell_m = re.search(r"per-cell ([\d.]+)-([\d.]+) J/tok",
                       a_row["limitations"])
    if cell_m:
        caveats.append(
            f"Generation-length dependent: per-cell {cell_m.group(1)}"
            f"–{cell_m.group(2)} J/token (recorded).")
    caveats.append(
        "GPU-telemetry scope (GPU0) — never whole-system wall power.")

    table = {
        "columns": ["config", "J/token", "cells", "verification", "engine",
                    "model", "measurement"],
        "rows": [[f"config {letter(r)}" if letter(r)
                  else "recorded chain intermediate", r["value"],
                  r["sample_count"], r["verification_class"],
                  r["engine_version"], r["model"], r["measurement_id"]]
                 for r in rows],
    }
    return {
        "id": "j-per-token", "section": "power", "fig": 6,
        "title": "Energy per completion token — recorded 1M-context chain "
                 "(J/token)",
        "question": "How many joules per completion token did the recorded "
                    "1M-context chain produce across engine configurations?",
        "type": "hbar", "unit": "J/token",
        "items": items,
        "caveats": caveats,
        "sources": ["CMP7-003", "REC7-004",
                    "CMP7-002 (config attribution)",
                    "measurements " + ", ".join(r["measurement_id"]
                                                for r in rows)],
        "interactions": {},
        "table": table,
        "note": note,
    }


def class_reliability(ctx):
    """Stream-window class reliability — recorded rows (table card)."""
    cls = {"pass_rate_tool": "tool", "pass_rate_obj": "obj",
           "pass_rate_code": "code", "pass_rate_long": "long"}
    rows = [r for r in ctx.measurements if r["metric"] in cls]
    gate_rows = [r for r in ctx.cd("production-gate.csv")
                 if r["panel"] == "gate"]
    c_tool = next((r for r in gate_rows if r["config"] == "C_tool"), None)
    floor = gate_score = fail_s = pass_s = None
    if c_tool:
        m = re.search(r"below the ([\d.]+) tool-class hold-band floor",
                      c_tool["note"])
        floor = m.group(1) if m else None
        gate_score = c_tool["value"]
        m = re.search(r"median ([\d.]+) s vs pass ([\d.]+) s",
                      c_tool["note"])
        if m:
            fail_s, pass_s = m.group(1), m.group(2)
    # Rows tying at the hold-band figure (score x 100 = percent rate).
    ties = []
    if floor is not None:
        target = float(floor) * 100.0
        ties = [r for r in rows if r["metric"] == "pass_rate_tool"
                and abs(float(r["value"]) - target) < 0.05]
    caveats = []
    if floor:
        caveats.append(
            f"The {floor} tool-class figure is a hold-band floor criterion "
            "for the tool class only.")
    caveats.append("The overall task-accuracy score carries no floor.")
    if fail_s and pass_s:
        caveats.append(
            f"Gate failures were deterministic refusals, not latency: "
            f"failure median {fail_s} s vs pass {pass_s} s.")
    if len(ties) > 1:
        tie_ids = ", ".join(r["measurement_id"] for r in ties)
        caveats.append(
            f"{len(ties)} recorded rows carry the {ties[0]['value']}% "
            f"tool-class rate ({tie_ids}); the production-confirmation "
            "stream is not uniquely identifiable from recorded fields.")
    elif gate_score:
        caveats.append(
            f"No stream row carries the gate evaluation's {gate_score} tool "
            "score; stream attribution for the gate is not recoverable.")
    table = {
        "columns": ["measurement", "class", "stream tag (recorded)",
                    "concurrency", "value (%)", "evidence",
                    "recorded limitations"],
        "rows": [[r["measurement_id"], cls[r["metric"]], _tag(r),
                  r["concurrency"], r["value"], r["evidence_id"],
                  r["limitations"][:120]] for r in rows],
    }
    note_parts = ["Table card disposition: a per-class hbar would require "
                  "naming a single production-confirmation stream, which "
                  "recorded fields do not support"]
    if len(ties) > 1:
        note_parts.append(
            f" — the {ties[0]['value']}% hold-band figure is carried by "
            f"{len(ties)} distinct rows")
    if gate_score:
        note_parts.append(
            f", and no stream row carries the gate evaluation's "
            f"{gate_score} tool score")
    note_parts.append(
        ". Every row is listed with its evidence id and recorded "
        "limitations.")
    return {
        "id": "class-reliability", "section": "reliability", "fig": 7,
        "title": "Stream-window class reliability — recorded rows (table)",
        "question": "What class-level reliability was recorded for each "
                    "DEC8 stream window?",
        "type": "table", "unit": "",
        "caveats": caveats,
        "sources": ["REC8-007", "REC8-008", "production-gate.csv",
                    f"measurements {rows[0]['measurement_id']}"
                    f"–{rows[-1]['measurement_id']}"],
        "table": table,
        "note": "".join(note_parts),
    }

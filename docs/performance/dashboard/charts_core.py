#!/usr/bin/env python3
"""Exemplar chart module (Phase 6M dashboard).

Four reference implementations of the chart-spec contract that every
chart module follows. Chart values are read from the canonical CSVs via
the Ctx predicates; caveat prose quotes recorded figures with their
evidence IDs (editorial summaries, labelled as such).
"""

from dashlib import fmt, pct_delta


ROLE_LABEL = {
    "A": "production baseline (A)",
    "B": "engine-only delta (B)",
    "C": "candidate C — fastest",
    "D": "MXFP8 arm (D)",
    "CAND": "updated RadixArk arm",
}
DEPTHS = ["short", "32768", "250000", "500000", "1000000"]
DEPTH_LABELS = ["short", "32K", "250K", "500K", "1M"]


def build(ctx):
    specs = []
    specs.append(decode_context(ctx))
    specs.append(power_averages(ctx))
    specs.append(gate_useful_per_hour(ctx))
    specs.append(gate_scores(ctx))
    return specs


def decode_context(ctx):
    """V01 — decode throughput vs context, single vs dual expert split."""
    rows = ctx.cd("chart01_decode_context.csv")
    by = {(r["depth"], r["config"]): r for r in rows}
    series = []
    for wl, key in (("conv", "conv"), ("struct", "struct"), ("prose", "prose")):
        col = wl + "_tps"
        series.append({
            "name": f"single-GPU · {wl}", "color_key": key, "dash": False,
            "points": [[i, float(by[(d, "single-int8")][col])]
                       for i, d in enumerate(DEPTHS)],
        })
        series.append({
            "name": f"dual-GPU · {wl}", "color_key": key, "dash": True,
            "points": [[i, float(by[(d, "dual-int8")][col])]
                       for i, d in enumerate(DEPTHS)],
        })
    table = {
        "columns": ["depth", "config", "conv tok/s", "struct tok/s",
                    "prose tok/s", "source"],
        "rows": [[r["depth"], r["config"], r["conv_tps"], r["struct_tps"],
                  r["prose_tps"], r["source"]] for r in rows],
    }
    return {
        "id": "decode-context", "section": "gpu-scaling", "fig": 1,
        "title": "Decode throughput vs context depth — single vs dual GPU",
        "question": "What does splitting one model across both GPUs cost at matched depths?",
        "type": "line", "unit": "tok/s",
        "x": {"label": "context depth (fixture)", "type": "categorical",
              "ticks": DEPTH_LABELS},
        "y": {"label": "decode tok/s", "type": "linear"},
        "series": series,
        "caveats": [
            "Placement-policy confound: GPU count and expert placement moved together; not a clean GPU-count experiment.",
            "Expert splitting is NOT tensor parallelism; no tensor-parallel measurements exist on this platform.",
            "Dual-GPU decode trails single at every matched depth below 1M on this ladder; at 1M the families are near parity (struct favors dual, 601 vs 543 tok/s).",
            "0.6.2-era Qwen4 campaign; opaque fixture workloads; single night, single boot window.",
            "The lines plot the int8-KV arms (single/dual); the recorded dual-fp16 arm rows (five, including the documented expert-cache-collapse history) are retained in the underlying table.",
        ],
        "sources": ["RC1-R01…R12", "chart01_decode_context.csv"],
        "interactions": {"legend": True},
        "table": table,
    }


def power_averages(ctx):
    """V25 — six canonical DEC8 campaign-average GPU watts (watts first)."""
    rows = ctx.cd("power-comparisons.csv")
    fam = {"flashnext": "fn", "fc1": "fc1", "q4opt": "q4opt"}
    label = {"flashnext": "FlashNext", "fc1": "FC1 stream", "q4opt": "q4opt"}
    cfg = {"single": "single (GPU1)", "dual": "dual (GPU0+1)",
           "nvfp4": "NVFP4 (A)", "mxfp8": "MXFP8 (B)",
           "prod_baseline": "prod baseline (A)", "v073_nvfp4": "v0.7.3 (C)"}
    items = []
    for r in rows:
        items.append({
            "label": f'{label[r["family"]]} · {cfg[r["config"]]}',
            "value": float(r["value"]), "color_key": fam[r["family"]],
            "sub": f'{r["scope"]} · {r["window"]} · {r["source"]}',
        })
    table = {
        "columns": ["family", "config", "avg W", "scope", "window", "method",
                    "source"],
        "rows": [[r["family"], r["config"], r["value"], r["scope"],
                  r["window"], r["method"], r["source"]] for r in rows],
    }
    return {
        "id": "power-averages", "section": "power", "fig": 2,
        "title": "Measured GPU power — DEC8 campaign averages (watts)",
        "question": "How much GPU power did the tested configurations draw?",
        "type": "hbar", "unit": "W",
        "items": items,
        "thresholds": [{"value": 600, "label": "600 W configured per-card LIMIT — not consumption",
                        "style": "limit"}],
        "caveats": [
            "GPU-telemetry scope on every bar (GPU1, or GPU0+1 for the dual arm) — never whole-system wall power.",
            "Families differ in model, engine, window and method: grouped for comparison, never ranked against one another.",
            "The dual-arm averages were re-verified from shipped 1-Hz telemetry (473.70 + 173.26 = 646.96 W); the single-arm 364 W is a campaign-record figure (its telemetry was lost).",
            "Do not use these figures for PSU sizing, circuit loading, or UPS capacity.",
        ],
        "sources": ["NGC-007", "NGC-014", "NGC-015", "NGC-026",
                    "power-comparisons.csv"],
        "interactions": {},
        "table": table,
    }


def gate_useful_per_hour(ctx):
    """V32 — useful tasks/hour by configuration at the production gate."""
    rows = [r for r in ctx.cd("production-gate.csv")
            if r["panel"] == "useful_per_hour"]
    color = {"A": "base", "C": "cand"}
    items = []
    for r in rows:
        items.append({
            "label": ROLE_LABEL[r["config"]], "value": float(r["value"]),
            "color_key": color.get(r["config"], "neutral"),
            "sub": r["note"],
        })
    table = {
        "columns": ["config", "useful tasks/h", "source"],
        "rows": [[r["config"], r["value"], r["source"]] for r in rows],
    }
    return {
        "id": "gate-useful-per-hour", "section": "reliability", "fig": 3,
        "title": "Production gate — useful tasks per hour by configuration",
        "question": "Which configuration produced the most useful work — and what happened to the fastest one?",
        "type": "hbar", "unit": "useful/h",
        "items": items,
        "caveats": [
            "Candidate C measured +10% useful tasks/hour (3,089.2 vs 2,810.0 for baseline A) and was REJECTED at the gate on reliability (next figure).",
            "900-second mixed-tool stream, concurrency 4, fixed seed; a small acceptance suite is a production gate, not proof of general reliability.",
            "Production kept the conservative configuration and re-verified acceptance 14/14, twice.",
        ],
        "sources": ["NGC-008", "production-gate.csv"],
        "interactions": {},
        "table": table,
    }


def gate_scores(ctx):
    """V33 — reliability scores against the 0.95 acceptance gate."""
    rows = [r for r in ctx.cd("production-gate.csv") if r["panel"] == "gate"]
    items = []
    for r in rows:
        items.append({
            "label": {"C_tool": "C tool-class reliability (190/228)",
                      "C_overall": "C overall task accuracy (798/855)"}[r["config"]],
            "value": float(r["value"]), "color_key": "cand",
            "sub": r["note"],
        })
    table = {
        "columns": ["score", "value", "threshold", "source"],
        "rows": [[r["config"], r["value"], r["threshold"], r["source"]]
                 for r in rows],
    }
    return {
        "id": "gate-scores", "section": "reliability", "fig": 4,
        "title": "Reliability scores vs the 0.95 acceptance gate",
        "question": "Why was the fastest configuration rejected?",
        "type": "hbar", "unit": "score",
        "items": items,
        "thresholds": [
            {"value": 0.95, "label": "0.95 acceptance requirement",
             "style": "threshold"},
            {"value": 0.926, "label": "0.926 tool-class hold-band floor (tool-class criterion only)",
             "style": "floor"},
        ],
        "x_max": 1.0,
        "caveats": [
            "C tool-class 0.833 (190/228) is a decisive FAIL: below both the 0.95 gate and the 0.926 tool-class floor.",
            "Overall 0.9333 (798/855) is below the same 0.95 task-accuracy gate; the 0.926 floor does not apply to the overall score.",
            "Failures were deterministic “no tools available” refusals, not latency (failure median 473.3 s vs pass 477.2 s).",
            "Candidates that failed to reach the same evaluation stage are not misclassified here; the gate population is the evaluated set.",
        ],
        "sources": ["NGC-009", "production-gate.csv"],
        "interactions": {},
        "table": table,
    }
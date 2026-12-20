#!/usr/bin/env python3
"""Recent-campaigns chart module (v0.8.0 → v0.10.0 era, 2026-12-20).

Covers the three campaigns integrated into the canonical dataset on
2026-12-20: the Basalt v0.8.0 single-GPU era (engine delta, pack
matrix, gates, isolation negatives), the DFlash2 domain-adaptation /
model-soup / v0.10.0 verification campaign, and the Muse Glimmer vs
Qwen4 comparison. Every series value is read from the canonical
measurements.csv rows at generation time; caveat prose quotes recorded
figures with their evidence IDs (editorial summaries, labelled as
such). Era-disjointness holds: these eras are never spliced with
DEC-era figures, and no figure averages different workloads.
"""

from dashlib import fmt

RECENT = ("V080-SINGLE-GPU", "DF2-DOMAIN-ADAPT", "MGG-VS-QWEN4")

ERA_LABEL = {
    "V080-SINGLE-GPU": "v0.8.0 era",
    "DF2-DOMAIN-ADAPT": "DFlash2 / v0.10.0 era",
    "MGG-VS-QWEN4": "Muse-vs-Qwen4 era",
}


def build(ctx):
    return [pack_matrix(ctx), engine_delta(ctx), mgg_concurrency(ctx),
            mgg_niah(ctx), soup_pareto(ctx), v010_prose_stack(ctx),
            recent_reliability(ctx)]


def _mrows(ctx, **pred):
    return ctx.mrows(**pred)


def _by(row, *fields):
    return tuple((row.get(f) or "").strip() for f in fields)


def pack_matrix(ctx):
    """Struct fixture decode across the four packs × two drafters."""
    rows = _mrows(ctx, experiment_id="V080-MATRIX",
                  metric="decode_tps_struct")
    acc = {(r["model_variant"], r["spec_method"]): r
           for r in _mrows(ctx, experiment_id="V080-MATRIX",
                           metric="accept_pct_struct")}
    dlen = {(r["model_variant"], r["spec_method"]): r
            for r in _mrows(ctx, experiment_id="V080-MATRIX",
                            metric="draft_len_struct")}
    items = []
    table_rows = []
    for r in sorted(rows, key=lambda r: (r["model_variant"],
                                         r["spec_method"])):
        key = _by(r, "model_variant", "spec_method")
        color = "official" if r["model_variant"].startswith("official") \
            else "radixark"
        a = acc.get(key)
        d = dlen.get(key)
        sub = (f"acceptance {a['value']}% · draft length "
               f"{d['value']}" if a and d else "")
        items.append({
            "label": f'{r["model_variant"]} · {r["spec_method"]}',
            "value": float(r["value"]), "color_key": color, "sub": sub,
        })
        table_rows.append([r["model_variant"], r["spec_method"],
                           r["value"], a["value"] if a else "—",
                           d["value"] if d else "—", r["evidence_id"]])
    return {
        "id": "v080-pack-matrix", "section": "recent-campaigns", "fig": 1,
        "title": "Basalt v0.8.0 four-pack × two-drafter matrix — struct "
                 "fixture decode (tok/s)",
        "question": "How do the four Qwen4-35B-A3B NVFP4-family packs "
                    "compare on structured decode at a fixed engine "
                    "version and flags?",
        "type": "hbar", "unit": "tok/s",
        "items": items,
        "caveats": [
            "Single GPU (RTX 5090, GPU 1); single run per cell (seed 42); "
            "engine-only comparisons at fixed pack and drafter.",
            "The official pack's prefill/decode advantage carries a "
            "measured P3 tool-gate regression (6/7 probe) — throughput "
            "alone does not promote a pack (decision record 005; "
            "V80-003).",
            "Packs are NOT interchangeable where material differences "
            "exist (calibration variant, layout, drafter storage form); "
            "the re-conversion and section-transplant results are in "
            "V80-004/V80-005.",
            "Acceptance is engine-reported, not externally validated.",
        ],
        "sources": ["V80-001", "V80-003", "measurements.csv "
                    "(V080-MATRIX)"],
        "interactions": {},
        "table": {
            "columns": ["pack", "drafter", "struct tok/s", "acceptance %",
                        "draft length", "evidence"],
            "rows": table_rows,
        },
    }


def engine_delta(ctx):
    """Engine-only delta v0.7.1 → v0.8.0 at the fixed RadixArk pack."""
    rows = _mrows(ctx, experiment_id="V080-MATRIX",
                  metric="decode_tps_delta_vs_v071_pct")
    import re as _re
    series = {}
    table_rows = []
    for r in rows:
        m = _re.search(r"\((\w+) fixture, (\w+) drafter\)", r["workload"])
        if not m:
            continue
        fx, drafter = m.group(1), m.group(2)
        series.setdefault(drafter, {})[fx] = float(r["value"])
        table_rows.append([drafter, fx, r["value"],
                           r["derivation"][:60], r["evidence_id"]])
    order = ["conv", "struct", "prose"]
    s = []
    for drafter, color in (("dflash2", "dflash"), ("mtp", "mtp")):
        vals = series.get(drafter, {})
        s.append({"name": f"v0.8.0 vs v0.7.1 · {drafter}",
                  "color_key": color,
                  "values": [vals.get(fx) for fx in order]})
    return {
        "id": "v080-engine-delta", "section": "recent-campaigns", "fig": 2,
        "title": "Engine-only decode delta v0.7.1 → v0.8.0 "
                 "(RadixArk NVFP4, fixed drafter)",
        "question": "What did the engine alone change at a fixed pack and "
                    "drafter?",
        "type": "vbar", "unit": "%",
        "x": {"label": "fixture", "ticks": order},
        "y": {"label": "decode delta % (positive = v0.8.0 faster)"},
        "series": s,
        "caveats": [
            "Single-run deltas at the RadixArk NVFP4 pack with identical "
            "hardware and flags; the v0.7.1 rows are same-campaign "
            "controls, not DEC-era figures.",
            "Peak VRAM also improved (−2,788 MiB DFlash2 / −2,064 MiB "
            "MTP, recorded as delta rows in the dataset).",
            "Prefill moved in both directions at deeper prompts "
            "(−0.2% to −4.9% at 32K–128K in the matrix); the delta "
            "chart shows decode only.",
        ],
        "sources": ["V80-001", "measurements.csv (V080-MATRIX deltas)"],
        "interactions": {"legend": True},
        "table": {
            "columns": ["drafter", "fixture", "delta %", "derivation",
                        "evidence"],
            "rows": table_rows,
        },
    }


def mgg_concurrency(ctx):
    """Muse vs Qwen4 aggregate throughput by offered concurrency."""
    rows = _mrows(ctx, experiment_id="MGG-CONCURRENCY",
                  metric="aggregate_tps")
    wall = {(r["model_family"], r["concurrency"]): r
            for r in _mrows(ctx, experiment_id="MGG-CONCURRENCY",
                            metric="wall_s")}
    ticks = ["1", "4", "8", "16", "32", "64"]
    by_model = {}
    for r in rows:
        by_model.setdefault(r["model_family"], {})[r["concurrency"]] = r
    series = []
    table_rows = []
    for fam, color in (("Muse-Glimmer-1.5-30B", "muse"),
                       ("Qwen4-35B-A3B", "qwen4")):
        cells = by_model.get(fam, {})
        points = []
        for i, t in enumerate(ticks):
            r = cells.get(t)
            if r is None:
                continue  # missing measurements stay missing — never zero
            points.append([i, float(r["value"])])
        series.append({"name": fam, "color_key": color, "dash": False,
                       "points": points})
    for r in sorted(rows, key=lambda r: (r["model_family"],
                                         int(r["concurrency"]))):
        w = wall.get((r["model_family"], r["concurrency"]))
        table_rows.append([r["model_family"], r["concurrency"],
                           r["value"], w["value"] if w else "—",
                           r["max_running_requests"], r["evidence_id"]])
    return {
        "id": "mgg-concurrency", "section": "recent-campaigns", "fig": 3,
        "title": "Aggregate decode throughput vs offered concurrency — "
                 "Muse Glimmer 1.5 30B vs Qwen4-35B-A3B soup_a050 "
                 "(tok/s)",
        "question": "How does each model scale with offered concurrency — "
                    "and what was actually tested for each?",
        "type": "line", "unit": "tok/s",
        "x": {"label": "offered concurrency (requests)", "type":
              "categorical", "ticks": ticks},
        "y": {"label": "aggregate tok/s (max_tokens=192 per request)"},
        "series": series,
        "caveats": [
            "Matched levels exist ONLY at c=1 and c=4 (Qwen4 ahead at "
            "both: 674.0 vs 284.7 and 1,476.4 vs 559.1 agg tok/s). "
            "Qwen4 was configured --max-running 4 — a CONFIGURED server "
            "limit, not an architectural ceiling; levels 8/16/32/64 "
            "were NOT tested for Qwen4 (the line stops; missing is not "
            "zero).",
            "Muse is demonstrated to c=64 (configured --max-running 64, "
            "zero errors, 1,810.9 agg tok/s). Demonstrated capability "
            "is not comparative superiority: no high-concurrency winner "
            "is declared.",
            "Deep-eval session: both models served simultaneously, one "
            "dedicated card each (identical GPU model).",
            "Short 192-token completions, single sweep cell per level; "
            "not sustained serving capacity.",
        ],
        "sources": ["MGG-006", "measurements.csv (MGG-CONCURRENCY)"],
        "interactions": {"legend": True},
        "table": {
            "columns": ["model", "concurrency", "agg tok/s", "wall s",
                        "max-running (configured)", "evidence"],
            "rows": table_rows,
        },
    }


def mgg_niah(ctx):
    """Needle-in-a-haystack retrieval wall time by nominal target."""
    rows = _mrows(ctx, experiment_id="MGG-NIAH",
                  metric="niah_retrieval_wall_s")
    ticks = ["32K", "128K", "256K", "512K"]
    by_model = {}
    table_rows = []
    for r in rows:
        fam = r["model_family"]
        tk = (r["context_nominal"] or "").replace("-target", "")
        by_model.setdefault(fam, {})[tk] = r
    series = []
    for fam, color in (("Muse-Glimmer-1.5-30B", "muse"),
                       ("Qwen4-35B-A3B", "qwen4")):
        cells = by_model.get(fam, {})
        points = []
        for i, t in enumerate(ticks):
            r = cells.get(t)
            if r is None:
                continue
            points.append([i, float(r["value"])])
        series.append({"name": fam, "color_key": color, "dash": False,
                       "points": points})
    for r in sorted(rows, key=lambda r: (r["model_family"],
                                         r["context_nominal"])):
        table_rows.append([r["model_family"], r["context_nominal"],
                           r["context_actual_tokens"], r["value"],
                           "HIT" if r["disposition"] == "pass" else "—",
                           r["evidence_id"]])
    return {
        "id": "mgg-niah", "section": "recent-campaigns", "fig": 4,
        "title": "Needle-in-a-haystack retrieval wall time by nominal "
                 "target depth (s)",
        "question": "How does long-context retrieval latency scale, and "
                    "what are the nominal targets versus the ACTUAL "
                    "tokenized prompt lengths?",
        "type": "line", "unit": "s",
        "x": {"label": "nominal target depth", "type": "categorical",
              "ticks": ticks},
        "y": {"label": "retrieval wall time (s, lower is better)"},
        "series": series,
        "caveats": [
            "RETRIEVAL ONLY — no long-context reasoning evaluation "
            "exists for either model in this campaign.",
            "Nominal target ≠ tokenized length: the 512K target "
            "contains 420,762 actual prompt tokens (Muse, --kv nvfp4); "
            "actual counts are recorded per row in the underlying table.",
            "Qwen4 512K was not run — the missing point stays missing, "
            "never zero.",
        ],
        "sources": ["MGG-007", "measurements.csv (MGG-NIAH)"],
        "interactions": {"legend": True},
        "table": {
            "columns": ["model", "nominal target", "actual prompt tokens",
                        "wall s", "result", "evidence"],
            "rows": table_rows,
        },
    }


def soup_pareto(ctx):
    """Model-soup Pareto: held-out agent throughput vs struct decode."""
    held = {r["model_variant"]: r for r in
            _mrows(ctx, experiment_id="DF2-SOUP",
                   metric="heldout_tps_end_of_user_t06")}
    struct = {r["model_variant"]: r for r in
              _mrows(ctx, experiment_id="DF2-SOUP",
                     metric="decode_tps_struct")}
    order = ["official-nvfp4-09bc931b", "soup_a025", "soup_a050",
             "soup_a075", "p25_lr5e5"]
    labels = {"official-nvfp4-09bc931b": "stock (α=0)",
              "soup_a025": "soup_a025 (α=0.25)",
              "soup_a050": "soup_a050 (α=0.50, promoted)",
              "soup_a075": "soup_a075 (α=0.75)",
              "p25_lr5e5": "p25_lr5e5 fine-tune (α=1.0)"}
    colors = {"official-nvfp4-09bc931b": "base", "soup_a025": "soup",
              "soup_a050": "soup", "soup_a075": "soup",
              "p25_lr5e5": "cand"}
    points = []
    table_rows = []
    for v in order:
        h, s = held.get(v), struct.get(v)
        if not h or not s:
            continue
        points.append({"x": float(h["value"]), "y": float(s["value"]),
                       "label": labels.get(v, v),
                       "color_key": colors.get(v, "neutral")})
        table_rows.append([labels.get(v, v), h["value"], s["value"],
                           h["limitations"][:60], h["evidence_id"]])
    return {
        "id": "df2-soup-pareto", "section": "recent-campaigns", "fig": 5,
        "title": "Model-soup Pareto frontier — held-out agent "
                 "end_of_user T=0.6 (tok/s) vs struct fixture decode "
                 "(tok/s)",
        "question": "What did the weight-space soup trade between "
                    "held-out agent throughput and structured decode?",
        "type": "scatter", "unit": "tok/s",
        "x": {"label": "held-out end_of_user T=0.6 tok/s (n=28)"},
        "y": {"label": "struct fixture decode tok/s"},
        "points": points,
        "caveats": [
            "Small held-out samples (mid_loop n=12; end_of_user n=28/"
            "68); single-repetition fixtures; modest gains reflect the "
            "small training corpus, not a fundamental DFlash2 ceiling.",
            "Every spliced checkpoint passed the 5/5 byte-identical "
            "identity gate (losslessness verified end-to-end).",
            "soup_a025 beats stock on all 4 unseen held-out splits; "
            "soup_a050 is the promoted point (peak held-out + prose); "
            "the pure fine-tune (α=1.0) carries the −8.5% struct "
            "deficit.",
            "The soup interpolates the stock and fine-tuned DFlash2 "
            "DRAFTER checkpoints (81/81 tensors).",
        ],
        "sources": ["DF2-003", "DF2-004", "measurements.csv (DF2-SOUP)"],
        "interactions": {},
        "table": {
            "columns": ["model", "held-out end_of_user T=0.6 tok/s",
                        "struct tok/s", "record", "evidence"],
            "rows": table_rows,
        },
    }


def v010_prose_stack(ctx):
    """Prose decode across the v0.8.0 → v0.10.0 stack steps."""
    picks = []
    for exp, variant, label, color in (
            ("DF2-SOUP", "official-nvfp4-09bc931b",
             "v0.8.0 stock", "official"),
            ("DF2-SOUP", "soup_a050", "v0.8.0 soup_a050", "soup"),
            ("DF2-V010", "official-nvfp4-09bc931b",
             "v0.10.0 stock", "official"),
            ("DF2-V010", "soup_a050", "v0.10.0 soup_a050 (promoted)",
             "soup")):
        r = next((r for r in _mrows(
            ctx, experiment_id=exp, metric="decode_tps_prose")
            if r["model_variant"] == variant), None)
        if r is None:
            continue
        picks.append((label, r, color))
    items = []
    table_rows = []
    for label, r, color in picks:
        items.append({"label": label, "value": float(r["value"]),
                      "color_key": color,
                      "sub": f"engine {r['engine_version']} · "
                             f"{r['measurement_date']}"})
        table_rows.append([label, r["engine_version"], r["value"],
                           r["measurement_date"], r["evidence_id"]])
    return {
        "id": "v010-prose-stack", "section": "recent-campaigns", "fig": 6,
        "title": "Prose fixture decode across the stack steps "
                 "(tok/s)",
        "question": "What did the v0.10.0 engine add, and what did the "
                    "promoted soup_a050 stack add on top?",
        "type": "hbar", "unit": "tok/s",
        "items": items,
        "caveats": [
            "Stacked steps, not a controlled single-variable series: "
            "engine version, pack layout, and drafter weights each "
            "move between the bars (the end-to-end gains in the dataset "
            "are labeled stacked, not controlled).",
            "Single-run values; soup_a050 passed the 5/5 byte-identical "
            "identity gate on v0.10.0 (losslessness verified).",
            "The v0.10.0 engine speedup holds across every fixture at "
            "unchanged acceptance rates (+6.3% to +8.2% decode, stock "
            "vs stock control).",
        ],
        "sources": ["DF2-004", "DF2-005", "measurements.csv "
                    "(DF2-SOUP, DF2-V010)"],
        "interactions": {},
        "table": {
            "columns": ["configuration", "engine", "prose tok/s",
                        "date", "evidence"],
            "rows": table_rows,
        },
    }


SUITE_LABEL = {
    "tool_probe_passed": "tool-probe suite",
    "acceptance_functional_passed": "acceptance suite (functional)",
    "tool_call_probes_passed": "tool-call probes",
    "identity_exact_matches": "lossless identity gate",
    "eval_tasks_passed": "deterministic 16-task suite",
    "vision_probes_passed": "vision probes",
    "text_probe_passed": "text smoke probe",
    "winner_variants_passed": "isolation-campaign winner criterion",
    "promotion_decision": "promotion decision",
}


def recent_reliability(ctx):
    """Suite-level reliability records across the three new eras."""
    rows = [r for r in ctx.mrows_fn(
        lambda r: (r["campaign"] in RECENT
                   and r["metric"] in SUITE_LABEL))]
    rows.sort(key=lambda r: (r["campaign"], r["metric"],
                             r["model_variant"]))
    table_rows = []
    for r in rows:
        table_rows.append([
            ERA_LABEL.get(r["campaign"], r["campaign"]),
            r["model_variant"] or "—",
            SUITE_LABEL.get(r["metric"], r["metric"]),
            f'{r["value"]} {r["unit"]}',
            r["disposition"] or "(unrecorded)",
            r["evidence_id"],
        ])
    return {
        "id": "recent-reliability", "section": "recent-campaigns",
        "fig": 7,
        "title": "Suite-level reliability records — v0.8.0 → v0.10.0 eras "
                 "(table)",
        "question": "What did the gates, probes, identity checks, and "
                    "deterministic suites record across the new eras?",
        "type": "table",
        "table": {
            "columns": ["era", "configuration", "suite", "recorded "
                        "result", "disposition", "evidence"],
            "rows": table_rows,
        },
        "caveats": [
            "Suite sizes differ and are never interchangeable: seven "
            "fixed probes are not a statistical sample; the 16-task "
            "suite is small and deterministic; the acceptance suite's "
            "identity pin fails by design on v0.8.0 and is excluded "
            "from functional judgment.",
            "A production gate is a gate for the workload class it "
            "encodes, not proof of general reliability (decision record "
            "005).",
            "Harness-related vs model-related failures are distinguished "
            "per row in the dataset limitations (Muse P3/P4: case-"
            "sensitive harness lookup; keyword-list miss; markup-leak "
            "model-artifact concern).",
            "No Qwen4 tool-probe result exists for the Muse campaign "
            "(corrections C38).",
        ],
        "sources": ["V80-003", "V80-004", "V80-005", "DF2-001", "DF2-002",
                    "DF2-004", "DF2-005", "MGG-005", "MGG-008",
                    "measurements.csv"],
        "interactions": {},
        "note": "every row is a suite-level record; per-check detail "
                "lives in the campaign JSON records referenced by "
                "source_ref.",
    }
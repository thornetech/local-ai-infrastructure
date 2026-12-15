#!/usr/bin/env python3
"""Scaling chart module (Phase 6M dashboard).

Seven figures across the GPU-scaling and context-scaling sections: the
cold-prefill ladder, the dual-split decode deficit, independent-instance
scaling, the recorded PCIe expert-read ranges, cache cold/warm TTFT, the
VRAM capacity budget, and KV bytes-per-token accounting.

Every displayed value is read from the canonical CSVs through the Ctx
predicates. Derived values appear only through documented arithmetic
(dashlib.pct_delta or the formula stated in the spec note); ranges stay
min/max and campaigns are never spliced.
"""

from dashlib import fmt, pct_delta

DEPTHS_4 = ["32768", "250000", "500000", "1000000"]
DEPTH_LABELS_4 = ["32K", "250K", "500K", "1M"]
DEPTHS_5 = ["short", "32768", "250000", "500000", "1000000"]
DEPTH_LABELS_5 = ["short", "32K", "250K", "500K", "1M"]


def _ctx_label(context):
    """Categorical tick label for a context length."""
    c = int(context)
    if c == 1000000:
        return "1M"
    if c == 1048576:
        return "1M (2^20)"
    if c % 1024 == 0:
        return f"{c // 1024}K"
    if c % 1000 == 0:
        return f"{c // 1000}K"
    return f"{c:,}"


def build(ctx):
    specs = []
    specs.append(cold_prefill(ctx))
    specs.append(dual_delta(ctx))
    specs.append(instances(ctx))
    specs.append(pcie_reads(ctx))
    specs.append(ttft_cache(ctx))
    specs.append(vram_capacity(ctx))
    specs.append(kv_bytes(ctx))
    return specs


def cold_prefill(ctx):
    """Cold prefill seconds vs context depth, single vs dual configs."""
    rows = ctx.cd("chart02_cold_prefill.csv")
    by = {(r["depth"], r["config"]): r for r in rows}
    series = []
    for cfg, key, dash in (("single-int8", "single", False),
                           ("dual-int8", "dual", True),
                           ("dual-fp16", "dual", False)):
        series.append({
            "name": cfg, "color_key": key, "dash": dash,
            "points": [[i, ctx.num(by[(d, cfg)], "prefill_seconds")]
                       for i, d in enumerate(DEPTHS_4)],
        })
    return {
        "id": "cold-prefill", "section": "gpu-scaling", "fig": 1,
        "title": "Cold prefill seconds vs context depth — single vs dual",
        "question": "How does cold prefill time scale with context depth "
                    "across the recorded GPU configurations?",
        "type": "line", "unit": "s",
        "x": {"label": "context depth (fixture)", "type": "categorical",
              "ticks": DEPTH_LABELS_4},
        "y": {"label": "cold prefill seconds", "type": "linear"},
        "series": series,
        "caveats": [
            "The dual 32K point is not calibration-matched: the CSV source column records first-request effects (no calibration request for the dual arm), so it is not strictly comparable to the calibrated points.",
            "The 1M identity facts never merge: the 996,223-token reproduction prompt (RC1-R21) and the exact 10⁶-token fixture (RC1-R05) are distinct prompt identities; the identities are recorded in the measurement-row limitations (findings F1/C8), not in this chart's source CSV.",
            "Fixture prompts are synthetic inputs; single night, single boot window.",
        ],
        "sources": ["RC1-R17…R19", "chart02_cold_prefill.csv"],
        "note": "Cold rows come from the DEC5 cache-summary records; each row's source column carries its artifact citation.",
        "table": {
            "columns": ["depth", "config", "prefill seconds",
                        "fresh tokens", "source"],
            "rows": [[r["depth"], r["config"], r["prefill_seconds"],
                      r["fresh_tokens"], r["source"]] for r in rows],
        },
    }


def dual_delta(ctx):
    """Decode deficit of dual-int8 splitting vs single-int8, per depth."""
    rows = ctx.cd("chart01_decode_context.csv")
    by = {(r["depth"], r["config"]): r for r in rows}
    series = []
    table_rows = []
    deficits = {}
    for wl in ("conv", "struct", "prose"):
        col = wl + "_tps"
        values = []
        for d in DEPTHS_5:
            single = ctx.num(by[(d, "single-int8")], col)
            dual = ctx.num(by[(d, "dual-int8")], col)
            deficit = -pct_delta(dual, single)
            deficits[(wl, d)] = deficit
            values.append(deficit)
            table_rows.append([d, wl, by[(d, "single-int8")][col],
                               by[(d, "dual-int8")][col],
                               fmt(deficit)])
        series.append({"name": wl, "color_key": wl, "values": values})
    below_1m = [v for (wl, d), v in deficits.items() if d != "1000000"]
    lo, hi = min(below_1m), max(below_1m)
    struct_1m = deficits[("struct", "1000000")]
    return {
        "id": "dual-delta", "section": "gpu-scaling", "fig": 2,
        "title": "Decode deficit of dual-GPU splitting vs context depth",
        "question": "How much decode throughput does splitting one model "
                    "across both GPUs cost at each depth?",
        "type": "vbar", "unit": "%",
        "x": {"label": "context depth (fixture)", "ticks": DEPTH_LABELS_5},
        "y": {"label": "decode deficit % (positive = dual slower)"},
        "series": series,
        "caveats": [
            f"The shipped-ladder dual-int8 deficit spans {lo:.1f}–{hi:.1f}% across the plotted depths below 1M.",
            "The study-recorded corrected range extends to a 2.4% floor whose underlying configuration is not itemized in the shipped dataset (findings F3; corrections C4/C7).",
            "Placement-policy confound: GPU count and expert placement moved together; not a clean GPU-count experiment.",
            "Expert splitting is NOT tensor parallelism; no tensor-parallelism measurements exist on this platform.",
            "The dual arm is dual-int8 — the same comparison the decode-context chart plots; dual-fp16 is excluded from this deficit view.",
            f"At 1M the convention flips on struct: dual is faster by {abs(struct_1m):.1f}% (negative deficit), while conv is at parity.",
        ],
        "sources": ["RC1-R01…R12", "chart01_decode_context.csv",
                    "findings F3"],
        "note": "deficit % = (single - dual)/single x 100; positive = dual "
                "slower (repo convention); computed as -pct_delta(dual, "
                "single) with single-int8 as the named baseline per cell "
                "(schema derivation rule 1).",
        "table": {
            "columns": ["depth", "workload", "single-int8 tok/s",
                        "dual-int8 tok/s", "deficit %"],
            "rows": table_rows,
        },
    }


def instances(ctx):
    """Independent-instance decode rates vs the isolated baseline."""
    rows = ctx.cd("chart09_instances.csv")
    iso = next(r for r in rows if not r["config"].startswith("simultaneous"))
    g0 = next(r for r in rows if r["config"].startswith("simultaneous")
              and "GPU0" in r["config"])
    g1 = next(r for r in rows if r["config"].startswith("simultaneous")
              and "GPU1" in r["config"])
    iso_v = ctx.num(iso, "decode_tps")
    g0_v = ctx.num(g0, "decode_tps")
    g1_v = ctx.num(g1, "decode_tps")
    agg = g0_v + g1_v
    ratio = agg / iso_v
    asym0 = pct_delta(g0_v, iso_v)
    asym1 = pct_delta(g1_v, iso_v)
    return {
        "id": "instances", "section": "gpu-scaling", "fig": 3,
        "title": "Decode rate: isolated baseline vs two simultaneous "
                 "instances",
        "question": "What do two independent server instances — one per GPU "
                    "— deliver against the isolated baseline?",
        "type": "hbar", "unit": "tok/s",
        "items": [
            {"label": "isolated baseline", "value": iso_v,
             "color_key": "base", "sub": iso["config"]},
            {"label": "GPU0 instance", "value": g0_v, "color_key": "gpu0",
             "sub": g0["note"]},
            {"label": "GPU1 instance", "value": g1_v, "color_key": "gpu1",
             "sub": g1["note"]},
            {"label": "aggregate (DERIVED sum)", "value": round(agg, 1),
             "color_key": "neutral",
             "sub": f"DERIVED sum {fmt(g0_v)} + {fmt(g1_v)}"},
        ],
        "caveats": [
            f"The {ratio:.2f}× aggregate rate is scoped to the short-output 128K retrieval task; it is not sustained long-form generation.",
            "INDEPENDENT instances, NOT continuous batching: one request per instance, max-running 1 each (recorded in the CSV note column).",
            f"Per-instance asymmetry vs the isolated baseline: GPU0 {asym0:+.1f}% / GPU1 {asym1:+.1f}%.",
        ],
        "sources": ["chart09_instances.csv", "RC1-R20", "RC1-R22"],
        "note": f"aggregate decode rate = {fmt(g0_v)} + {fmt(g1_v)} = "
                f"{fmt(agg)} tok/s — DERIVED sum of the two recorded "
                "per-instance rates (schema derivation rule 2: a labeled sum "
                "of concurrent per-instance rates, not a wall-time ratio).",
        "table": {
            "columns": ["config", "decode tok/s", "wall s",
                        "completion tokens", "note", "source"],
            "rows": [[r["config"], r["decode_tps"], r["wall_s"],
                      r["completion_tokens"], r["note"], r["source"]]
                     for r in rows] +
                    [["aggregate (DERIVED sum)", fmt(agg), "—", "—",
                      "DERIVED: labeled sum of the two recorded "
                      "simultaneous-instance rates",
                      "derived in-module from chart09_instances.csv"]],
        },
    }


def pcie_reads(ctx):
    """Cross-PCIe expert-read share ranges for recorded dual/peer configs."""
    rows = ctx.cd("pcie-expert-reads.csv")
    items = []
    for r in rows:
        if r["config_family"].startswith("final-scaling"):
            key = "gpu0"
        elif r["config_family"].startswith("cache-experiment"):
            key = "gpu1"
        else:
            key = "neutral"
        items.append({
            "label": r["config_family"],
            "value": float(r["share_max"]),
            "color_key": key,
            "min": float(r["share_min"]),
            "max": float(r["share_max"]),
            "sub": r["note"],
        })
    overall = next(r for r in rows
                   if r["config_family"].startswith("overall"))
    lo, hi = float(overall["share_min"]), float(overall["share_max"])
    return {
        "id": "pcie-reads", "section": "gpu-scaling", "fig": 4,
        "title": "Cross-PCIe expert-read share — recorded dual/peer ranges",
        "question": "What share of decode expert reads crosses PCIe in the "
                    "recorded dual and peer configurations?",
        "type": "hbar", "unit": "%",
        "items": items,
        "caveats": [
            "Single-GPU runs keep every expert resident: 0% of decode expert reads cross PCIe by construction (recorded in the CSV note column).",
            f"The overall recorded range is the corrected range per C7: {fmt(lo)}–{fmt(hi)}% (the pre-correction root-audit row carried 12.6–62.6%).",
        ],
        "sources": ["pcie-expert-reads.csv", "RC1-R10", "findings F3",
                    "corrections C7"],
        "note": "Each row is a recorded min–max range of the share of decode "
                "expert reads crossing PCIe; ranges stay min/max, never "
                "midpoints.",
        "table": {
            "columns": ["configuration family", "share min", "share max",
                        "unit", "recorded note"],
            "rows": [[r["config_family"], r["share_min"], r["share_max"],
                      r["unit"], r["note"]] for r in rows],
        },
    }


def ttft_cache(ctx):
    """Cold vs warm prefill (TTFT) vs context depth on a log scale."""
    rows = ctx.cd("chart07_cold_warm.csv")
    depths = sorted({r["depth"] for r in rows}, key=int)
    by = {(r["depth"], r["state"]): r for r in rows}
    series = []
    for state, key, dash in (("cold", "cand", False),
                             ("warm1", "kv8", False),
                             ("warm2", "kv8", True)):
        series.append({
            "name": state, "color_key": key, "dash": dash,
            "points": [[i, ctx.num(by[(d, state)], "prefill_seconds")]
                       for i, d in enumerate(depths)],
        })
    cold_1m = by[("1000000", "cold")]
    warm_1m = by[("1000000", "warm1")]
    ratio = (ctx.num(cold_1m, "prefill_seconds")
             / ctx.num(warm_1m, "prefill_seconds"))
    return {
        "id": "ttft-cache", "section": "context-scaling", "fig": 5,
        "title": "Cold vs warm prefill (TTFT) vs context depth — log scale",
        "question": "What does the prompt cache do to time-to-first-token "
                    "across the depth ladder?",
        "type": "line", "unit": "s",
        "x": {"label": "context depth (fixture)", "type": "categorical",
              "ticks": [_ctx_label(d) for d in depths]},
        "y": {"label": "prefill seconds (log)", "type": "log"},
        "series": series,
        "caveats": [
            "Warm-path tokens-per-second over the total prompt is a cache artifact and is never published as throughput (methodology rule); this figure shows TTFT and reuse % only.",
            f"The ≈{ratio:.0f}× 1M cold-vs-warm TTFT reduction is M072 (DERIVED arithmetic {cold_1m['prefill_seconds']} / {warm_1m['prefill_seconds']} = {ratio:.1f}; C6 corrected the early ≈390× draft).",
            f"The warm {warm_1m['prefill_seconds']} s at 1M is engine processing of ~813 fresh tokens after the prefix hit — NOT a prefill of 1M tokens (C11; recorded with M072).",
        ],
        "sources": ["chart07_cold_warm.csv", "RC1-R17", "measurements M072"],
        "note": "cold/warm1/warm2 are the recorded cache states per row; "
                "reuse_pct is the engine-recorded prefix reuse.",
        "table": {
            "columns": ["depth", "state", "prefill seconds", "reuse %",
                        "source"],
            "rows": [[r["depth"], r["state"], r["prefill_seconds"],
                      r["reuse_pct"], r["source"]] for r in rows],
        },
    }


def vram_capacity(ctx):
    """Peak VRAM vs context against the recorded per-card capacity."""
    rows = ctx.cd("chart08_vram_peak.csv")
    cap_row = next(r for r in rows if r["context"] == "capacity")
    cap = ctx.num(cap_row, "peak_vram_mib")
    data = [r for r in rows if r["context"] != "capacity"]
    contexts = sorted({int(r["context"]) for r in data})
    cidx = {c: i for i, c in enumerate(contexts)}
    run_types = []
    for r in data:
        if r["run_type"] not in run_types:
            run_types.append(r["run_type"])
    color_map = {"pp-only": "fc1", "decode": "q4opt",
                 "serve sample": "plain",
                 "decode (dual-long single)": "neutral"}
    series = []
    for rt in run_types:
        rs = sorted((r for r in data if r["run_type"] == rt),
                    key=lambda r: int(r["context"]))
        series.append({
            "name": rt, "color_key": color_map.get(rt, "neutral"),
            "points": [[cidx[int(r["context"])],
                        ctx.num(r, "peak_vram_mib")] for r in rs],
        })
    peaks_1m = [float(r["peak_vram_mib"]) for r in data
                if int(r["context"]) >= 1000000]
    hr_lo = (cap - max(peaks_1m)) / cap * 100.0
    hr_hi = (cap - min(peaks_1m)) / cap * 100.0
    return {
        "id": "vram-capacity", "section": "context-scaling", "fig": 6,
        "title": "Peak VRAM vs context against recorded per-card capacity",
        "question": "Does peak VRAM stay inside the recorded per-card "
                    "capacity as context grows?",
        "type": "line", "unit": "MiB",
        "x": {"label": "context", "type": "categorical",
              "ticks": [_ctx_label(c) for c in contexts]},
        "y": {"label": "peak VRAM (MiB)", "type": "linear"},
        "series": series,
        "thresholds": [{"value": cap,
                        "label": f"recorded capacity {fmt(cap)} MiB per "
                                 "card"}],
        "caveats": [
            f"Headroom at 1M is {hr_lo:.1f}–{hr_hi:.1f}% of recorded capacity — measured, not guaranteed: any additional resident allocation could overflow.",
            "Allocation, resident backing, and peak VRAM are distinct numbers; only recorded peaks are plotted here.",
            "The ladder mixes 10⁶-class and 2²⁰ (1,048,576) context cells; the ticks keep the two identities distinct.",
        ],
        "sources": ["chart08_vram_peak.csv", "RC1-R23"],
        "note": "The capacity threshold is the CSV's capacity row "
                "(nvidia-smi memory.total, read-only observation at audit "
                "time); every peak row cites its peak-gpu.txt artifact in "
                "the source column.",
        "table": {
            "columns": ["context", "run type", "peak VRAM (MiB)", "source"],
            "rows": [[r["context"], r["run_type"], r["peak_vram_mib"],
                      r["source"]] for r in rows],
        },
    }


def kv_bytes(ctx):
    """KV bytes per token at full context, int8 vs fp16 (M065/M066)."""
    m065 = ctx.mid("M065")
    m066 = ctx.mid("M066")
    ratio = ctx.num(m066) / ctx.num(m065)
    items = [
        {"label": m065["quantization"], "value": ctx.num(m065),
         "color_key": "kv8", "sub": m065["derivation"]},
        {"label": m066["quantization"], "value": ctx.num(m066),
         "color_key": "kv16", "sub": m066["derivation"]},
    ]
    return {
        "id": "kv-bytes", "section": "context-scaling", "fig": 7,
        "title": "KV cache bytes per token — int8 vs fp16",
        "question": "What does one million tokens of KV cache cost per "
                    "token at each KV precision?",
        "type": "hbar", "unit": "B/token",
        "items": items,
        "caveats": [
            "The recorded byte totals are authoritative: naive constant arithmetic (10 × 2 × 2 × 256 × 1 B = 10,240 B/token) misses the measured 9,920 B/token quantized portion by −3.1%, and the engine's KV layout detail is not recorded in the artifacts.",
            "Allocation is at the configured 2^20 context, not at the 10⁶ prompt (recorded with M065); the hybrid-attention decomposition covers 10 full-attention layers of 40.",
        ],
        "sources": ["measurements M065", "measurements M066", "RC1-R24"],
        "note": f"Schema derivation rule 3 — recorded byte totals quoted "
                f"verbatim with the arithmetic shown; the recorded values "
                f"give ratio {ratio:.3f}: {m066['derivation']}",
        "table": {
            "columns": ["measurement", "quantization", "value", "unit",
                        "context", "derivation"],
            "rows": [[m["measurement_id"], m["quantization"], m["value"],
                      m["unit"], m["context_length"], m["derivation"]]
                     for m in (m065, m066)],
        },
    }

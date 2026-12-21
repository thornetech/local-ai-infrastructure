#!/usr/bin/env python3
"""Category table specifications.

Declarative table definitions for the 15 research categories. Every table
renders FROM the canonical dataset (measurements.csv / telemetry-summaries.csv
/ historical-references.csv) via the query helpers passed in by
generate_categories.py; no hand-maintained numbers. Queries use the
experiment_id vocabulary and metric naming conventions documented in
SPEC-INGEST / data/schema.md; they are written as flexible regex/exact
matches so a staging-naming variation degrades to an explicit empty-state
note rather than a wrong number.

register(TABLES, table, H) populates the TABLES dict. H carries the helpers:
  q, measurement_table, tel_table, his_table, fmt, md_table, stat, _num,
  MEAS, EVID, REPS, TEL, HIS.
"""
import re


def register(TABLES, table, H):
    q = H["q"]
    mt = H["measurement_table"]
    tel_table = H["tel_table"]
    his_table = H["his_table"]
    fmt = H["fmt"]
    md_table = H["md_table"]
    vdisp = H["vdisp"]

    MEAS = H["MEAS"]
    TEL = H["TEL"]
    HIS = H["HIS"]
    _NEW_ERA = H.get("NEW_ERA_CAMPAIGNS", frozenset())

    # Campaign-purity: table ids encode their era (tNN_<era>_*). Each grid
    # table and q-based table renders ONLY its own era's rows — the
    # publication rule that "campaigns are disjoint eras; cross-campaign
    # comparison is invalid". _derive_campaign resolves a table id to its
    # campaign: an explicit _TID_CAM entry wins, else the era token in the
    # id (dec4/dec5/dec7/dec8) maps to its campaign. Tables whose id carries
    # neither (t05_depth_matrix "across campaigns", t05_cache, t07_accept,
    # and other disclosed cross-era references) resolve to None and are
    # intentionally not filtered — their rows carry era labels (campaign /
    # experiment columns where rendered) and the category text carries the
    # era caveat.
    #
    # Baseline-era rows predate the experiment-family vocabulary
    # (experiment_id arrived with the 6J recovery). Grid tables render a
    # "—" experiment cell for those rows, and suppress a blank-experiment
    # baseline row wherever a labeled recovered twin of the same measurement
    # exists (same campaign/metric/value/context/source_ref), so one
    # measurement is never published twice under two labels. Baseline rows
    # with no recovered twin still render.
    _ERA_CAM = {"dec4": "DEC4-FLASHNEXT", "dec5": "DEC5-QWEN4",
                "dec7": "DEC7-ENGINE-PACK", "dec8": "DEC8-NEXTGEN"}
    _TID_CAM = {
        "t03_ttft_chain": "DEC7-ENGINE-PACK",  # v0.7.1 TTFT tail + probes
        "t04_topology": "DEC5-QWEN4",          # DEC5 topology comparison
        "t04_fc2": "DEC8-NEXTGEN",             # DEC8 FC2 single vs dual
        "t06_abba": "DEC5-QWEN4",              # DEC5 ABBA quantization era
        "t07_width": "DEC4-FLASHNEXT",         # DEC4 spec-width sweep
        "t07_mtp": "DEC4-FLASHNEXT",           # DEC4 MTP depth/window/suffix
        "t07_arms": "DEC5-QWEN4",              # DEC5 drafter arms
        "t08_streams": "DEC8-NEXTGEN",         # DEC8 stream absolutes
        "t12_collapse": "DEC8-NEXTGEN",        # v0.7.3-era 1M-struct collapse
        "t13_affinity": "DEC4-FLASHNEXT",      # DEC4 affinity masks 8-arm
        "t06_official_packs": "DEC7-ENGINE-PACK",  # DEC7-D official pack rows
    }
    _CUR = {"tid": ""}

    def _derive_campaign(tid):
        if tid in _TID_CAM:
            return _TID_CAM[tid]
        t = f"_{tid}_"
        for era, camp in _ERA_CAM.items():
            if f"_{era}_" in t:
                return camp
        return None

    # Era-aware q wrapper: q-based tables (mt(q(MEAS, ...))) get the same
    # auto campaign filter as grid_table, resolved from the calling table id
    # that add()'s wrapper stores in _CUR. An explicit campaign= kwarg wins.
    _q_base = H["q"]

    def q(rows=None, campaign=None, **kw):
        if campaign is None:
            campaign = _derive_campaign(_CUR["tid"])
        return _q_base(rows, campaign=campaign, **kw)

    # Generic single-metric measurement-table builder. Robust to missing
    # columns (uses .get throughout) so it renders an explicit empty-state
    # note on the baseline dataset before the 6J migration adds rows/columns.
    # Row labeling: experiment ("—" when the row predates the experiment-
    # family vocabulary), metric, workload, context, gpu (gpu_config), quant
    # (quantization), engine (engine_version), config (spec_config), value
    # (source literal, else the recorded value_min–value_max band), sd, unit.
    # Twin-suppression per the
    # policy in the campaign-purity comment above.
    def grid_table(rows, value_metric_re, workload_re=None,
                   context_order=None, experiment_re=None, limit=None):
        def g(r, f):
            return (r.get(f) or "").strip()

        # Era-disjointness publication rule: the v0.8.0+ era campaigns
        # are excluded from the generated category tables (their rows
        # are published in the campaign documents / dashboard / explorer
        # from the same canonical dataset).
        rows = [r for r in rows
                if (r.get("campaign") or "") not in _NEW_ERA]

        camp = _derive_campaign(_CUR["tid"])
        if camp:
            camps = camp if isinstance(camp, (list, tuple, set)) else {camp}
            rows = [r for r in rows if g(r, "campaign") in camps]

        # Twin-suppression key set: labeled (recovered) rows only. A
        # blank-experiment baseline row whose (campaign, metric, value,
        # context, source) matches a labeled row is the same measurement
        # curated twice; the labeled copy is canonical for rendering.
        labeled = {(g(r, "campaign"), g(r, "metric"), g(r, "value"),
                    g(r, "context_length"), g(r, "source_ref"))
                   for r in rows if g(r, "experiment_id")}

        sel = []
        for r in rows:
            if not re.search(value_metric_re, g(r, "metric")):
                continue
            if workload_re and not re.search(workload_re, g(r, "workload")):
                continue
            if experiment_re and not re.search(
                    experiment_re, g(r, "experiment_id")):
                continue
            if not g(r, "experiment_id"):
                key = (g(r, "campaign"), g(r, "metric"), g(r, "value"),
                       g(r, "context_length"), g(r, "source_ref"))
                if key in labeled:
                    continue
            sel.append(r)

        headers = ["experiment", "metric", "workload", "context", "gpu",
                   "quant", "engine", "config", "value", "sd", "unit"]
        body = []
        for r in sel:
            body.append([g(r, "experiment_id") or "—", g(r, "metric"),
                         g(r, "workload"), g(r, "context_length"),
                         g(r, "gpu_config") or "—",
                         g(r, "quantization") or "—",
                         g(r, "engine_version") or "—",
                         g(r, "spec_config") or "—", vdisp(r),
                         g(r, "variability_sd"), g(r, "unit")])

        if context_order:
            order = {c: i for i, c in enumerate(context_order)}
            body.sort(key=lambda x: (x[0], order.get(x[3], 99), x[2]))
        else:
            body.sort(key=lambda x: (x[0], x[3], x[2]))
        if limit:
            body = body[:limit]
        if not body:
            return "_No rows matched this query in the canonical dataset._"
        for row in body:
            for i, v in enumerate(row):
                if isinstance(v, str) and v.strip():
                    try:
                        float(v)
                        row[i] = fmt(v)
                    except ValueError:
                        pass
        return md_table(headers, body)

    def _gpu_scope(r):
        # Baseline power rows recorded GPU scope in their workload text
        # before the gpu_scope column existed; derive it from the recorded
        # scope statement (workload only — unambiguous for the power rows).
        s = (r.get("gpu_scope") or "").strip()
        if s:
            return s
        wl = (r.get("workload") or "")
        if "GPU1" in wl:
            return "gpu1"
        if "combined" in wl or "GPU0+1" in wl:
            return "gpu0+1"
        return ""

    def add(tid, title, note, render_fn):
        def wrapped():
            _CUR["tid"] = tid
            try:
                return render_fn()
            finally:
                _CUR["tid"] = ""
        TABLES[tid] = {"title": title, "note": note, "render": wrapped}

    # =======================================================================
    # 01 Model & engine comparisons
    # =======================================================================
    add("t01_dec7_chain",
        "DEC7 engine × pack chain (A→C→D, all contexts, within-era)",
        "Baseline-conditional: DEC7-A is a 0.6.2-DEV build (+618 commits over "
        "tagged v0.6.2; CMP7-013). DEC7-B omitted 500K/1M by design and "
        "carried the v0.7.0 tail-loss defect. Official-pack revisions are "
        "byte-size-equal across eras with different hashes; never merged "
        "(C26). Campaign-local config letters map to recorded fields: A = "
        "0.6.2-dev @ 0b31983148e9; B = v0.7.0 @ bf55f01d0fca; C = v0.7.1 @ "
        "7f065b409ba3 + RadixArk NVFP4 (d8766aa8); D = v0.7.1 + official "
        "engine-author pack (82d6bdee, FP8 HC / IQ4_NL): the engine/quant "
        "columns carry them; letters are campaign-local, never spliced.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           workload_re=r"conv",
                           context_order=["32768", "250000", "500000",
                                          "1000000", "short"]))

    add("t01_dec8_matrix",
        "DEC8 configuration matrix (stream + short/250K decode, within-era)",
        "FC1 A-vs-B arms differ in slot count, expert placement, and window "
        "length (limitations §2.22); not a clean single-variable comparison. "
        "FC2 FlashNext arms failed strict batch identity (NGC-016; "
        "exploratory). n=1 probes are variance-flagged.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           workload_re=r"conv|mixed|stream",
                           context_order=["short", "32768", "250000",
                                          "1000000"]))

    add("t01_dec5_packs",
        "DEC5 pack comparisons (ABBA-designed, within-era)",
        "ABBA ×2 passes interleaved across the recorded model-file boundary. "
        "The flash-next accuracy cell is triple-confounded (engine build + "
        "topology + drafter); invalid for quantization claims. n=1 accuracy "
        "cells are exploratory. Rows are the curated comparison averages; "
        "per-pass ABBA detail remains in the published case-study narrative "
        "(quantization-and-efficiency.md).",
        lambda: grid_table(MEAS, r"^decode_tps",
                           workload_re=r"decode, (calibrated|DQ8|KV)"))

    # =======================================================================
    # 02 Decode throughput
    # =======================================================================
    add("t02_dec5_ladder",
        "DEC5 final-scaling ladder: decode by context × topology × workload",
        "Fixture workloads are synthetic and opaque (workload-conditional "
        "labels); the gpu/quant columns carry the recorded topology × "
        "KV-precision variants. Do not splice ladders: the final-scaling "
        "int8 and long-decode DFlash2 series diverge 10–23% at 250K/500K "
        "(cause not recorded). Acceptance is engine-reported, not externally "
        "validated; acceptance ladders are in t07_accept.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           experiment_re=r"^DEC5-FINAL-SCALING$",
                           context_order=["short", "32768", "250000",
                                          "500000", "1000000"]))

    add("t02_dec7_grid",
        "DEC7 throughput grid: decode medians (single-request cells)",
        "3 reps/cell, median + recorded sd. B omitted 500K/1M by design. "
        "Pass-2 bias cells are n=1 (sd 0.0) and are a measurement-discipline "
        "check, not steady-state throughput.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           context_order=["short", "32768", "250000",
                                          "500000", "1000000"]))

    add("t02_dec8_ladders",
        "DEC8 ladder decode medians (short..250K per config; 1M probes "
        "variance-flagged)",
        "2 reps/cell (medians); the FlashNext family's native context is "
        "262,144: no 1M cells for it by design; the rendered 1M rows are "
        "Qwen4-era FC1/Q4OPT ladder cells and 1M probes (n=1, "
        "variance-flagged). Q4OPT arms A (v0.7.1) / B–D (v0.7.3) share "
        "recorded quantization/config strings; the engine column "
        "(engine_version) + dataset provenance distinguish arms.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           context_order=["short", "8192", "32768", "65536",
                                          "131072", "250000"]))

    add("t02_dec4_probes",
        "DEC4 probe decode (400-token cold, conv/struct/prose)",
        "DEC4 cold 400-token probes are prefill+decode mixed, not "
        "steady-state; era-bounded (FlashNext model, basalt 0.6.0). Flags for "
        "two sweeps were recorded as directory names only. Rows span the "
        "recovered worker/governor/affinity and MTP-configuration probe "
        "campaigns plus the recorded spec-width probes; the config column "
        "carries per-run labels (A1…D2, run-N-mtp-X). DEC4-WORKER-GOV spans "
        "two comparison directories (worker-count and affinity-mask; the "
        "duplicate-dir fact is one experiment, D-6I-4); arm labels repeat "
        "once per directory; the rows are distinct measurements distinguished "
        "by value + dataset provenance (source_ref).",
        lambda: grid_table(MEAS, r"^decode_tps"))

    # =======================================================================
    # 03 Prefill throughput
    # =======================================================================
    add("t03_dec5_prefill",
        "DEC5 prefill ladder (best-of-3, per cell)",
        "Best-of-3 convention; warm-path t/s-over-total-prompt is a cache "
        "artifact and is not published as throughput. The 996,223-vs-10⁶ "
        "prompt distinction is preserved where relevant.",
        lambda: grid_table(MEAS, r"^prefill_tps$",
                           context_order=["short", "32768", "250000",
                                          "500000", "1000000"]))

    add("t03_dec7_prefill",
        "DEC7 grid prefill medians",
        "3 reps/cell median; prefill-dominated at 1M (the J/token chain is "
        "prefill-dominated, not decode efficiency; C33/power §4).",
        lambda: grid_table(MEAS, r"^prefill_tps$",
                           context_order=["short", "32768", "250000",
                                          "500000", "1000000"]))

    add("t03_ttft_chain",
        "TTFT chains and post-1M tail probe rounds",
        "The v0.7.1 post-1M TTFT tail (+5.5 s on the next short request) is "
        "OPEN and reproducible; 250K triggers nothing; no fix claim (CMP7-006). "
        "Probe rounds are replicate-level detail behind the published "
        "mechanism. Scope: every DEC7 TTFT-scope row renders here: grid/"
        "concurrency TTFT (build/pack provenance via the engine/quant "
        "columns), cache-contention TTFT, the A/C/D 1M chains, and the tail "
        "probes.",
        lambda: grid_table(MEAS, r"^ttft",
                           context_order=["short", "32768", "250000",
                                          "500000", "1000000"]))

    # =======================================================================
    # 04 Single vs dual GPU
    # =======================================================================
    add("t04_topology",
        "DEC5 topology comparison by context (single vs dual-peer; KV int8 "
        "vs fp16)",
        "Placement-policy confound: expert placement moved with GPU count "
        "(\"device-planned MoE tail is off\"); not a clean GPU-count "
        "experiment. The gpu column carries the recorded topology "
        "(single / dual-peer); the quant column carries KV precision and "
        "peer split (the recorded dual variants). Expert splitting is not "
        "tensor parallelism (zero TP measurements exist; DR 002 "
        "evaluated-and-rejected).",
        lambda: grid_table(MEAS, r"^decode_tps",
                           experiment_re=r"^DEC5-FINAL-SCALING$",
                           context_order=["short", "32768", "250000",
                                          "500000", "1000000"]))

    add("t04_fc2",
        "DEC8 FC2 FlashNext single (C) vs dual (D)",
        "FC2 dual is exploratory: strict batch-identity failed both arms "
        "(NGC-016), never presented as a correctness pass. Power ≈1.78× for "
        "≈1.82× throughput (≈energy-neutral); verdict: does not justify "
        "dedicating either GPU.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           experiment_re=r"^DEC8-FC2-LADDER$",
                           context_order=["short", "8192", "32768", "65536",
                                          "131072", "250000"]))

    add("t04_scaling",
        "Instance scaling, 8-slot aggregates, and layer-split",
        "Two independent instances (1.93× aggregate) is short-output 128K "
        "retrieval scope: not continuous batching, not sustained long-form. "
        "Layer-split ≠ pipeline parallelism (never tested). The 8-slot "
        "aggregate row is the DEC7-D8 concurrency summary; DEC7/DEC8 "
        "concurrency-grid aggregates are in category 08; per-slot KV byte "
        "accounting is in t05_kv.",
        lambda: grid_table(MEAS,
                           r"aggregate_decode_tps|instance[01]_decode_tps|"
                           r"concurrent_decode_aggregate_tps",
                           workload_re=None))

    add("t04_expert_reads",
        "Expert reads over PCIe (dual/peer decode)",
        "12.6–74.7% overall (C7 corrected); plotted final-scaling dual runs "
        "22.8–37.5%; cache-experiment dual 65.7–74.7%. This is the measured "
        "mechanism behind the dual-GPU decode cost.",
        lambda: grid_table(MEAS, r"expert", workload_re=None))

    # =======================================================================
    # 05 Context-length scaling
    # =======================================================================
    add("t05_depth_matrix",
        "Context depth → prefill / decode / VRAM (across campaigns)",
        "Configured ≠ measured: DEC5 allocates full 1M KV slots in every "
        "batch run regardless of tested depth; FlashNext native context is "
        "262,144 (no 1M cells for that family); the 204,800 fixture set was "
        "never used. The 'dual fp16 1M decode OUTLIER run' row is a "
        "recorded outlier (expert-cache hit collapse; the published re-run "
        "values appear alongside; mechanism in the dataset's limitations).",
        lambda: grid_table(MEAS, r"^prefill_tps$|^decode_tps",
                           context_order=["short", "32768", "250000",
                                          "500000", "1000000"]))

    add("t05_kv",
        "KV accounting, allocation, and prefix plans",
        "int8 12,189 B/token (12.19 KB); engine allocation at configured "
        "1,048,576 = 12,781,219,328 B; fp16 22,109 B/token; per-token ratio "
        "1.814. Allocation ≠ usage ≠ resident (elastic backing ~1.1% residual "
        "disclosed, not explained).",
        lambda: mt(q(MEAS, metric=r"kv|bytes_per_token", sort_key="metric"),
                   [("metric", "metric"), ("value", "value"),
                    ("unit", "unit"), ("context", "context_length"),
                    ("source", "source_ref")]))

    add("t05_cache",
        "Cache ladder: cold vs warm (TTFT + reuse)",
        "Cold 1M 87.744 s (0.000% reuse) vs warm 0.226 s (99.919%) ≈ 388× "
        "TTFT reduction (C6 corrected from ≈390×; C11: warm 0.226 s is ~813 "
        "fresh tokens, not a 1M prefill). Warm-path t/s is a cache artifact. "
        "Rows: the DEC5 cold-prefill/warm-hit cache ladder (prefill_seconds/"
        "ttft_seconds) + every era's cold/warm TTFT and reuse rows.",
        lambda: mt(q(MEAS,
                     metric=r"cold_ttft|warm_ttft|reuse|ttft_reduction|"
                            r"prefill_seconds|ttft_seconds",
                     sort_key=("campaign", "experiment_id", "workload")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"),
                    ("workload", "workload"), ("metric", "metric"),
                    ("value", "value"), ("unit", "unit")]))

    # =======================================================================
    # 06 Quantization
    # =======================================================================
    add("t06_abba",
        "Three ABBA quantization/KV comparisons",
        "Calibration (calibrated NVFP4 expert scales), DQ8, and KV int8-vs-"
        "fp16: ABBA ×2. Acceptance shifts are distribution-change signals, "
        "not quality scores (this is not a quantization accuracy study). "
        "Rows are the curated comparison averages; per-pass ABBA detail "
        "remains in the published case-study narrative.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           workload_re=r"decode, (calibrated|DQ8|KV)"))

    add("t06_mxfp8",
        "MXFP8 rejection bundle",
        "Mean-decode −24.1% (FC1 context) and −71.6% (q4opt context) are "
        "different comparisons, never combined. Identity failures at sizes "
        "2/4/8; VRAM 98.1%; coexistence-infeasible at 128 GiB (114.6 GiB "
        "campaign-record demand vs the 13.4 GiB floor; the shipped "
        "coexistence row carries a separate estimated figure; decision "
        "record 006 reconciles the two).",
        lambda: mt(q(MEAS, metric=r"mxfp8|identity|coexist",
                     sort_key="metric"),
                   [("metric", "metric"), ("value", vdisp),
                    ("unit", "unit"), ("workload", "workload"),
                    ("source", "source_ref")]))

    add("t06_official_packs",
        "DEC7-D official engine-author pack (FP8 HC / IQ4_NL): decode + "
        "prefill",
        "Official-pack rows are identified by the recorded pack composition "
        "(FP8 HC experts / int8 dense / IQ4_NL n-gram), GPU0 bench arm. "
        "Revision trap (C26): DEC7 config D (rev 8d5b2768, sha256 82d6bdee) "
        "vs DEC8 q4opt config C (rev 4fb875b2, sha256 09bc931b): same byte "
        "size, different snapshots, never merged (hardware-and-software.md). "
        "DEC8 official-pack evaluation: the MXFP8 rejection bundle is "
        "t06_mxfp8; DEC8 pack rows are not separable by a data field here.",
        lambda: grid_table(
            [r for r in MEAS
             if re.search(r"FP8 HC|IQ4_NL", r.get("quantization") or "")],
            r"^decode_tps|^prefill_tps",
            context_order=["short", "32768", "250000", "500000",
                           "1000000"]))

    add("t06_kv_prec",
        "KV precision (int8 / fp16 / nvfp4 subtest)",
        "fp16 KV costs 8–10% decode / 5.4–5.9% prefill vs int8. The KV-nvfp4 "
        "subtest is single-rep (variance caveat attached); its workload mix "
        "is not comparable to the main ladder (NGC-021).",
        lambda: mt(q(MEAS, metric=r"kv|bytes_per|fp16|nvfp4",
                     sort_key="metric"),
                   [("metric", "metric"), ("value", "value"),
                    ("unit", "unit"), ("baseline", "baseline"),
                    ("source", "source_ref")]))

    # =======================================================================
    # 07 Speculative decoding
    # =======================================================================
    add("t07_width",
        "DEC4 spec-width sweep (2 / 4 / 6 / 8)",
        "Width is not monotonic: width-2 collapsed (conv −38.1 / struct "
        "−53.4 / prose −31.4, mean −41.0; C32 exact deficits, "
        "corrections.md) into an engine auto-tuner trap (mechanism recorded "
        "verbatim). Recorded rows: the width-2 collapse probe and the "
        "width-8 comparison anchor (conv); the per-workload deficits are "
        "the C32 correction record.",
        lambda: grid_table(MEAS, r"^decode_tps",
                           workload_re=r"spec width"))

    add("t07_mtp",
        "DEC4 MTP depth / window / suffix sweeps",
        "MTP depth 4/6/8; window 8192/32768/65536; suffix 0/3/5 at 131K. "
        "Per-run flags for the last two sweeps were recorded as directory "
        "names only (exact values are inference from naming).",
        lambda: grid_table(MEAS, r"^decode_tps",
                           experiment_re=r"^DEC4-SPEC-SWEEPS$"))

    add("t07_arms",
        "DEC5 drafter arms (plain / MTP / DFlash2 / peer-dflash2 0.50-0.50)",
        "DFlash2 spec-8 struct 3.42× plain at 95.4% acceptance "
        "(engine-reported, not externally validated). Struct fixtures are "
        "highly draftable: a workload-conditional ceiling, not a general "
        "decode rate. The peer-dflash2 0.50/0.50 third peer-share layout is "
        "identified in the campaign records but its sweep is not part of "
        "the published measurement set. DMTP is structurally unsupported "
        "(never measured).",
        lambda: grid_table(MEAS, r"^decode_tps",
                           workload_re=r"DFlash2 spec-8|plain \(no spec\)|"
                                       r"single MTP",
                           context_order=["262144", "1000000"]))

    add("t07_accept",
        "Acceptance ladders and production spec-8 acceptance",
        "Acceptance is engine-reported, not externally validated (standing "
        "caveat). Rendered DEC5 struct cells span 94.0–96.1% across ladder "
        "scopes; findings.md F2 quotes 94.0–95.2% for the long-decode "
        "single series vs MTP 70.9–78.1% (evidence RC1-R05..R09/R12/R14; "
        "MTP acceptance rows are not retained in the published set). CAND "
        "supersession 69.5%→75.0% stream-phase (C24 correction recorded; "
        "campaign-record narrative).",
        lambda: mt(q(MEAS, metric=r"accept", unit="%",
                     sort_key=("experiment_id", "workload")),
                   [("experiment", "experiment_id"),
                    ("workload", "workload"), ("context", "context_length"),
                    ("accept %", "value"), ("spec", "spec_config")]))

    # =======================================================================
    # 08 Concurrent serving
    # =======================================================================
    add("t08_dec7",
        "DEC7 concurrency grid (offered vs active, n=1..8, 2/8-slot)",
        "Offered-vs-active semantics are distinct (CMP7-008). A8 had a "
        "21/24-incomplete history and a 966.5-stale vs 933-valid correction "
        "(C23). Sustained multi-slot long-form curves and >8 slots were "
        "never measured.",
        lambda: mt(q(MEAS, metric=r"aggregate|concurrent|per_request",
                     sort_key=("experiment_id", "concurrency")),
                   [("experiment", "experiment_id"),
                    ("concurrency", "concurrency"),
                    ("workload", "workload"),
                    ("engine", "engine_version"),
                    ("semantics", "concurrency_semantics"),
                    ("metric", "metric"), ("value", "value"),
                    ("unit", "unit")]))

    add("t08_dec8_grids",
        "DEC8 concurrency grids (the n=8 dip is visible only in retained data)",
        "FC1 A short n1..n8 = 535.4/693.25/863.45/985.3/749.95 tok/s; the "
        "n=8 dip (749.95 vs 985.3 at n=4) is retained-only detail. Stream "
        "windows are conc 4; not continuous batching where stated.",
        lambda: mt(q(MEAS, metric=r"aggregate_tps",
                     sort_key=("experiment_id", "concurrency")),
                   [("experiment", "experiment_id"),
                    ("concurrency", "concurrency"),
                    ("workload", "workload"),
                    ("engine", "engine_version"),
                    ("aggregate tok/s", "value"), ("unit", "unit"),
                    ("semantics", "concurrency_semantics")]))

    add("t08_streams",
        "DEC8 stream absolutes (useful/h, pass rate, latency percentiles)",
        "Useful-work vs raw-token distinction is central (the fastest "
        "candidate was rejected on reliability, not speed). Latency "
        "percentiles are stream-window aggregates; W1-A latency fields are "
        "stream-relative positions (runner metric-semantics caveat).",
        lambda: mt(q(MEAS, metric=r"useful|pass_rate|latency|raw_tasks",
                     sort_key=("experiment_id", "metric")),
                   [("experiment", "experiment_id"), ("metric", "metric"),
                    ("model", "model"), ("gpu", "gpu_config"),
                    ("value", "value"), ("unit", "unit"),
                    ("workload", "workload")]))

    add("t08_instances",
        "Two-independent-instances and the journal-verified window",
        "1.93× aggregate decode (1,691.3 vs 878.0 tok/s) on a short-output "
        "128K retrieval task: not continuous batching, not sustained "
        "long-form. The F10 journal window is a 4-request ceiling "
        "(journal-verified observation).",
        lambda: "_The two-independent-instances records (1.93× aggregate "
                "decode, short-output 128K retrieval scope) are the "
                "t04_scaling rows in category 04: not continuous batching, "
                "not sustained long-form. The F10 supplemental concurrency "
                "window (4-request ceiling) is the journal-verified "
                "observation published in findings.md (F10); no separate "
                "measurement rows are retained for it._")

    # =======================================================================
    # 09 GPU power (watts-first)
    # =======================================================================
    add("t09_watt_records",
        "Published GPU-power records (all campaigns, watts)",
        "GPU telemetry scope, not wall power. The 600 W per-card figure "
        "is a configured limit, not consumption. Sampled peaks, window "
        "averages, and configured limits are distinct. GPU scope is as "
        "recorded per row (derived from the recorded scope statements where "
        "baseline rows predate the gpu_scope column); the 535–572 W band "
        "row is single-GPU scope for 1M decode runs; per-card attribution "
        "is not finer than recorded (power-and-efficiency.md).",
        lambda: mt(q(MEAS, unit="W", sort_key=("campaign", "experiment_id")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"),
                    ("metric", "metric"), ("value", vdisp),
                    ("gpu_scope", lambda r: _gpu_scope(r)),
                    ("gpu_scope_note", "limitations"),
                    ("window", "workload")]))

    add("t09_windows",
        "Recovered telemetry windows (per-card power / temp / VRAM / clocks)",
        "Re-derived from retained sampler files; GPU scope on every row. "
        "Era-verified sampling intervals: DEC5 ~1.001 s/GPU, DEC7 1.825 s "
        "observed (the campaign's \"1 Hz\" was the configured interval; "
        "C33), DEC8 1.000 s. DEC5 telemetry has no clock fields. The min-W "
        "column is omitted from the render: no retained window populated "
        "`min_w`.",
        lambda: tel_table(TEL,
                          [("campaign", "campaign"),
                           ("window", "window_label"),
                           ("gpu", "gpu"), ("samples", "samples"),
                           ("interval s", "sampling_interval_s"),
                           ("avg W", "avg_w"), ("max W", "max_w"),
                           ("temp max C", "temp_max_c"),
                           ("VRAM max MiB", "vram_max_mib")],
                          sort_key=lambda r: (r["campaign"],
                                              r["window_label"], r["gpu"])))

    add("t09_idle",
        "Idle references and floor treatments",
        "DEC5 derived idle windows (GPU1 ~16–27 W) are a historically "
        "grounded idle reference for the same cards; the DEC8 net-energy "
        "20 W floor is a labeled estimate from W1 observations (17.1–25.3 W), "
        "not an in-window bare-idle protocol.",
        lambda: tel_table(
            [r for r in TEL if r.get("gpu", "") in ("1", "gpu1")],
            [("campaign", "campaign"), ("window", "window_label"),
             ("gpu", "gpu"), ("avg W", "avg_w"),
             ("interval s", "sampling_interval_s")],
            sort_key=lambda r: (r["campaign"], r["window_label"])))

    add("t09_energy",
        "Secondary energy metrics (J/token, Wh/task): with corrections",
        "Energy is secondary to watts. The DEC7 J/token chain (126.58→102.36"
        "→79.59) uses measured wall time, so the C33 sampling-label error "
        "never entered its arithmetic; the recorded chain is not exactly "
        "reproducible (computation script not retained) but is corroborated "
        "within ±6%. C31 net-energy residuals are labelled UNRESOLVED. "
        "Every energy figure is GPU-scoped (GPU telemetry × client wall "
        "time); wall power is a separate boundary; see "
        "power-and-efficiency.md and the Whole-system AC wall-power "
        "category.",
        lambda: mt(q(MEAS, metric=r"energy|j_per|wh", sort_key="metric"),
                   [("metric", "metric"), ("value", "value"),
                    ("unit", "unit"), ("campaign", "campaign"),
                    ("limitations", "limitations")]))

    # =======================================================================
    # 10 VRAM & system memory
    # =======================================================================
    add("t10_peak_ladder",
        "Peak VRAM by context (the 1M headroom card)",
        "1M peak VRAM 31,358–31,418 MiB of 32,607 (3.6–3.8% headroom; "
        "measured, not guaranteed). Allocation ≠ resident ≠ peak. GPU1 VRAM "
        "bandwidth: failed probe read in 10 of 12 DEC4 runs; working reads "
        "1590/1592 GB/s in spec run-4/5 (C40); no systematic GPU1 "
        "characterization.",
        lambda: mt(q(MEAS, metric=r"peak_vram_mib|vram_peak_mib",
                     sort_key="context_length"),
                   [("experiment", "experiment_id"),
                    ("context", "context_length"), ("metric", "metric"),
                    ("value", vdisp), ("unit", "unit"),
                    ("gpu_scope", "gpu_scope")]))

    add("t10_slot",
        "8-slot peaks and FC1 saturation",
        "DEC7 8-slot peaks 28,894/30,554/30,432 MiB (C27 exact values) and "
        "the DEC7-D GPU0 peak 31,704 MiB live in the recovered telemetry "
        "windows (category 09, t09_windows), not in this table; the DEC8 "
        "FC1 VRAM 98.1% utilization (MXFP8 saturation) row renders below.",
        lambda: mt(q(MEAS, metric=r"peak_vram_mib|vram_peak_mib|mxfp8_vram|"
                            r"mxfp8_coexistence",
                     sort_key="experiment_id"),
                   [("experiment", "experiment_id"), ("metric", "metric"),
                    ("value", vdisp), ("unit", "unit"),
                    ("gpu_scope", "gpu_scope")]))

    add("t10_ram",
        "System RAM demand, swap, and MemAvailable floors",
        "ple-io-ram swap storm at 128 GiB (not viable; ple-io direct "
        "viable) is published negative-results narrative; the ple-io "
        "family rows are not part of the published measurement set. MXFP8 "
        "114.6 GiB peak demand (campaign record) vs the 13.4 GiB "
        "MemAvailable floor → coexistence infeasible; the shipped "
        "coexistence row carries a separate estimated figure; decision "
        "record 006 reconciles the two. Two cards are two independent "
        "32 GiB budgets.",
        lambda: mt(q(MEAS,
                     metric=r"coexistence_peak_demand|ram_demand|swap|"
                            r"mem_available",
                     sort_key="metric"),
                   [("metric", "metric"), ("value", vdisp),
                    ("unit", "unit"), ("campaign", "campaign"),
                    ("limitations", "limitations")]))

    add("t10_bandwidth",
        "Memory / VRAM / PCIe / peer bandwidth probes",
        "RAM non-temporal 81.9–85.9 GB/s across 93 guard files (checksum "
        "11.00); under-load 66–70 GB/s; VRAM 1,579–1,585 GB/s; PCIe "
        "27.3–28.4 GB/s; peer staged 24.8–25.1 GB/s. Band rows render as "
        "the recorded min–max range. Three RAM methodologies measure "
        "different access patterns; never compare across them.",
        lambda: mt(q(MEAS, unit="GB/s", sort_key="metric"),
                   [("metric", "metric"), ("value", vdisp),
                    ("unit", "unit"), ("campaign", "campaign"),
                    ("workload", "workload")]))

    # =======================================================================
    # 11 Quality & reliability
    # =======================================================================
    add("t11_suites",
        "Accuracy suites (DEC5 exploratory; DEC7 suite scores)",
        "Supplemental-exploratory context, not a ranking: n=1/cell, 1 task = 5.6/"
        "8.3 pp, off-condition floor effect, strict-shape scoring. The "
        "disputed dq6-int8 grader-v3 cell is excluded from headlines (both "
        "states published).",
        lambda: mt(q(MEAS, metric=r"score|suite|objective|coding|exact",
                     sort_key=("campaign", "experiment_id")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"), ("metric", "metric"),
                    ("value", "value"), ("unit", "unit")]))

    add("t11_correctness",
        "Correctness batteries (image / tools-call / burst / retrieval "
        "scores)",
        "Per-config correctness batteries; the v0.7.0 B tail-loss failure "
        "(2048–32768) is published (CMP7-005). Exploratory caveats apply. "
        "The tail-loss failure and the cancel/followup/reasoning battery "
        "outcomes are published narrative; no separate rows are retained "
        "for every subtest.",
        lambda: mt(q(MEAS,
                     metric=r"correct|burst|cancel|image|tools_call|"
                            r"followup|reasoning|retrieval",
                     sort_key=("campaign", "experiment_id")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"), ("metric", "metric"),
                    ("value", "value"), ("unit", "unit")]))

    add("t11_identity",
        "Identity failure records",
        "DEC8 MXFP8 identity failed at sizes 2/4/8 (row above). The DEC7 "
        "batch-identical A/B/C/D results at slots 2/4/8, the FC2 strict "
        "batch-identity failures (never a pass; NGC-016), and the "
        "v0.7.1+RadixArk production size-8 identity failure are published "
        "correctness-battery narrative (negative-results.md; CMP7). Per-slot "
        "KV byte accounting is in t05_kv.",
        lambda: mt(q(MEAS, metric=r"identit",
                     sort_key=("campaign", "experiment_id")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"), ("metric", "metric"),
                    ("value", "value"), ("unit", "unit"),
                    ("limitations", "limitations")]))

    add("t11_gates",
        "Production gates, tool-check, and retrieval-at-depth",
        "The production gate: candidate C +10% useful/h rejected (tool-class "
        "0.833 < 0.95; the 0.926 hold-band floor is a tool-class criterion → "
        "decisive fail, not hold; overall 0.9333 < 0.95 separately); the "
        "190/228 and window-level figures are campaign-record narrative "
        "(case study 2; NGC-008/009). Retrieval at depth is the only 1M "
        "quality evidence (retrieval-only). The model column labels each "
        "stream-window row's pack.",
        lambda: mt(q(MEAS,
                     metric=r"tool_reliability|pass_rate_tool|"
                            r"class_tool_tasks|retrieval_codes",
                     sort_key=("campaign", "experiment_id")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"), ("metric", "metric"),
                    ("model", "model"), ("value", "value"),
                    ("unit", "unit")]))

    # =======================================================================
    # 12 Engine upgrade regressions
    # =======================================================================
    add("t12_v070",
        "v0.7.0 decode regressions by context/workload",
        "conv/short −10.1%, conv/32K −29.6%, conv/250K −17.3%; prose faster "
        "+24.7%/+33.0% at 32K/250K (conv-specific; C28). One build per "
        "campaign; baseline-conditional A. The recorded row carries the "
        "per-context deltas in its limitations; the prose-faster result is "
        "the C28 correction narrative.",
        lambda: mt(q(MEAS, metric=r"v070",
                     sort_key=("context_length", "workload")),
                   [("metric", "metric"), ("value", "value"),
                    ("unit", "unit"), ("context", "context_length"),
                    ("workload", "workload")]))

    add("t12_tailloss",
        "v0.7.0 tail-loss defect record",
        "The tail-loss defect was fixed (intro 8d0062afc / fix 97c10413); "
        "B >2K results are unsuitable for useful-work comparisons. This is a "
        "closed defect, distinct from the OPEN post-1M TTFT tail.",
        lambda: "_The tail-loss defect record is published narrative: the "
                "v0.7.0 B tail-loss failure (2048–32768) in the correctness "
                "batteries (CMP7-005), fixed by intro 8d0062afc / fix "
                "97c10413. It is a closed defect, distinct from the OPEN "
                "post-1M TTFT tail (t12_ttft_tail). No separate measurement "
                "rows: the defect is a correctness-battery outcome, not a "
                "benchmark metric._")

    add("t12_ttft_tail",
        "v0.7.1 post-1M TTFT tail probe rounds",
        "OPEN and reproducible: +5.5 s on the next short request after a 1M "
        "context; −0.01/−0.05 s at 250K; baseline 0.2598 s median. No fix "
        "claim. Probe rounds are replicate-level detail (CMP7-006).",
        lambda: mt(q(MEAS, metric=r"ttft_probe_delay|ttft_tail_after",
                     sort_key="experiment_id"),
                   [("experiment", "experiment_id"), ("metric", "metric"),
                    ("value", "value"), ("unit", "unit"),
                    ("limitations", "limitations")]))

    add("t12_collapse",
        "1M-struct collapse and acceptance ranges",
        "1M-struct decode records (v0.7.3 era): production confirmation "
        "24.1 tok/s median (n=3): the collapse value; the n=1 "
        "variance-flagged probes recorded at 1M-struct span 21.7–191.7 "
        "tok/s across arms and builds (quant column: FC1 NVFP4 191.7 / "
        "MXFP8 151.9; 1M-PROBES 144.6 and 146.6 as-recorded; Q4OPT a-arm "
        "137.6; c-arm 21.7 NVFP4 / d-arm 21.7 MXFP8). Probe values are "
        "arm- and build-conditional; keep scopes attached, D-6I-3. The "
        "acceptance ranges (B 61–72% vs A 68–82%) are the DEC7 v0.7.0 "
        "A/B correction record (C28 exact); DEC7 acceptance rows render "
        "in t07_accept.",
        lambda: mt(q(MEAS,
                     metric=r"struct_1m_decode|^decode_tps$",
                     workload=r"struct", context=r"1000000",
                     sort_key="experiment_id"),
                   [("experiment", "experiment_id"), ("metric", "metric"),
                    ("quant", "quantization"), ("value", "value"),
                    ("unit", "unit"), ("limitations", "limitations")]))

    # =======================================================================
    # 13 CPU & system tuning
    # =======================================================================
    add("t13_nulls",
        "Null-optimization results (CCD / governor / workers)",
        "The recorded CPU expert-pool "
        "workers null (row above): zero scaling 8→31 (spread 0.16%), decode "
        "224.3–224.4 tok/s across configs: the pipeline is GPU/prefill-"
        "bound. The CCD pinning/grouping null (~0%, ±1%; activation "
        "verified in engine logs) and the DEC4 governor comparison null are "
        "published negative-results narrative (negative-results.md; "
        "findings.md; limitations.md). The DEC4 worker duplicate dirs are "
        "one experiment (D-6I-4); their configuration-comparison decode "
        "rows render in the category 02/07 DEC4 probe tables.",
        lambda: mt(q(MEAS, workload=r"workers|expert-pool",
                     sort_key="measurement_id", limit=8),
                   [("campaign", "campaign"),
                    ("metric", "metric"), ("value", vdisp),
                    ("unit", "unit"), ("limitations", "limitations")]))

    add("t13_affinity",
        "CPU affinity masks and the advanced 8-arm sweep",
        "Masks A=0-31 / B=0-7,16-23 / C=8-15,24-31 / D=interleaved-16 "
        "(config column = arm labels, two passes each); the published "
        "aggregate conclusion: single-CCD −2…−5% struct, interleaved ≈ "
        "full machine; the E-01 repeat's arm-to-arm variance is wider "
        "(C-arm struct ≈ flat vs A). The per-arm RAM bandwidth detail "
        "(67–74 GB/s) for the affinity-advanced 8-arm repeat is retained "
        "campaign detail, not part of the published measurement set.",
        lambda: mt(q(MEAS, experiments=["DEC4-AFFINITY-ADV"],
                     metric=r"decode|affinity|mask",
                     sort_key=("workload", "experiment_id")),
                   [("experiment", "experiment_id"), ("workload", "workload"),
                    ("metric", "metric"), ("config", "spec_config"),
                    ("value", "value"), ("unit", "unit")]))

    add("t13_bandwidth",
        "Per-arm RAM bandwidth and host memory probes",
        "Host non-temporal bandwidth 81.9–85.9 GB/s across 93 guard files "
        "(checksum 11.00); under-load 66–70 GB/s. Three RAM methodologies "
        "coexist; never compare across them. GPU1 VRAM bandwidth: failed "
        "probe read in 10 of 12 runs; working reads 1590/1592 GB/s in spec "
        "run-4/5 (C40).",
        lambda: mt(q(MEAS, unit="GB/s", sort_key="metric"),
                   [("metric", "metric"), ("value", vdisp),
                    ("unit", "unit"), ("workload", "workload")]))

    add("t13_fma",
        "Per-core FMA sanity (500M-iteration AVX2 loop)",
        "The summary row records 442.0–445.0 ms across cores 0–15 "
        "(uniform; published summary figure 442.0, RC1-S10). The 48 "
        "per-core rows (3 rounds × cores 0–15, 442.0–443.1 ms) are "
        "retained campaign detail, not part of the published measurement "
        "set. No AVX-512 (the engine warned AVX-2 every run).",
        lambda: mt(q(MEAS, metric=r"^fma", sort_key="experiment_id"),
                   [("metric", "metric"), ("value", vdisp),
                    ("unit", "unit"), ("sample_count", "sample_count")]))

    # =======================================================================
    # 14 P2P & PCIe
    # =======================================================================
    add("t14_layers",
        "Three-layer P2P verdict card (connectivity / enabled / engine)",
        "Peer staged-copy "
        "24.8–25.1 GB/s (microbenchmark); head-transport ~2× faster peer copy "
        "(T=1 23.969 vs 51.381 µs; T=8 134.414 vs 265.140; parity PASS; "
        "greedy identity SHA256-identical); engine-level zero end-to-end gain "
        "(~1% noise). No P2P inference-speedup claim exists. Non-stock: "
        "upstream third-party patch (credited); installed-module provenance "
        "SHA-256-verified against the retained compiled module (documented "
        "in hardware-and-software.md).",
        lambda: mt(q(MEAS, metric=r"p2p|peer|pcie|staged|copy|transport",
                     sort_key=("campaign", "experiment_id")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"), ("metric", "metric"),
                    ("value", vdisp), ("unit", "unit")]))

    add("t14_transport",
        "Head-transport A/B and timing distributions",
        "µs distributions (mean/median/p90) per T=0..8 × early/late × 2 "
        "transports × 2 reps are retained campaign detail (not part of the "
        "published measurement set; e.g. host early T=0 mean 3476.989 µs, "
        "p90 5361.824). The experimental engine had no build stamp "
        "(de2c27d1 unstamped).",
        lambda: "_The published transport verdict (direct-vram wins only "
                "T=1–2; mapped-host wins T≥5 and aggregate wall) is in "
                "negative-results.md §2; the timing tables add retained "
                "per-cell context, not new claims._")

    add("t14_stress",
        "Peer-transport stress (bitwise parity, no-hang)",
        "Peer-transport stress evidence: no hang, 0 aborted, bitwise equal "
        "(mapped-host vs direct-vram) across the recorded window modes; the "
        "duplicate-dir fact is published (negative-results.md §7 item 11). "
        "Correctness evidence beyond the published summary.",
        lambda: "_The raw per-window µs rows are not part of the published "
                "measurement set (a documented recovery-scope boundary, "
                "not a data gap): the published stress summary (no hang, "
                "0 aborted, bitwise parity held on both transports) is "
                "negative-results.md §2; the duplicate-directory fact is "
                "§7 item 11. This table carries no rows by design._")

    add("t14_pcie",
        "PCIe probes and expert-reads-over-PCIe",
        "PCIe probe 27.3–28.4 GB/s; Gen4 x16 negotiated; no NVLink; no Gen5 "
        "data (platform ceiling Gen4 x16). Expert-reads-over-PCIe 12.6–74.7% "
        "overall (C7 corrected). H100 APM logs excluded (wrong host).",
        lambda: mt(q(MEAS, metric=r"pcie|expert|reads", sort_key="metric"),
                   [("metric", "metric"), ("value", vdisp),
                    ("unit", "unit"), ("campaign", "campaign"),
                    ("workload", "workload")]))

    # =======================================================================
    # 15 Negative & inconclusive
    # =======================================================================
    add("t15_detail",
        "Retained negative-result detail",
        "Cache-thrash matrix (A concurrent-session 21.4 t/s 0% reuse vs D "
        "61.1 t/s 49.955%); width-2 collapse; MXFP8 bundle; 1M-struct "
        "collapse; ple-io-ram swap storm; FC2 batch-identity failures; E-phase "
        "deferred; DMTP unsupported; KV-nvfp4 single-rep.",
        lambda: mt(q(MEAS, metric=r"thrash|collapse|fail|abort|swap|storm|"
                             r"reject|null|negative|deficit",
                     sort_key=("campaign", "experiment_id")),
                   [("campaign", "campaign"),
                    ("experiment", "experiment_id"), ("metric", "metric"),
                    ("value", "value"), ("unit", "unit")]))

    add("t15_open",
        "Open / unresolved items (status labeled)",
        "The 7× platform fault is UNDIAGNOSED (no causal claim); the v0.7.1 "
        "post-1M TTFT tail is OPEN; C31 net-energy residuals UNRESOLVED; "
        "cross-ladder divergence cause not recorded; DEC1 attribution "
        "UNRESOLVED (C34); wall-power correlation is retrospective "
        "(whole-system AC-input telemetry recorded continuously "
        "2026-10-27 -> 2026-12-17; see power-and-efficiency.md and the "
        "Whole-system AC wall-power category); GPU tuning applicability "
        "under separate investigation.",
        lambda: mt(q(MEAS, metric=r"open|unresolved|residual|drift|fault|"
                             r"collapse|undiagnosed",
                     sort_key="campaign"),
                   [("campaign", "campaign"), ("metric", "metric"),
                    ("value", "value"), ("unit", "unit"),
                    ("limitations", "limitations")]))

    add("t15_historical",
        "Historical-era reference values (DEC1 + NInfer; attributed, "
        "separate table)",
        "NInfer-era and DEC1 historical values are kept in "
        "historical-references.csv with attribution + re-verifiability "
        "caveats; not controlled comparisons against the campaigns. DEC1 "
        "engine/model attribution is UNRESOLVED (C34). Empty value cells "
        "are DEC1 multi-rate configuration rows (e.g. the prefill rows: "
        "3× fresh ~19.1k-token prefills at 8143/8294/8300 tok/s recorded "
        "in the dataset's config text); rates are preserved verbatim, "
        "not re-aggregated.",
        lambda: his_table(HIS,
                          [("era", "era"), ("model", "model"),
                           ("metric", "metric"), ("value", "value"),
                           ("unit", "unit"),
                           ("re-verifiable", "independently_reverifiable")],
                          sort_key=lambda r: (r["era"], r["metric"])))

    add("t15_published",
        "Published negative-results pointers",
        "The canonical narrative is negative-results.md (per-entry structure: "
        "expectation → observed → concluded → unknown). This category adds "
        "the retained detail tables + open-items status; it does not replace "
        "the published narrative.",
        lambda: "_See [negative-results.md](../negative-results.md) for the "
                "canonical narrative; the tables above add the retained "
                "per-cell detail and open-items status._")

    # =======================================================================
    # 16 Whole-system AC wall power
    # =======================================================================
    WS = H["WS"]

    add("t16_idle",
        "Whole-system idle power (qualified idle windows)",
        "Qualified idle 2-hour windows: >=7,080 s supported, max <250 W, "
        "GPU utilization <10%, VRAM coverage >=50%. Sliding and "
        "non-overlapping bases are reported separately. Scope: whole-system "
        "AC power at the metered wall outlet. Bare-VRAM evidence is a "
        "single non-overlapping window - indicative only, never an "
        "equivalence claim.",
        lambda: tel_table(WS["idle"],
                          [("population", "population"),
                           ("basis", "basis"),
                           ("windows", "n_windows"),
                           ("median W", "median_tw_w"),
                           ("q1 W", "q1_tw_w"), ("q3 W", "q3_tw_w"),
                           ("quietest W", "quietest_tw_w"),
                           ("quietest window (UTC)",
                            "quietest_window_start_utc")],
                          sort_key=lambda r: (r["population"], r["basis"])))

    add("t16_sustained",
        "Sustained-load thresholds: unbroken runs vs merged clusters",
        "Runs are unbroken qualifying samples (inter-sample gap <=45 s, "
        "reset on any below-threshold sample); clusters are 300 s merged "
        "spans and are not uninterrupted operation. Scope: whole-system AC "
        "power at the metered wall outlet; sampled maxima are not "
        "instantaneous sub-second electrical transients.",
        lambda: tel_table([r for r in WS["sustained"]
                           if r["kind"] == "threshold_summary"],
                          [("threshold W", "threshold_w"),
                           ("clusters", "clusters_300s_merge"),
                           ("runs", "qualifying_runs"),
                           ("longest run s", "longest_run_span_s"),
                           ("run samples", "longest_run_samples"),
                           ("supported s", "supported_time_s"),
                           ("tw in runs W", "tw_mean_during_runs_w")],
                          sort_key=lambda r: float(r["threshold_w"])))

    add("t16_nov12",
        "November high-load cluster: runs and interruptions",
        "The 35,475 s merged cluster decomposes into 6 unbroken runs with 5 "
        "interruptions (45, 225, 45, 195, 60 s); the cluster span is never "
        "described as uninterrupted operation.",
        lambda: tel_table([r for r in WS["sustained"]
                           if r["kind"] == "cluster_detail"],
                          [("cluster start (UTC)", "cluster_start_utc"),
                           ("cluster end (UTC)", "cluster_end_utc"),
                           ("span s", "cluster_span_s"),
                           ("runs", "qualifying_runs"),
                           ("interruptions s", "interruptions_s"),
                           ("supported run s", "supported_time_s")]))

    add("t16_peaks",
        "Highest sampled wall-power observations",
        "Top retained observations with attribution basis. Sampled maxima "
        "(30 s source / 15 s scrape cadence) are not instantaneous "
        "sub-second electrical transients; FC2 single-arm AC reconstruction "
        "is unavailable (short intervals dominated by system idle).",
        lambda: tel_table(WS["peaks"],
                          [("rank", "rank"), ("peak (UTC)", "t_max_utc"),
                           ("W", "max_w"), ("cluster s", "cluster_span_s"),
                           ("runs", "n_runs_in_cluster"),
                           ("longest run s", "longest_run_span_s"),
                           ("attribution", "attribution")],
                          sort_key=lambda r: int(r["rank"])))

    add("t16_matched",
        "Matched campaign windows: AC wall vs combined GPU board (highlights)",
        "Common-support matched windows (highlights: DEC7 long windows). "
        "The curated 72-window dataset is "
        "[whole-system-matched-gpu-wall.csv](../data/"
        "whole-system-matched-gpu-wall.csv): 62 matched, 10 unavailable "
        "(<60 s, blank derived columns), 2 short dual-int8 windows retain "
        "negative residuals (30 s wall-source vs 15 s GPU cadence "
        "aliasing). Residual watts are the unattributed whole-platform "
        "remainder - never CPU power.",
        lambda: tel_table([r for r in WS["matched"]
                           if r["artifact_ref"].endswith(
                               ("A-telemetry.jsonl", "C-telemetry.jsonl"))
                           and r["classification"] == "matched"],
                          [("campaign", "campaign"),
                           ("window (UTC)", "window_start_utc"),
                           ("matched s", "matched_duration_s"),
                           ("wall tw W", "wall_tw_w"),
                           ("GPU0 tw W", "gpu0_tw_w"),
                           ("GPU1 tw W", "gpu1_tw_w"),
                           ("combined W", "gpu_combined_tw_w"),
                           ("residual W", "residual_w"),
                           ("GPU share %", "gpu_share_pct")],
                          sort_key=lambda r: r["artifact_ref"]))

    add("t16_efficiency",
        "DEC8 q4opt gross-AC efficiency vs published GPU-scope net",
        "Gross whole-system AC per task (metered outlet; clamped step "
        "integration over [first_completion, last_completion)) with "
        "attempted and successful denominators, beside the published "
        "GPU-board net figure. The scopes are separate and never compared "
        "across scopes; no estimated AC idle floor is subtracted.",
        lambda: tel_table(WS["efficiency"],
                          [("stream", "stream"), ("span s", "span_s"),
                           ("attempted", "attempted_tasks"),
                           ("successful", "successful_tasks"),
                           ("tokens attempted",
                            "completion_tokens_attempted_total"),
                           ("tokens successful",
                            "completion_tokens_successful_total"),
                           ("tw mean W", "tw_mean_w"),
                           ("gross AC Wh", "gross_ac_wh"),
                           ("Wh/attempted", "wh_per_attempted_task"),
                           ("Wh/successful", "wh_per_successful_task"),
                           ("tok/kWh (attempted)",
                            "completion_tok_per_kwh_attempted_total"),
                           ("published GPU net Wh/successful",
                            "published_gpu_scope_net_wh_per_successful_task")],
                          sort_key=lambda r: r["stream"]))

    add("t16_energy",
        "Energy-counter reconciliation segments",
        "Internal consistency between two signals from the same meter "
        "(integrated stored active power vs cumulative counter), not "
        "external lab calibration. Segments are gap-free (>45 s split); "
        "counter edges matched to the nearest stored sample (|offset| <=30 "
        "s). Segments with >=2% differences are flagged (short-segment "
        "cadence quantization / transitional-load sampling error).",
        lambda: tel_table(WS["energy"],
                          [("segment start (UTC)", "segment_start_utc"),
                           ("nominal s", "nominal_s"),
                           ("supported s", "supported_s"),
                           ("integrated Wh", "integrated_wh"),
                           ("counter Wh", "counter_delta_wh"),
                           ("diff %", "diff_pct"),
                           ("flag", "flag")],
                          sort_key=lambda r: r["segment_start_utc"]))

    add("t16_ledger",
        "Gap ledger (>45 s) and record support",
        "Every stored gap >45 s with classification, plus the record "
        "summary: supported share of nominal span and the ledger identity "
        "(sum of gaps == nominal - supported). Counter resets: 0.",
        lambda: tel_table(WS["ledger"],
                          [("kind", "kind"), ("start (UTC)", "gap_start_utc"),
                           ("end (UTC)", "gap_end_utc"),
                           ("gap s", "gap_s"),
                           ("classification", "classification"),
                           ("supported s", "supported_s"),
                           ("coverage %", "coverage_pct")],
                          sort_key=lambda r: (r["kind"], r["gap_start_utc"])))
#!/usr/bin/env python3
"""Deterministic integration of the 2026-12-18→20 campaign records into the
canonical evidence dataset, plus the research-integrity metadata extension.

Steps (idempotent; no timestamps; no randomness; stable ordering):

1. SCHEMA EXTENSION — appends the research-integrity columns (RI_COLS) to
   measurements.csv. Strictly additive: every pre-existing row keeps its
   measurement_id, evidence_id, and all original values.

2. METADATA RECONSTRUCTION — fills the new columns for pre-existing rows
   ONLY where a shipped, citable source documents the value. Every rule and
   its source is documented in schema.md ("Research-integrity metadata
   extension"). Empty = unrecorded; nothing is invented.

3. CAMPAIGN INTEGRATION — converts the six campaign JSON records (Basalt
   v0.8.0 single-GPU + lossless tuning + RadixArk re-conversion + 7-of-7
   isolation; DFlash2 domain adaptation + model soup + v0.10.0
   verification; Muse Glimmer vs Qwen4) into evidence-index rows and
   measurement rows. The campaign JSONs remain the source artifacts
   (referenced by source_ref). No measurement is ingested twice: the Qwen4
   v0.10.0 baseline values measured 2026-12-19 live once, under the
   DFlash2 campaign (DF2-005); the Muse campaign cross-references them.

4. TELEMETRY — the three retained Muse arm telemetry windows become
   telemetry-summaries.csv rows (GPU scope on every row; never wall power).

Verification levels: rows extracted programmatically from a retained
campaign JSON carry `script-verified` (the integration script is the
deterministic parser; the campaign-report tables were cross-checked against
the JSONs during integration — see schema.md). Rows whose values are
recorded in a shipped campaign report table but NOT retained in the
campaign JSON carry `direct-open` with an explicit provenance note in
`limitations`.

Usage:
    python3 integrate_recent_campaigns.py          # integrate in place
    python3 integrate_recent_campaigns.py --check  # regenerate to a temp
                                                    # file and byte-compare;
                                                    # exit 1 on drift
"""

import csv
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

MEAS_PATH = os.path.join(HERE, "measurements.csv")
EVID_PATH = os.path.join(HERE, "evidence-index.csv")
TEL_PATH = os.path.join(HERE, "telemetry-summaries.csv")

# --- campaign identifiers (validator vocabularies extended in lockstep) ---
C_V080 = "V080-SINGLE-GPU"
C_DF2 = "DF2-DOMAIN-ADAPT"
C_MGG = "MGG-VS-QWEN4"

# --- research-integrity columns (additive; schema.md documents each) ------
RI_COLS = [
    # MODEL IDENTITY
    "model_family", "model_exact", "model_variant", "architecture",
    "total_params_b", "active_params_b", "variant_class", "pack_provider",
    "calibration_variant", "drafter_model",
    # QUANTIZATION (weight and KV-cache dimensions are separate; never
    # merged; the recorded free-text `quantization` column stays
    # authoritative for the full mixed configuration)
    "weight_quant", "dense_quant", "kv_quant", "activation_quant",
    "drafter_quant",
    # ENGINE AND SERVING
    "engine_build", "serving_mode", "max_running_requests", "batch_config",
    "spec_method", "spec_width", "spec_depth", "tuning_config",
    # HARDWARE
    "gpu_model", "gpu_count", "vram_capacity_mib", "pcie_config",
    "p2p_status", "power_limit_w", "hardware_tuning",
    # WORKLOAD TOKEN ACCOUNTING (nominal target vs actual tokenized input)
    "context_nominal", "context_actual_tokens", "output_tokens",
    # EVALUATION DISPOSITION
    "disposition",
]

# Platform constants documented in hardware-and-software.md / schema.md
# ("All campaigns ran on the same physical platform").
PLATFORM = {
    "gpu_model": "RTX 5090",
    "vram_capacity_mib": "32607",
    "pcie_config": "gen4-x16",
    "hardware_tuning": "lact-nonstock",
}

GPU_COUNT_MAP = {
    "single": "1",
    "dual-peer": "2",
    "dual-layer-split": "2",
    "independent-instances": "2",
}

POWER_SCOPE = ("GPU telemetry (nvidia-smi sampling); GPU-scope, never "
               "whole-system wall power; the 600 W figure is a configured "
               "limit, not consumption")


def fnum(x):
    """Recorded-precision formatting: no invented digits, no trailing .0."""
    if x is None:
        return ""
    if isinstance(x, bool):
        return "1" if x else "0"
    if isinstance(x, int):
        return str(x)
    fx = float(x)
    if fx.is_integer():
        return str(int(fx))
    return repr(fx)


def _fill(row, col, val):
    """Fill only when empty: reconstruction never overwrites a recorded or
    previously reconstructed value."""
    if val is not None and val != "" and not (row.get(col) or "").strip():
        row[col] = str(val)


def reconstruct(row):
    """Documented reconstruction rules for pre-existing rows (schema.md,
    'Research-integrity metadata extension'). Fills empty cells only."""
    camp = row.get("campaign", "")
    model = row.get("model", "") or ""
    quant = row.get("quantization", "") or ""
    ev = row.get("engine_version", "") or ""
    spec_cfg = row.get("spec_config", "") or ""
    gpu_cfg = row.get("gpu_config", "") or ""
    text = " ".join((row.get(k) or "") for k in
                    ("workload", "baseline", "limitations", "derivation"))
    low = text.lower()

    for k, v in PLATFORM.items():
        _fill(row, k, v)
    if camp != "DEC1-HISTORICAL":
        # Owner-confirmed enabled throughout benchmarking; the DEC1 driver
        # state is unrecorded (hardware-and-software.md).
        _fill(row, "p2p_status", "patched-enabled")
        # hardware-and-software.md platform paragraph (benchmark era).
        _fill(row, "power_limit_w", "600")

    mlow = model.lower()
    # Comparison rows ("X vs Y") describe TWO configurations; the
    # single-valued identity/quantization columns stay unrecorded for
    # them rather than picking one side.
    comp = " vs " in mlow
    fam = ""
    if "qwen4" in mlow:
        fam = "Qwen4-35B-A3B"
    elif "flash" in mlow:
        fam = "Qwen3.8-FlashNext"
    if not fam and camp in ("DEC5-QWEN4", "DEC7-ENGINE-PACK",
                            "DEC8-NEXTGEN"):
        # Campaign-era inference (documented in schema.md): the DEC5
        # study and the DEC7/DEC8 engine/pack comparisons are Qwen4-
        # family campaigns ("later engine/pack-comparison campaigns on
        # the current model family", findings.md); rows whose recorded
        # model text names another family were caught above. DEC1
        # (attribution UNRESOLVED) and NInfer-era rows are excluded.
        fam = "Qwen4-35B-A3B"

    if fam:
        _fill(row, "model_family", fam)
        _fill(row, "model_exact", fam)
        if fam == "Qwen4-35B-A3B":
            _fill(row, "architecture", "moe")
            _fill(row, "total_params_b", "35")
            _fill(row, "active_params_b", "3")

    # Pack-variant slug from the recorded model string (hash when present).
    hm = re.search(r"\b([0-9a-f]{8})\b", model)
    h = hm.group(1) if hm else ""
    v = ""
    if "dq8" in mlow:
        v = "radixark-dq8" + (("-" + h) if h else "")
    elif "radixark" in mlow:
        v = "radixark-nvfp4" + (("-" + h) if h else "")
    elif "mxfp8" in mlow:
        v = "official-mxfp8" + (("-" + h) if h else "")
    elif "standard" in mlow:
        v = "standard-nvfp4"
    elif "official" in mlow:
        v = ("official-nvfp4" if ("nvfp4" in mlow or h == "09bc931b")
             else "official") + (("-" + h) if h else "")
    elif "flash" in mlow:
        v = "flashnext" + (("-" + h) if h else "")
    if comp:
        v = ""
    _fill(row, "model_variant", v)

    if v.startswith("radixark-nvfp4"):
        _fill(row, "pack_provider", "RadixArk")
        _fill(row, "calibration_variant", "modelopt-calibrated")
    elif v.startswith("radixark-dq8"):
        _fill(row, "pack_provider", "RadixArk")
    elif v.startswith("official"):
        _fill(row, "pack_provider", "engine-author")
        if h == "09bc931b":
            _fill(row, "calibration_variant", "error-feedback-gptq")
    elif v == "standard-nvfp4":
        _fill(row, "calibration_variant", "unrecorded")

    if not comp and not (row.get("variant_class") or "").strip():
        _fill(row, "variant_class", "base")

    qlow = quant.lower()
    if "nvfp4" in qlow and "mxfp8" not in qlow:
        _fill(row, "weight_quant", "nvfp4")
    elif "mxfp8" in qlow and "nvfp4" not in qlow:
        _fill(row, "weight_quant", "mxfp8")
    if "q6_k" in qlow or "dq6_k" in qlow:
        _fill(row, "dense_quant", "q6_k")
    elif "q8_0" in qlow or "dq8" in qlow:
        _fill(row, "dense_quant", "q8_0")
    elif "int8 dense" in qlow:
        _fill(row, "dense_quant", "int8-row")
    if re.search(r"kv int8", qlow):
        _fill(row, "kv_quant", "int8")
    elif re.search(r"kv fp16", qlow):
        _fill(row, "kv_quant", "fp16")

    bm = re.search(r"@\s*([0-9a-f]{7,})", ev)
    if bm:
        _fill(row, "engine_build", bm.group(1))

    sl = spec_cfg.lower()
    if "drafter=dflash2" in sl:
        _fill(row, "spec_method", "dflash2")
        _fill(row, "drafter_model", "dflash2-395m")
        wm = re.search(r"spec=(\d+)", sl)
        if wm:
            _fill(row, "spec_width", wm.group(1))
    elif "drafter=mtp" in sl:
        _fill(row, "spec_method", "mtp")
        _fill(row, "drafter_model", "mtp")
        dm = re.search(r"depth=(\d+)", sl)
        if dm:
            _fill(row, "spec_depth", dm.group(1))
    elif re.search(r"(?<![\w])width=(\d+)", sl):
        wm = re.search(r"width=(\d+)", sl)
        _fill(row, "spec_width", wm.group(1))
    elif "suffix=" in sl:
        _fill(row, "spec_method", "suffix-drafts")
    elif "drafter=plain" in sl:
        _fill(row, "spec_method", "plain")
        _fill(row, "drafter_model", "none")
    if not (row.get("spec_method") or "").strip():
        if re.search(r"plain \(no spec\)", low):
            _fill(row, "spec_method", "plain")
            _fill(row, "drafter_model", "none")

    mm = re.search(r"--max-running\s+(\d+)", text)
    if mm:
        _fill(row, "max_running_requests", mm.group(1))

    if "996,223" in text or "996223" in text:
        _fill(row, "context_actual_tokens", "996223")
        _fill(row, "context_nominal", "1M-target")
    if "118–125" in text or "118-125" in text:
        _fill(row, "output_tokens", "118-125")

    gc = GPU_COUNT_MAP.get(gpu_cfg.strip().lower(), "")
    if gc:
        _fill(row, "gpu_count", gc)


# --- row construction ------------------------------------------------------

def mk(defaults, **over):
    row = {c: "" for c in ALL_COLS}
    row.update(defaults)
    row.update({k: v for k, v in over.items() if v is not None})
    return row

# ===========================================================================
# Campaign 1: Basalt v0.8.0 single-GPU evaluation (V080-SINGLE-GPU)
# Sources: data/basalt-v0.8.0-single-gpu.json (matrix),
#          data/basalt-v0.8.0-lossless-tuning.json (tuning sweep),
#          data/basalt-v0.8.0-radixark-reconvert.json (gates + re-conversion),
#          data/basalt-v0.8.0-radixark-7of7.json (isolation campaign).
# ===========================================================================

V080_HW = "reference workstation (see hardware-and-software.md)"
V080_BUILD = {"v0.7.1": "7f065b409ba3", "v0.8.0": "bb70ebecd4"}
# The reconvert JSON's acceptance-suite key was renamed to a neutral
# public identifier in phase 3 (coordinated with the JSON artifact); the
# former internal alias no longer appears anywhere in the published tree.
V080_ACC_KEY = "research_c_acceptance"

# Pack identity table (V080 report §2/§5 + perf README pack provenance).
V080_PACKS = {
    "radixark-nvfp4": {
        "model": "Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8)",
        "model_variant": "radixark-nvfp4-d8766aa8",
        "quantization": "NVFP4 experts + Q6_K dense; KV int8",
        "pack_provider": "RadixArk",
        "calibration_variant": "modelopt-calibrated",
        "weight_quant": "nvfp4", "dense_quant": "q6_k",
        "drafter_quant": "bf16-raw",
    },
    "official-nvfp4": {
        "model": "Qwen4-35B-A3B official NVFP4 (09bc931b)",
        "model_variant": "official-nvfp4-09bc931b",
        "quantization": ("NVFP4 experts + int8-row dense + FP8 HC + "
                         "IQ4_NL table; KV int8"),
        "pack_provider": "engine-author",
        "calibration_variant": "error-feedback-gptq",
        "weight_quant": "nvfp4", "dense_quant": "int8-row",
        "drafter_quant": "q8_0-tensors",
    },
    "official-mxfp8": {
        "model": "Qwen4-35B-A3B official MXFP8 (70435cde)",
        "model_variant": "official-mxfp8-70435cde",
        "quantization": "MXFP8 experts; KV int8",
        "pack_provider": "engine-author",
        "calibration_variant": "",
        "weight_quant": "mxfp8", "dense_quant": "int8-row",
        "drafter_quant": "q8_0-tensors",
    },
    "radixark-dq8": {
        "model": "Qwen4-35B-A3B RadixArk DQ8 (48994d84)",
        "model_variant": "radixark-dq8-48994d84",
        "quantization": "NVFP4 experts + Q8_0 dense; KV int8",
        "pack_provider": "RadixArk",
        "calibration_variant": "",
        "weight_quant": "nvfp4", "dense_quant": "q8_0",
        "drafter_quant": "",
    },
}


def v080_defaults(version, pack_key, drafter, extra=None):
    d = {
        "campaign": C_V080,
        "hardware": V080_HW,
        "engine_version": f"basalt {version} @ {V080_BUILD[version]}",
        "engine_build": V080_BUILD[version],
        "model_family": "Qwen4-35B-A3B",
        "model_exact": "Qwen4-35B-A3B",
        "architecture": "moe",
        "total_params_b": "35",
        "active_params_b": "3",
        "variant_class": "control" if version == "v0.7.1" else "base",
        "kv_quant": "int8",
        "serving_mode": "bench",
        "spec_method": drafter,
        "spec_width": "8",
        "spec_config": f"drafter={drafter};spec=8",
        "drafter_model": ("dflash2-395m" if drafter == "dflash2"
                          else "mtp"),
        "gpu_model": "RTX 5090", "gpu_count": "1",
        "vram_capacity_mib": "32607", "pcie_config": "gen4-x16",
        "p2p_status": "patched-enabled", "power_limit_w": "600",
        "hardware_tuning": "lact-nonstock",
        "gpu_config": "single", "gpu_scope": "gpu1",
        "stat_summary": "single",
        "data_class": "empirical",
        "verification_class": "MEASURED",
        "verification_level": "script-verified",
        "measurement_date": "2026-12-18",
        "sample_count": "1 run (seed 42)",
    }
    d.update(V080_PACKS[pack_key])
    if extra:
        d.update(extra)
    return d


def v080_run_rows(rec, version, pack_key, drafter, eid, ref, exp,
                  defaults_extra=None):
    """Per-run bench rows of one matrix/tuning/reconvert record."""
    d = v080_defaults(version, pack_key, drafter, defaults_extra)
    d["evidence_id"] = eid
    d["campaign"] = C_V080
    rows = []
    base_limits = ("single run; GPU 0 isolated on v0.7.1 production serving "
                   "during the matrix/tuning runs")
    for depth in ("16384", "32768", "65536", "131072"):
        key = f"pp{depth}_tps"
        if key not in rec:
            continue
        rows.append(mk(d, evidence_id=eid, campaign=C_V080,
                      metric="prefill_tps", value=fnum(rec[key]),
                      unit="tok/s",
                      workload="basalt-bench prefill ladder (seed 42)",
                      context_length=depth, source_ref=ref,
                      limitations=base_limits + "; cold prefill at the "
                      "recorded prompt depth", experiment_id=exp))
    for fx in ("conv", "struct", "prose"):
        rows.append(mk(d, metric="decode_tps_" + fx,
                      value=fnum(rec[f"tg_{fx}_tps"]), unit="tok/s",
                      workload="basalt-bench fixture decode (seed 42)",
                      source_ref=ref,
                      limitations=base_limits + "; fixture decode context "
                      "not separately recorded in the campaign record",
                      experiment_id=exp))
        rows.append(mk(d, metric="accept_pct_" + fx,
                      value=fnum(rec[f"tg_{fx}_acc"]), unit="%",
                      workload="basalt-bench fixture decode acceptance "
                      "(engine-reported)",
                      source_ref=ref,
                      limitations="engine-reported acceptance, not "
                      "externally validated; " + base_limits,
                      experiment_id=exp))
        rows.append(mk(d, metric="draft_len_" + fx,
                      value=fnum(rec[f"tg_{fx}_dlen"]), unit="tokens/draft",
                      workload="basalt-bench fixture decode draft length "
                      "(engine-reported)", source_ref=ref,
                      limitations=base_limits, experiment_id=exp))
    rows.append(mk(d, metric="vram_peak_mib",
                  value=fnum(rec["peak_vram_mib"]), unit="MiB",
                  workload="basalt-bench run telemetry aggregate",
                  source_ref=ref, limitations="peak over the run window; "
                  + base_limits, experiment_id=exp))
    rows.append(mk(d, metric="power_peak_w",
                  value=fnum(rec["peak_power_w"]), unit="W",
                  workload="basalt-bench run telemetry aggregate",
                  source_ref=ref,
                  limitations=POWER_SCOPE + "; sampled peaks may "
                  "transiently exceed the configured limit; " + base_limits,
                  experiment_id=exp))
    if rec.get("avg_power_w") is not None:
        rows.append(mk(d, metric="power_avg_w",
                      value=fnum(rec["avg_power_w"]), unit="W",
                      workload="basalt-bench run telemetry aggregate",
                      source_ref=ref, limitations=POWER_SCOPE + "; "
                      + base_limits, experiment_id=exp))
    if rec.get("peak_temp_c") is not None:
        rows.append(mk(d, metric="temp_peak_c",
                      value=fnum(rec["peak_temp_c"]), unit="C",
                      workload="basalt-bench run telemetry aggregate",
                      source_ref=ref,
                      limitations="peak over the run window; " + base_limits,
                      experiment_id=exp))
    if rec.get("ready_s") is not None:
        rows.append(mk(d, metric="ready_s", value=fnum(rec["ready_s"]),
                      unit="s", workload="basalt-bench engine ready time",
                      source_ref=ref, limitations=base_limits,
                      experiment_id=exp))
    return rows


def build_v080(j_single, j_tuning, j_reconvert, j_7of7, state):
    rows = state["rows"]

    # --- V80-001: main matrix (10 runs incl. the two v0.7.1 controls) ----
    for rec in j_single:
        ref = f"data/basalt-v0.8.0-single-gpu.json#run={rec['run_id']}"
        extra = ({"disposition": "control",
                  "baseline": "v0.8.0 same-pack same-drafter runs (engine-"
                              "only delta comparison)"}
                 if rec["version"] == "v0.7.1" else None)
        rows.extend(v080_run_rows(
            rec, rec["version"], rec["pack"], rec["drafter"],
            "V80-001", ref, "V080-MATRIX", defaults_extra=extra))

    # --- V80-002: lossless tuning sweep (768K context floor) -------------
    for rec in j_tuning:
        run_id = rec["run_id"]
        pack_key = run_id.split("__")[0]
        tuning = "max-context=786432"
        sm = re.search(r"spec(\d+)", run_id)
        w = sm.group(1) if sm else "8"
        tuning += f";spec={w}"
        wf = f"spec {w}"
        if "kvfull" in run_id:
            tuning += ";kv-pool=full"
            wf += "; kv-pool full"
        if "ram2g" in run_id:
            tuning += ";ram-reserve-mib=2048"
            wf += "; ram-reserve 2048"
        ref = f"data/basalt-v0.8.0-lossless-tuning.json#run={run_id}"
        d = v080_defaults("v0.8.0", pack_key, "dflash2", {
            "evidence_id": "V80-002", "experiment_id": "V080-TUNING",
            "tuning_config": tuning,
            "spec_width": w,
            "spec_config": f"drafter=dflash2;spec={w}",
        })
        base_limits = ("lossless tuning sweep; single run; GPU 0 isolated "
                       "on v0.7.1 production serving")
        for depth in ("16384", "32768", "65536", "131072"):
            rows.append(mk(d, metric="prefill_tps",
                          value=fnum(rec[f"pp{depth}_tps"]), unit="tok/s",
                          workload="lossless tuning sweep prefill "
                          f"(seed 42; {wf})",
                          context_length=depth, source_ref=ref,
                          limitations=base_limits + "; cold prefill at the "
                          "recorded prompt depth",
                          experiment_id="V080-TUNING"))
        for fx in ("conv", "struct", "prose"):
            rows.append(mk(d, metric="decode_tps_" + fx,
                          value=fnum(rec[f"tg_{fx}_tps"]), unit="tok/s",
                          workload="lossless tuning sweep fixture decode "
                          f"(seed 42; {wf})", source_ref=ref,
                          limitations=base_limits,
                          experiment_id="V080-TUNING"))
            rows.append(mk(d, metric="accept_pct_" + fx,
                          value=fnum(rec[f"tg_{fx}_acc"]), unit="%",
                          workload="lossless tuning sweep acceptance "
                          f"(engine-reported; {wf})", source_ref=ref,
                          limitations="engine-reported acceptance; "
                          + base_limits, experiment_id="V080-TUNING"))
            rows.append(mk(d, metric="draft_len_" + fx,
                          value=fnum(rec[f"tg_{fx}_dlen"]),
                          unit="tokens/draft",
                          workload="lossless tuning sweep draft length "
                          f"(engine-reported; {wf})", source_ref=ref,
                          limitations=base_limits,
                          experiment_id="V080-TUNING"))
        rows.append(mk(d, metric="vram_peak_mib",
                      value=fnum(rec["peak_vram_mib"]), unit="MiB",
                      workload="lossless tuning sweep telemetry aggregate",
                      source_ref=ref,
                      limitations="peak over the run window; " + base_limits,
                      experiment_id="V080-TUNING"))
        rows.append(mk(d, metric="power_peak_w",
                      value=fnum(rec["peak_power_w"]), unit="W",
                      workload="lossless tuning sweep telemetry aggregate",
                      source_ref=ref,
                      limitations=POWER_SCOPE + "; " + base_limits,
                      experiment_id="V080-TUNING"))

    # --- V80-003: reliability gates for the two NVFP4 packs (report §4) --
    gates = j_reconvert["gates_v080_gpu1"]
    gate_common = {
        "campaign": C_V080, "hardware": V080_HW,
        "engine_version": "basalt v0.8.0 @ bb70ebecd4",
        "engine_build": "bb70ebecd4",
        "model_family": "Qwen4-35B-A3B", "model_exact": "Qwen4-35B-A3B",
        "architecture": "moe", "total_params_b": "35", "active_params_b": "3",
        "variant_class": "base", "kv_quant": "int8",
        "serving_mode": "gate-serve", "max_running_requests": "4",
        "spec_method": "dflash2", "spec_width": "8",
        "spec_config": "drafter=dflash2;spec=8",
        "drafter_model": "dflash2-395m",
        "gpu_model": "RTX 5090", "gpu_count": "1",
        "vram_capacity_mib": "32607", "pcie_config": "gen4-x16",
        "p2p_status": "patched-enabled", "power_limit_w": "600",
        "hardware_tuning": "lact-nonstock",
        "gpu_config": "single", "gpu_scope": "gpu1",
        "data_class": "empirical", "verification_class": "MEASURED",
        "verification_level": "script-verified",
        "measurement_date": "2026-12-18",
        "sample_count": "1 run per probe/check (cold in-suite protocol)",
        "experiment_id": "V080-GATES",
        "tuning_config": ("production serving flags (--kv int8 "
                          "--max-context 1048576 --max-running 4 "
                          "--pool-workers 15 --ple-io ram "
                          "--ram-reserve-mib 4096 --spec 8 --drafter "
                          "dflash2 --vision dynamic)"),
    }
    for pack_key in ("radixark-nvfp4", "official-nvfp4"):
        d = dict(gate_common)
        d.update(V080_PACKS[pack_key])
        probe = gates["tool_probe_suite_full"][pack_key]
        passed, total = (int(x) for x in probe["result"].split("/"))
        probe_limits = ("tool-probe suite: seven fixed prompts, not a "
                        "statistical sample; cold in-suite gate protocol")
        if pack_key == "radixark-nvfp4":
            probe_limits += ("; P3: 2 parallel calls in round 1; comparison "
                             "uses both tool results")
            disp = "pass"
        else:
            probe_limits += ("; P3 FAIL: one call per round instead of both "
                             "in parallel (first_round_calls=1); verdict "
                             "fields comparison_uses_both=false, "
                             "final_uses_data=false; the final comparison "
                             "cited the second city's weather (15 C, "
                             "overcast) from the probe's second-round "
                             "fallback response")
            disp = "fail"
        ref_g = ("data/basalt-v0.8.0-radixark-reconvert.json"
                 "#gates_v080_gpu1")
        rows.append(mk(d, evidence_id="V80-003", metric="tool_probe_passed",
                      value=str(passed), unit="probes (of 7)",
                      workload="tool-probe suite P1-P7 (gate-serve)",
                      source_ref=ref_g, limitations=probe_limits,
                      disposition=disp, experiment_id="V080-GATES"))
        acc = gates[V080_ACC_KEY][pack_key]
        func = int(acc["functional"].split("/")[0])
        rows.append(mk(d, evidence_id="V80-003",
                      metric="acceptance_functional_passed",
                      value=str(func), unit="checks (of 14)",
                      workload="production acceptance suite (gate-serve)",
                      source_ref=ref_g,
                      limitations=("15 scripted checks; 3_identity_gpu pins "
                                   "a pre-v0.8.0 identity (v0.7.3-era "
                                   "engine SHA; official-pack SHA/path) and "
                                   "fails by design on v0.8.0 with either "
                                   "pack (identity pin, not functional); "
                                   "functional judgment excludes it"),
                      disposition="pass", experiment_id="V080-GATES"))
        if pack_key == "official-nvfp4":
            rows.append(mk(d, evidence_id="V80-003",
                          metric="tool_probe_P3_multistep_passed",
                          value="0", unit="count",
                          workload="tool-probe suite P1-P7 (gate-serve)",
                          source_ref=ref_g,
                          limitations="0 = fail; P3 parallel-tool-call "
                          "probe failed on the official pack (mechanism in "
                          "the suite row); the RadixArk pack passed P3 — "
                          "weights-side attribution (report §4/§5). A "
                          "model-quality concern for tool-using production "
                          "workloads per decision record 005",
                          disposition="fail", experiment_id="V080-GATES"))

    # --- V80-004: RadixArk re-conversion hypothesis test (report §5) -----
    rc = j_reconvert["reconversion"]
    rc_common = {
        "campaign": C_V080, "hardware": V080_HW,
        "engine_version": "basalt v0.8.0 @ bb70ebecd4",
        "engine_build": "bb70ebecd4",
        "model_family": "Qwen4-35B-A3B", "model_exact": "Qwen4-35B-A3B",
        "architecture": "moe", "total_params_b": "35", "active_params_b": "3",
        "model": ("Qwen4-35B-A3B RadixArk NVFP4 v080 reconvert "
                  "(dc2242e9)"),
        "model_variant": "radixark-nvfp4-v080-reconvert",
        "variant_class": "reconverted",
        "pack_provider": "RadixArk",
        "calibration_variant": "modelopt-calibrated",
        "weight_quant": "nvfp4", "dense_quant": "int8-row",
        "quantization": ("NVFP4 experts (byte-identical to the 7/7 pack) "
                         "+ int8-row dense + FP8 HC + IQ4_NL table; "
                         "KV int8"),
        "drafter_quant": "q8_0-tensors",
        "kv_quant": "int8", "serving_mode": "bench",
        "spec_method": "dflash2", "spec_width": "8",
        "spec_config": "drafter=dflash2;spec=8",
        "drafter_model": "dflash2-395m",
        "gpu_model": "RTX 5090", "gpu_count": "1",
        "vram_capacity_mib": "32607", "pcie_config": "gen4-x16",
        "p2p_status": "patched-enabled", "power_limit_w": "600",
        "hardware_tuning": "lact-nonstock",
        "gpu_config": "single", "gpu_scope": "gpu1",
        "data_class": "empirical", "verification_class": "MEASURED",
        "verification_level": "script-verified",
        "measurement_date": "2026-12-18",
    }
    ref_rc = "data/basalt-v0.8.0-radixark-reconvert.json"
    rows.append(mk(rc_common, evidence_id="V80-004", experiment_id=
                  "V080-RECONVERT", metric="pack_bytes",
                  value=fnum(rc["bytes"]), unit="B",
                  workload="re-converted pack identity (v080 recipe, RadixArk "
                  "checkpoint sources)",
                  source_ref=ref_rc + "#reconversion",
                  limitations=("sha256 dc2242e9… (full hash in the campaign "
                               "JSON); format version 3 (comparison packs "
                               "are version 2; the v0.8.0 engine reads "
                               "both); experts section byte-identical to "
                               "the 7/7 radixark-nvfp4 pack"),
                  sample_count="1 conversion (427 s, no errors)"))
    rows.append(mk(rc_common, evidence_id="V80-004",
                  experiment_id="V080-RECONVERT", metric="convert_duration_s",
                  value=fnum(rc["duration_s"]), unit="s",
                  workload="re-conversion duration", source_ref=ref_rc
                  + "#reconversion",
                  limitations="427 s, no errors; upstream published-pack "
                  "recipe minus the calibration-statistics step (an NVFP4 "
                  "checkpoint keeps its own expert codes)",
                  sample_count="1"))
    # re-conversion bench (single run, identical flags to the matrix)
    bench = j_reconvert["bench_reconvert"]["record"]
    rows.extend(v080_run_rows(
        bench, "v0.8.0", "radixark-nvfp4", "dflash2", "V80-004",
        ref_rc + "#bench_reconvert", "V080-RECONVERT",
        defaults_extra={
            "model": rc_common["model"],
            "model_variant": "radixark-nvfp4-v080-reconvert",
            "variant_class": "reconverted",
            "sample_count": "1 run (seed 42)",
            "disposition": "",
        }))
    # re-conversion bench limitations override (GPU 0 idle-service caveat)
    for r in rows:
        if (r.get("evidence_id") == "V80-004"
                and r.get("experiment_id") == "V080-RECONVERT"
                and "GPU 0 isolated" in r.get("limitations", "")):
            r["limitations"] = r["limitations"].replace(
                "GPU 0 isolated on v0.7.1 production serving during the "
                "matrix/tuning runs",
                "GPU 0 ran the idle v0.8.0 official-pack service during "
                "the re-conversion runs (both states idle; measurement "
                "single-GPU on GPU 1)")
    # re-conversion gates (run 1 + rerun + fresh check)
    gr = j_reconvert["gates_reconvert"]
    gate_runs = [("gate_run_1", "run 1 (cold in-suite)"),
                 ("gate_rerun", "rerun"),
                 ("freshcheck_in_suite", "fresh-restart check")]
    for gkey, glabel in gate_runs:
        g = gr.get(gkey)
        if not g or "tool_probe" not in g:
            continue
        probe = g["tool_probe"]
        passed, total = (int(x) for x in probe["result"].split("/"))
        ref_gg = ref_rc + "#gates_reconvert." + gkey
        rows.append(mk(rc_common, evidence_id="V80-004",
                      experiment_id="V080-RECONVERT",
                      metric="tool_probe_passed", value=str(passed),
                      unit="probes (of 7)",
                      workload=f"tool-probe suite P1-P7 ({glabel})",
                      source_ref=ref_gg,
                      limitations=("P2 FAIL: shape-specific refusal "
                                   "(verbatim-identical text 3/3 across "
                                   "runs); P3 passes (2 parallel calls, "
                                   "both results used); seven fixed "
                                   "prompts, not a statistical sample"),
                      disposition="fail", serving_mode="gate-serve",
                      max_running_requests="4"))
        accg = g.get(V080_ACC_KEY)
        if accg:
            func = int(accg["functional"].split("/")[0])
            rows.append(mk(rc_common, evidence_id="V80-004",
                          experiment_id="V080-RECONVERT",
                          metric="acceptance_functional_passed",
                          value=str(func), unit="checks (of 14)",
                          workload=f"production acceptance suite ({glabel})",
                          source_ref=ref_gg,
                          limitations=("7_tools FAIL (plus_city shape gate "
                                       "refusal); 3_identity_gpu expected "
                                       "identity-pin fail excluded from "
                                       "functional judgment; verdict_raw "
                                       + accg.get("verdict_raw", "")),
                          disposition="fail", serving_mode="gate-serve",
                          max_running_requests="4"))
    rows.append(mk(rc_common, evidence_id="V80-004",
                  experiment_id="V080-RECONVERT",
                  metric="hypothesis_reliability_transfer", value="0",
                  unit="count",
                  workload="hypothesis test: do the 7/7 gate properties "
                  "transfer to the fast layout?",
                  source_ref=ref_rc + "#hypothesis_verdict",
                  limitations=("0 = refuted as stated: 7/7 does not "
                               "transfer under the gate protocol (6/7 tool "
                               "probe + 13/14 functional acceptance); "
                               "speed CONFIRMED layout-driven (prefill and "
                               "struct decode match the official pack "
                               "within ±0.5% with byte-identical expert "
                               "codes); not promoted on throughput alone "
                               "(decision record 005)"),
                  disposition="negative-result",
                  sample_count="2 gate runs + 1 fresh check"))
    rows.append(mk(rc_common, evidence_id="V80-004",
                  experiment_id="V080-RECONVERT",
                  metric="hypothesis_speed_layout", value="1", unit="count",
                  workload="hypothesis test: is the speed advantage a "
                  "property of the pack layout rather than the weights?",
                  source_ref=ref_rc + "#hypothesis_verdict",
                  limitations=("1 = confirmed: layout-driven. Prefill "
                               "+56.9–+70.2% vs the old RadixArk pack and "
                               "within ±0.5% of the official pack while "
                               "carrying the old pack's expert codes "
                               "byte-for-byte; the dominant size delta is "
                               "the gguf section (Q8_0 n-gram table ~20.3 "
                               "GiB vs IQ4_NL ~10.7 GiB) plus the int8-row "
                               "dense / FP8 hyper-connection tensor-core "
                               "path. Exception: tg conv -5.9% vs official "
                               "(drafter×target interaction, draft length "
                               "2.72 vs 3.01/3.19)"),
                  disposition="pass", sample_count="1 bench run"))

    # --- V80-005/V80-006: 7-of-7 section-transplant isolation ------------
    g7 = j_7of7["gates"]
    variant_meta = {
        "baseline-control": ("radixark-nvfp4-v080-reconvert", "reconverted",
                             "baseline control (re-converted, hand-"
                             "launched)"),
        "v1-gguf": ("radixark-7of7-var1-gguf-official", "section-transplant",
                    "v1-gguf: official IQ4_NL table"),
        "v2-dense": ("radixark-7of7-var2-dense-i8-official",
                     "section-transplant",
                     "v2-dense: official dense_i8"),
        "v3-hc": ("radixark-7of7-var3-hc-fp8-official", "section-transplant",
                  "v3-hc: official hc_fp8"),
        "v-all": ("radixark-7of7-var-all-official", "section-transplant",
                  "v-all: all three sections official"),
        "v4-b5e5f103": ("radixark-b5e5f103-v080", "reconverted",
                        "v4: second RadixArk revision (b5e5f103)"),
        "v5-dense-fp16": ("radixark-7of7-var5-dense-fp16",
                         "section-transplant",
                         "v5: --dense-i8-scale fp16 row scales"),
    }
    ref_7 = "data/basalt-v0.8.0-radixark-7of7.json"

    def variant_common(tag):
        variant, vclass, label = variant_meta[tag]
        c = dict(rc_common)
        sha8 = ""
        if tag in j_7of7["variants"]:
            sha8 = j_7of7["variants"][tag]["sha256"][:8]
        c.update({
            "model_variant": variant,
            "variant_class": vclass,
            "model": ("Qwen4-35B-A3B RadixArk NVFP4 v080 " + tag
                      + (f" ({sha8})" if sha8 else " (dc2242e9)")),
        })
        return c, label

    for tag in ("baseline-control", "v1-gguf", "v2-dense", "v3-hc",
                "v-all", "v4-b5e5f103", "v5-dense-fp16"):
        c, label = variant_common(tag)
        g = g7.get(tag)
        if tag == "baseline-control":
            bc = j_7of7["baseline_control"]
            probe = bc["tool_probe"]
            passed, total = (int(x) for x in probe["result"].split("/"))
            rows.append(mk(c, evidence_id="V80-005",
                          experiment_id="V080-7OF7",
                          metric="tool_probe_passed", value=str(passed),
                          unit="probes (of 7)",
                          workload="tool-probe suite P1-P7 (hand-launched "
                          "control)",
                          source_ref=ref_7 + "#baseline_control",
                          limitations=("P2 refusal verbatim; acceptance "
                                       "invalid under hand serving "
                                       "(check_slots requires unit-managed "
                                       "serving) — the campaign-recorded "
                                       "13/14 baseline for the unmodified "
                                       "pack stands as reference"),
                          disposition="fail", sample_count="1 run"))
            continue
        for pr in g["probe_runs"]:
            passed, total = (int(x) for x in pr["result"].split("/"))
            run_no = pr["run"]
            cold = "run 1 cold (first traffic after restart)" \
                if run_no == "r1" else f"run {run_no[-1]} warm"
            fails = [k for k, v in pr["per_check"].items() if not v]
            lim = (f"probe suite result {passed}/{total}; failing checks: "
                   + (", ".join(fails) if fails else "none"))
            if "P2_direct" in fails:
                lim += ("; P2 shape-specific refusal (verbatim-identical "
                        "text 3/3)")
            if any(f.startswith(("P1_", "P3_", "P4_", "P5_", "P6_"))
                   for f in fails) and len(fails) > 3:
                lim += ("; broad failure signature (source-lineage "
                        "inference: official dense bytes are semantically "
                        "incompatible with the RadixArk-sourced pack, or "
                        "the fp16 scale form destabilizes the pack)")
            rows.append(mk(c, evidence_id="V80-005",
                          experiment_id="V080-7OF7",
                          metric="tool_probe_passed", value=str(passed),
                          unit="probes (of 7)",
                          workload=f"tool-probe suite P1-P7 ({label}; "
                          f"{cold})",
                          source_ref=f"{ref_7}#gates.{tag}",
                          limitations=lim + "; unit-managed serving with a "
                          "pack-identity guard; refusal/pass determinism "
                          "observed across the three runs",
                          serving_mode="gate-serve",
                          max_running_requests="4",
                          disposition="fail" if passed < total else "pass",
                          sample_count="1 of 3 runs"))
        acc = g["acceptance"]
        func, ftotal = (int(x) for x in acc["functional"].split("/"))
        status_fails = [k for k, v in acc["statuses"].items()
                        if v == "FAIL" and k != "3_identity_gpu"]
        alim = (f"acceptance functional {func}/{ftotal}; failing checks: "
                + (", ".join(status_fails) if status_fails else "none")
                + "; 3_identity_gpu expected identity-pin fail excluded")
        if "7_tools" in status_fails:
            alim += ("; 7_tools plus_city shape-gate refusal (table-"
                     "roundings × expert-codes causal)")
        if len(status_fails) >= 4:
            alim += ("; broad failure (inference, coding fixtures, tools, "
                     "vision, continuity)")
        rows.append(mk(c, evidence_id="V80-005",
                      experiment_id="V080-7OF7",
                      metric="acceptance_functional_passed",
                      value=str(func), unit="checks (of 14)",
                      workload=f"production acceptance suite ({label})",
                      source_ref=f"{ref_7}#gates.{tag}",
                      limitations=alim,
                      serving_mode="gate-serve",
                      max_running_requests="4",
                      disposition="pass" if func == ftotal else "fail",
                      sample_count="1 run (winner criterion: 7/7 probe ×3 "
                      "+ 14/14 functional)"))
    # winner + section diff + hot-expert negative
    w = j_7of7["winner"]
    rows.append(mk(rc_common, evidence_id="V80-005",
                  experiment_id="V080-7OF7", metric="winner_variants_passed",
                  value="0", unit="count",
                  workload="isolation-campaign winner criterion (7/7 probe "
                  "×3 + 14/14 functional)",
                  source_ref=ref_7 + "#winner",
                  limitations=("0 variants passed — no winner; the pack-side "
                               "lever space within the campaign's "
                               "constraints (~34 GB, production flags) is "
                               "exhausted; best partial: v1-gguf 14/14 "
                               "functional at official-class speed but "
                               "keeps the probe-side P2 refusal; nothing "
                               "promoted"),
                  disposition="negative-result",
                  sample_count="7 variants gated"))
    for sec in ("gguf", "dense_i8", "hc_fp8"):
        sd = j_7of7["section_diff"][sec]
        rows.append(mk(rc_common, evidence_id="V80-005",
                      experiment_id="V080-7OF7",
                      metric="section_diff_differing_pct",
                      value=fnum(sd["differing_pct"]), unit="%",
                      workload=f"section transplant diff: {sec} (base "
                      "re-converted vs official pack)",
                      source_ref=ref_7 + "#section_diff",
                      limitations=(f"{sd['differing_bytes']:,} of "
                                   f"{sd['section_bytes']:,} bytes differ; "
                                   f"{sd['span_count']} span(s); sizes "
                                   "equal; causal attribution per report "
                                   "§6 (table roundings × expert codes for "
                                   "plus_city; hc_fp8 neutral)"),
                      disposition="", sample_count="1 byte-level diff"))
    rows.append(mk(rc_common, evidence_id="V80-005",
                  experiment_id="V080-7OF7",
                  metric="meta_tensor_mismatches", value="0", unit="count",
                  workload="section transplant geometry safety (meta.tensors "
                  "offsets/bytes/types, base vs official)",
                  source_ref=ref_7 + "#section_diff",
                  limitations="0 mismatches: the base meta stays valid over "
                  "the transplanted bytes", disposition="pass",
                  sample_count="1 geometry check"))
    # v1 speed confirmation bench (V80-006)
    v1 = j_7of7["speed"]["v1_bench"]
    c1, label1 = variant_common("v1-gguf")
    c1.update({"model": "Qwen4-35B-A3B RadixArk NVFP4 v080 var1-gguf "
                        "(8f5a062c)",
               "model_variant": "radixark-7of7-var1-gguf-official",
               "variant_class": "section-transplant"})
    rows.extend(v080_run_rows(
        v1, "v0.8.0", "radixark-nvfp4", "dflash2", "V80-006",
        ref_7 + "#speed.v1_bench", "V080-V1-BENCH",
        defaults_extra={
            "model": c1["model"],
            "model_variant": c1["model_variant"],
            "variant_class": "section-transplant",
            "drafter_quant": "q8_0-tensors",
        }))
    for r in rows:
        if r.get("evidence_id") == "V80-006":
            r["limitations"] = r["limitations"].replace(
                "GPU 0 isolated on v0.7.1 production serving during the "
                "matrix/tuning runs",
                "official IQ4_NL table transplanted into the re-converted "
                "base; acceptance-side fix (14/14 functional) at "
                "official-class speed; probe-side P2 refusal remains")

# ===========================================================================
# Campaign 2: DFlash2 domain adaptation + model soup + v0.10.0 verification
# (DF2-DOMAIN-ADAPT). Source: data/dflash2-domain-adaptation.json; report:
# case-studies/dflash2-domain-adaptation.md.
# Splice-base pack: the report's stock-control values and the v0.10.0
# verification identify the official-NVFP4-09bc931b pack as the base (the
# campaign JSON's upstream target_checkpoint field names the RadixArk
# checkpoint family; the discrepancy is flagged in corrections.md C37, not
# reconciled — raw capture artifacts are outside the shipped set).
# ===========================================================================

DF2_HW = "reference workstation (see hardware-and-software.md)"
DF2_MODEL_BASE = {
    "model": "Qwen4-35B-A3B official NVFP4 (09bc931b)",
    "model_family": "Qwen4-35B-A3B", "model_exact": "Qwen4-35B-A3B",
    "model_variant": "official-nvfp4-09bc931b",
    "architecture": "moe", "total_params_b": "35", "active_params_b": "3",
    "pack_provider": "engine-author",
    "calibration_variant": "error-feedback-gptq",
    "weight_quant": "nvfp4", "dense_quant": "int8-row",
    "quantization": ("NVFP4 experts + int8-row dense + FP8 HC + IQ4_NL "
                     "table; KV int8"),
    "kv_quant": "int8",
}
DF2_PLATFORM = {
    "hardware": DF2_HW,
    "gpu_model": "RTX 5090", "gpu_count": "1",
    "vram_capacity_mib": "32607", "pcie_config": "gen4-x16",
    "p2p_status": "patched-enabled", "power_limit_w": "600",
    "hardware_tuning": "lact-nonstock",
    "gpu_config": "single",
    "data_class": "empirical", "verification_class": "MEASURED",
}
# The campaign record does not state the GPU index for this campaign;
# gpu_scope stays empty (unrecorded) rather than inferred.


def df2_row(state, eid, exp, metric, value, unit, *, workload, limits,
            date="2026-12-18", ref="data/dflash2-domain-adaptation.json",
            vclass="MEASURED", vlevel="script-verified", samples="1 run",
            **over):
    d = dict(DF2_MODEL_BASE)
    d.update(DF2_PLATFORM)
    d.update({
        "campaign": C_DF2, "evidence_id": eid, "experiment_id": exp,
        "engine_version": "basalt v0.8.0 @ bb70ebecd4",
        "engine_build": "bb70ebecd4",
        "metric": metric, "value": value, "unit": unit,
        "workload": workload, "limitations": limits,
        "measurement_date": date, "source_ref": ref,
        "verification_class": vclass, "verification_level": vlevel,
        "sample_count": samples, "stat_summary": "single",
        "drafter_model": "dflash2-395m",
    })
    d.update({k: v for k, v in over.items() if v is not None})
    return mk(d)


def build_df2(j_df2, state):
    rows = state["rows"]
    ref = "data/dflash2-domain-adaptation.json"
    smoke = j_df2["phase1_smoke"]
    ds = j_df2["dataset"]

    # --- DF2-001: Phase 1 smoke (pipeline bring-up + representation proof)
    smoke_limits = ("smoke bring-up (sanitized local coding/agent corpus + "
                    "public data; zero transcript content in this "
                    "repository); dataset: "
                    f"{ds['train_rows']} train / {ds['heldout_rows']} "
                    "held-out rows, max_length "
                    f"{ds['max_length']}, capture context "
                    f"{ds['capture_context_length']}")
    for metric, key, unit, wl in (
            ("capture_duration_s", "capture_s", "s",
             "offline hidden-state capture"),
            ("captured_rows", "captured_rows", "count",
             "smoke capture sample count"),
            ("train_steps", "train_steps", "count", "smoke training"),
            ("train_duration_s", "train_duration_s", "s",
             "smoke training duration"),
            ("step_time_s", "step_time_s", "s", "smoke training step time"),
            ("vram_peak_alloc_gib", "peak_vram_alloc_gib", "GiB",
             "smoke training VRAM"),
            ("vram_peak_reserved_gib", "peak_vram_reserved_gib", "GiB",
             "smoke training VRAM")):
        rows.append(df2_row(state, "DF2-001", "DF2-SMOKE", metric,
                            fnum(smoke[key]), unit,
                            workload=wl + " (Phase 1 smoke, 94 samples / "
                            "100 steps)", limits=smoke_limits))
    for i, loss in enumerate(smoke["loss_step5_to_100"], start=1):
        rows.append(df2_row(state, "DF2-001", "DF2-SMOKE",
                            "train_avg_loss", fnum(loss), "nats",
                            workload=f"smoke training loss curve at step "
                            f"{5 * 10 ** (i - 1) if i < 3 else 100}",
                            limits=smoke_limits + "; loss curve points "
                            "5/50/100 as recorded"))
    for i, acc in enumerate(smoke["acc_step5_to_100"], start=1):
        rows.append(df2_row(state, "DF2-001", "DF2-SMOKE",
                            "train_token_acc_pct", fnum(acc), "%",
                            workload="smoke training token-accuracy curve",
                            limits=smoke_limits + "; curve points 5/50/100 "
                            "as recorded"))
    rows.append(df2_row(state, "DF2-001", "DF2-SMOKE",
                        "identity_exact_matches", "5", "prompts (of 5)",
                        workload="lossless identity gate (seeded_identity)",
                        limits=smoke_limits + "; conv/struct/prose/"
                        "tool_json/code prompts byte-identical; exported "
                        "drafter ~754 MB spliced into a 34,396,849,425 B "
                        "(20-section) pack", disposition="pass"))

    # --- DF2-002: Phase 2 full training (lr 6e-4) — NEGATIVE RESULT ------
    p2 = j_df2["phase2_lr6e4"]
    full_limits = ("full training lr=6e-4, 4,000 steps (~11 epochs); "
                   "NEGATIVE RESULT: warm-start forgetting — held-out "
                   "eval loss minimized at step 1,000 then climbed; "
                   "throughput regressed across every benchmark; NOT "
                   "promoted")
    rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                        "capture_duration_s", "989", "s",
                        workload="full offline hidden-state capture",
                        limits=full_limits + "; capture 16m29s recorded in "
                        "the campaign report (not retained in the campaign "
                        "JSON)", vlevel="direct-open"))
    for metric, key, unit in (
            ("train_duration_s", "duration_s", "s"),
            ("train_steps", "max_steps", "count"),
            ("step_time_s", None, "s"),
            ("vram_peak_alloc_gib", None, "GiB"),
            ("vram_peak_reserved_gib", None, "GiB"),
            ("selected_step", "selected_step", "count"),
            ("eval_avg_loss", "eval_avg_loss", "nats"),
            ("eval_avg_acc", "eval_avg_acc", "score"),
            ("eval_simulated_acc_len", "eval_simulated_acc_len",
             "tokens/draft")):
        if key:
            val = fnum(p2[key])
        else:
            val = {"step_time_s": "0.44", "vram_peak_alloc_gib": "15.83",
                   "vram_peak_reserved_gib": "22.70"}[metric]
        rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN", metric, val,
                            unit,
                            workload="Phase 2 full training (lr 6e-4)",
                            limits=full_limits,
                            samples="4,000 steps" if metric == "train_steps"
                            else "1 run"))
    rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                        "eval_avg_loss", "6.096", "nats",
                        workload="held-out eval loss at step 1,000 (min)",
                        limits=full_limits + "; recorded in the campaign "
                        "report (eval curve minimum)", vlevel="direct-open"))
    rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                        "eval_avg_loss", "7.419", "nats",
                        workload="held-out eval loss at step 4,000 (final)",
                        limits=full_limits + "; recorded in the campaign "
                        "report (eval curve endpoint)",
                        vlevel="direct-open"))
    rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                        "identity_exact_matches", "5", "prompts (of 5)",
                        workload="lossless identity gate (Phase 2 ckpt)",
                        limits=full_limits + "; 5/5 byte-identical",
                        disposition="pass"))
    for arm in ("stock", "ft"):
        rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                            "tool_call_probes_passed",
                            p2["tool_probes"][arm].split("/")[0],
                            "probes (of 10)",
                            workload=f"tool-call probes ({arm} arm, "
                            "Phase 2)",
                            limits=full_limits + "; 8/10 vs 8/10 = zero "
                            "regressions", disposition="pass"))
    rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                        "tool_probe_regressions", "0", "count",
                        workload="tool-call probe regressions (ft vs stock)",
                        limits=full_limits, disposition="pass"))
    rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                        "promotion_decision", "0", "count",
                        workload="promotion decision (Phase 2 checkpoint)",
                        limits="0 = not promoted: warm-start forgetting; "
                        "throughput regressed across every benchmark "
                        "(deltas recorded below and in the campaign report)",
                        disposition="not-promoted", samples="1 decision"))
    stock_den = {"conv": "655.2", "struct": "1,353.1", "prose": "498.0"}
    for fx, delta in (("conv", "-16.7"), ("prose", "-14.5"),
                      ("struct", "-37.4")):
        rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                            "decode_tps_regression_vs_stock_pct", delta, "%",
                            workload=f"Phase 2 throughput regression "
                            f"({fx} fixture, step 2500 vs stock)",
                            baseline=("stock DFlash2 drafter control "
                                      "(DF2-SOUP stock rows)"),
                            limits="negative result; raw fine-tuned-arm "
                            "tok/s not retained in the shipped campaign "
                            "JSON; delta as recorded in the campaign report",
                            vclass="DERIVED", vlevel="direct-open",
                            derivation=f"recorded delta {delta}% vs stock; "
                            f"stock denominator {stock_den[fx]} tok/s "
                            "(DF2-SOUP stock row)",
                            disposition="negative-result"))
    rows.append(df2_row(state, "DF2-002", "DF2-FULLTRAIN",
                        "heldout_end_of_user_t0_regression_pct", "-15.8",
                        "%",
                        workload="Phase 2 held-out end_of_user T=0 "
                        "regression (vs stock)",
                        baseline=("stock DFlash2 drafter control "
                                  "(DF2-SOUP stock rows)"),
                        limits="negative result; raw fine-tuned-arm value "
                        "not retained in the shipped campaign JSON; delta "
                        "as recorded in the campaign report",
                        vclass="DERIVED", vlevel="direct-open",
                        derivation="recorded delta -15.8% vs stock; stock "
                        "denominator 1,153.9 tok/s (DF2-SOUP stock row)",
                        disposition="negative-result"))

    # --- DF2-003: Phase 2.5 lower-LR sweep -------------------------------
    for arm in j_df2["phase25_lr_sweep"]:
        wl = (f"lower-LR sweep arm {arm['run']} (lr "
              f"{fnum(arm['lr'])}, best step {arm['best_step']})")
        lim = ("reused the already-captured hidden-state cache (zero "
               "re-capture; 25m48s total across 3 arms)")
        for metric, key, unit in (
                ("eval_avg_loss", "eval_avg_loss", "nats"),
                ("eval_avg_acc", "eval_avg_acc", "score"),
                ("eval_simulated_acc_len", "eval_simulated_acc_len",
                 "tokens/draft"),
                ("selected_step", "best_step", "count")):
            rows.append(df2_row(state, "DF2-003", "DF2-LRSWEEP", metric,
                                fnum(arm[key]), unit, workload=wl,
                                limits=lim, samples="800 steps max"))
    rows.append(df2_row(state, "DF2-003", "DF2-LRSWEEP",
                        "sweep_duration_s", "1548", "s",
                        workload="lower-LR sweep total duration (3 arms)",
                        limits="25m48s recorded in the campaign report "
                        "(zero re-capture; cache reuse)",
                        vlevel="direct-open"))

    # --- DF2-004: Phase 2.6 weight-space model soup Pareto frontier ------
    soup_lim = ("weight-space model soup: linear interpolation across all "
                "81/81 tensors (w(a) = (1-a)*w_stock + a*w_ft, bf16 output "
                "with float32 accumulation, 18m12s, zero extra training); "
                "stock and fine-tuned DFlash2 drafter checkpoints; lossless "
                "identity gate 5/5 byte-identical for every spliced "
                "checkpoint; held-out splits are small-sample (n=12/28/68)")
    for m in j_df2["phase26_model_soup_pareto"]:
        name = m["model"]
        alpha = fnum(m["alpha"])
        wl = (f"model soup {name} (alpha {alpha})"
              if name not in ("stock",) else "stock drafter control (alpha 0)")
        vclass_variant = ("model-soup" if name.startswith("soup")
                          else ("fine-tune" if name == "p25_lr5e5"
                                else "base"))
        base_over = {
            "variant_class": vclass_variant,
            "drafter_model": ("dflash2-395m-finetuned"
                              if vclass_variant in ("model-soup", "fine-tune")
                              else "dflash2-395m"),
        }
        if name.startswith("soup"):
            base_over["model"] = (f"Qwen4-35B-A3B official NVFP4 base + "
                                  f"{name} drafter soup")
            base_over["model_variant"] = name
        elif name == "p25_lr5e5":
            base_over["model"] = ("Qwen4-35B-A3B official NVFP4 base + "
                                  "p25_lr5e5 fine-tuned drafter")
            base_over["model_variant"] = "p25_lr5e5"
        for metric, key, unit, n in (
                ("heldout_tps_mid_loop_t06", "mid_loop_t06", "tok/s",
                 "n=12, T=0.6"),
                ("heldout_tps_mid_loop_t0", "mid_loop_t0", "tok/s",
                 "n=12, T=0"),
                ("heldout_tps_end_of_user_t06", "end_of_user_t06", "tok/s",
                 "n=28, T=0.6"),
                ("heldout_tps_end_of_user_t0", "end_of_user_t0", "tok/s",
                 "n=68, T=0")):
            rows.append(df2_row(state, "DF2-004", "DF2-SOUP", metric,
                                fnum(m[key]), unit,
                                workload=f"held-out agent workload "
                                f"{key} ({n})",
                                limits=soup_lim + "; " + wl,
                                samples=n.split(", ")[0], **base_over))
        for fx in ("prose", "conv", "struct"):
            rows.append(df2_row(state, "DF2-004", "DF2-SOUP",
                                "decode_tps_" + fx, fnum(m[f"tg_{fx}_tps"]),
                                "tok/s",
                                workload="basalt-bench fixture decode "
                                "(soup evaluation window)",
                                limits=soup_lim + "; " + wl
                                + "; single-run variance vs the v0.8.0 "
                                "matrix stock row (656/1,354/498) is "
                                "expected between windows", **base_over))
            rows.append(df2_row(state, "DF2-004", "DF2-SOUP",
                                "accept_pct_" + fx, fnum(m[f"tg_{fx}_acc"]),
                                "%",
                                workload="basalt-bench fixture acceptance "
                                "(engine-reported, soup window)",
                                limits="engine-reported acceptance; "
                                + soup_lim + "; " + wl, **base_over))
        if m["identity"] != "baseline":
            rows.append(df2_row(state, "DF2-004", "DF2-SOUP",
                                "identity_exact_matches", "5",
                                "prompts (of 5)",
                                workload=f"lossless identity gate ({name})",
                                limits=soup_lim + "; " + wl
                                + "; 5/5 byte-identical",
                                disposition="pass", **base_over))
    rows.append(df2_row(state, "DF2-004", "DF2-SOUP",
                        "soup_interpolation_duration_s", "1092", "s",
                        workload="soup interpolation (81/81 tensors, all "
                        "alphas)", limits=soup_lim,
                        samples="18m12s total"))
    rows.append(df2_row(state, "DF2-004", "DF2-SOUP",
                        "soup_tensors_interpolated", "81", "count",
                        workload="soup interpolation tensor count",
                        limits=soup_lim + "; 81/81 tensors, every spliced "
                        "checkpoint passed the 5/5 identity gate",
                        samples="1 sweep"))

    # --- DF2-005: Basalt v0.10.0 verification + soup_a050 promotion ------
    v10 = j_df2["basalt_v010_verification"]
    ref10 = ref + "#basalt_v010_verification"
    for run in v10["runs"]:
        is_soup = run["pack"] == "soup_a050"
        over = {
            "engine_version": "basalt v0.10.0 @ a4cfc94",
            "engine_build": "a4cfc94",
            "measurement_date": "2026-12-19",
        }
        if is_soup:
            over.update({
                "model": "Qwen4-35B-A3B soup_a050 (7efa6ff0)",
                "model_variant": "soup_a050",
                "variant_class": "model-soup",
                "drafter_model": "dflash2-395m-finetuned",
            })
        rows.append(df2_row(state, "DF2-005", "DF2-V010", "prefill_tps",
                            fnum(run["pp16384_tps"]), "tok/s",
                            workload="basalt-bench prefill 16384 (v0.10.0 "
                            "verification)",
                            context_length="16384",
                            limits="v0.10.0 verification window "
                            "(2026-12-19); -p 16384 -t conv,struct,prose "
                            "--seed 42 -r 1; single RTX 5090",
                            ref=ref10, date="2026-12-19", **over))
        for fx in ("conv", "struct", "prose"):
            rows.append(df2_row(state, "DF2-005", "DF2-V010",
                                "decode_tps_" + fx, fnum(run[f"tg_{fx}_tps"]),
                                "tok/s",
                                workload="basalt-bench fixture decode "
                                "(v0.10.0 verification)",
                                limits="v0.10.0 verification window "
                                "(2026-12-19); seed 42; single run",
                                ref=ref10, date="2026-12-19", **over))
            rows.append(df2_row(state, "DF2-005", "DF2-V010",
                                "accept_pct_" + fx,
                                fnum(run[f"tg_{fx}_acc"]), "%",
                                workload="basalt-bench fixture acceptance "
                                "(engine-reported, v0.10.0 verification)",
                                limits="engine-reported acceptance; "
                                "v0.10.0 verification window (2026-12-19)",
                                ref=ref10, date="2026-12-19", **over))
        if is_soup:
            rows.append(df2_row(state, "DF2-005", "DF2-V010",
                                "identity_exact_matches", "5",
                                "prompts (of 5)",
                                workload="lossless identity gate (soup_a050 "
                                "on v0.10.0 vs v0.8.0 stock)",
                                limits="5/5 byte-identical; stacks cleanly "
                                "on v0.10.0", disposition="pass",
                                ref=ref10, date="2026-12-19", **over))
    rows.append(df2_row(state, "DF2-005", "DF2-V010", "pack_bytes",
                        fnum(v10["promoted_pack_bytes"]), "B",
                        workload="promoted soup_a050 pack identity",
                        limits=("sha256 7efa6ff0… (prefix as recorded); "
                                "20 sections; promotion per decision record "
                                "005 (losslessness verified; acceptance "
                                "rates unchanged vs v0.8.0 stock)"),
                        ref=ref10, date="2026-12-19", samples="1 pack"))
    # Doc-recorded v0.8.0 control re-run (campaign report table; raw
    # artifacts not retained in the shipped JSON) — flagged, not reconciled.
    ctrl_limits = ("control re-run recorded in the campaign report's "
                   "v0.10.0 verification table; raw artifacts not retained "
                   "in the shipped campaign JSON; the 2026-12-18 matrix "
                   "stock row (656/1,354/498 tok/s) is the JSON-traceable "
                   "variant — single-run spread, discrepancy flagged in "
                   "corrections.md C36, not reconciled")
    for metric, val, unit, ctx in (
            ("prefill_tps", "39517", "tok/s", "16384"),
            ("decode_tps_conv", "655.6", "tok/s", ""),
            ("decode_tps_struct", "1353.7", "tok/s", ""),
            ("decode_tps_prose", "498.0", "tok/s", ""),
            ("accept_pct_conv", "60.2", "%", ""),
            ("accept_pct_struct", "93.3", "%", ""),
            ("accept_pct_prose", "49.0", "%", "")):
        rows.append(df2_row(state, "DF2-005", "DF2-V010", metric, val, unit,
                            workload="v0.8.0 stock control (v0.10.0 "
                            "verification table)",
                            context_length=ctx or None,
                            limits=ctrl_limits,
                            ref="case-studies/dflash2-domain-adaptation.md"
                            "#basalt-v010-verification--a4cfc94-2026-12-19",
                            vlevel="direct-open", date="2026-12-19"))
    rows.append(df2_row(state, "DF2-005", "DF2-V010", "prefill_tps",
                        "39423", "tok/s",
                        workload="v0.8.0 soup_a050 control prefill "
                        "(v0.10.0 verification table)",
                        context_length="16384",
                        limits="recorded in the campaign report table; the "
                        "soup decode/acceptance values are the DF2-SOUP "
                        "rows (same window); raw artifact not retained in "
                        "the shipped JSON",
                        ref="case-studies/dflash2-domain-adaptation.md"
                        "#basalt-v010-verification--a4cfc94-2026-12-19",
                        vlevel="direct-open", date="2026-12-19",
                        variant_class="model-soup",
                        model_variant="soup_a050",
                        model="Qwen4-35B-A3B soup_a050 (7efa6ff0)"))
    # Engine-speedup deltas (v0.10.0 stock vs v0.8.0 stock control).
    for fx, delta, num, den in (("conv", "+6.7", "699.4", "655.6"),
                                ("struct", "+8.2", "1465.2", "1353.7"),
                                ("prose", "+6.3", "529.3", "498.0")):
        rows.append(df2_row(state, "DF2-005", "DF2-V010",
                            "decode_tps_delta_vs_v080_stock_pct", delta, "%",
                            workload=f"v0.10.0 engine speedup ({fx} fixture,"
                            f" stock vs stock control)",
                            baseline=("v0.8.0 stock control (campaign "
                                      "report table row; see provenance "
                                      "note)"),
                            limits="engine-version comparison at unchanged "
                            "acceptance rates; the control denominator is "
                            "the doc-recorded v0.8.0 stock control row "
                            "(see provenance note); the 2026-12-18 matrix "
                            "stock row gives +6.6/+8.1/+6.4 (single-run "
                            "spread)",
                            vclass="DERIVED", vlevel="derived-arithmetic",
                            derivation=f"{num} / {den} - 1 = {delta}%",
                            date="2026-12-19"))
    # End-to-end campaign gains (stacked; NOT a controlled comparison).
    e2e_limits = ("stacked end-to-end gain across engine version, pack "
                  "layout, and drafter fine-tune/soup: NOT a controlled "
                  "single-variable comparison; components: v0.7.1→v0.8.0 "
                  "engine delta, fast-layout re-conversion, soup_a050 "
                  "weights; baselines are the v0.7.1 RadixArk NVFP4 "
                  "DFlash2 control rows of the Basalt v0.8.0 campaign "
                  "matrix")
    for metric, delta, num, den in (
            ("prefill_tps_delta_end_to_end_pct", "+71.3", "39,238",
             "22,907"),
            ("decode_tps_delta_end_to_end_struct_pct", "+31.7", "1,433",
             "1,088"),
            ("decode_tps_delta_end_to_end_conv_pct", "+25.0", "696",
             "557"),
            ("decode_tps_delta_end_to_end_prose_pct", "+22.2", "539",
             "441")):
        rows.append(df2_row(state, "DF2-005", "DF2-V010", metric, delta, "%",
                            workload="end-to-end campaign gain "
                            "(v0.7.1 RadixArk control → v0.10.0 soup_a050)",
                            baseline=("v0.7.1 RadixArk NVFP4 DFlash2 "
                                      "control (Basalt v0.8.0 campaign "
                                      "matrix rows)"),
                            limits=e2e_limits,
                            vclass="DERIVED", vlevel="derived-arithmetic",
                            derivation=f"{num} / {den} - 1 = {delta}% "
                            "(endpoint v0.10.0 soup_a050; baseline v0.7.1 "
                            "control)",
                            date="2026-12-19"))

# ===========================================================================
# Campaign 3: Muse Glimmer 1.5 30B vs Qwen4-35B-A3B on Basalt v0.10.0
# (MGG-VS-QWEN4). Source: data/muse-glimmer-vs-qwen4.json; report:
# case-studies/muse-glimmer-vs-qwen4.md.
# The Qwen4 v0.10.0 stock/soup baseline values were measured 2026-12-19
# under the DFlash2 campaign (DF2-005) and are NOT ingested twice here;
# evidence record MGG-004 documents the cross-reference.
# ===========================================================================

MGG_HW = "reference workstation (see hardware-and-software.md)"
MGG_MODEL = {
    "model": "Muse-Glimmer-1.5-30B NVFP4 (653c7117)",
    "model_family": "Muse-Glimmer-1.5-30B",
    "model_exact": "Muse-Glimmer-1.5-30B",
    "model_variant": "muse-glimmer-1.5-30b-nvfp4",
    "architecture": "dense",
    "total_params_b": "30",
    "variant_class": "base",
    "pack_provider": "Meta",
    "calibration_variant": "nvfp4-qat-release",
    "weight_quant": "nvfp4",
    "quantization": "NVFP4 QAT release weights; KV int8",
    "dense_quant": "",
    "drafter_model": "dflash2-meta-assistant",
    "drafter_quant": "",
}
MGG_PLATFORM = {
    "hardware": MGG_HW,
    "engine_version": "basalt v0.10.0 @ a4cfc94",
    "engine_build": "a4cfc94",
    "measurement_date": "2026-12-20",
    "gpu_model": "RTX 5090", "gpu_count": "1",
    "vram_capacity_mib": "32607", "pcie_config": "gen4-x16",
    "p2p_status": "patched-enabled", "power_limit_w": "600",
    "hardware_tuning": "lact-nonstock",
    "gpu_config": "single", "gpu_scope": "gpu0",
    "data_class": "empirical", "verification_class": "MEASURED",
    "verification_level": "script-verified",
    "stat_summary": "single",
}
MGG_REF = "data/muse-glimmer-vs-qwen4.json"


def mgg_row(state, eid, exp, metric, value, unit, *, workload, limits,
            ref=MGG_REF, samples="1 run (seed 42)", **over):
    d = dict(MGG_MODEL)
    d.update(MGG_PLATFORM)
    d.update({
        "campaign": C_MGG, "evidence_id": eid, "experiment_id": exp,
        "metric": metric, "value": value, "unit": unit,
        "workload": workload, "limitations": limits,
        "source_ref": ref, "sample_count": samples,
    })
    d.update({k: v for k, v in over.items() if v is not None})
    return mk(d)


def build_mgg(j_mgg, state):
    rows, tel = state["rows"], state["tel"]

    # --- MGG-001: conversion & verification -------------------------------
    conv = j_mgg["conversion"]
    conv_lim = ("convert.py from Meta's NVFP4 release + assistant "
                "(DFlash 2 drafter) checkpoints; convert.py --verify PASS "
                "(gguf+meta section sha256 ok; 2,931 release tensors "
                "byte-identical in the pack)")
    for metric, val, unit, wl in (
            ("pack_bytes", conv["pack_bytes"], "B",
             "Muse pack identity"),
            ("source_checkpoint_bytes",
             conv["source_bytes"]["checkpoint"], "B",
             "source checkpoint size"),
            ("source_drafter_bytes", conv["source_bytes"]["drafter"], "B",
             "source drafter checkpoint size"),
            ("convert_duration_s", 88, "s", "conversion + verify duration"),
            ("tensors_verified", 2931, "count",
             "release tensors verified byte-identical")):
        rows.append(mgg_row(state, "MGG-001", "MGG-CONVERT", metric,
                            fnum(val), unit, workload=wl, limits=conv_lim,
                            quantization=("NVFP4 QAT release weights "
                                          "(Meta release); DFlash 2 "
                                          "assistant drafter")))
    rows.append(mgg_row(state, "MGG-001", "MGG-CONVERT",
                        "convert_verify_exit", "0", "count",
                        workload="convert.py --verify exit code",
                        limits="0 = PASS (exit 0, 88 s); " + conv_lim,
                        disposition="pass"))

    # --- MGG-002: single-user bench arms A/B/C ----------------------------
    arms = j_mgg["bench_protocol"]["arms"]
    res = j_mgg["muse_glimmer_results"]
    arm_kv = {"A": "int8", "B": "nvfp4", "C": "int8"}
    arm_spec = {"A": "16", "B": "16", "C": "0"}
    for arm in arms:
        letter = arm["arm"]
        r = res[f"arm_{letter}"]
        kv = arm_kv[letter]
        spec = int(arm_spec[letter])
        base = {
            "kv_quant": kv,
            "quantization": f"NVFP4 QAT release weights; KV {kv}",
            "spec_method": "dflash2" if spec else "none",
            "spec_width": str(spec) if spec else "",
            "spec_config": (f"drafter=dflash2-meta-assistant;spec={spec}"
                            if spec else "drafter=none;spec=0"),
            "drafter_model": ("dflash2-meta-assistant" if spec else "none"),
            "serving_mode": "bench",
            "tuning_config": (f"--kv {kv} --spec {spec} "
                              f"--max-context {arm['max_context']}"),
        }
        lim_arm = (f"single-GPU basalt-bench (GPU 0; --gpu 0), seed 42, "
                   f"model-specific museglimmer fixtures; Muse arm "
                   f"{letter} (--kv {kv}, --spec {spec}, --max-context "
                   f"{arm['max_context']})")
        for depth in arm["prefill_depths"]:
            rows.append(mgg_row(state, "MGG-002", "MGG-BENCH",
                                "prefill_tps",
                                fnum(r["pp_tok_s"][str(depth)]), "tok/s",
                                workload="basalt-bench prefill ladder "
                                "(seed 42)",
                                context_length=str(depth), limits=lim_arm,
                                **base))
        for fx in ("conv", "struct", "prose"):
            tgr = r[f"tg_{fx}"]
            rows.append(mgg_row(state, "MGG-002", "MGG-BENCH",
                                "decode_tps_" + fx, fnum(tgr["tok_s"]),
                                "tok/s",
                                workload="basalt-bench fixture decode "
                                "(seed 42)", limits=lim_arm,
                                **base))
            if spec:
                rows.append(mgg_row(state, "MGG-002", "MGG-BENCH",
                                    "accept_pct_" + fx,
                                    fnum(tgr["accept_pct"]), "%",
                                    workload="basalt-bench fixture "
                                    "acceptance (engine-reported)",
                                    limits="engine-reported acceptance; "
                                    + lim_arm, **base))
                rows.append(mgg_row(state, "MGG-002", "MGG-BENCH",
                                    "draft_len_" + fx, fnum(tgr["draft_len"]),
                                    "tokens/draft",
                                    workload="basalt-bench fixture draft "
                                    "length (engine-reported)",
                                    limits=lim_arm, **base))

    # --- MGG-003: retained arm telemetry windows --------------------------
    for letter in ("A", "B", "C"):
        t = res["telemetry_summary"][f"arm_{letter}"]
        tid = f"TELMGG-{letter}"
        lim = (POWER_SCOPE + "; 1 s nvidia-smi cadence on GPU 0; power "
               "mean/max as recorded; min-W not recorded for this campaign")
        tel.append({
            "telemetry_id": tid, "evidence_id": "MGG-003",
            "campaign": C_MGG, "experiment_id": "MGG-TELEMETRY",
            "window_label": f"Muse arm {letter} bench window",
            "gpu": "0", "samples": str(t["samples"]),
            "sampling_interval_s": "1.000",
            "window_first_ts": t["window"][0],
            "window_last_ts": t["window"][1],
            "avg_w": fnum(t["power_draw_w"]["mean"]),
            "max_w": fnum(t["power_draw_w"]["max"]),
            "min_w": "",
            "temp_max_c": fnum(t["temperature_gpu_c"]["max"]),
            "vram_max_mib": fnum(t["memory_used_mib"]["max"]),
            "sm_clock_min_mhz": "",
            "sm_clock_avg_mhz": fnum(t["clocks_gr_mhz"]["mean"]),
            "sm_clock_max_mhz": fnum(t["clocks_gr_mhz"]["max"]),
            "source_ref": MGG_REF + "#muse_glimmer_results.telemetry_summary",
            "verification_class": "MEASURED",
            "verification_level": "script-verified",
            "limitations": lim,
            "derivation": "window aggregates of retained GPU0 telemetry "
                          "samples (mean/max as recorded)",
        })
        base = {"kv_quant": arm_kv[letter], "serving_mode": "bench",
                "quantization": f"NVFP4 QAT release weights; KV "
                f"{arm_kv[letter]}",
                "sample_count": f"{t['samples']} telemetry samples"}
        for metric, val, unit, wl in (
                ("power_avg_w", t["power_draw_w"]["mean"], "W",
                 "arm bench-window GPU power mean"),
                ("power_peak_w", t["power_draw_w"]["max"], "W",
                 "arm bench-window GPU power peak"),
                ("vram_peak_mib", t["memory_used_mib"]["max"], "MiB",
                 "arm bench-window VRAM peak"),
                ("temp_peak_c", t["temperature_gpu_c"]["max"], "C",
                 "arm bench-window temperature peak"),
                ("utilization_gpu_avg_pct",
                 t["utilization_gpu_pct"]["mean"], "%",
                 "arm bench-window GPU utilization mean")):
            rows.append(mgg_row(state, "MGG-003", "MGG-TELEMETRY", metric,
                                fnum(val), unit, workload=wl +
                                f" (Muse arm {letter})",
                                limits=POWER_SCOPE + "; " +
                                f"{t['samples']} samples, 1 s cadence",
                                **base))

    # --- MGG-005: deterministic 16-task evaluation (both models) ----------
    deep = j_mgg["deep_eval"]
    eval_models = (
        ("muse_glimmer_15_30b", "Muse Glimmer 1.5 30B",
         dict(MGG_MODEL, quantization="NVFP4 QAT release weights; "
              "KV nvfp4", kv_quant="nvfp4"),
         "gpu0", "Muse arm-B config (--kv nvfp4)"),
        ("qwen4_35b_a3b_soup50", "Qwen4-35B-A3B soup_a050",
         {"model": "Qwen4-35B-A3B soup_a050 (7efa6ff0)",
          "model_family": "Qwen4-35B-A3B",
          "model_exact": "Qwen4-35B-A3B",
          "model_variant": "soup_a050", "architecture": "moe",
          "total_params_b": "35", "active_params_b": "3",
          "variant_class": "model-soup", "pack_provider": "derived",
          "calibration_variant": "error-feedback-gptq",
          "weight_quant": "nvfp4", "dense_quant": "int8-row",
          "quantization": "NVFP4 experts + int8-row dense; KV int8",
          "drafter_model": "dflash2-395m-finetuned", "kv_quant": "int8"},
         "gpu1", "Qwen4 soup_a050 (--kv int8)"),
    )
    doc_avg = {"muse_glimmer_15_30b": 1.04, "qwen4_35b_a3b_soup50": 0.35}
    for key, label, model_over, scope, cfg in eval_models:
        blk = deep[key]
        base = dict(model_over)
        base.update({"gpu_scope": scope, "serving_mode": "serve",
                     "measurement_date": "2026-12-20"})
        base["limitations_note"] = ("deep-eval session: both models served "
                                    "simultaneously, one dedicated card "
                                    "each; deterministic suite (T=0, "
                                    "Python-graded, 16 tasks: 4 math, "
                                    "4 logic, 2 JSON, 6 code); a small "
                                    "deterministic suite, not a "
                                    "statistical reliability gate")
        note = base.pop("limitations_note")
        walls = []
        for t in blk["eval_tasks"]:
            walls.append(float(t["wall_s"]))
            rows.append(mgg_row(state, "MGG-005", "MGG-EVAL",
                                "eval_task_wall_s", fnum(t["wall_s"]), "s",
                                workload=f"deterministic task {t['task']} "
                                f"({t['kind']})",
                                limits=(f"pass={str(t['pass']).lower()}; "
                                        f"completion tokens {t['comp_tok']}; "
                                        + note),
                                samples="1 task run (T=0)", **base))
        mean_wall = sum(walls) / len(walls)
        avg_row = mgg_row(state, "MGG-005", "MGG-EVAL",
                          "eval_avg_task_wall_s", fnum(round(mean_wall, 2)),
                          "s",
                          workload="mean per-task wall time",
                          limits="mean of the 16 per-task wall_s rows; "
                          + note, vclass="DERIVED",
                          vlevel="script-verified",
                          derivation=f"mean of 16 per-task wall_s values = "
                          f"{mean_wall:.4f} s",
                          samples="16 tasks", **base)
        if abs(mean_wall - doc_avg[key]) > 0.005:
            avg_row["limitations"] += (f"; the campaign report records "
                                       f"avg {doc_avg[key]} s/task — "
                                       f"recomputed {mean_wall:.2f} s "
                                       "(rounding spread flagged, not "
                                       "reconciled)")
        rows.append(avg_row)
        rows.append(mgg_row(state, "MGG-005", "MGG-EVAL",
                            "eval_tasks_passed", str(blk["eval_passed"]),
                            "tasks (of 16)",
                            workload="deterministic 16-task suite",
                            limits="16/16 PASS (both models); " + note,
                            disposition="pass", samples="16 tasks",
                            **base))

    # --- MGG-006: concurrency sweep ---------------------------------------
    conc_models = (
        ("muse_glimmer_15_30b", "Muse Glimmer 1.5 30B", "64",
         dict(MGG_MODEL, quantization="NVFP4 QAT release weights; "
              "KV nvfp4"), "gpu0", "nvfp4"),
        ("qwen4_35b_a3b_soup50", "Qwen4-35B-A3B soup_a050", "4",
         eval_models[1][2], "gpu1", "int8"),
    )
    for key, label, max_run, model_over, scope, kv in conc_models:
        blk = deep[key]
        base = dict(model_over)
        base.update({"gpu_scope": scope, "serving_mode": "serve",
                     "max_running_requests": max_run,
                     "kv_quant": kv, "output_tokens": "192",
                     "concurrency_semantics": "offered-slots",
                     "measurement_date": "2026-12-20"})
        note = ("max_tokens=192 per request; deep-eval session: both models "
                "served simultaneously, one dedicated card each; "
                + ("configured server limit --max-running 64 for this arm; "
                   "the architectural ceiling was not separately probed"
                   if max_run == "64" else
                   "CONFIGURED server limit --max-running 4: concurrency "
                   "levels above 4 were NOT tested for this model in this "
                   "campaign (configured limit, not an architectural "
                   "ceiling); matched comparisons exist only at c=1 and "
                   "c=4"))
        for cell in blk["concurrency"]:
            c = cell["concurrency"]
            common = dict(workload=f"concurrency sweep c={c}",
                          concurrency=str(c), samples="1 sweep cell")
            rows.append(mgg_row(state, "MGG-006", "MGG-CONCURRENCY",
                                "aggregate_tps", fnum(cell["agg_tok_s"]),
                                "tok/s",
                                limits=f"completion tokens "
                                f"{cell['completion_tokens']}; wall "
                                f"{cell['wall_s']} s; {note}", **common,
                                **base))
            rows.append(mgg_row(state, "MGG-006", "MGG-CONCURRENCY",
                                "wall_s", fnum(cell["wall_s"]), "s",
                                limits=note, **common, **base))
            rows.append(mgg_row(state, "MGG-006", "MGG-CONCURRENCY",
                                "errors", str(cell["errors"]), "count",
                                limits="harness error count; " + note,
                                disposition="pass" if cell["errors"] == 0
                                else "fail", **common, **base))

    # --- MGG-007: needle-in-a-haystack retrieval --------------------------
    niah_models = (
        ("muse_glimmer_15_30b", "Muse Glimmer 1.5 30B", "nvfp4",
         dict(MGG_MODEL, quantization="NVFP4 QAT release weights; "
              "KV nvfp4"), "gpu0"),
        ("qwen4_35b_a3b_soup50", "Qwen4-35B-A3B soup_a050", "int8",
         eval_models[1][2], "gpu1"),
    )
    for key, label, kv, model_over, scope in niah_models:
        blk = deep[key]
        base = dict(model_over)
        base.update({"gpu_scope": scope, "serving_mode": "serve",
                     "kv_quant": kv, "measurement_date": "2026-12-20"})
        note = ("50% depth, exact passcode; deep-eval session: both models "
                "served simultaneously, one dedicated card each; nominal "
                "target depth vs actual tokenized prompt length are "
                "distinct (the actual count is recorded per row)")
        for n in blk["niah"]:
            tk = n["target_k"]
            common = dict(
                context_length=f"{tk}K-target",
                context_nominal=f"{tk}K-target",
                context_actual_tokens=str(n["prompt_tokens"]),
                samples="1 retrieval run")
            rows.append(mgg_row(state, "MGG-007", "MGG-NIAH",
                                "niah_retrieval_wall_s", fnum(n["wall_s"]),
                                "s",
                                workload=(f"needle-in-a-haystack "
                                          f"retrieval {tk}K target"),
                                limits=f"HIT (passcode {n['reply_head']}); "
                                f"{n['prompt_tokens']:,} actual prompt "
                                f"tokens for the {tk}K nominal target; "
                                + note,
                                disposition="pass" if n["hit"] else "fail",
                                **common, **base))
            rows.append(mgg_row(state, "MGG-007", "MGG-NIAH",
                                "prompt_tokens", str(n["prompt_tokens"]),
                                "tokens",
                                workload=f"NIAH actual tokenized prompt "
                                f"({tk}K target)",
                                limits="actual tokenized input length "
                                "(distinct from the nominal target); " + note,
                                **common, **base))

    # --- MGG-008: reliability probes (Muse only) --------------------------
    rel = j_mgg["reliability"]
    tp = rel["tool_probe"]
    probe_base = {"serving_mode": "serve",
                  "tuning_config": ("--kv int8 --spec 16 --vision dynamic "
                                    "--max-context 262144"),
                  "spec_method": "dflash2", "spec_width": "16",
                  "spec_config": "drafter=dflash2-meta-assistant;spec=16",
                  "drafter_model": "dflash2-meta-assistant",
                  "kv_quant": "int8"}
    # Strict suite result per the campaign report: P1/P2/P5/P6/P7 pass as
    # recorded; P3/P4 carry strict_metric failures (harness-related lookups
    # plus one model-artifact concern), so they do not count as passes.
    passed = sum(1 for k in ("P1_basic", "P2_direct", "P3_multistep",
                             "P4_error", "P5_structured", "P6_phrasing",
                             "P7_template") if tp[k] == "pass")
    rows.append(mgg_row(state, "MGG-008", "MGG-RELIABILITY",
                        "tool_probe_passed", str(passed), "probes (of 7)",
                        workload="tool-probe suite full (Muse Glimmer, "
                        "gate-serve flags)",
                        limits=("strict suite result 5/7: P1/P2/P5/P6/P7 "
                                "PASS; P3 hit a case-sensitive harness "
                                "lookup (the probe's city lookup is "
                                "case-sensitive, so the London call fell "
                                "back to the probe's default 15/cloudy "
                                "values — harness-related); P4 recognized "
                                "the timeout in prose but the keyword list "
                                "missed 'timed out' (harness-related) AND "
                                "raw <atem:function_calls> dialect markup "
                                "leaked into message content on the "
                                "post-error retry turn (model-artifact "
                                "concern); seven fixed prompts, not a "
                                "statistical sample; NO Qwen4 tool-probe "
                                "result exists for this campaign — the "
                                "comparison 'cleaner post-error tool-call "
                                "handling' is not supported by shipped "
                                "data (corrections.md C38)"),
                        disposition="fail", samples="1 run per probe"))
    for pname, pkey in (("P3_multistep", "P3_multistep"),
                        ("P4_error", "P4_error")):
        rows.append(mgg_row(state, "MGG-008", "MGG-RELIABILITY",
                            f"tool_probe_{pname}_passed", "0", "count",
                            workload=f"tool-probe {pname} (Muse Glimmer)",
                            limits=("0 = fail under strict scoring; "
                                    "harness-vs-model distinction in the "
                                    "suite row"),
                            disposition="fail", samples="1 run"))
    rows.append(mgg_row(state, "MGG-008", "MGG-RELIABILITY",
                        "text_probe_passed", "1", "count",
                        workload="text smoke probe (Muse Glimmer)",
                        limits=("1 = pass: PONG; requires max_tokens > 16 "
                                "(the dialect spends initial tokens on "
                                "reasoning); first attempt with "
                                "max_tokens=16 returned empty, rechecked "
                                "with 256"),
                        disposition="pass", samples="1 run"))
    rows.append(mgg_row(state, "MGG-008", "MGG-RELIABILITY",
                        "vision_probes_passed", "2", "probes (of 2)",
                        workload="vision probes (Muse Glimmer, --vision "
                        "dynamic)",
                        limits="2/2 PASS: exact text extraction and figure "
                        "extraction from a local infographic",
                        disposition="pass", samples="1 run per probe"))
    for r in rows:
        if r.get("evidence_id") == "MGG-008":
            r.update(probe_base)

# ===========================================================================
# Engine-only delta rows (V80-001, DERIVED): the report §1 delta column,
# recomputed from the retained matrix rows.
# ===========================================================================

def add_v080_deltas(state, j_single):
    idx = {(r["version"], r["pack"], r["drafter"]): r for r in j_single}
    ref = "data/basalt-v0.8.0-single-gpu.json"
    for drafter in ("dflash2", "mtp"):
        a = idx.get(("v0.7.1", "radixark-nvfp4", drafter))
        b = idx.get(("v0.8.0", "radixark-nvfp4", drafter))
        if not a or not b:
            continue
        d = {
            "campaign": C_V080, "evidence_id": "V80-001",
            "experiment_id": "V080-MATRIX", "hardware": V080_HW,
            "engine_version": "basalt v0.8.0 @ bb70ebecd4",
            "engine_build": "bb70ebecd4",
            "model_family": "Qwen4-35B-A3B", "model_exact": "Qwen4-35B-A3B",
            "model": V080_PACKS["radixark-nvfp4"]["model"],
            "model_variant": "radixark-nvfp4-d8766aa8",
            "architecture": "moe", "total_params_b": "35",
            "active_params_b": "3", "variant_class": "base",
            "pack_provider": "RadixArk",
            "calibration_variant": "modelopt-calibrated",
            "weight_quant": "nvfp4", "dense_quant": "q6_k",
            "quantization": "NVFP4 experts + Q6_K dense; KV int8",
            "kv_quant": "int8", "serving_mode": "bench",
            "spec_method": drafter, "spec_width": "8",
            "spec_config": f"drafter={drafter};spec=8",
            "drafter_model": ("dflash2-395m" if drafter == "dflash2"
                              else "mtp"),
            "gpu_model": "RTX 5090", "gpu_count": "1",
            "vram_capacity_mib": "32607", "pcie_config": "gen4-x16",
            "p2p_status": "patched-enabled", "power_limit_w": "600",
            "hardware_tuning": "lact-nonstock",
            "gpu_config": "single", "gpu_scope": "gpu1",
            "data_class": "empirical", "verification_class": "DERIVED",
            "verification_level": "derived-arithmetic",
            "measurement_date": "2026-12-18",
            "sample_count": "1 run per engine version (seed 42)",
            "baseline": "v0.7.1 control row (same pack, same drafter, "
                        "same flags)",
            "source_ref": ref + "#run=v0.7.1__radixark-nvfp4__" + drafter,
            "stat_summary": "single",
        }
        for fx in ("conv", "struct", "prose"):
            old, new = a[f"tg_{fx}_tps"], b[f"tg_{fx}_tps"]
            delta = (new / old - 1) * 100
            d["metric"] = "decode_tps_delta_vs_v071_pct"
            d["value"] = f"{delta:.1f}"
            d["unit"] = "%"
            d["workload"] = (f"engine-only delta ({fx} fixture, "
                             f"{drafter} drafter)")
            d["derivation"] = (f"{fnum(new)} / {fnum(old)} - 1 = "
                               f"{delta:+.1f}% (report §1 delta column "
                               "agrees)")
            d["limitations"] = ("single-run deltas; same hardware and "
                                "flags; engine-only comparison at fixed "
                                "pack and drafter")
            state["rows"].append(mk(d))
        old_v, new_v = a["peak_vram_mib"], b["peak_vram_mib"]
        d["metric"] = "vram_peak_delta_vs_v071_mib"
        d["value"] = fnum(new_v - old_v)
        d["unit"] = "MiB"
        d["workload"] = f"engine-only delta (peak VRAM, {drafter} drafter)"
        d["derivation"] = (f"{fnum(new_v)} - {fnum(old_v)} = "
                           f"{new_v - old_v:+d} MiB")
        d["limitations"] = ("single-run peak-VRAM delta; dynamic KV pool "
                            "allocates as context grows")
        state["rows"].append(mk(d))


# ===========================================================================
# Evidence records (evidence-index.csv). gpu_placement texts stay
# consistent with the measurement rows' gpu_config (single) per the
# explorer-semantics contract.
# ===========================================================================

EVIDENCE_COLS = ["evidence_id", "campaign", "purpose", "measurement_date",
                 "hardware", "engine_version", "model", "quantization",
                 "gpu_placement", "workload", "context_length",
                 "sample_count", "verification_class", "limitations",
                 "reproduction_limitation", "source_ref"]

V080_PLACEMENT = ("single (GPU 1; GPU 0 isolated on v0.7.1 production "
                  "serving during the matrix/tuning runs; gate and "
                  "re-conversion runs on the same single-GPU "
                  "configuration)")
V080_REPRO = ("launch flags recorded in the campaign report and JSON "
              "records; harness binaries live in the engine repo; no "
              "multi-day replication")
V080_LIMITS = ("single host, single repetition (-r 1); throughput, "
               "acceptance, VRAM, and GPU power only; KLD quality gates "
               "not re-run; tool reliability recorded separately "
               "(V80-003); power is GPU telemetry scope and the 600 W "
               "figure is a configured limit, not consumption")

EVIDENCE_NEW = [
    {"evidence_id": "V80-001", "campaign": C_V080,
     "purpose": "Basalt v0.7.1→v0.8.0 engine-only delta (RadixArk NVFP4 "
                "controls, DFlash2 + MTP) and the 4-pack × 2-drafter "
                "matrix on v0.8.0; single-GPU RTX 5090, production-"
                "adjacent bench flags",
     "measurement_date": "2026-12-18", "hardware": V080_HW,
     "engine_version": "basalt v0.7.1 / v0.8.0",
     "model": "Qwen4-35B-A3B (4 packs: radixark-nvfp4, official-nvfp4, "
              "official-mxfp8, radixark-dq8)",
     "quantization": "NVFP4 / MXFP8 / DQ8 packs; KV int8 throughout",
     "gpu_placement": V080_PLACEMENT,
     "workload": "basalt-bench prefill ladder 16K-128K + conv/struct/"
                 "prose fixture decode",
     "context_length": "16384-131072 prompt depths (configured "
                       "max-context 1048576)",
     "sample_count": "10 runs (seed 42, -r 1)",
     "verification_class": "MEASURED", "limitations": V080_LIMITS,
     "reproduction_limitation": V080_REPRO,
     "source_ref": "data/basalt-v0.8.0-single-gpu.json"},
    {"evidence_id": "V80-002", "campaign": C_V080,
     "purpose": "Strictly lossless runtime tuning sweep at the 768K "
                "context floor (spec 8/12/16, kv-pool full, ram-reserve "
                "2048): negative/confirmation result — the v0.8.0 "
                "defaults (--max-context 1048576 --kv-pool on --spec 8 "
                "--drafter dflash2) are already at the lossless ceiling "
                "on a single RTX 5090; DFlash2DraftModel has a fixed "
                "block_size=8 so spec 12/16 produce identical draft "
                "lengths",
     "measurement_date": "2026-12-18", "hardware": V080_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4",
     "model": "Qwen4-35B-A3B (official-nvfp4, radixark-nvfp4)",
     "quantization": "NVFP4 packs; KV int8; kv-pool full variant recorded",
     "gpu_placement": V080_PLACEMENT,
     "workload": "lossless tuning sweep (prefill + fixture decode)",
     "context_length": "786432 configured floor; prompt depths "
                       "16384-131072",
     "sample_count": "6 runs (seed 42)",
     "verification_class": "MEASURED",
     "limitations": V080_LIMITS + "; --kv-pool full pre-allocates +4.97 "
                    "GiB VRAM and slightly lowers prefill (-1.0% to "
                    "-2.8%)",
     "reproduction_limitation": V080_REPRO,
     "source_ref": "data/basalt-v0.8.0-lossless-tuning.json"},
    {"evidence_id": "V80-003", "campaign": C_V080,
     "purpose": "Production reliability gates on v0.8.0 (GPU 1, "
                "production serving flags): radixark-nvfp4 7/7 tool "
                "probe + 14/14 functional acceptance; official-nvfp4 "
                "6/7 (P3 parallel-call fail) + 14/14 functional; "
                "throughput alone does not promote a pack (decision "
                "record 005)",
     "measurement_date": "2026-12-18", "hardware": V080_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4",
     "model": "Qwen4-35B-A3B (radixark-nvfp4, official-nvfp4)",
     "quantization": "NVFP4 packs; KV int8",
     "gpu_placement": V080_PLACEMENT,
     "workload": "tool-probe suite P1-P7 + production acceptance suite "
                 "(cold in-suite gate protocol)",
     "context_length": "production serving flags (--max-context "
                       "1048576)",
     "sample_count": "1 run per probe/check; both packs",
     "verification_class": "MEASURED",
     "limitations": "the tool-probe suite is seven fixed prompts, not a "
                    "statistical sample; 3_identity_gpu fails by design "
                    "on v0.8.0 (identity pin predates it) and is "
                    "excluded from the functional judgment; gate "
                    "records are one run per probe/check",
     "reproduction_limitation": V080_REPRO,
     "source_ref": "data/basalt-v0.8.0-radixark-reconvert.json"
                   "#gates_v080_gpu1"},
    {"evidence_id": "V80-004", "campaign": C_V080,
     "purpose": "RadixArk re-conversion hypothesis test: is the "
                "official pack's speed advantage a property of the pack "
                "layout rather than the weights? Re-converting "
                "RadixArk/Qwen4-35B-A3B-NVFP4 with the v0.8.0 "
                "converter into the published fast layout. Verdict: "
                "speed CONFIRMED layout-driven (prefill/struct match "
                "the official pack within ±0.5% with byte-identical "
                "expert codes); reliability REFUTED as stated (6/7 + "
                "13/14 under the gate protocol); not promoted; the "
                "P2/plus_city refusals are decomposed in V80-005",
     "measurement_date": "2026-12-18", "hardware": V080_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4 (converter "
                       "bb70ebecd4)",
     "model": "Qwen4-35B-A3B RadixArk NVFP4 v080 reconvert (dc2242e9)",
     "quantization": "NVFP4 experts (byte-identical to the 7/7 pack); "
                     "int8-row dense; FP8 HC; IQ4_NL table; KV int8",
     "gpu_placement": V080_PLACEMENT,
     "workload": "re-conversion + bench + gate protocol (2 runs + 1 "
                 "fresh-restart check)",
     "context_length": "production serving flags (--max-context "
                       "1048576)",
     "sample_count": "1 conversion (427 s); 1 bench run; 3 gate runs",
     "verification_class": "MEASURED",
     "limitations": "GPU 0 ran the idle v0.8.0 official-pack service "
                    "during the re-conversion runs (both states idle); "
                    "MTP rows invalid for the re-converted pack (24,000 "
                    "vs 106,056-id draft_vocab); post-gate replays "
                    "ambiguous — the token-level mechanism is open, "
                    "flagged not resolved; shared-infrastructure caveat "
                    "(the gate server port doubles as a model-provider "
                    "endpoint; full-residency greedy tokens are "
                    "bitwise identical alone and batched)",
     "reproduction_limitation": V080_REPRO,
     "source_ref": "data/basalt-v0.8.0-radixark-reconvert.json"},
    {"evidence_id": "V80-005", "campaign": C_V080,
     "purpose": "Section-transplant isolation of the P2/plus_city "
                "tool-result refusals: cross-pack byte transplants of "
                "the gguf/dense_i8/hc_fp8 sections into the re-converted "
                "base. NEGATIVE WINNER: no variant reaches 7/7 probe ×3 "
                "+ 14/14 functional; the pack-side lever space within "
                "the campaign constraints (~34 GB, production flags) is "
                "exhausted. Attribution (measured): plus_city/7_tools ← "
                "table roundings × expert codes; P2 verbatim ← expert "
                "codes × the int8-row dense form; hc_fp8 neutral; "
                "official dense source-incompatible (fine-tune "
                "lineage); fp16 dense scales destabilize; refusals "
                "robust across RadixArk revisions",
     "measurement_date": "2026-12-18", "hardware": V080_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4",
     "model": "Qwen4-35B-A3B RadixArk NVFP4 v080 variants (7 gated)",
     "quantization": "NVFP4 experts throughout; section-level layout "
                     "factors",
     "gpu_placement": V080_PLACEMENT,
     "workload": "tool-probe suite ×3 per variant (run 1 cold, runs "
                 "2-3 warm) + acceptance ×1; unit-managed serving with "
                 "a pack-identity guard",
     "context_length": "production serving flags",
     "sample_count": "7 variants; winner criterion 7/7 ×3 + 14/14",
     "verification_class": "MEASURED",
     "limitations": "each variant gated once (determinism observed "
                    "across the three probe runs); no multi-day "
                    "replication; the v2/v-all/v5 broad-failure "
                    "readings rest on source-lineage inference (the "
                    "official source checkpoint is not on the host); "
                    "the baseline control was hand-launched (probe "
                    "evidence valid; acceptance requires unit-managed "
                    "serving)",
     "reproduction_limitation": V080_REPRO,
     "source_ref": "data/basalt-v0.8.0-radixark-7of7.json"},
    {"evidence_id": "V80-006", "campaign": C_V080,
     "purpose": "v1-gguf speed confirmation: the official IQ4_NL table "
                "variant reaches 14/14 functional acceptance at "
                "official-class speed (struct decode 1,373 tok/s, "
                "+1.4% vs official; prose 520 tok/s the highest of the "
                "three packs); the probe-side P2 refusal remains → not "
                "promotable per decision record 005",
     "measurement_date": "2026-12-18", "hardware": V080_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4",
     "model": "Qwen4-35B-A3B RadixArk NVFP4 v080 var1-gguf-official "
              "(8f5a062c)",
     "quantization": "NVFP4 experts; official IQ4_NL table; int8-row "
                     "dense; FP8 HC; KV int8",
     "gpu_placement": V080_PLACEMENT,
     "workload": "basalt-bench (identical flags to the matrix; single "
                 "run)",
     "context_length": "16384-131072 prompt depths",
     "sample_count": "1 run",
     "verification_class": "MEASURED", "limitations": V080_LIMITS,
     "reproduction_limitation": V080_REPRO,
     "source_ref": "data/basalt-v0.8.0-radixark-7of7.json#speed.v1_bench"},
    {"evidence_id": "V80-007", "campaign": C_V080,
     "purpose": "Hot-expert profile question (documented negative): in "
                "v0.8.0 the adaptive expert tier is Flash-Next-only; "
                "--expert-profile accepts shipped-format binary "
                "profiles with no writer tool in the tree; and the "
                "engine's placement plan for this pack on a 32 GiB card "
                "placed 19.1 GiB on the GPU with a 0.0 GiB RAM-copy "
                "target and 0.0 GiB of experts on SSD — full residency, "
                "so a workload-tuned profile has no residency headroom "
                "to reclaim",
     "measurement_date": "2026-12-18", "hardware": V080_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4",
     "model": "Qwen4-35B-A3B (official NVFP4 pack)",
     "quantization": "NVFP4 experts",
     "gpu_placement": "single (engine placement plan, 32 GiB card)",
     "workload": "placement-plan inspection (qualitative record; no "
                 "measurement rows)",
     "context_length": "",
     "sample_count": "1 placement plan",
     "verification_class": "MEASURED",
     "limitations": "qualitative/negative record; no throughput "
                    "measurements were run for this question",
     "reproduction_limitation": "the engine placement plan is reproducible "
                                "only with the engine repo",
     "source_ref": "data/basalt-v0.8.0-radixark-7of7.json#speed."
                   "hot_expert_profile"},
    {"evidence_id": "DF2-001", "campaign": C_DF2,
     "purpose": "DFlash2 fine-tuning pipeline bring-up: offline teacher "
                "hidden-state capture on sm_120 with pinned sglang "
                "(five root causes resolved: qwen4_moe→qwen4_exp "
                "rename, dead TRTLLM MoE branch, VLM double-unpack "
                "ordering, hyper-connection vs tapped-layer mismatch, "
                "post_next_hc_mix representation); 94-sample smoke: "
                "loss 8.569→2.629, token acc 44.6%→81.1%, identity "
                "5/5 byte-identical",
     "measurement_date": "2026-12-18", "hardware": DF2_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4 (sglang c19e9c7 "
                       "capture; SpecForge training)",
     "model": "Qwen4-35B-A3B official NVFP4 base + smoke DFlash2 "
              "drafter export",
     "quantization": "NVFP4 experts; KV int8",
     "gpu_placement": "single (production lane remained isolated "
                      "throughout; GPU index not recorded in the "
                      "campaign artifacts)",
     "workload": "offline capture + 100-step smoke training + identity "
                 "gate",
     "context_length": "8256 capture context (exact 8,192-token inputs)",
     "sample_count": "94 smoke samples; 100 steps",
     "verification_class": "MEASURED",
     "limitations": "privacy: training used sanitized local "
                    "coding/agent conversations combined with public "
                    "data; zero transcript content is included in this "
                    "repository — only methodology, hyperparameters, "
                    "and aggregate metrics",
     "reproduction_limitation": "training scripts and checkpoints live "
                                "outside any git repo by design; the "
                                "runbook records commands",
     "source_ref": "data/dflash2-domain-adaptation.json#phase1_smoke"},
    {"evidence_id": "DF2-002", "campaign": C_DF2,
     "purpose": "Phase 2 full training (lr 6e-4, 4,000 steps, ~11 "
                "epochs): NEGATIVE RESULT — warm-start forgetting "
                "(held-out eval loss minimized at step 1,000 then "
                "climbed to 7.419 at step 4,000); throughput regressed "
                "across every benchmark (tg conv -16.7%, tg prose "
                "-14.5%, tg struct -37.4%, held-out end_of_user T=0 "
                "-15.8%); identity 5/5 and tool-call probes 8/10 vs "
                "8/10 (zero regressions) passed; NOT promoted",
     "measurement_date": "2026-12-18", "hardware": DF2_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4 (SpecForge)",
     "model": "Qwen4-35B-A3B official NVFP4 base + fine-tuned DFlash2 "
              "drafter (lr 6e-4)",
     "quantization": "NVFP4 experts; KV int8",
     "gpu_placement": "single (production lane remained isolated "
                      "throughout; GPU index not recorded in the "
                      "campaign artifacts)",
     "workload": "full offline capture (1,434 train / 367 held-out "
                 "rows) + 4,000-step training + eval + gates",
     "context_length": "8256 capture context",
     "sample_count": "1 training run; eval curves as recorded",
     "verification_class": "MEASURED",
     "limitations": "negative result preserved, not repaired; the "
                    "regression deltas are recorded in the campaign "
                    "report; the raw fine-tuned-arm tok/s are not "
                    "retained in the shipped campaign JSON; privacy "
                    "note as DF2-001",
     "reproduction_limitation": "training scripts and checkpoints live "
                                "outside any git repo by design",
     "source_ref": "data/dflash2-domain-adaptation.json#phase2_lr6e4"},
    {"evidence_id": "DF2-003", "campaign": C_DF2,
     "purpose": "Phase 2.5 lower-LR sweep (1e-5 / 3e-5 / 5e-5, 800 "
                "steps, reusing the captured hidden-state cache): 5e-5 "
                "best (eval loss 5.5262, best step 700); dropping LR "
                "12× cut held-out eval loss by 1.30 nats, beat stock on "
                "unseen agent mid_loop (+5.7% T=0.6, +2.3% T=0) and tg "
                "prose acceptance (+1.7 pts), passed 5/5 exact identity, "
                "leaving only a -8.5% tg struct deficit (1,238.6 vs "
                "1,353.1 tok/s)",
     "measurement_date": "2026-12-18", "hardware": DF2_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4 (SpecForge)",
     "model": "Qwen4-35B-A3B official NVFP4 base + fine-tuned DFlash2 "
              "drafter (3 LR arms)",
     "quantization": "NVFP4 experts; KV int8",
     "gpu_placement": "single (production lane remained isolated "
                      "throughout; GPU index not recorded in the "
                      "campaign artifacts)",
     "workload": "lower-LR sweep arms (800 steps max each)",
     "context_length": "8256 capture context",
     "sample_count": "3 arms; 25m48s total (zero re-capture)",
     "verification_class": "MEASURED",
     "limitations": "small held-out samples (mid_loop n=12); modest "
                    "gains reflect the small training corpus rather "
                    "than a fundamental DFlash2 ceiling; privacy note "
                    "as DF2-001",
     "reproduction_limitation": "training scripts and checkpoints live "
                                "outside any git repo by design",
     "source_ref": "data/dflash2-domain-adaptation.json#phase25_lr_sweep"},
    {"evidence_id": "DF2-004", "campaign": C_DF2,
     "purpose": "Phase 2.6 weight-space model soup Pareto frontier "
                "(stock + p25_lr5e5, linear interpolation across all "
                "81/81 tensors, 18m12s, zero extra training): "
                "soup_a025 beats stock on all 4 unseen held-out splits; "
                "soup_a050 hits peak end_of_user T=0.6 (1,187.1 tok/s) "
                "and tg prose (502.8 tok/s, +1.0%) with +2.9% mid_loop "
                "T=0.6 and tg struct within -3.4%; every spliced "
                "checkpoint passed the 5/5 byte-identical identity gate",
     "measurement_date": "2026-12-18", "hardware": DF2_HW,
     "engine_version": "basalt v0.8.0 @ bb70ebecd4",
     "model": "Qwen4-35B-A3B official NVFP4 base + DFlash2 drafter "
              "soup (alphas 0.25/0.50/0.75) and the fine-tuned arm "
              "(alpha 1.0)",
     "quantization": "NVFP4 experts; KV int8",
     "gpu_placement": "single (production lane remained isolated "
                      "throughout; GPU index not recorded in the "
                      "campaign artifacts)",
     "workload": "soup evaluation: held-out agent splits (n=12/28/68) + "
                 "basalt-bench fixtures + identity gates",
     "context_length": "fixture decode; held-out agent workloads",
     "sample_count": "5 models; single-repetition fixtures",
     "verification_class": "MEASURED",
     "limitations": "single-host, single-repetition (-r 1) "
                    "measurements on 1,434 training rows; held-out "
                    "mid_loop sample size is small (n=12); the soup "
                    "interpolates the stock and fine-tuned DFlash2 "
                    "drafter checkpoints (target pack weights unchanged "
                    "— losslessness verified by the identity gate); "
                    "larger structured-JSON/code replay corpora remain "
                    "the next lever; privacy note as DF2-001",
     "reproduction_limitation": "training scripts and checkpoints live "
                                "outside any git repo by design",
     "source_ref": "data/dflash2-domain-adaptation.json"
                   "#phase26_model_soup_pareto"},
    {"evidence_id": "DF2-005", "campaign": C_DF2,
     "purpose": "Basalt v0.10.0 verification (a4cfc94) + soup_a050 "
                "promotion: v0.10.0 engine speedup +6.3% to +8.2% "
                "decode across every fixture at unchanged acceptance "
                "rates; soup_a050 (sha256 7efa6ff0…, 34,266,827,343 B, "
                "20 sections) stacks cleanly on v0.10.0 reaching 539.0 "
                "tok/s prose (+8.2% vs v0.8.0 stock, +1.8% vs v0.10.0 "
                "stock) with 5/5 byte-identical lossless output; "
                "end-to-end campaign gains (v0.7.1 RadixArk → v0.10.0 "
                "soup_a050) recorded as STACKED, not controlled",
     "measurement_date": "2026-12-19", "hardware": DF2_HW,
     "engine_version": "basalt v0.8.0 / v0.10.0 @ a4cfc94",
     "model": "Qwen4-35B-A3B official NVFP4 stock + soup_a050",
     "quantization": "NVFP4 experts; KV int8",
     "gpu_placement": "single (verification window; the Muse campaign "
                      "record notes this window ran on the workstation's "
                      "second physical card with its serving lane "
                      "stopped)",
     "workload": "basalt-bench (-p 16384 -t conv,struct,prose --seed 42 "
                 "-r 1) on v0.10.0 + identity gates",
     "context_length": "16384 prompt depth",
     "sample_count": "2 runs (stock, soup) + control values",
     "verification_class": "MEASURED",
     "limitations": "the v0.8.0 control re-run values (655.6/1,353.7 "
                    "tok/s) are recorded in the campaign report table; "
                    "the raw artifacts are not retained in the shipped "
                    "campaign JSON and differ slightly from the "
                    "2026-12-18 matrix stock row (656/1,354) — "
                    "single-run spread, flagged in corrections.md C36, "
                    "not reconciled; the end-to-end deltas stack engine "
                    "+ layout + drafter changes and are not a "
                    "controlled comparison",
     "reproduction_limitation": "engine binaries are third-party; "
                                "bench flags recorded",
     "source_ref": "data/dflash2-domain-adaptation.json"
                   "#basalt_v010_verification"},
    {"evidence_id": "MGG-001", "campaign": C_MGG,
     "purpose": "Muse-Glimmer-1.5-30B-NVFP4 pack conversion from "
                "Meta's NVFP4 release (Apache-2.0) + assistant (DFlash "
                "2 drafter) checkpoints; convert.py --verify PASS "
                "(exit 0, 88 s; gguf+meta section sha256 ok; 2,931 "
                "release tensors byte-identical in the pack)",
     "measurement_date": "2026-12-20", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94 (converter)",
     "model": "Muse-Glimmer-1.5-30B NVFP4 (653c7117)",
     "quantization": "NVFP4 QAT release weights; Meta DFlash 2 "
                     "assistant drafter",
     "gpu_placement": "single (conversion is host-local; no GPU "
                      "measurement)",
     "workload": "conversion + verification",
     "context_length": "",
     "sample_count": "1 conversion + verify",
     "verification_class": "MEASURED",
     "limitations": "conversion/verification record; no inference "
                    "measurements in this record",
     "reproduction_limitation": "source checkpoints are public "
                                "releases; conversion command recorded",
     "source_ref": "data/muse-glimmer-vs-qwen4.json#conversion"},
    {"evidence_id": "MGG-002", "campaign": C_MGG,
     "purpose": "Single-user speed & VRAM on basalt-bench v0.10.0 "
                "(GPU 0, seed 42): Muse arms A (int8/spec16), B "
                "(nvfp4/spec16, 1M configured ctx, prefill to 524288), "
                "C (int8/spec0) vs the Qwen4 v0.10.0 baselines; DFlash "
                "2 speedup on Muse: 11.3× struct (102→1,158 tok/s), "
                "3.0× conv, 2.2× prose. The Qwen4 stock/soup values are "
                "the DF2-005 v0.10.0 verification rows (measured "
                "2026-12-19); no duplicate rows are ingested",
     "measurement_date": "2026-12-20", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94",
     "model": "Muse-Glimmer-1.5-30B (3 arms)",
     "quantization": "NVFP4 release weights; KV int8 (A/C) and nvfp4 "
                     "(B) — weight and KV-cache quantization are "
                     "recorded separately",
     "gpu_placement": "single (GPU 0; --gpu 0; the second GPU and its "
                      "serving lane were untouched throughout)",
     "workload": "basalt-bench prefill ladders + conv/struct/prose "
                 "fixture decode (model-specific museglimmer fixtures)",
     "context_length": "16384-524288 prompt depths (arm B to 524288 "
                       "under a 1048576 configured max)",
     "sample_count": "3 arms × 1 run (seed 42, -r 1)",
     "verification_class": "MEASURED",
     "limitations": "single run per arm; the deepest prompt EXECUTED in "
                    "arm B was 524,288 tokens under a 1,048,576 "
                    "configured max (the arm label '1M ctx' is the "
                    "configured maximum, not an exercised 1M prompt); "
                    "upstream-reference comparisons are uncontrolled "
                    "(see MGG-009)",
     "reproduction_limitation": "fixtures are model-specific "
                                "(data/bench/museglimmer); engine "
                                "binaries are third-party",
     "source_ref": "data/muse-glimmer-vs-qwen4.json"
                   "#muse_glimmer_results"},
    {"evidence_id": "MGG-003", "campaign": C_MGG,
     "purpose": "Retained 1 s nvidia-smi telemetry windows for Muse "
                "arms A/B/C (GPU 0): power mean/max, VRAM, temperature, "
                "graphics/memory clocks, utilization; GPU scope on "
                "every row, never wall power",
     "measurement_date": "2026-12-20", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94",
     "model": "Muse-Glimmer-1.5-30B (3 arms)",
     "quantization": "KV int8 (A/C), nvfp4 (B)",
     "gpu_placement": "single (GPU 0; nvidia-smi -i 0)",
     "workload": "bench-window telemetry aggregates",
     "context_length": "",
     "sample_count": "3 windows (55/352/119 samples)",
     "verification_class": "MEASURED",
     "limitations": POWER_SCOPE + "; min-W not recorded for this "
                    "campaign; SM clock minimum not recorded (mean/max "
                    "retained)",
     "reproduction_limitation": "retained sampler aggregates only; raw "
                                "1-Hz files are outside the shipped set",
     "source_ref": "data/muse-glimmer-vs-qwen4.json"
                   "#muse_glimmer_results.telemetry_summary"},
    {"evidence_id": "MGG-004", "campaign": C_MGG,
     "purpose": "Qwen4 v0.10.0 baseline cross-reference: the stock "
                "official-NVFP4-09bc931b and soup_a050 values quoted in "
                "the Muse case study were measured 2026-12-19 under the "
                "DFlash2 campaign's v0.10.0 verification (evidence "
                "DF2-005; the workstation's second physical card, "
                "serving lane stopped for the window; --kv int8 "
                "--max-context 1048576 --spec 8 --drafter dflash2, -p "
                "16384 -t conv,struct,prose --seed 42 -r 1; same GPU "
                "model and 600 W configured limit as this campaign's "
                "card). No duplicate measurement rows are ingested for "
                "this campaign",
     "measurement_date": "2026-12-19", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94",
     "model": "Qwen4-35B-A3B official NVFP4 stock + soup_a050",
     "quantization": "NVFP4 experts; KV int8",
     "gpu_placement": "single (second physical card; cross-reference "
                      "record only)",
     "workload": "cross-reference provenance record (no measurement "
                 "rows of its own)",
     "context_length": "16384 prompt depth",
     "sample_count": "n/a (cross-reference)",
     "verification_class": "HISTORICALLY DOCUMENTED",
     "limitations": "provenance/cross-reference record; the measured "
                    "values live under DF2-005",
     "reproduction_limitation": "see DF2-005",
     "source_ref": "data/muse-glimmer-vs-qwen4.json"
                   "#qwen4_baseline_v0100"},
    {"evidence_id": "MGG-005", "campaign": C_MGG,
     "purpose": "Deterministic 16-task evaluation (T=0, Python-graded; "
                "4 math, 4 logic, 2 JSON, 6 code): Muse Glimmer 1.5 30B "
                "(--kv nvfp4) 16/16 PASS and Qwen4-35B-A3B soup_a050 "
                "(--kv int8) 16/16 PASS; Qwen4 mean per-task wall "
                "≈3× faster (report avg 0.35 vs 1.04 s/task; the "
                "recomputed per-task means are recorded per row)",
     "measurement_date": "2026-12-20", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94",
     "model": "Muse-Glimmer-1.5-30B vs Qwen4-35B-A3B soup_a050",
     "quantization": "KV nvfp4 (Muse) / int8 (Qwen4)",
     "gpu_placement": "single per model (deep-eval session: both models "
                      "served simultaneously, one dedicated card each — "
                      "Muse GPU 0, Qwen4 the other card)",
     "workload": "deterministic coding/math/logic/JSON suite (T=0, "
                 "Python-graded)",
     "context_length": "short task prompts",
     "sample_count": "16 tasks × 2 models (T=0, single run each)",
     "verification_class": "MEASURED",
     "limitations": "a small deterministic suite, not a statistical "
                    "reliability gate; 16/16 on both models does not "
                    "separate the models on accuracy; deep-eval session "
                    "ran both servers simultaneously (one dedicated "
                    "card each)",
     "reproduction_limitation": "suite definitions and grading harness "
                                "are campaign-local",
     "source_ref": "data/muse-glimmer-vs-qwen4.json#deep_eval"},
    {"evidence_id": "MGG-006", "campaign": C_MGG,
     "purpose": "Concurrency / aggregate-throughput sweep "
                "(max_tokens=192 per request, 0 errors): Muse tested "
                "c=1..64 (--max-running 64 CONFIGURED) reaching "
                "1,810.9 agg tok/s at c=64; Qwen4 soup_a050 measured at "
                "c=1 and c=4 ONLY (--max-running 4 CONFIGURED server "
                "limit — levels 8/16/32/64 were NOT tested for Qwen4 in "
                "this campaign; a configured limit is not an "
                "architectural ceiling). Matched comparisons exist only "
                "at c=1 and c=4 (Qwen4 ahead at both: 674.0 vs 284.7 "
                "and 1,476.4 vs 559.1 agg tok/s). Muse's c≥8 figures "
                "are demonstrated capability WITHOUT a matched Qwen4 "
                "counterpart; no comparative high-concurrency winner is "
                "declared",
     "measurement_date": "2026-12-20", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94",
     "model": "Muse-Glimmer-1.5-30B vs Qwen4-35B-A3B soup_a050",
     "quantization": "KV nvfp4 (Muse) / int8 (Qwen4)",
     "gpu_placement": "single per model (deep-eval session: both models "
                      "served simultaneously, one dedicated card each — "
                      "Muse GPU 0, Qwen4 the other card)",
     "workload": "concurrency sweep (fixed 192-token completions per "
                 "request)",
     "context_length": "short prompts; c=1..64 offered",
     "sample_count": "Muse 6 levels; Qwen4 2 levels (configured ceiling "
                     "4)",
     "verification_class": "MEASURED",
     "limitations": "unmatched Qwen4 concurrency levels (8/16/32/64) "
                    "are a testing gap, not a measured result; "
                    "demonstrated capability ≠ comparative superiority; "
                    "configured server limits ≠ architectural limits; "
                    "short 192-token completions, single sweep cell per "
                    "level; deep-eval session ran both servers "
                    "simultaneously",
     "reproduction_limitation": "sweep harness is campaign-local",
     "source_ref": "data/muse-glimmer-vs-qwen4.json#deep_eval"},
    {"evidence_id": "MGG-007", "campaign": C_MGG,
     "purpose": "Needle-in-a-haystack long-context retrieval (50% "
                "depth, exact passcode): Muse 4/4 HIT up to the 512K "
                "target (420,762 ACTUAL prompt tokens; --kv nvfp4); "
                "Qwen4 soup_a050 3/3 HIT at 32K/128K/256K (512K not "
                "run; --kv int8). Nominal target depth vs actual "
                "tokenized prompt length are recorded per row and "
                "never merged",
     "measurement_date": "2026-12-20", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94",
     "model": "Muse-Glimmer-1.5-30B vs Qwen4-35B-A3B soup_a050",
     "quantization": "KV nvfp4 (Muse) / int8 (Qwen4)",
     "gpu_placement": "single per model (deep-eval session: both models "
                      "served simultaneously, one dedicated card each — "
                      "Muse GPU 0, Qwen4 the other card)",
     "workload": "needle-in-a-haystack retrieval (exact passcode "
                 "recovery)",
     "context_length": "32K/128K/256K/512K nominal targets (actual "
                       "tokenized lengths recorded per row)",
     "sample_count": "Muse 4 depths; Qwen4 3 depths (512K not run)",
     "verification_class": "MEASURED",
     "limitations": "retrieval only — no long-context reasoning "
                    "evaluation exists for either model in this "
                    "campaign; the 512K target contains 420,762 actual "
                    "prompt tokens (the nominal target is not the "
                    "tokenized length); Qwen4 512K is untested",
     "reproduction_limitation": "NIAH harness is campaign-local",
     "source_ref": "data/muse-glimmer-vs-qwen4.json#deep_eval"},
    {"evidence_id": "MGG-008", "campaign": C_MGG,
     "purpose": "Muse reliability probes (gate-serve flags --kv int8 "
                "--spec 16 --vision dynamic --max-context 262144): "
                "text PONG (requires max_tokens > 16 — the dialect "
                "spends initial tokens on reasoning); vision 2/2 PASS "
                "(exact text and figure extraction); tool suite strict "
                "5/7 — P3 hit a case-sensitive harness lookup "
                "(harness-related) and P4's keyword list missed 'timed "
                "out' (harness-related) while raw <atem:function_calls> "
                "markup leaked on the post-error retry turn "
                "(model-artifact concern). NO Qwen4 tool-probe result "
                "exists for this campaign",
     "measurement_date": "2026-12-20", "hardware": MGG_HW,
     "engine_version": "basalt v0.10.0 @ a4cfc94",
     "model": "Muse-Glimmer-1.5-30B",
     "quantization": "KV int8; DFlash 2 spec-16",
     "gpu_placement": "single (GPU 0; served endpoint)",
     "workload": "text smoke + vision probes + tool-probe suite (full)",
     "context_length": "--max-context 262144",
     "sample_count": "1 run per probe",
     "verification_class": "MEASURED",
     "limitations": "seven fixed prompts, not a statistical sample; "
                    "harness-related vs model-related failures are "
                    "distinguished per probe; the Qwen4 side of any "
                    "tool-call comparison is untested in this campaign "
                    "(corrections.md C38)",
     "reproduction_limitation": "probe suite is campaign-local",
     "source_ref": "data/muse-glimmer-vs-qwen4.json#reliability"},
    {"evidence_id": "MGG-009", "campaign": C_MGG,
     "purpose": "External upstream 400 W reference context "
                "(jesdga95/basalt docs/models/museglimmer.md, fetched "
                "and verified 2026-12-20): RTX 5090 at a 400 W CONFIGURED "
                "limit, seed 1, cold engine, mean of two runs. "
                "Single-user decode (spec 16): 292/999/199 tok/s "
                "(conv/struct/prose); spec 0: 91/89/90; prefill "
                "10,268/9,154/7,409/5,295 tok/s at 16K/32K/64K/128K. "
                "64-request aggregate (batch_identity.py harness, 256 "
                "tokens per slot): drafter-on 1,545 tok/s — the figure "
                "the case-study verdict quotes. External documentation "
                "value: not a measurement of this repository; retained "
                "as traceable comparison context ONLY (the campaign "
                "JSON's upstream block retains the single-user decode "
                "and prefill figures; the 1,545 aggregate is quoted "
                "from the upstream table). The '+17%' verdict claim is "
                "an UNCONTROLLED comparison: power limit (600 vs 400 W "
                "configured), per-request output length (192 vs 256 "
                "tokens), harness, seed (42 vs 1), run count (single vs "
                "mean of two cold runs), and engine build all differ; "
                "no efficiency or superiority claim is made from it "
                "(corrections.md C35)",
     "measurement_date": "", "hardware": "external upstream documentation "
                                         "(RTX 5090, 400 W configured)",
     "engine_version": "upstream docs (build not stated in the quoted "
                       "table)",
     "model": "Muse-Glimmer-1.5-30B (upstream reference)",
     "quantization": "upstream reference configuration",
     "gpu_placement": "external machine (not this platform)",
     "workload": "external reference values (context record; no "
                 "measurement rows of its own)",
     "context_length": "",
     "sample_count": "mean of two upstream runs",
     "verification_class": "HISTORICALLY DOCUMENTED",
     "limitations": "external documentation table from another machine "
                    "configuration; never enters measurement rows; "
                    "uncontrolled comparison context only; the "
                    "configured 400 W limit is not measured consumption "
                    "of either machine",
     "reproduction_limitation": "external doc; not independently "
                                "re-verifiable from this repository's "
                                "artifacts",
     "source_ref": "external: jesdga95/basalt docs/models/museglimmer.md "
                   "(Speed section; fetched 2026-12-20)",
}
]


# ===========================================================================
# Normalization + assembly
# ===========================================================================

BASE_COLS = ["measurement_id", "evidence_id", "campaign", "metric",
             "value", "value_min", "value_max", "unit", "workload",
             "context_length", "model", "quantization", "engine_version",
             "hardware", "baseline", "sample_count", "verification_class",
             "verification_level", "measurement_date", "source_ref",
             "limitations", "derivation", "data_class", "gpu_config",
             "gpu_scope", "concurrency", "concurrency_semantics",
             "spec_config", "cache_state", "stat_summary",
             "variability_sd", "comparison_class", "telemetry_ref",
             "sampling_interval_s", "experiment_id"]

TRAIN_FAMILIES = {"DF2-SMOKE", "DF2-FULLTRAIN", "DF2-LRSWEEP"}


def normalize(row):
    """Idempotent post-pass rules (documented in schema.md)."""
    camp = row.get("campaign", "")
    exp = row.get("experiment_id", "")
    if camp == C_DF2 and exp in TRAIN_FAMILIES:
        if row.get("variant_class", "") == "base":
            row["variant_class"] = "fine-tune"
    if row.get("disposition", "") == "control":
        row["baseline"] = ""
    mv = row.get("model_variant", "")
    if mv.startswith("soup") or mv == "p25_lr5e5":
        row["pack_provider"] = "derived"


def _read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        rdr = csv.DictReader(fh)
        return list(rdr.fieldnames or []), list(rdr)


def _write(path, fields, rows):
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore",
                       lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def build_all():
    meas_fields, meas_rows = _read(MEAS_PATH)
    ev_fields, ev_rows = _read(EVID_PATH)
    tel_fields, tel_rows = _read(TEL_PATH)

    def jload(name):
        with open(os.path.join(HERE, name), encoding="utf-8") as fh:
            return json.load(fh)

    state = {"rows": [], "tel": [], "evidence": []}
    build_v080(jload("basalt-v0.8.0-single-gpu.json"),
               jload("basalt-v0.8.0-lossless-tuning.json"),
               jload("basalt-v0.8.0-radixark-reconvert.json"),
               jload("basalt-v0.8.0-radixark-7of7.json"), state)
    add_v080_deltas(state, jload("basalt-v0.8.0-single-gpu.json"))
    build_df2(jload("dflash2-domain-adaptation.json"), state)
    build_mgg(jload("muse-glimmer-vs-qwen4.json"), state)

    out_fields = list(meas_fields)
    for c in RI_COLS:
        if c not in out_fields:
            out_fields.append(c)

    existing_ev_ids = {r["evidence_id"] for r in ev_rows}
    existing_camps = {r.get("campaign", "") for r in meas_rows}
    existing_tel_ids = {r.get("telemetry_id", "") for r in tel_rows}

    max_id = 0
    for r in meas_rows:
        m = re.fullmatch(r"M(\d+)", r.get("measurement_id", "") or "")
        if m:
            max_id = max(max_id, int(m.group(1)))
    next_id = max_id + 1

    # Idempotence: a campaign is integrated exactly once — if the
    # canonical CSV already carries any row of a campaign, every
    # constructed row of that campaign is skipped. Per-row key dedup
    # would be wrong here: legitimately distinct rows share
    # metric/value/workload across packs, arms, and tuning runs.
    new_rows = []
    for r in state["rows"]:
        if r.get("campaign", "") in existing_camps:
            continue
        r["measurement_id"] = f"M{next_id}"
        next_id += 1
        new_rows.append(r)

    all_rows = meas_rows + new_rows
    for r in all_rows:
        reconstruct(r)
        normalize(r)

    new_ev = [e for e in EVIDENCE_NEW
              if e["evidence_id"] not in existing_ev_ids]
    new_tel = [t for t in state["tel"]
               if t["telemetry_id"] not in existing_tel_ids]

    meas_out = _write(None, out_fields, all_rows)
    ev_out = _write(None, ev_fields, ev_rows + new_ev)
    tel_out = _write(None, tel_fields, tel_rows + new_tel)
    return (meas_out, ev_out, tel_out,
            (MEAS_PATH, EVID_PATH, TEL_PATH))


def main(argv):
    check = "--check" in argv
    meas_out, ev_out, tel_out, paths = build_all()
    outputs = dict(zip(paths, (meas_out, ev_out, tel_out)))
    if check:
        drift = False
        for path, content in outputs.items():
            with open(path, encoding="utf-8") as fh:
                committed = fh.read()
            if committed != content:
                drift = True
                tmpdir = tempfile.mkdtemp(prefix="integrate-check-")
                tmp = os.path.join(tmpdir, os.path.basename(path))
                with open(tmp, "w", encoding="utf-8") as fh:
                    fh.write(content)
                print(f"INTEGRATE-FAIL: {os.path.basename(path)} drift; "
                      f"regenerated copy at {tmp}")
        if drift:
            print("  the committed dataset is stale or hand-edited; run "
                  "integrate_recent_campaigns.py to regenerate")
            return 1
        print("INTEGRATE-OK: dataset regenerates byte-identically "
              "(idempotent)")
        return 0
    for path, content in outputs.items():
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        print(f"Wrote {path} ({len(content):,} bytes)")
    return 0


ALL_COLS = BASE_COLS + [c for c in RI_COLS if c not in BASE_COLS]

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
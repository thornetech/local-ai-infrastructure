#!/usr/bin/env python3
"""Phase 6J category-table generator.

Renders the 15 research-category documents under docs/performance/categories/
FROM the canonical sanitized dataset (../data/*.csv) plus per-category
markdown templates (templates/NN-*.md.tmpl). Single authoritative numerical
source: no table value is hand-maintained; every number traces to a dataset
row (schema.md derivation rules apply to display rounding: values keep
recorded precision in the dataset; tables display source literals with a
stated display-rounding rule for float artifacts).

Usage:
    python3 generate_categories.py          # regenerate all 15 documents
    python3 generate_categories.py --check  # byte-compare vs committed
                                            # documents (fidelity gate);
                                            # exit 1 on drift

Deterministic: fixed ordering, no timestamps, no randomness. Stdlib only.

Template placeholders:
    {{TABLE:<id>}}        -> a generated markdown table (spec in TABLES)
    {{STAT:<name>}}       -> a dataset statistic (counts computed here)
    {{CATEGORY_TITLE}}    -> the category title (from the registry)
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(HERE, "..", "data"))
TEMPLATE_DIR = os.path.join(HERE, "templates")

# ---------------------------------------------------------------- registry

CATEGORIES = [
    ("01-model-engine-comparisons.md",
     "01. Model and engine comparisons"),
    ("02-decode-throughput.md", "02. Decode throughput"),
    ("03-prefill-throughput.md", "03. Prefill throughput"),
    ("04-single-vs-dual-gpu.md", "04. Single GPU versus dual GPU"),
    ("05-context-length-scaling.md", "05. Context-length scaling"),
    ("06-quantization.md", "06. Quantization"),
    ("07-speculative-decoding.md", "07. Speculative decoding"),
    ("08-concurrent-serving.md", "08. Concurrent serving"),
    ("09-gpu-power-consumption.md", "09. GPU power consumption"),
    ("10-vram-and-system-memory.md", "10. VRAM and system memory"),
    ("11-quality-and-reliability.md", "11. Quality and reliability"),
    ("12-engine-upgrade-regressions.md", "12. Engine upgrade regressions"),
    ("13-cpu-and-system-tuning.md", "13. CPU and system tuning"),
    ("14-p2p-and-pcie.md", "14. P2P and PCIe experiments"),
    ("15-negative-inconclusive.md", "15. Negative and inconclusive results"),
    ("16-whole-system-ac-wall-power.md",
     "16. Whole-system AC wall power"),
]

# ------------------------------------------------------------ data loading

def _read(name):
    path = os.path.join(DATA_DIR, name)
    if not os.path.isfile(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


MEAS = _read("measurements.csv")
EVID = _read("evidence-index.csv")
REPS = _read("repetitions.csv")
TEL = _read("telemetry-summaries.csv")
HIS = _read("historical-references.csv")
WS = {
    "idle": _read("whole-system-idle.csv"),
    "matched": _read("whole-system-matched-gpu-wall.csv"),
    "sustained": _read("whole-system-sustained.csv"),
    "peaks": _read("whole-system-peaks.csv"),
    "efficiency": _read("whole-system-q4opt-efficiency.csv"),
    "energy": _read("whole-system-energy-reconciliation.csv"),
    "ledger": _read("whole-system-gap-ledger.csv"),
}

# 2026-12-20 research-integrity extension: the generated category tables
# remain the DEC-era + whole-system surface (publication rule: "campaigns
# are disjoint eras; cross-campaign comparison is invalid"). The v0.8.0+
# era campaigns (Basalt v0.8.0 single-GPU, DFlash2 domain adaptation,
# Muse Glimmer vs Qwen4) are published from the same canonical dataset in
# their campaign documents, case studies, the interactive dashboard, and
# the interactive explorer; their rows are excluded from the generated
# category tables unless a table explicitly opts in (include_new_era).
NEW_ERA_CAMPAIGNS = {"V080-SINGLE-GPU", "DF2-DOMAIN-ADAPT",
                     "MGG-VS-QWEN4"}

# ---------------------------------------------------------------- helpers

def _is_float(text):
    try:
        float(text)
        return "." in text or "e" in text.lower()
    except (TypeError, ValueError):
        return False


def fmt(v, nd=4):
    """Display formatter: source literals pass through; float artifacts
    (long decimal tails from recorded medians/aggregates) display rounded
    to `nd` decimals with trailing zeros trimmed. The dataset keeps the
    literal; this rounding is stated in every generated document."""
    v = (v or "").strip()
    if not v:
        return ""
    if _is_float(v):
        try:
            f = float(v)
        except ValueError:
            return v
        if len(v.replace("-", "").replace(".", "").lstrip("0")) > 12:
            r = round(f, nd)
            s = f"{r:.{nd}f}".rstrip("0").rstrip(".")
            return s if s not in ("", "-0") else "0"
        return v
    return v


def vdisp(r):
    """Value-cell display for measurement rows: the source literal
    `value`; else the recorded band `value_min`–`value_max` for rows
    curated as ranges; else empty."""
    v = (r.get("value") or "").strip()
    if v:
        return v
    lo = (r.get("value_min") or "").strip()
    hi = (r.get("value_max") or "").strip()
    if lo or hi:
        return f"{lo}–{hi}"
    return ""


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return None


def q(rows=None, campaign=None, experiments=None, metric=None, unit=None,
      workload=None, context=None, mid=None, nonempty=None,
      sort_key=None, reverse=False, limit=None, include_new_era=False):
    """Query helper: filter measurement rows by field predicates.

    campaign/experiments/unit/context/mid: exact or comma-list membership
    (or a compiled regex when passed as a str starting with 're:').
    metric/workload: regex search (substring when no regex markers).
    nonempty: list of field names that must be non-empty.
    sort_key: field name, tuple/list of field names, or callable(row)->sort
    value.
    include_new_era: the v0.8.0+ era campaign rows are excluded by
    default (era-disjointness publication rule); set True only for a
    table that explicitly renders them.
    """
    rows = MEAS if rows is None else rows
    out = rows
    if not include_new_era:
        out = [r for r in out
               if (r.get("campaign") or "") not in NEW_ERA_CAMPAIGNS]

    def _match(field, want, row):
        have = (row.get(field) or "").strip()
        if isinstance(want, str) and want.startswith("re:"):
            return re.search(want[3:], have) is not None
        if isinstance(want, (list, tuple, set)):
            return have in want
        return have == want

    def _search(field, want, row):
        # metric/workload: regex search ("re:" prefix) or bare regex/substring
        # (honoring the docstring); a list matches if any element matches.
        have = (row.get(field) or "").strip()
        if isinstance(want, (list, tuple, set)):
            return any(_search(field, w, row) for w in want)
        if isinstance(want, str) and want.startswith("re:"):
            return re.search(want[3:], have) is not None
        return re.search(want, have) is not None

    if campaign is not None:
        out = [r for r in out if _match("campaign", campaign, r)]
    if experiments is not None:
        out = [r for r in out if _match("experiment_id", experiments, r)]
    if metric is not None:
        out = [r for r in out if _search("metric", metric, r)]
    if unit is not None:
        out = [r for r in out if _match("unit", unit, r)]
    if workload is not None:
        out = [r for r in out if _search("workload", workload, r)]
    if context is not None:
        out = [r for r in out if _match("context_length", context, r)]
    if mid is not None:
        out = [r for r in out if _match("measurement_id", mid, r)]
    if nonempty:
        out = [r for r in out
               if all((r.get(f) or "").strip() for f in nonempty)]
    if sort_key is not None:
        if callable(sort_key):
            out = sorted(out, key=sort_key, reverse=reverse)
        elif isinstance(sort_key, (list, tuple)):
            out = sorted(out, key=lambda r: tuple((r.get(k) or "")
                                                  for k in sort_key),
                         reverse=reverse)
        else:
            out = sorted(out, key=lambda r: (r.get(sort_key) or ""),
                         reverse=reverse)
    if limit is not None:
        out = out[:limit]
    return out


def md_table(headers, rows, aligns=None):
    """Render a markdown table. rows: list of list-of-str."""
    if aligns is None:
        aligns = ["l"] + ["r"] * (len(headers) - 1)
    marks = {"l": "---", "r": "---:", "c": ":---:"}
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(marks.get(a, "---") for a in aligns) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def measurement_table(rows, columns, sort_key=None, limit=None,
                      empty_note="_No rows matched._"):
    """columns: list of (header, field-or-callable, optional fmt-nd)."""
    rows = q(rows) if rows and isinstance(rows, dict) else rows
    if sort_key:
        rows = q(rows, sort_key=sort_key)
    if limit:
        rows = rows[:limit]
    if not rows:
        return empty_note
    headers = [c[0] for c in columns]
    body = []
    for r in rows:
        line = []
        for c in columns:
            v = c[1](r) if callable(c[1]) else r.get(c[1], "")
            if isinstance(v, str) and _is_float(v.strip()):
                v = fmt(v, c[2] if len(c) > 2 else 4)
            line.append(v)
        body.append(line)
    return md_table(headers, body)


def tel_table(rows, columns, sort_key=None):
    rows = [r for r in rows
            if (r.get("campaign") or "") not in NEW_ERA_CAMPAIGNS]
    if sort_key:
        rows = sorted(rows, key=sort_key)
    if not rows:
        return "_No telemetry rows present._"
    headers = [c[0] for c in columns]
    body = []
    for r in rows:
        line = []
        for c in columns:
            v = c[1](r) if callable(c[1]) else r.get(c[1], "")
            if isinstance(v, str) and _is_float(v.strip()):
                v = fmt(v)
            line.append(v)
        body.append(line)
    return md_table(headers, body)


def his_table(rows, columns, sort_key=None):
    if sort_key:
        rows = sorted(rows, key=sort_key)
    if not rows:
        return "_No historical-reference rows present._"
    headers = [c[0] for c in columns]
    body = []
    for r in rows:
        line = []
        for c in columns:
            v = c[1](r) if callable(c[1]) else r.get(c[1], "")
            if isinstance(v, str) and _is_float(v.strip()):
                v = fmt(v)
            line.append(v)
        body.append(line)
    return md_table(headers, body)


def stat(name):
    counts = {
        "measurements": len(MEAS),
        "evidence": len(EVID),
        "repetitions": len(REPS),
        "telemetry_windows": len(TEL),
        "historical": len(HIS),
        "charts": len([n for n in os.listdir(os.path.join(HERE, "..", "charts"))
                       if n.endswith(".svg")])
        if os.path.isdir(os.path.join(HERE, "..", "charts")) else 0,
    }
    return str(counts.get(name, 0))


# ---------------------------------------------------------------- TABLES
# Each entry: id -> dict(title, note, render(rows)->markdown).
# Render functions are defined below the registry and reference the query
# helpers; table specs stay declarative where possible.

TABLES = {}


def table(tid, title, note=""):
    def deco(fn):
        TABLES[tid] = {"title": title, "note": note, "render": fn}
        return fn
    return deco


# The table render functions themselves live in table_specs.py (kept
# separate for reviewability); this framework imports it.
import table_specs  # noqa: E402  (sibling module, stdlib-only)
table_specs.register(TABLES, table, {
    "MEAS": MEAS, "EVID": EVID, "REPS": REPS, "TEL": TEL, "HIS": HIS,
    "WS": WS,
    "q": q, "fmt": fmt, "md_table": md_table, "measurement_table":
    measurement_table, "tel_table": tel_table, "his_table": his_table,
    "stat": stat, "_num": _num, "vdisp": vdisp,
    "NEW_ERA_CAMPAIGNS": NEW_ERA_CAMPAIGNS,
})

# ---------------------------------------------------------------- render

PLACEHOLDER_RE = re.compile(r"\{\{(TABLE|STAT|CATEGORY_TITLE)(?::([^}]+))?\}\}")


def render(template_text, title):
    def sub(m):
        kind, name = m.group(1), (m.group(2) or "").strip()
        if kind == "CATEGORY_TITLE":
            return title
        if kind == "STAT":
            return stat(name)
        if kind == "TABLE":
            spec = TABLES.get(name)
            if spec is None:
                raise SystemExit(f"unknown table id: {name}")
            body = spec["render"]()
            out = []
            if spec.get("title"):
                out.append(f"**{spec['title']}**")
            out.append(body)
            if spec.get("note"):
                out.append("")
            if spec.get("note"):
                out.append(spec["note"])
            return "\n".join(out)
        return m.group(0)
    return PLACEHOLDER_RE.sub(sub, template_text)


def main():
    check = "--check" in sys.argv
    drifted = []
    missing = []
    for fname, title in CATEGORIES:
        tmpl_path = os.path.join(TEMPLATE_DIR, fname.replace(".md", ".md.tmpl"))
        out_path = os.path.join(HERE, fname)
        if not os.path.isfile(tmpl_path):
            missing.append(tmpl_path)
            continue
        with open(tmpl_path, encoding="utf-8") as fh:
            tmpl = fh.read()
        rendered = render(tmpl, title)
        if check:
            if not os.path.isfile(out_path):
                drifted.append(f"{fname}: committed document missing")
                continue
            with open(out_path, encoding="utf-8") as fh:
                committed = fh.read()
            if committed != rendered:
                drifted.append(f"{fname}: committed document differs from "
                               "generation")
        else:
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(rendered)
            print(f"wrote {fname}")
    if missing:
        print("MISSING TEMPLATES:", *missing, sep="\n  ")
        return 2
    if check:
        if drifted:
            print("category documents drifted from generation:")
            for d in drifted:
                print("  -", d)
            return 1
        print(f"all {len(CATEGORIES)} category documents regenerate "
              "byte-identically from the canonical dataset")
        return 0
    print(f"generated {len(CATEGORIES)} category documents")
    return 0


if __name__ == "__main__":
    sys.exit(main())
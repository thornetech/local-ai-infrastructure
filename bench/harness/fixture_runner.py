#!/usr/bin/env python3
"""fixture_runner.py - CPU-only fixture-mode runner (bench evidence track).

This runner is NEW work for this repository. It is NOT a port of the
historical study's tooling: the source study ships no serving/performance
harness, and this runner never claims otherwise.

It parses SYNTHETIC-FIXTURE measurement records from
bench/fixtures/measurements.jsonl (record shape inspired by the
repository's measurements schema semantics, see
docs/performance/data/schema.md), validates them, and reports:

  summarize         per-config throughput summary (human text + machine JSON)
  compare           percentage changes vs a named baseline config, with
                    denominator validation (baseline must be present and
                    positive; invalid percentages are rejected)
  efficiency        synthetic performance-per-watt and energy-per-token
                    metrics, computed ONLY from synthetic power+throughput
                    records; scope labels are echoed from the records
  gate              illustrative reliability gate: candidates failing the
                    gate are rejected EVEN IF faster (the production-gate
                    lesson, demonstrated with synthetic data)
  report            combined JSON report of the above (deterministic order)
  validate-records  standalone record validation listing invalid records
                    with reasons (missing unit, non-positive duration,
                    percentage out of range, duplicate record id,
                    value/type errors)

Every record must carry campaign=SYNTHETIC-FIXTURE and a SYNTH- evidence
id; records lacking the synthetic label are rejected. No number this
runner prints is a measured result, and none may be cited as one.

Determinism: no wall-clock timestamps, no randomness, no dict-order
dependence; every output list is sorted. Two consecutive runs produce
byte-identical stdout.

Exit codes:
  0  success
  1  data error: empty fixture file, no valid records, missing or
     non-positive baseline, invalid percentage, no gate-eligible candidates
  2  usage/environment error: unknown subcommand, missing fixture file

Python 3 standard library only. No network access, no GPU, no model
downloads, no inference.
"""

import argparse
import json
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(SCRIPT_DIR, "..", ".."))
DEFAULT_FIXTURES = os.path.normpath(
    os.path.join(SCRIPT_DIR, "..", "fixtures", "measurements.jsonl"))

SYNTHETIC_CAMPAIGN = "SYNTHETIC-FIXTURE"
THROUGHPUT_UNIT = "tok/s"
RELIABILITY_METRIC = "reliability_score"
GATE_METRIC = "decode_tps"
PCT_MIN, PCT_MAX = -100.0, 1000.0
DEFAULT_BASELINE = "synth-a"
DEFAULT_THRESHOLD = 0.95

REQUIRED_STRING_FIELDS = (
    "record_id", "evidence_id", "campaign", "config", "metric", "unit", "scope",
)
NUMERIC_OPTIONAL_FIELDS = ("duration_s", "power_w", "pct_change", "sample_count")


class RunnerError(Exception):
    """Data-level failure; exit code 1."""

    exit_code = 1


class FixtureNotFound(RunnerError):
    """The fixture file does not exist; exit code 2."""

    exit_code = 2


class FixtureUnreadable(RunnerError):
    """The fixture path exists but cannot be opened (permissions, I/O);
    exit code 2 — environment-class, per the documented exit-code
    contract (2 = usage/environment error).
    """

    exit_code = 2


# ------------------------------------------------------------- small helpers

def _is_num(value):
    """True for finite real numbers (bools are not numbers here)."""
    return (isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value))


def portable_path(path, sep=None, altsep=None):
    """Normalize path separators to '/' for deterministic cross-platform
    output.

    `sep`/`altsep` default to the running platform's os.sep / os.altsep, so
    only emitted display strings are normalized; internal filesystem
    behavior (open, os.path.join) is untouched. Tests may pass Windows
    values ('\\\\', '/') to exercise that representation on any host.
    """
    if sep is None:
        sep = os.sep
    if altsep is None:
        altsep = os.altsep
    out = path
    if sep and sep != "/":
        out = out.replace(sep, "/")
    if altsep and altsep != "/":
        out = out.replace(altsep, "/")
    return out


def display_path(path):
    """Repo-relative display path so output never embeds machine paths.
    Separators are normalized to '/' so captured output is byte-identical
    across operating systems (Windows os.sep is '\\', POSIX is '/')."""
    full = os.path.abspath(path)
    rel = os.path.relpath(full, REPO_ROOT)
    if rel == os.pardir or rel.startswith(os.pardir + os.sep):
        return portable_path(full)
    return portable_path(rel)


def mean(values):
    return sum(values) / len(values)


def fmt_tps(value):
    return f"{value:.2f}"


def fmt_rel(value):
    return f"{value:.3f}"


def fmt_eff(value):
    return f"{value:.4f}"


def dump_json(obj):
    return json.dumps(obj, indent=2, sort_keys=True)


# ------------------------------------------------------ load and validate

def validate_record(rec, line_no, first_seen):
    """Return a list of rejection reasons (empty list = valid record).

    `first_seen` maps record_id -> first line number; it is mutated so a
    repeated record_id is reported as a duplicate.
    """
    if not isinstance(rec, dict):
        return ["record is not a JSON object"]
    reasons = []
    for field in REQUIRED_STRING_FIELDS:
        if field not in rec:
            reasons.append(f"missing required field: {field}")
        elif not isinstance(rec[field], str) or not rec[field].strip():
            reasons.append(
                f"field {field} must be a non-empty string: {rec[field]!r}")
    campaign = rec.get("campaign")
    if isinstance(campaign, str) and campaign.strip() \
            and campaign != SYNTHETIC_CAMPAIGN:
        reasons.append("record is not labeled synthetic: campaign must be "
                       f"{SYNTHETIC_CAMPAIGN!r} (got {campaign!r})")
    eid = rec.get("evidence_id")
    if isinstance(eid, str) and eid.strip() and not eid.startswith("SYNTH"):
        reasons.append("record is not labeled synthetic: evidence_id must "
                       f"start with 'SYNTH-' (got {eid!r})")
    if "value" not in rec:
        reasons.append("missing required field: value")
    elif not _is_num(rec["value"]):
        reasons.append(f"value is not a finite number: {rec['value']!r}")
    for field in NUMERIC_OPTIONAL_FIELDS:
        if field in rec and not _is_num(rec[field]):
            reasons.append(f"{field} is not a finite number: {rec[field]!r}")
    duration = rec.get("duration_s")
    if _is_num(duration) and duration <= 0:
        reasons.append(f"duration_s must be a positive number: {duration!r}")
    power = rec.get("power_w")
    if _is_num(power) and power < 0:
        reasons.append(f"power_w must be a non-negative number: {power!r}")
    pct = rec.get("pct_change")
    if _is_num(pct) and not (PCT_MIN <= pct <= PCT_MAX):
        reasons.append(
            f"pct_change out of range [{PCT_MIN}, {PCT_MAX}]: {pct!r}")
    sample_count = rec.get("sample_count")
    if _is_num(sample_count) and (not isinstance(sample_count, int)
                                  or sample_count <= 0):
        reasons.append(
            f"sample_count must be a positive integer: {sample_count!r}")
    value = rec.get("value")
    if rec.get("unit") == THROUGHPUT_UNIT and _is_num(value) and value <= 0:
        reasons.append(f"throughput value must be positive: {value!r}")
    if rec.get("metric") == RELIABILITY_METRIC and _is_num(value) \
            and not (0.0 <= value <= 1.0):
        reasons.append("reliability_score value out of range [0.0, 1.0]: "
                       f"{value!r}")
    record_id = rec.get("record_id")
    if isinstance(record_id, str) and record_id.strip():
        if record_id in first_seen:
            reasons.append(f"duplicate record_id: {record_id} "
                           f"(first seen at line {first_seen[record_id]})")
        else:
            first_seen[record_id] = line_no
    return reasons


def load_and_validate(path, require_valid=True):
    """Parse the JSONL fixture file; split records into valid and invalid.

    Returns (valid_records, invalid, stats) where valid_records is a list
    of valid record dicts in file order, invalid is a list of
    (line_no, label, reasons), and stats counts total/valid/invalid.
    """
    if not os.path.isfile(path):
        raise FixtureNotFound(f"fixture file not found: {display_path(path)}")
    records = []
    invalid = []
    first_seen = {}
    total = 0
    try:
        fixture_handle = open(path, "r", encoding="utf-8")
    except OSError as exc:
        raise FixtureUnreadable(
            f"fixture file unreadable: {display_path(path)} ({exc})") from exc
    with fixture_handle as handle:
        for line_no, raw in enumerate(handle, 1):
            line = raw.strip()
            if not line:
                continue
            total += 1
            try:
                rec = json.loads(line)
            except ValueError as exc:
                invalid.append((line_no, f"line {line_no}",
                                [f"malformed JSON: {exc}"]))
                continue
            record_id = rec.get("record_id") if isinstance(rec, dict) else None
            if isinstance(record_id, str) and record_id.strip():
                label = record_id
            else:
                label = f"line {line_no}"
            reasons = validate_record(rec, line_no, first_seen)
            if reasons:
                invalid.append((line_no, label, reasons))
            else:
                records.append(rec)
    if total == 0:
        raise RunnerError(f"fixture file contains no records: "
                          f"{display_path(path)}")
    if require_valid and not records:
        raise RunnerError(
            f"no valid records in {display_path(path)}: all {total} "
            "record(s) are invalid (see validate-records)")
    stats = {"invalid": len(invalid), "total": total, "valid": len(records)}
    return records, invalid, stats


# ------------------------------------------------------------- aggregations

def throughput_groups(records):
    """Group throughput records by config / metric / scope."""
    groups = {}
    for rec in records:
        if rec.get("unit") != THROUGHPUT_UNIT:
            continue
        groups.setdefault(rec["config"], {}).setdefault(rec["metric"], {}) \
            .setdefault(rec["scope"], []).append(rec["value"])
    return groups


def metric_by_config(records, metric):
    """Per-config {n, mean} over valid records of one throughput metric."""
    per_config = {}
    for rec in records:
        if rec.get("metric") != metric or rec.get("unit") != THROUGHPUT_UNIT:
            continue
        per_config.setdefault(rec["config"], []).append(rec["value"])
    return {config: {"mean": mean(values), "n": len(values)}
            for config, values in per_config.items()}


def reliability_by_config(records):
    """Per-config {n, mean} over reliability_score records."""
    per_config = {}
    for rec in records:
        if rec.get("metric") != RELIABILITY_METRIC:
            continue
        per_config.setdefault(rec["config"], []).append(rec["value"])
    return {config: {"mean": mean(values), "n": len(values)}
            for config, values in per_config.items()}


def efficiency_groups(records):
    """Group throughput records by (config, scope, metric) with power data."""
    groups = {}
    for rec in records:
        if rec.get("unit") != THROUGHPUT_UNIT:
            continue
        key = (rec["config"], rec["scope"], rec["metric"])
        entry = groups.setdefault(
            key, {"n": 0, "powered_tps": [], "powered_w": []})
        entry["n"] += 1
        power = rec.get("power_w")
        if _is_num(power) and power > 0:
            entry["powered_tps"].append(rec["value"])
            entry["powered_w"].append(float(power))
    return groups


# -------------------------------------------------------------- subcommands

def summarize_json(records, stats, source):
    groups = throughput_groups(records)
    configs = {}
    for config in sorted(groups):
        metrics = {}
        for metric in sorted(groups[config]):
            scopes = {}
            for scope in sorted(groups[config][metric]):
                values = groups[config][metric][scope]
                scopes[scope] = {
                    "max_tps": round(float(max(values)), 2),
                    "mean_tps": round(float(mean(values)), 2),
                    "min_tps": round(float(min(values)), 2),
                    "n": len(values),
                }
            metrics[metric] = scopes
        configs[config] = metrics
    return {
        "campaign": SYNTHETIC_CAMPAIGN,
        "configs": configs,
        "invalid_records": stats["invalid"],
        "note": ("synthetic fixture throughput summary; contains no "
                 "measured results"),
        "records_valid": stats["valid"],
        "source": source,
        "unit": THROUGHPUT_UNIT,
    }


def summarize_text(records, stats, source):
    lines = [
        "# fixture_runner summarize - per-config throughput summary",
        f"# WARNING: synthetic records only (campaign={SYNTHETIC_CAMPAIGN}).",
        "# These are NOT measured results; they must not be cited as such.",
        f"# source: {source}",
        f"# records: {stats['valid']} valid, {stats['invalid']} invalid "
        "(invalid records are intentional negatives; see validate-records)",
        "",
        "== per-config throughput summary "
        "(grouped by config / metric / scope) ==",
    ]
    groups = throughput_groups(records)
    for config in sorted(groups):
        lines.append("")
        lines.append(f"config {config}")
        for metric in sorted(groups[config]):
            for scope in sorted(groups[config][metric]):
                values = groups[config][metric][scope]
                lines.append(
                    f"  {metric} [scope {scope}]: n={len(values)} "
                    f"mean={fmt_tps(mean(values))} {THROUGHPUT_UNIT} "
                    f"min={fmt_tps(min(values))} "
                    f"max={fmt_tps(max(values))}")
    return "\n".join(lines)


def compute_compare(records, baseline, metric):
    """Percentage changes vs the baseline config, with denominator checks."""
    stats_by_config = metric_by_config(records, metric)
    if baseline not in stats_by_config:
        available = ", ".join(sorted(stats_by_config)) or "(none)"
        raise RunnerError(
            f"baseline config not found: {baseline!r} (configs with "
            f"{metric} records: {available})")
    base = stats_by_config[baseline]
    if base["mean"] <= 0:
        raise RunnerError(
            "baseline mean must be positive (denominator validation): "
            f"{baseline} mean={fmt_tps(base['mean'])} {THROUGHPUT_UNIT}")
    baseline_scopes = sorted({rec["scope"] for rec in records
                              if rec.get("config") == baseline
                              and rec.get("metric") == metric
                              and rec.get("unit") == THROUGHPUT_UNIT})
    changes = {}
    for config in sorted(stats_by_config):
        if config == baseline:
            continue
        pct = ((stats_by_config[config]["mean"] - base["mean"])
               / abs(base["mean"]) * 100.0)
        if not (PCT_MIN <= pct <= PCT_MAX):
            raise RunnerError(
                f"invalid percentage for config {config}: {fmt_tps(pct)}% is "
                f"outside [{fmt_tps(PCT_MIN)}, {fmt_tps(PCT_MAX)}]")
        changes[config] = {
            "mean_tps": round(stats_by_config[config]["mean"], 2),
            "n": stats_by_config[config]["n"],
            "pct_change": round(pct, 2),
        }
    return {
        "baseline": baseline,
        "baseline_mean_tps": round(base["mean"], 2),
        "baseline_n": base["n"],
        "baseline_scopes": baseline_scopes,
        "changes": changes,
        "formula": ("(candidate_mean - baseline_mean) / "
                    "abs(baseline_mean) * 100"),
        "metric": metric,
    }


def compare_text(data):
    lines = [
        "# fixture_runner compare - percentage change vs baseline config",
        f"# WARNING: synthetic records only (campaign={SYNTHETIC_CAMPAIGN}).",
        f"# baseline config: {data['baseline']}",
        f"# metric: {data['metric']}",
        f"# baseline mean: {fmt_tps(data['baseline_mean_tps'])} "
        f"{THROUGHPUT_UNIT} (n={data['baseline_n']}; scopes: "
        f"{', '.join(data['baseline_scopes'])})",
        "# rule: " + data["formula"],
        "#       (dataset derivation rule 1; the baseline must be present "
        "and positive)",
        "",
    ]
    for config in sorted(data["changes"]):
        change = data["changes"][config]
        lines.append(
            f"config {config}: {change['pct_change']:+.2f}% "
            f"(mean {fmt_tps(change['mean_tps'])} {THROUGHPUT_UNIT} vs "
            f"baseline {fmt_tps(data['baseline_mean_tps'])} "
            f"{THROUGHPUT_UNIT}, n={change['n']})")
    lines.append("")
    lines.append(f"{data['baseline']} is the baseline reference and is "
                 "excluded from comparison.")
    return "\n".join(lines)


def efficiency_json(records):
    groups = efficiency_groups(records)
    entries = []
    for (config, scope, metric) in sorted(groups):
        entry = groups[(config, scope, metric)]
        item = {
            "config": config,
            "metric": metric,
            "n": entry["n"],
            "n_powered": len(entry["powered_tps"]),
            "scope": scope,
        }
        if entry["powered_tps"]:
            mean_tps = mean(entry["powered_tps"])
            mean_w = mean(entry["powered_w"])
            item["energy_per_token_j"] = round(mean_w / mean_tps, 4)
            item["mean_power_w"] = round(mean_w, 2)
            item["mean_throughput_tps"] = round(mean_tps, 2)
            item["performance_per_watt"] = round(mean_tps / mean_w, 4)
        entries.append(item)
    return {
        "energy_per_token_formula": ("mean_power_w / mean_throughput_tps "
                                     "(J/token)"),
        "entries": entries,
        "note": ("synthetic power+throughput records only; scope labels are "
                 "echoed from the records; NOT measured results"),
        "performance_per_watt_formula": ("mean_throughput_tps / mean_power_w "
                                         "(tok/s per W)"),
    }


def efficiency_text(records):
    lines = [
        "# fixture_runner efficiency - synthetic performance-per-watt / "
        "energy-per-token",
        f"# WARNING: synthetic records only (campaign={SYNTHETIC_CAMPAIGN}).",
        "# Computed ONLY from synthetic power+throughput records; scope "
        "labels are",
        "# echoed from each record's scope field. NOT measured results.",
        "# formulas:",
        "#   performance_per_watt = mean_throughput_tps / mean_power_w  "
        "[tok/s per W]",
        "#   energy_per_token     = mean_power_w / mean_throughput_tps  "
        "[J per token]",
        "#   (unit identity: W / (tok/s) = J/token)",
    ]
    groups = efficiency_groups(records)
    by_config = {}
    for key in sorted(groups):
        by_config.setdefault(key[0], []).append(key)
    for config in sorted(by_config):
        lines.append("")
        lines.append(f"config {config}")
        by_scope = {}
        for key in by_config[config]:
            by_scope.setdefault(key[1], []).append(key)
        for scope in sorted(by_scope):
            lines.append(f"  scope {scope}")
            for (_config, _scope, metric) in sorted(by_scope[scope]):
                entry = groups[(config, scope, metric)]
                if not entry["powered_tps"]:
                    lines.append(
                        f"    {metric}: n={entry['n']} powered=0 - skipped "
                        "(no power_w records in group)")
                    continue
                mean_tps = mean(entry["powered_tps"])
                mean_w = mean(entry["powered_w"])
                lines.append(
                    f"    {metric}: n={entry['n']} "
                    f"powered={len(entry['powered_tps'])} "
                    f"mean_throughput={fmt_tps(mean_tps)} {THROUGHPUT_UNIT} "
                    f"mean_power={fmt_tps(mean_w)} W")
                lines.append(
                    f"      performance_per_watt={fmt_eff(mean_tps / mean_w)}"
                    f" tok/s/W  "
                    f"energy_per_token={fmt_eff(mean_w / mean_tps)} J/token")
    return "\n".join(lines)


def compute_gate(records, threshold):
    """Rank configs by mean decode_tps; reject gate failures even if faster."""
    throughput = metric_by_config(records, GATE_METRIC)
    if not throughput:
        raise RunnerError(f"no configs have {GATE_METRIC} records; gate "
                          "cannot rank candidates")
    reliability = reliability_by_config(records)
    candidates = []
    for config in sorted(throughput):
        entry = {
            "config": config,
            "mean_tps": round(throughput[config]["mean"], 2),
            "mean_tps_raw": throughput[config]["mean"],
            "n": throughput[config]["n"],
        }
        if config not in reliability:
            entry["status"] = "NOT-ELIGIBLE"
            entry["reason"] = "no reliability_score records"
            candidates.append(entry)
            continue
        rel = reliability[config]["mean"]
        entry["reliability"] = round(rel, 3)
        entry["reliability_raw"] = rel
        if rel < threshold:
            entry["status"] = "REJECTED"
            entry["reason"] = (f"reliability {fmt_rel(rel)} < threshold "
                               f"{fmt_rel(threshold)}")
        else:
            entry["status"] = "PASS"
            entry["reason"] = ""
        candidates.append(entry)
    candidates.sort(key=lambda c: (-c["mean_tps_raw"], c["config"]))
    passing = [c for c in candidates if c["status"] == "PASS"]
    if not passing:
        raise RunnerError(
            f"no gate-eligible candidates: no config reaches reliability "
            f"{fmt_rel(threshold)}")
    fastest = candidates[0]
    selected = passing[0]
    return {
        "candidates": candidates,
        "fastest": fastest,
        "metric": GATE_METRIC,
        "rejected_despite_faster": (
            None if fastest["status"] == "PASS" else fastest),
        "selected": selected,
        "threshold": threshold,
    }


def gate_text(data, threshold):
    lines = [
        "# fixture_runner gate - illustrative reliability gate",
        f"# WARNING: synthetic records only (campaign={SYNTHETIC_CAMPAIGN}).",
        "# This gate illustrates the production-gate lesson (a faster "
        "configuration",
        "# that fails a reliability gate is rejected); with synthetic data "
        "it is NOT",
        "# a measured reliability result. See "
        "docs/decision-records/005-*.md.",
        f"# threshold: {fmt_rel(threshold)} (configure with --threshold)",
        f"# rule: candidates are ranked by mean {data['metric']}; a candidate",
        "#       whose mean reliability_score is below the threshold is "
        "rejected",
        "#       EVEN IF faster; the selected candidate is the fastest "
        "gate-passing one.",
        "",
        f"== candidates (mean {data['metric']}, descending) ==",
        "",
    ]
    for candidate in data["candidates"]:
        if candidate["status"] == "NOT-ELIGIBLE":
            lines.append(
                f"  {candidate['config']}: "
                f"{fmt_tps(candidate['mean_tps'])} {THROUGHPUT_UNIT}, "
                f"reliability n/a -> NOT-ELIGIBLE "
                f"({candidate['reason']})")
            continue
        status = candidate["status"]
        if status == "REJECTED":
            detail = f" -> REJECTED ({candidate['reason']})"
        else:
            detail = " -> PASS"
        lines.append(
            f"  {candidate['config']}: "
            f"{fmt_tps(candidate['mean_tps'])} {THROUGHPUT_UNIT}, "
            f"reliability {fmt_rel(candidate['reliability'])}{detail}")
    lines.append("")
    lines.append("== gate outcome ==")
    lines.append("")
    rejected = data["rejected_despite_faster"]
    if rejected is not None:
        lines.append(
            f"REJECTED-DESPITE-FASTER: {rejected['config']} is the fastest "
            f"candidate ({fmt_tps(rejected['mean_tps'])} {THROUGHPUT_UNIT})")
        verdict = ("fails the reliability gate"
                   if rejected["status"] == "REJECTED"
                   else "is not gate-eligible")
        lines.append(f"  but {verdict} ({candidate_reason(rejected)}).")
        lines.append("  It is rejected in favor of slower gate-passing "
                     "candidates - the production-gate")
        lines.append("  lesson, demonstrated with synthetic data.")
        lines.append("")
    selected = data["selected"]
    lines.append(
        f"SELECTED: {selected['config']} "
        f"({fmt_tps(selected['mean_tps'])} {THROUGHPUT_UNIT}, "
        f"reliability {fmt_rel(selected['reliability'])} >= "
        f"{fmt_rel(threshold)}) - the fastest")
    if rejected is not None:
        lines.append("  gate-passing candidate.")
    else:
        lines.append("  gate-passing candidate (the fastest candidate also "
                     "passes the gate).")
    return "\n".join(lines)


def candidate_reason(candidate):
    return candidate["reason"]


def validate_records_text(invalid, stats, source):
    lines = [
        "# fixture_runner validate-records - standalone record validation",
        f"# source: {source}",
        "# WARNING: the fixture file intentionally contains invalid records",
        "# (negative controls); they are listed below with reasons.",
        f"# total records: {stats['total']}  valid: {stats['valid']}  "
        f"invalid: {stats['invalid']}",
        "",
    ]
    if invalid:
        lines.append("INVALID RECORDS (excluded from all other subcommands):")
        for line_no, label, reasons in invalid:
            lines.append(f"  line {line_no}: {label} - "
                         + "; ".join(reasons))
        lines.append("")
    else:
        lines.append("No invalid records found.")
        lines.append("")
    lines.append(
        f"RESULT: {stats['valid']} valid record(s) available for the other "
        "subcommands.")
    return "\n".join(lines)


def build_report(records, stats, source, baseline, metric, threshold):
    gate = compute_gate(records, threshold)
    gate_json = {
        "candidates": [
            {key: value for key, value in candidate.items()
             if not key.endswith("_raw")}
            for candidate in gate["candidates"]
        ],
        "metric": gate["metric"],
        "rejected_despite_faster": (
            None if gate["rejected_despite_faster"] is None else {
                key: value
                for key, value in gate["rejected_despite_faster"].items()
                if not key.endswith("_raw")
            }),
        "selected": {key: value for key, value in gate["selected"].items()
                     if not key.endswith("_raw")},
        "threshold": threshold,
    }
    return {
        "campaign": SYNTHETIC_CAMPAIGN,
        "compare": compute_compare(records, baseline, metric),
        "determinism": ("sorted output; no timestamps; no randomness; two "
                        "consecutive runs are byte-identical"),
        "efficiency": efficiency_json(records),
        "gate": gate_json,
        "records": stats,
        "summarize": summarize_json(records, stats, source),
        "synthetic_note": ("all inputs are synthetic fixture records "
                           f"(campaign={SYNTHETIC_CAMPAIGN}); this report "
                           "contains no measured results"),
        "source": source,
    }


# ---------------------------------------------------------------------- CLI

def build_parser():
    parser = argparse.ArgumentParser(
        prog="fixture_runner.py",
        description=("CPU-only fixture-mode runner over SYNTHETIC-FIXTURE "
                     "records (new work; not a port of the historical "
                     "study's tooling; no measured results)."))
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    def add_common(subparser):
        subparser.add_argument(
            "--fixtures", default=DEFAULT_FIXTURES,
            help="path to the JSONL fixture file (default: "
                 "bench/fixtures/measurements.jsonl)")

    p = subparsers.add_parser(
        "summarize", help="per-config throughput summary (text + JSON)")
    add_common(p)
    p.add_argument("--format", choices=("text", "json", "both"),
                   default="both",
                   help="output form (default: both human text and "
                        "machine JSON to stdout)")

    p = subparsers.add_parser(
        "compare", help="percentage changes vs a named baseline config")
    add_common(p)
    p.add_argument("--baseline", default=DEFAULT_BASELINE,
                   help="baseline config name (default: "
                        f"{DEFAULT_BASELINE})")
    p.add_argument("--metric", default=GATE_METRIC,
                   help="throughput metric to compare (default: "
                        f"{GATE_METRIC})")

    p = subparsers.add_parser(
        "efficiency",
        help="synthetic performance-per-watt / energy-per-token (scope "
             "labelled)")
    add_common(p)

    p = subparsers.add_parser(
        "gate",
        help="illustrative reliability gate (faster candidates rejected on "
             "failure)")
    add_common(p)
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD,
                   help="reliability threshold in (0.0, 1.0] (default: "
                        f"{DEFAULT_THRESHOLD})")

    p = subparsers.add_parser(
        "report", help="combined JSON report of all analyses")
    add_common(p)
    p.add_argument("--baseline", default=DEFAULT_BASELINE,
                   help="baseline config name (default: "
                        f"{DEFAULT_BASELINE})")
    p.add_argument("--metric", default=GATE_METRIC,
                   help="throughput metric to compare (default: "
                        f"{GATE_METRIC})")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD,
                   help="reliability threshold in (0.0, 1.0] (default: "
                        f"{DEFAULT_THRESHOLD})")

    p = subparsers.add_parser(
        "validate-records",
        help="standalone record validation listing invalid records with "
             "reasons")
    add_common(p)
    return parser


def dispatch(args):
    source = display_path(args.fixtures)
    if args.subcommand == "validate-records":
        records, invalid, stats = load_and_validate(
            args.fixtures, require_valid=False)
        print(validate_records_text(invalid, stats, source))
        if stats["valid"] == 0:
            raise RunnerError(
                f"no valid records in {source}: all {stats['total']} "
                "record(s) are invalid")
        return 0
    records, _invalid, stats = load_and_validate(args.fixtures)
    if args.subcommand == "summarize":
        if args.format in ("text", "both"):
            print(summarize_text(records, stats, source))
        if args.format == "both":
            print("")
            print("== machine-readable JSON (same data) ==")
            print("")
        if args.format in ("json", "both"):
            print(dump_json(summarize_json(records, stats, source)))
        return 0
    if args.subcommand == "compare":
        print(compare_text(compute_compare(records, args.baseline,
                                           args.metric)))
        return 0
    if args.subcommand == "efficiency":
        print(efficiency_text(records))
        return 0
    if args.subcommand == "gate":
        if not (0.0 < args.threshold <= 1.0):
            raise RunnerError(
                f"threshold must be in (0.0, 1.0]: {args.threshold}")
        print(gate_text(compute_gate(records, args.threshold),
                        args.threshold))
        return 0
    if args.subcommand == "report":
        if not (0.0 < args.threshold <= 1.0):
            raise RunnerError(
                f"threshold must be in (0.0, 1.0]: {args.threshold}")
        print(dump_json(build_report(records, stats, source, args.baseline,
                                     args.metric, args.threshold)))
        return 0
    raise RunnerError(f"unknown subcommand: {args.subcommand}")


def main(argv=None):
    # Deterministic line endings: emit '\n' regardless of platform so
    # captured output is byte-identical across operating systems (Phase
    # 6D.1 F-4). Internal filesystem behavior is untouched.
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(newline="\n")
        except (ValueError, OSError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return dispatch(args)
    except RunnerError as exc:
        print(f"fixture_runner: {args.subcommand}: {exc}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
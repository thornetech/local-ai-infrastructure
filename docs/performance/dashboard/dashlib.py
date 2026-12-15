#!/usr/bin/env python3
"""Shared helpers for the Phase 6M dashboard chart modules.

Every helper is a documented, deterministic derivation or lookup over the
canonical CSVs. No measured value is hardcoded here or in chart modules:
chart modules select rows via predicates and read values from them.
"""

import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(HERE, "..", "data"))
CHART_DATA_DIR = os.path.join(DATA_DIR, "chart-data")



class Ctx:
    """Read-only access to the canonical dataset for chart modules."""

    def __init__(self, root=None):
        root = root or os.path.normpath(os.path.join(HERE, ".."))
        self.root = root
        self.measurements = self._rows(os.path.join(DATA_DIR, "measurements.csv"))
        self.evidence = {r["evidence_id"]: r for r in
                         self._rows(os.path.join(DATA_DIR, "evidence-index.csv"))}
        self.telemetry = self._rows(os.path.join(DATA_DIR, "telemetry-summaries.csv"))
        self._by_id = {r["measurement_id"]: r for r in self.measurements}
        self._cd_cache = {}

    @staticmethod
    def _rows(path):
        with open(path, encoding="utf-8", newline="") as fh:
            return list(csv.DictReader(fh))

    def mrows(self, **pred):
        """Measurement rows matching every equality predicate ("" = any)."""
        out = []
        for r in self.measurements:
            if all((v == "" or r.get(k, "") == v) for k, v in pred.items()):
                out.append(r)
        return out

    def mrows_fn(self, fn):
        return [r for r in self.measurements if fn(r)]

    def mid(self, measurement_id):
        return self._by_id[measurement_id]

    def cd(self, name):
        if name not in self._cd_cache:
            self._cd_cache[name] = self._rows(os.path.join(CHART_DATA_DIR, name))
        return self._cd_cache[name]

    def ev(self, evidence_id):
        return self.evidence.get(evidence_id, {})

    @staticmethod
    def num(row, field="value"):
        """Numeric value of a row; range rows expose min/max instead."""
        v = row.get(field, "")
        return float(v)

    @staticmethod
    def bounds(row):
        """(min, max) of a row: range columns when present, else the value."""
        lo, hi = row.get("value_min", ""), row.get("value_max", "")
        if lo != "" and hi != "":
            return float(lo), float(hi)
        v = row.get("value", "")
        if v == "":
            return None, None
        return float(v), float(v)


def pct_delta(new, old):
    """Documented derivation: (new - old) / |old| * 100 (schema rule 1)."""
    if old == 0:
        raise ValueError("pct_delta: measured denominator is zero")
    return (new - old) / abs(old) * 100.0


def fmt(v, nd=None):
    if v is None:
        return "—"
    if nd is not None:
        return f"{v:,.{nd}f}"
    if abs(v - round(v)) < 1e-9:
        return f"{v:,.0f}"
    if abs(v) < 10:
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    return f"{v:,.1f}"

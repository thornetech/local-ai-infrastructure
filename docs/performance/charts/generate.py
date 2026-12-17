#!/usr/bin/env python3
"""Deterministic chart generator for docs/performance/charts/.

Renders every chart SVG in this directory from the committed dataset CSVs in
docs/performance/data/chart-data/ -- Python 3 standard library only, no
network, no randomness, no timestamps. Two consecutive runs are
byte-identical.

Usage:
  python3 docs/performance/charts/generate.py           # render all charts
  python3 docs/performance/charts/generate.py --check   # byte-compare against
                                                        # committed SVGs + run
                                                        # geometry self-checks

Adding a chart = one render function + one entry in CHARTS. Nothing else.
"""

import argparse
import csv
import html
import math
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(HERE, os.pardir, "data", "chart-data"))

# ---------------------------------------------------------------- palette ---
# Okabe-Ito, colorblind-safe, semantic. All text colors >= 4.5:1 on white.
C_BASE = "#0072B2"   # baseline / reference / single / first series
C_ALT = "#E69F00"    # first alternative / second series
C_GOOD = "#009E73"   # improved / calibrated
C_BAD = "#D55E00"    # regression / rejected / collapse (vermillion)
C_VAR2 = "#CC79A7"   # second variant
C_GRAY = "#6b7280"   # neutral
C_TITLE = "#111827"  # chart title
C_AXIS = "#374151"   # axis / labels
C_NOTE = "#475569"   # annotations / footnotes
C_GRID = "#e5e7eb"   # gridlines

FONT = "DejaVu Sans, Arial, Helvetica, sans-serif"

W, H = 960, 540

# layout constants
TITLE_Y = 34
SUB_Y = 52
NOTE_Y = (68, 84)          # annotation band line baselines (max two lines)
PLOT_Y0 = 100              # plot-area top
PLOT_Y1 = 430              # plot-area bottom
XTICK_Y = 446              # first x-label row
XTICK2_Y = 462             # second x-label row
FOOT_Y = (505, 521)        # footer line baselines

FOOTER_LEFT = ("Thorne Tech \u2014 local-ai-infrastructure \u00b7 benchmark evidence "
               "track \u00b7 evidence era: December 2026")


class SelfCheckError(Exception):
    """Raised when a geometry self-check fails; names chart + element."""


def esc(s):
    return html.escape(str(s), quote=True)


def _n(v):
    """Deterministic number formatting for SVG coordinates."""
    v = round(float(v), 3)
    if v == int(v):
        return str(int(v))
    return f"{v:.3f}".rstrip("0").rstrip(".")


def est_w(s, fs, bold=False):
    """Text-width estimate: 0.6 x font-size x len (0.65 bold). Latent-risk
    note: measured DejaVu advance widths can exceed this for caps/arrow
    glyphs (worst observed +9.7 px on committed text); independent
    re-measurement found no live overflow on the committed set."""
    return (0.65 if bold else 0.6) * fs * len(s)


def text_bbox(t):
    """Estimated bounding box (x0, y0, x1, y1) of a registered text element."""
    w = est_w(t["s"], t["fs"], t["bold"])
    if t["rot"] is not None:
        hw = t["fs"] * 0.75
        return (t["x"] - hw, t["y"] - w / 2.0, t["x"] + hw, t["y"] + w / 2.0)
    if t["anchor"] == "start":
        x0, x1 = t["x"], t["x"] + w
    elif t["anchor"] == "middle":
        x0, x1 = t["x"] - w / 2.0, t["x"] + w / 2.0
    else:  # end
        x0, x1 = t["x"] - w, t["x"]
    return (x0, t["y"] - t["fs"] * 0.92, x1, t["y"] + t["fs"] * 0.28)


class Chart:
    """Accumulates SVG elements and runs geometry self-checks on finish()."""

    def __init__(self, slug, title, desc):
        self.slug = slug
        self.title = title
        self.desc = desc
        self.elems = []
        self.texts = []
        self.panels = {}      # panel name -> (x0, y0, x1, y1)
        self.plot_areas = {}  # panel name -> (x0, y0, x1, y1) data region
        self.plotted = []     # (panel, x0, y0, x1, y1, what)

    # -- registration -------------------------------------------------------
    def panel(self, name, rect):
        self.panels[name] = rect

    def plot_area(self, panel, rect):
        self.plot_areas[panel] = rect

    def mark(self, panel, x0, y0, x1, y1, what):
        self.plotted.append((panel, x0, y0, x1, y1, what))

    # -- primitives ----------------------------------------------------------
    def text(self, panel, x, y, s, fs=11, fill=C_AXIS, anchor="start",
             bold=False, rot=None):
        attrs = [f'x="{_n(x)}"', f'y="{_n(y)}"', f'font-family="{FONT}"',
                 f'font-size="{_n(fs)}"', f'fill="{fill}"',
                 f'text-anchor="{anchor}"']
        if bold:
            attrs.append('font-weight="bold"')
        if rot is not None:
            attrs.append(f'transform="rotate({_n(rot)} {_n(x)} {_n(y)})"')
        self.elems.append(f'<text {" ".join(attrs)}>{esc(s)}</text>')
        self.texts.append({"panel": panel, "x": float(x), "y": float(y),
                           "s": str(s), "fs": float(fs), "fill": fill,
                           "anchor": anchor, "bold": bold, "rot": rot})

    def rect(self, x, y, w_, h_, fill="none", stroke="none", sw=1.0,
             rx=0, dash=None, opacity=1.0):
        a = [f'x="{_n(x)}"', f'y="{_n(y)}"', f'width="{_n(w_)}"',
             f'height="{_n(h_)}"', f'fill="{fill}"']
        if stroke != "none":
            a += [f'stroke="{stroke}"', f'stroke-width="{_n(sw)}"']
        if rx:
            a.append(f'rx="{_n(rx)}"')
        if dash:
            a.append(f'stroke-dasharray="{dash}"')
        if opacity != 1.0:
            a.append(f'opacity="{_n(opacity)}"')
        self.elems.append(f'<rect {" ".join(a)}/>')

    def line(self, x0, y0, x1, y1, stroke=C_AXIS, sw=1.0, dash=None):
        a = [f'x1="{_n(x0)}"', f'y1="{_n(y0)}"', f'x2="{_n(x1)}"',
             f'y2="{_n(y1)}"', f'stroke="{stroke}"', f'stroke-width="{_n(sw)}"']
        if dash:
            a.append(f'stroke-dasharray="{dash}"')
        self.elems.append(f'<line {" ".join(a)}/>')

    def circle(self, cx, cy, r, fill, stroke="none", sw=1.0):
        a = [f'cx="{_n(cx)}"', f'cy="{_n(cy)}"', f'r="{_n(r)}"', f'fill="{fill}"']
        if stroke != "none":
            a += [f'stroke="{stroke}"', f'stroke-width="{_n(sw)}"']
        self.elems.append(f'<circle {" ".join(a)}/>')

    def path(self, d, fill, stroke="none", sw=1.0):
        a = [f'd="{d}"', f'fill="{fill}"']
        if stroke != "none":
            a += [f'stroke="{stroke}"', f'stroke-width="{_n(sw)}"']
        self.elems.append(f'<path {" ".join(a)}/>')

    # -- self-checks ----------------------------------------------------------
    def _check(self):
        # 1. every text inside the viewBox and inside its panel
        for t in self.texts:
            x0, y0, x1, y1 = text_bbox(t)
            if x0 < 0 or x1 > W or y0 < 0 or y1 > H:
                raise SelfCheckError(
                    f"text overflows viewBox: {t['s']!r} "
                    f"bbox=({_n(x0)}, {_n(y0)}, {_n(x1)}, {_n(y1)})")
            rect = self.panels.get(t["panel"])
            if rect is None:
                raise SelfCheckError(f"text has no registered panel: {t['s']!r}")
            px0, py0, px1, py1 = rect
            if x0 < px0 - 0.5 or x1 > px1 + 0.5 or y0 < py0 - 0.5 or y1 > py1 + 0.5:
                raise SelfCheckError(
                    f"text outside panel {t['panel']!r}: {t['s']!r} "
                    f"bbox=({_n(x0)}, {_n(y0)}, {_n(x1)}, {_n(y1)}) "
                    f"panel=({px0}, {py0}, {px1}, {py1})")
        # 2. no two texts in the same panel overlap by more than 2px
        by_panel = {}
        for t in self.texts:
            by_panel.setdefault(t["panel"], []).append(t)
        for panel in sorted(by_panel):
            boxes = [(t, text_bbox(t)) for t in by_panel[panel]]
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    (ta, a), (tb, b) = boxes[i], boxes[j]
                    ix = min(a[2], b[2]) - max(a[0], b[0])
                    iy = min(a[3], b[3]) - max(a[1], b[1])
                    if ix > 2 and iy > 2:
                        raise SelfCheckError(
                            f"text overlap in panel {panel!r}: {ta['s']!r} vs "
                            f"{tb['s']!r} (ix={_n(ix)}, iy={_n(iy)})")
        # 3. every plotted data coordinate inside its panel's plot area
        for panel, x0, y0, x1, y1, what in self.plotted:
            rect = self.plot_areas.get(panel)
            if rect is None:
                raise SelfCheckError(f"plotted element has no plot area: {what}")
            px0, py0, px1, py1 = rect
            if x0 < px0 - 0.5 or x1 > px1 + 0.5 or y0 < py0 - 0.5 or y1 > py1 + 0.5:
                raise SelfCheckError(
                    f"plot coordinate outside plot area: {what} "
                    f"bbox=({_n(x0)}, {_n(y0)}, {_n(x1)}, {_n(y1)})")

    def finish(self):
        self._check()
        body = "\n".join(self.elems)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
                f'width="{W}" height="{H}" role="img" '
                f'aria-labelledby="{self.slug}-title {self.slug}-desc">\n'
                f'<title id="{self.slug}-title">{esc(self.title)}</title>\n'
                f'<desc id="{self.slug}-desc">{esc(self.desc)}</desc>\n'
                f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>\n'
                f'{body}\n</svg>\n')


class LinScale:
    """Linear value -> pixel scale; refuses values outside the axis range."""

    def __init__(self, name, v0, v1, y_bottom, y_top):
        self.name, self.v0, self.v1 = name, v0, v1
        self.y0, self.y1 = y_bottom, y_top

    def px(self, v):
        if not (self.v0 <= v <= self.v1):
            raise SelfCheckError(
                f"{self.name}: value {v} outside axis range [{self.v0}, {self.v1}]")
        return self.y0 + (v - self.v0) / (self.v1 - self.v0) * (self.y1 - self.y0)


class LogScale(LinScale):
    def px(self, v):
        import math
        if not (self.v0 <= v <= self.v1):
            raise SelfCheckError(
                f"{self.name}: value {v} outside axis range [{self.v0}, {self.v1}]")
        lv0, lv1, lv = math.log10(self.v0), math.log10(self.v1), math.log10(v)
        return self.y0 + (lv - lv0) / (lv1 - lv0) * (self.y1 - self.y0)


# ------------------------------------------------------------- small helpers --
def rows(name):
    path = os.path.join(DATA_DIR, name)
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def add_header(ch, subtitle):
    ch.panel("header", (0, 0, W, 58))
    ch.text("header", 40, TITLE_Y, ch.title, fs=17, fill=C_TITLE, bold=True)
    ch.text("header", 40, SUB_Y, subtitle, fs=12, fill=C_AXIS)


def add_notes(ch, lines):
    ch.panel("notes", (0, 56, W, 96))
    if len(lines) > len(NOTE_Y):
        raise SelfCheckError(
            f"annotation band holds {len(NOTE_Y)} lines; {len(lines)} given "
            f"(consolidate notes to fit the band)")
    for i, ln in enumerate(lines):
        ch.text("notes", 40, NOTE_Y[i], ln, fs=10, fill=C_NOTE)


def add_footer(ch, source, evidence):
    ch.panel("footer", (0, 488, W, H))
    ch.text("footer", 40, FOOT_Y[0], FOOTER_LEFT, fs=9.5, fill=C_NOTE)
    ch.text("footer", 40, FOOT_Y[1],
            f"source: data/chart-data/{source} \u00b7 evidence: {evidence} \u00b7 "
            "regenerated by docs/performance/charts/generate.py",
            fs=9.5, fill=C_NOTE)


def add_legend(ch, panel, y, items, x_end=920, fs=10):
    """Right-aligned legend row; items = [(label, color, marker)]."""
    widths = [est_w(lbl, fs, False) + 24 for lbl, _, _ in items]
    total = sum(widths) + 14 * (len(items) - 1)
    x = x_end - total
    for (lbl, color, marker), w in zip(items, widths):
        if marker == "circle":
            ch.circle(x + 5, y - 3.2, 5, color)
        elif marker == "triangle":
            ch.path(f"M {_n(x + 5)} {_n(y - 8.2)} L {_n(x + 10.5)} {_n(y + 1.8)} "
                    f"L {_n(x - 0.5)} {_n(y + 1.8)} Z", color)
        else:  # rect / square
            ch.rect(x, y - 8.2, 10, 10, fill=color)
        ch.text(panel, x + 14, y, lbl, fs=fs, fill=C_AXIS)
        x += w + 14


def vgrid(ch, panel, x0, x1, scale, ticks, fmt, label_x, fs=10.5,
          label_only=None):
    """Horizontal gridlines + y tick labels. label_only: subset to label."""
    for v in ticks:
        y = scale.px(v)
        ch.line(x0, y, x1, y, stroke=C_GRID, sw=1)
        if label_only is None or v in label_only:
            ch.text(panel, label_x, y + fs * 0.35, fmt(v), fs=fs,
                    fill=C_AXIS, anchor="end")


def xticks(ch, panel, positions, labels, y=XTICK_Y, fs=10.5, bold=False):
    for (cx, lbl) in zip(positions, labels):
        ch.text(panel, cx, y, lbl, fs=fs, fill=C_AXIS, anchor="middle",
                bold=bold)# ============================================================== chart 1 =====
def chart_decode_context():
    rs = rows("chart01_decode_context.csv")
    depths = ["short", "32768", "250000", "500000", "1000000"]
    depth_lbl = {"short": "short", "32768": "32K", "250000": "250K",
                 "500000": "500K", "1000000": "1M"}
    configs = [("single-int8", C_BASE), ("dual-int8", C_ALT),
               ("dual-fp16", C_VAR2)]
    workloads = [("conv", "conv_tps"), ("struct", "struct_tps"),
                 ("prose", "prose_tps")]
    ch = Chart(
        "decode-context",
        "Decode tok/s by context depth \u00d7 GPU config",
        "Three small-multiple panels (conv, struct, prose workloads) plot recorded "
        "decode throughput in tokens per second for five context depths, grouped "
        "by GPU configuration: single-int8, dual-int8 and dual-fp16, on a shared "
        "0\u20131200 scale. Throughput falls with context for every config at "
        "every depth except one (dual-int8 conv rises 351 at 32K to 362 at 250K). "
        "Dual-GPU configs trail single-int8 on every workload through 500K; at "
        "1M the conv gap closes (242/224 vs 241), struct reverses (601/578 vs "
        "543), and prose still trails (212/203 vs 215). Scope: single-pass "
        "recorded runs; the 32K dual rows carry first-request warm-up effects "
        "and the 1M dual-fp16 row is a re-run after an earlier expert-cache-hit "
        "collapse.",
    )
    add_header(ch, "conv / struct / prose workloads \u00b7 shared scale "
                   "0\u20131200 tok/s")
    add_notes(ch, ["dual 32K: first-request warm-up (no calibration request); "
                   "1M dual-fp16 re-run \u2014 earlier dir 152/188/158 "
                   "(expert-cache hit collapse 47.7\u201368.5%)"])
    scale = LinScale("decode tok/s", 0, 1200, PLOT_Y1, PLOT_Y0)
    for wi, (wl, col) in enumerate(workloads):
        px0 = 70 + wi * 290
        px1 = px0 + 270
        p = f"panel{wi}"
        ch.panel(p, (px0, 78, px1, 470))
        ch.plot_area(p, (px0 + 38, PLOT_Y0, px1 - 4, PLOT_Y1))
        ch.text(p, px0 + 135, 90, wl, fs=11.5, fill=C_TITLE, anchor="middle",
                bold=True)
        vgrid(ch, p, px0 + 38, px1 - 4, scale, [0, 300, 600, 900, 1200],
              lambda v: f"{v:.0f}", px0 + 32, fs=10.5)
        ch.line(px0 + 38, PLOT_Y1, px1 - 4, PLOT_Y1, stroke=C_AXIS, sw=1.2)
        slot = 228.0 / 5
        for gi, d in enumerate(depths):
            gx = px0 + 38 + gi * slot + (slot - 42) / 2
            for ci, (cfg, color) in enumerate(configs):
                v = None
                for r in rs:
                    if r["depth"] == d and r["config"] == cfg:
                        v = float(r[col])
                if v is None:
                    raise SelfCheckError(f"chart01: missing row {d}/{cfg}/{wl}")
                bx = gx + ci * 14.5
                bw = 13.0
                top = scale.px(v)
                ch.rect(bx, top, bw, PLOT_Y1 - top, fill=color)
                ch.mark(p, bx, top, bx + bw, PLOT_Y1, f"{wl}/{d}/{cfg} bar")
                lbl = f"{v:.0f}"
                wlbl = est_w(lbl, 8.5, False)
                ch.text(p, bx + bw / 2, top - 4 - wlbl / 2, lbl, fs=8.5,
                        fill=C_AXIS, anchor="middle", rot=-90)
        xticks(ch, p, [px0 + 38 + (gi + 0.5) * slot for gi in range(5)],
               [depth_lbl[d] for d in depths], y=XTICK_Y, fs=10.5)
        ch.text(p, px0 + 135, XTICK2_Y, "context (tokens)", fs=10.5,
                fill=C_AXIS, anchor="middle")
    add_legend(ch, "header", SUB_Y,
               [(lbl, color, "rect") for lbl, color in configs])
    add_footer(ch, "chart01_decode_context.csv", "RC1-R01..R05")
    return ch.finish()


# ============================================================== chart 2 =====
def chart_cold_prefill():
    rs = rows("chart02_cold_prefill.csv")
    depths = ["32768", "250000", "500000", "1000000"]
    depth_lbl = {"32768": "32K", "250000": "250K", "500000": "500K",
                 "1000000": "1M"}
    configs = [("single-int8", C_BASE), ("dual-int8", C_ALT),
               ("dual-fp16", C_VAR2)]
    ch = Chart(
        "cold-prefill",
        "Cold-prefill seconds by context depth \u00d7 GPU config",
        "Grouped bars show recorded cold-prefill wall seconds for the full fresh "
        "prompt at four context depths, grouped by GPU configuration "
        "(single-int8, dual-int8, dual-fp16); bars start at zero. Prefill time "
        "grows steeply with depth, and dual-GPU configs prefill markedly faster "
        "than single-int8 at 250K and beyond (8.66 s vs 14.66 s at 250K; "
        "48.3 s vs 87.7 s at 1M). The 32K dual rows carry first-request effects "
        "because no calibration request was recorded for dual.",
    )
    add_header(ch, "prefill of the full fresh prompt, single pass \u00b7 "
                   "values as recorded (s)")
    add_legend(ch, "header", SUB_Y,
               [(lbl, color, "rect") for lbl, color in configs])
    add_notes(ch, ["32K dual rows: no calibration request recorded \u2014 "
                   "first-request effects apply (per source notes)"])
    scale = LinScale("prefill seconds", 0, 90, PLOT_Y1, PLOT_Y0)
    p = "plot"
    ch.panel(p, (60, 80, 930, 470))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    vgrid(ch, p, 110, 914, scale, [0, 15, 30, 45, 60, 75, 90],
          lambda v: f"{v:.0f}", 104, fs=10.5)
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    ch.text("ytitle", 70, 265, "prefill seconds (s)", fs=11, fill=C_AXIS,
            anchor="middle", rot=-90)
    ch.panel("ytitle", (56, 80, 96, 470))
    slot = 804.0 / 4
    for gi, d in enumerate(depths):
        gx = 110 + gi * slot + (slot - 158) / 2
        for ci, (cfg, color) in enumerate(configs):
            v = None
            for r in rs:
                if r["depth"] == d and r["config"] == cfg:
                    v = float(r["prefill_seconds"])
            if v is None:
                raise SelfCheckError(f"chart02: missing row {d}/{cfg}")
            bx = gx + ci * 54
            top = scale.px(v)
            ch.rect(bx, top, 50, PLOT_Y1 - top, fill=color)
            ch.mark(p, bx, top, bx + 50, PLOT_Y1, f"{d}/{cfg} bar")
            ch.text(p, bx + 25, top - 6, f"{v:.3f}", fs=9, fill=C_AXIS,
                    anchor="middle")
    xticks(ch, p, [110 + (gi + 0.5) * slot for gi in range(4)],
           [depth_lbl[d] for d in depths], y=XTICK_Y, fs=10.5)
    ch.text(p, 512, XTICK2_Y, "context depth (tokens)", fs=11, fill=C_AXIS,
            anchor="middle")
    add_footer(ch, "chart02_cold_prefill.csv", "RC1-R17/R18/R19")
    return ch.finish()


# ============================================================== chart 3 =====
def chart_spec_short():
    rs = rows("chart03_spec_short.csv")
    workloads = ["conv", "struct", "prose"]
    drafters = [("plain (no spec)", "plain"), ("MTP (built-in)", "MTP"),
                ("DFlash2 spec-8", "DFlash2")]
    ch = Chart(
        "spec-decode-short",
        "Speculative decoding on short context: workload \u00d7 drafter",
        "Grouped bars show recorded decode throughput (tok/s) for three fixture "
        "workloads under three drafters: plain (no speculation), built-in MTP, "
        "and DFlash2 spec-8, with recorded \u00b1sd whiskers over 2 passes. "
        "DFlash2 dominates on the highly-draftable struct workload "
        "(1155 tok/s at 95.4% acceptance, 6.44 mean draft length \u2014 3.42\u00d7 "
        "plain, derived); gains over built-in MTP on conv/prose are modest "
        "(+3% / \u22121%; vs plain +55% / +41%). Scope: "
        "short-context campaign runs (2-pass means ± recorded sd).",
    )
    add_header(ch, "decode tok/s \u00b7 error bars \u00b1sd (2 passes) \u00b7 "
                   "plain = no speculation \u00b7 accept % \u00b7 draft len above "
                   "spec bars")
    add_notes(ch, [
        "DFlash2 struct: 1155 tok/s = 3.42\u00d7 plain 338 tok/s (derived: 1155/338)",
        "whiskers show recorded \u00b1sd (2 passes) for every bar; acceptance % "
        "\u00b7 draft length above spec bars",
    ])
    scale = LinScale("decode tok/s", 0, 1300, PLOT_Y1, PLOT_Y0)
    p = "plot"
    ch.panel(p, (56, 80, 934, 486))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    vgrid(ch, p, 110, 914, scale, [0, 300, 600, 900, 1200],
          lambda v: f"{v:.0f}", 104, fs=10.5)
    ch.text(p, 70, 265, "decode tok/s", fs=11, fill=C_AXIS, anchor="middle",
            rot=-90)
    ch.panel("ytitle", (56, 80, 96, 486))
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    slot = 804.0 / 3
    for gi, wl in enumerate(workloads):
        gx = 110 + gi * slot + (slot - 192) / 2
        for ci, (drafter, short) in enumerate(drafters):
            v = sd = acc = dl = None
            for r in rs:
                if r["workload"] == wl and r["drafter"] == drafter:
                    v = float(r["decode_tps"])
                    sd = float(r["sd"])
                    acc = r["accept_pct"]
                    dl = r["draft_len"]
            if v is None:
                raise SelfCheckError(f"chart03: missing row {wl}/{drafter}")
            bx = gx + ci * 66
            cx = bx + 30
            top = scale.px(v)
            wtop = scale.px(v + sd)
            ch.rect(bx, top, 60, PLOT_Y1 - top, fill=[C_BASE, C_ALT, C_VAR2][ci])
            ch.mark(p, bx, top, bx + 60, PLOT_Y1, f"{wl}/{short} bar")
            # whisker (recorded +/- sd)
            ch.line(cx, wtop, cx, top, stroke=C_AXIS, sw=1.2)
            ch.line(cx - 8, wtop, cx + 8, wtop, stroke=C_AXIS, sw=1.2)
            ch.line(cx - 8, scale.px(max(0.0, v - sd)), cx + 8,
                    scale.px(max(0.0, v - sd)), stroke=C_AXIS, sw=1.2)
            ch.mark(p, cx - 8, wtop, cx + 8, scale.px(max(0.0, v - sd)),
                    f"{wl}/{short} whisker")
            ch.text(p, cx, wtop - 6, f"{v:.0f}", fs=9, fill=C_AXIS,
                    anchor="middle")
            if acc:
                ch.text(p, cx, wtop - 20, f"{acc}% \u00b7 {dl}", fs=8.5,
                        fill=C_NOTE, anchor="middle")
            ch.text(p, cx, XTICK_Y, short, fs=9, fill=C_AXIS, anchor="middle")
    xticks(ch, p, [110 + (gi + 0.5) * slot for gi in range(3)], workloads,
           y=XTICK2_Y, fs=11.5, bold=True)
    ch.text(p, 512, 478, "workload \u00d7 drafter (plain = no speculation)",
            fs=10.5, fill=C_AXIS, anchor="middle")
    add_footer(ch, "chart03_spec_short.csv", "RC1-R13/R14/R15")
    return ch.finish()


# ============================================================== chart 4 =====
def chart_workload_context():
    rs = rows("chart04_workload_context.csv")
    depths = ["32768", "250000", "500000", "1000000"]
    depth_lbl = {"32768": "32K", "250000": "250K", "500000": "500K",
                 "1000000": "1M"}
    workloads = ["conv", "struct", "prose"]
    drafters = [("dflash2", "DFlash2", C_BASE), ("mtp", "MTP", C_ALT)]

    def lookup(ctx, dr, wl, col):
        for r in rs:
            if (r["context"] == ctx and r["drafter"] == dr
                    and r["workload"] == wl):
                return float(r[col])
        raise SelfCheckError(f"chart04: missing row {ctx}/{dr}/{wl}")

    ch = Chart(
        "workload-context",
        "DFlash2 vs MTP across context depths, by workload",
        "Two rows of small multiples per workload (conv, struct, prose) over "
        "four context depths. Row A plots recorded decode tok/s and row B "
        "plots draft acceptance percent, DFlash2 (spec-8) against built-in MTP. "
        "The DFlash2 struct advantage widens overall but non-monotonically: "
        "+62% at 32K, +67% at 250K, +65% at 500K and +73% at 1M (derived: "
        "(1124\u2212694)/694, (1080\u2212647)/647, (1016\u2212617)/617, "
        "(545\u2212315)/315), while conv and prose gaps are small or reverse. "
        "Scope: long-decode campaign runs at each depth.",
    )
    add_header(ch, "decode tok/s and draft acceptance % vs context depth \u2014 "
                   "DFlash2 vs MTP, small multiples per workload")
    add_legend(ch, "header", SUB_Y,
               [("DFlash2", C_BASE, "rect"), ("MTP", C_ALT, "rect")])

    # row A: decode tok/s
    ch.text("rowA-head", 40, 70, "A \u2014 decode tok/s (DFlash2 vs MTP)",
            fs=12, fill=C_TITLE, bold=True)
    ch.panel("rowA-head", (0, 58, 960, 76))
    scaleA = LinScale("rowA tok/s", 0, 1200, 250, 96)
    for wi, wl in enumerate(workloads):
        px0 = 70 + wi * 290
        px1 = px0 + 270
        p = f"A{wi}"
        ch.panel(p, (px0, 74, px1, 270))
        ch.plot_area(p, (px0 + 34, 96, px1 - 4, 250))
        ch.text(p, px0 + 135, 86, wl, fs=10.5, fill=C_TITLE, anchor="middle",
                bold=True)
        vgrid(ch, p, px0 + 34, px1 - 4, scaleA, [0, 300, 600, 900, 1200],
              lambda v: f"{v:.0f}", px0 + 28, fs=9.5)
        ch.line(px0 + 34, 250, px1 - 4, 250, stroke=C_AXIS, sw=1.2)
        slot = 232.0 / 4
        for gi, d in enumerate(depths):
            gx = px0 + 34 + gi * slot + (slot - 44) / 2
            for ci, (dr, _, color) in enumerate(drafters):
                v = lookup(d, dr, wl, "decode_tps")
                bx = gx + ci * 24
                top = scaleA.px(v)
                ch.rect(bx, top, 20, 250 - top, fill=color)
                ch.mark(p, bx, top, bx + 20, 250, f"A/{wl}/{d}/{dr} bar")
                ch.text(p, bx + 10, top - 4, f"{v:.0f}", fs=8, fill=C_AXIS,
                        anchor="middle")
        xticks(ch, p, [px0 + 34 + (gi + 0.5) * slot for gi in range(4)],
               [depth_lbl[d] for d in depths], y=264, fs=9.5)

    # row B: acceptance %
    ch.text("rowB-head", 40, 292,
            "B \u2014 draft acceptance % (DFlash2 vs MTP)", fs=12,
            fill=C_TITLE, bold=True)
    ch.panel("rowB-head", (0, 278, 960, 298))
    scaleB = LinScale("rowB acceptance", 0, 100, 452, 318)
    for wi, wl in enumerate(workloads):
        px0 = 70 + wi * 290
        px1 = px0 + 270
        p = f"B{wi}"
        ch.panel(p, (px0, 296, px1, 472))
        ch.plot_area(p, (px0 + 34, 318, px1 - 4, 452))
        ch.text(p, px0 + 135, 308, wl, fs=10.5, fill=C_TITLE, anchor="middle",
                bold=True)
        vgrid(ch, p, px0 + 34, px1 - 4, scaleB, [0, 25, 50, 75, 100],
              lambda v: f"{v:.0f}", px0 + 28, fs=9.5)
        ch.line(px0 + 34, 452, px1 - 4, 452, stroke=C_AXIS, sw=1.2)
        slot = 232.0 / 4
        for gi, d in enumerate(depths):
            gx = px0 + 34 + gi * slot + (slot - 44) / 2
            for ci, (dr, _, color) in enumerate(drafters):
                v = lookup(d, dr, wl, "accept_pct")
                bx = gx + ci * 24
                top = scaleB.px(v)
                ch.rect(bx, top, 20, 452 - top, fill=color)
                ch.mark(p, bx, top, bx + 20, 452, f"B/{wl}/{d}/{dr} bar")
                ch.text(p, bx + 10, top - 4, f"{v:.1f}", fs=8, fill=C_AXIS,
                        anchor="middle")
        xticks(ch, p, [px0 + 34 + (gi + 0.5) * slot for gi in range(4)],
               [depth_lbl[d] for d in depths], y=466, fs=9.5)

    # derived struct-gap annotation
    ch.panel("annot", (0, 468, W, 486))
    _struct = {}
    for r in rs:
        if r["workload"] == "struct":
            _struct[(int(r["context"]), r["drafter"])] = float(r["decode_tps"])
    _gaps = [(_struct[(d, "dflash2")] - _struct[(d, "mtp")])
             / _struct[(d, "mtp")] * 100
             for d in (32768, 250000, 500000, 1000000)]
    for _g, _lit in zip(_gaps, (62, 67, 65, 73)):
        if abs(round(_g)) != _lit:
            raise SelfCheckError(
                f"chart04: annotation gap {_lit}% != computed {_g:.1f}%")
    ch.text("annot", 40, 480,
            "struct: DFlash2 \u2212 MTP gap widens overall, non-monotonic: "
            "+62% (32K) / +67% (250K) / +65% (500K) / +73% (1M) \u2014 derived",
            fs=10, fill=C_NOTE)
    add_footer(ch, "chart04_workload_context.csv", "RC1-R05..R12")
    return ch.finish()


# ============================================================== chart 5 =====
def chart_quantization():
    rs5 = rows("chart05_calibration.csv")
    rs6 = rows("chart06_quant_deltas.csv")
    workloads = ["conv", "struct", "prose"]
    ch = Chart(
        "quantization",
        "Calibration and quantization deltas \u2014 decode tok/s",
        "Panel A shows recorded decode tok/s per workload for the two ABBA "
        "calibration arms (standard, provenance unrecorded, versus calibrated "
        "RadixArk scales), with acceptance annotations; calibration lifts "
        "conv/prose (542\u2192608 and 488\u2192500 tok/s) with struct roughly "
        "flat. Panel B shows signed percentage deltas versus the same baseline "
        "arms for DQ6→DQ8 dense requantization and KV int8→fp16: every "
        "recorded delta is negative; the two comparisons are drawn in group "
        "colors (orange = DQ6→DQ8, pink = KV int8→fp16), e.g. conv "
        "DQ6→DQ8 608→512 = −15.8%. Scope: single-GPU calibration-020752 and "
        "dq8/kv comparison runs.",
    )
    add_header(ch, "A: calibration ABBA arms \u00b7 B: signed % deltas vs "
                   "baseline")

    # ---- panel A ----
    pA = "panelA"
    ch.panel(pA, (55, 60, 475, 486))
    ch.text(pA, 70, 76, "A \u2014 decode tok/s: standard vs calibrated arms",
            fs=12, fill=C_TITLE, bold=True)
    add_legend(ch, pA, 92, [("standard", C_GRAY, "rect"),
                            ("calibrated", C_GOOD, "rect")], x_end=466, fs=9.5)
    ch.plot_area(pA, (106, PLOT_Y0, 466, PLOT_Y1))
    scaleA = LinScale("panelA tok/s", 0, 1250, PLOT_Y1, PLOT_Y0)
    vgrid(ch, pA, 106, 466, scaleA, [0, 250, 500, 750, 1000, 1250],
          lambda v: f"{v:.0f}", 100, fs=9.5)
    ch.line(106, PLOT_Y1, 466, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    arms = [("standard (provenance unrecorded)", "standard", C_GRAY),
            ("calibrated (RadixArk scales)", "calibrated", C_GOOD)]
    slot = 360.0 / 3
    for gi, wl in enumerate(workloads):
        gx = 106 + gi * slot + (slot - 78) / 2
        for ai, (arm_full, arm_short, color) in enumerate(arms):
            v = acc = None
            for r in rs5:
                if r["workload"] == wl and r["arm"] == arm_full:
                    v = float(r["decode_tps"])
                    acc = float(r["accept_pct"])
            if v is None:
                raise SelfCheckError(f"chart05: missing row {wl}/{arm_short}")
            bx = gx + ai * 42
            top = scaleA.px(v)
            ch.rect(bx, top, 36, PLOT_Y1 - top, fill=color)
            ch.mark(pA, bx, top, bx + 36, PLOT_Y1, f"A/{wl}/{arm_short} bar")
            ch.text(pA, bx + 18, top - 5, f"{v:.0f}", fs=8.5, fill=C_AXIS,
                    anchor="middle")
            ch.text(pA, bx + 18, top - 17, f"{acc:.1f}%", fs=8, fill=C_NOTE,
                    anchor="middle")
        ch.text(pA, 106 + (gi + 0.5) * slot, XTICK_Y, wl, fs=10.5, fill=C_AXIS,
                anchor="middle")
    ch.text(pA, 286, XTICK2_Y, "workload \u2014 ABBA-ordered runs (2 per arm)",
            fs=10.5, fill=C_AXIS, anchor="middle")

    # ---- panel B ----
    pB = "panelB"
    ch.panel(pB, (505, 60, 935, 486))
    ch.text(pB, 520, 76, "B \u2014 decode tok/s change vs baseline (%)",
            fs=12, fill=C_TITLE, bold=True)
    add_legend(ch, pB, 92, [("DQ6\u2192DQ8", C_ALT, "rect"),
                            ("KV int8\u2192fp16", C_VAR2, "rect")],
               x_end=916, fs=9.5)
    ch.plot_area(pB, (560, PLOT_Y0, 916, PLOT_Y1))
    scaleB = LinScale("panelB delta %", -20, 2, PLOT_Y1, PLOT_Y0)
    vgrid(ch, pB, 560, 916, scaleB, [-20, -15, -10, -5, 0],
          lambda v: f"{v:.0f}", 554, fs=9.5)
    ch.line(560, scaleB.px(0), 916, scaleB.px(0), stroke=C_GRAY, sw=1.5)
    comps = [("DQ6 -> DQ8 (dense Q6_K -> Q8_0; experts NVFP4 both)", "DQ6\u2192DQ8", C_ALT),
             ("KV int8 -> fp16 (weights identical)", "KV", C_VAR2)]
    slot = 356.0 / 3
    for gi, wl in enumerate(workloads):
        gx = 560 + gi * slot + (slot - 80) / 2
        for ci, (comp_full, short, color) in enumerate(comps):
            b = v = None
            for r in rs6:
                if r["workload"] == wl and r["comparison"].startswith(
                        "DQ6" if ci == 0 else "KV"):
                    b = float(r["baseline_tps"])
                    v = float(r["variant_tps"])
            if b is None or v is None:
                raise SelfCheckError(f"chart06: missing row {wl}/{ci}")
            delta = (v - b) / b * 100
            bx = gx + ci * 44
            y0 = scaleB.px(0)
            y1 = scaleB.px(delta)
            ch.rect(bx, y0, 36, y1 - y0, fill=color)
            ch.mark(pB, bx, min(y0, y1), bx + 36, max(y0, y1),
                    f"B/{wl}/{short} bar")
            ch.text(pB, bx + 18, y1 + 11, f"{delta:+.1f}%", fs=8.5,
                    fill=C_AXIS, anchor="middle")
        ch.text(pB, 560 + (gi + 0.5) * slot, XTICK_Y, wl, fs=10.5,
                fill=C_AXIS, anchor="middle")
    ch.text(pB, 738, XTICK2_Y, "workload", fs=10.5, fill=C_AXIS,
            anchor="middle")
    ch.panel("annot5", (0, 468, W, 486))
    ch.text("annot5", 40, 478,
            "deltas: (variant \u2212 baseline)/baseline \u00d7 100 \u2014 e.g. "
            "conv DQ6\u2192DQ8: (512\u2212608)/608 = \u221215.8%; all recorded "
            "deltas negative", fs=9.5, fill=C_NOTE)
    add_footer(ch, "chart05_calibration.csv + chart06_quant_deltas.csv",
               "RC1-R25/R26/R27")
    return ch.finish()


# ============================================================== chart 6 =====
def chart_cold_warm():
    rs = rows("chart07_cold_warm.csv")
    depths = ["32768", "250000", "500000", "1000000"]
    depth_lbl = {"32768": "32K", "250000": "250K", "500000": "500K",
                 "1000000": "1M"}
    states = [("cold", C_BASE), ("warm1", C_ALT), ("warm2", C_VAR2)]
    ch = Chart(
        "cold-warm-ttft",
        "Cold vs warm prefill by depth \u2014 log scale",
        "Grouped bars show recorded prefill seconds for cold (0% cache reuse) "
        "and two warm repeat requests at four context depths, on a logarithmic "
        "scale with bars measured from the 0.1 s axis floor; reuse percent is "
        "annotated above every bar. Warm requests with 97.5\u201399.9% prompt-cache "
        "reuse complete in 0.15\u20130.23 s versus 1.78\u201387.7 s cold. Scope: "
        "the warm-path tokens-per-second over total prompt is a cache artifact "
        "and is never published as throughput.",
    )
    add_header(ch, "prefill seconds (s) \u00b7 LOG SCALE \u2014 bars from the "
                   "0.1 s floor \u00b7 reuse % above bars")
    add_legend(ch, "header", SUB_Y,
               [("cold", C_BASE, "rect"), ("warm 1", C_ALT, "rect"),
                ("warm 2", C_VAR2, "rect")])
    ch.panel("notes", (0, 56, W, 96))
    ch.text("notes", 40, NOTE_Y[0],
            "warm-path tok/s over the total prompt is a cache artifact \u2014 "
            "never published as throughput (study rule)", fs=10, fill=C_AXIS,
            bold=True)
    ch.text("notes", 40, NOTE_Y[1],
            "reuse % = cached tokens / prompt tokens; cold = 0.0% by "
            "construction; prefill s = TTFT for isolated runs", fs=10, fill=C_NOTE)
    p = "plot"
    ch.panel(p, (60, 80, 930, 470))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    scale = LogScale("prefill seconds (log)", 0.1, 100, PLOT_Y1, PLOT_Y0)
    # gridlines: labeled decades + unlabeled minor lines
    for v in (0.1, 0.3, 1, 3, 10, 30, 100):
        y = scale.px(v)
        ch.line(110, y, 914, y, stroke=C_GRID, sw=1)
    for v in (0.1, 1, 10, 100):
        lbl = {0.1: "0.1", 1: "1", 10: "10", 100: "100"}[v]
        ch.text(p, 104, scale.px(v) + 3.7, lbl, fs=10.5, fill=C_AXIS,
                anchor="end")
    ch.text(p, 76, 265, "prefill seconds (s, log)", fs=11, fill=C_AXIS,
            anchor="middle", rot=-90)
    ch.panel("ytitle", (60, 80, 92, 470))
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    slot = 804.0 / 4
    for gi, d in enumerate(depths):
        gx = 110 + gi * slot + (slot - 140) / 2
        for si, (st, color) in enumerate(states):
            secs = reuse = None
            for r in rs:
                if r["depth"] == d and r["state"] == st:
                    secs = float(r["prefill_seconds"])
                    reuse = float(r["reuse_pct"])
            if secs is None:
                raise SelfCheckError(f"chart07: missing row {d}/{st}")
            bx = gx + si * 48
            top = scale.px(secs)
            ch.rect(bx, top, 44, PLOT_Y1 - top, fill=color)
            ch.mark(p, bx, top, bx + 44, PLOT_Y1, f"{d}/{st} bar")
            ch.text(p, bx + 22, top - 5, f"{secs:.3f}", fs=8.5, fill=C_AXIS,
                    anchor="middle")
            ch.text(p, bx + 22, top - 17, f"{reuse:.1f}%", fs=8.5, fill=C_NOTE,
                    anchor="middle")
    xticks(ch, p, [110 + (gi + 0.5) * slot for gi in range(4)],
           [depth_lbl[d] for d in depths], y=XTICK_Y, fs=10.5)
    ch.text(p, 512, XTICK2_Y, "context depth (tokens)", fs=11, fill=C_AXIS,
            anchor="middle")
    add_footer(ch, "chart07_cold_warm.csv", "RC1-R17")
    return ch.finish()# ============================================================== chart 7 =====
def chart_vram_peak():
    rs = rows("chart08_vram_peak.csv")
    contexts = sorted({int(r["context"]) for r in rs
                       if r["context"] != "capacity"})
    cap = None
    for r in rs:
        if r["context"] == "capacity":
            cap = float(r["peak_vram_mib"])
    if cap is None:
        raise SelfCheckError("chart08: capacity row missing")
    ch = Chart(
        "vram-peak",
        "Peak VRAM by context vs recorded capacity",
        "Points show recorded peak VRAM in MiB per run at seven recorded "
        "contexts, with run classes (pp-only, decode, decode (dual-long single), "
        "serve-sample) distinguished by marker and color; per-point run-class provenance is in the chart-data CSV; a dashed horizontal line marks the recorded capacity "
        "of 32,607 MiB (nvidia-smi memory.total). Every recorded peak fits "
        "within capacity, leaving 1,189\u20131,249 MiB of headroom at the 1M "
        "contexts. Scope: the y-axis starts at 20,000 MiB because this is a "
        "point chart, not bars.",
    )
    add_header(ch, "peak VRAM (MiB) \u00b7 axis starts at 20,000 MiB "
                   "(point chart, not bars)")
    add_legend(ch, "header", SUB_Y,
               [("pp-only", C_BASE, "circle"), ("decode", C_ALT, "rect"),
                ("serve sample", C_VAR2, "triangle")])
    add_notes(ch, [
        "headroom at 1M contexts: 1,189\u20131,249 MiB (headroom = capacity "
        "\u2212 peak; recorded capacity = 32,607 MiB)",
        "1,000,000 and 1,048,576-token contexts recorded separately "
        "(decimal vs binary conventions)",
    ])
    p = "plot"
    ch.panel(p, (52, 80, 930, 470))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    scale = LinScale("peak VRAM", 20000, 33000, PLOT_Y1, PLOT_Y0)
    vgrid(ch, p, 110, 914, scale, [20000, 24000, 28000, 32000],
          lambda v: f"{v:.0f}", 104, fs=9.5)
    ch.text(p, 66, 265, "peak VRAM (MiB)", fs=11, fill=C_AXIS,
            anchor="middle", rot=-90)
    ch.panel("ytitle", (52, 80, 84, 470))
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    # capacity line + label (value must lie inside the axis range)
    ycap = scale.px(cap)
    ch.line(110, ycap, 914, ycap, stroke=C_GRAY, sw=1.5, dash="6,4")
    ch.mark(p, 110, ycap, 914, ycap, "capacity line")
    ch.text(p, 914, ycap - 6,
            "recorded capacity (nvidia-smi memory.total)", fs=9.5, fill=C_NOTE,
            anchor="end")
    # headroom bracket at the 1M context
    peaks_1m = [float(r["peak_vram_mib"]) for r in rs
                if r["context"] != "capacity" and int(r["context"]) >= 1000000]
    hi = max(peaks_1m)
    yhi = scale.px(hi)
    slot_w = 804.0 / len(contexts)
    if 1000000 not in contexts:
        raise SelfCheckError("chart08: 1M context row missing")
    bx = 110 + (contexts.index(1000000) + 0.5) * slot_w
    ch.line(bx, ycap, bx, yhi, stroke=C_NOTE, sw=1.2)
    ch.line(bx - 5, ycap, bx + 5, ycap, stroke=C_NOTE, sw=1.2)
    ch.line(bx - 5, yhi, bx + 5, yhi, stroke=C_NOTE, sw=1.2)
    ch.mark(p, bx - 5, ycap, bx + 5, yhi, "headroom bracket")
    ch.text(p, bx - 7, 128,
            f"headroom {cap - max(peaks_1m):,.0f}\u2013{cap - min(peaks_1m):,.0f} MiB",
            fs=9, fill=C_NOTE, anchor="end")
    # points
    slot = 804.0 / len(contexts)
    series_order = {"pp-only": 0, "decode": 1, "serve sample": 2}

    def series_of(rt):
        if rt == "pp-only":
            return ("pp-only", C_BASE, "circle")
        if rt.startswith("decode"):
            return ("decode", C_ALT, "rect")
        return ("serve sample", C_VAR2, "triangle")

    for ci, ctx in enumerate(contexts):
        cx0 = 110 + (ci + 0.5) * slot
        pts = []
        for r in rs:
            if r["context"] == "capacity":
                continue
            if int(r["context"]) == ctx:
                s_name, color, marker = series_of(r["run_type"])
                pts.append((series_order[s_name], float(r["peak_vram_mib"]),
                            color, marker, s_name))
        pts.sort(key=lambda t: (t[0], t[1]))
        n = len(pts)
        for i, (_, v, color, marker, s_name) in enumerate(pts):
            cx = cx0 + (i - (n - 1) / 2) * 14
            cy = scale.px(v)
            if marker == "circle":
                ch.circle(cx, cy, 5.5, color)
                ch.mark(p, cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5,
                        f"{ctx}/{s_name} point")
            elif marker == "rect":
                ch.rect(cx - 5.5, cy - 5.5, 11, 11, fill=color)
                ch.mark(p, cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5,
                        f"{ctx}/{s_name} point")
            else:
                ch.path(f"M {_n(cx)} {_n(cy - 6)} L {_n(cx + 5.5)} "
                        f"{_n(cy + 4.5)} L {_n(cx - 5.5)} {_n(cy + 4.5)} Z",
                        color)
                ch.mark(p, cx - 5.5, cy - 6, cx + 5.5, cy + 4.5,
                        f"{ctx}/{s_name} point")
            if i % 2 == 0:
                ch.text(p, cx - 10, cy + 3.2, f"{v:,.0f}", fs=9, fill=C_AXIS,
                        anchor="end")
            else:
                ch.text(p, cx + 10, cy + 3.2, f"{v:,.0f}", fs=9, fill=C_AXIS,
                        anchor="start")
    xticks(ch, p, [110 + (ci + 0.5) * slot for ci in range(len(contexts))],
           [f"{c:,}" for c in contexts], y=XTICK_Y, fs=9)
    ch.text(p, 512, XTICK2_Y, "context (tokens)", fs=11, fill=C_AXIS,
            anchor="middle")
    add_footer(ch, "chart08_vram_peak.csv", "RC1-R23")
    return ch.finish()


# ============================================================== chart 8 =====
def chart_instance_scaling():
    rs = rows("chart09_instances.csv")
    iso = dual0 = dual1 = None
    for r in rs:
        if r["config"].startswith("single instance"):
            iso = float(r["decode_tps"])
        elif r["config"].startswith("simultaneous GPU0"):
            dual0 = float(r["decode_tps"])
        elif r["config"].startswith("simultaneous GPU1"):
            dual1 = float(r["decode_tps"])
    if iso is None or dual0 is None or dual1 is None:
        raise SelfCheckError("chart09: incomplete rows")
    agg = dual0 + dual1  # DERIVED sum (arithmetic in the note)
    ch = Chart(
        "instance-scaling",
        "Two independent instances vs isolated single instance",
        "Bars show recorded decode tok/s for the isolated single-instance "
        "baseline (878.0) against the two per-instance rates measured "
        "simultaneously on GPU0 (899.7, +2.5%) and GPU1 (791.6, \u22129.8%), "
        "plus the aggregate 1,691.3 tok/s shown as a distinct derived bar "
        "(labeled DERIVED sum, 1.93\u00d7 isolated). Scope: short-output 128K "
        "retrieval with 118\u2013125 completion tokens; NOT continuous batching; "
        "one request per server.",
    )
    add_header(ch, "decode tok/s per configuration \u2014 isolated baseline "
                   "vs simultaneous instances")
    add_notes(ch, [
        "scope: short-output 128K retrieval (118\u2013125 completion tokens); "
        "NOT continuous batching; one request per server",
        f"aggregate {agg:,.1f} tok/s = DERIVED sum {dual0:.1f} + {dual1:.1f} "
        f"({agg / iso:.2f}\u00d7 isolated) \u2014 not a wall-time ratio",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    scale = LinScale("decode tok/s", 0, 1800, PLOT_Y1, PLOT_Y0)
    vgrid(ch, p, 110, 914, scale, [0, 300, 600, 900, 1200, 1500, 1800],
          lambda v: f"{v:.0f}", 104, fs=10.5)
    ch.text(p, 70, 265, "decode tok/s", fs=11, fill=C_AXIS, anchor="middle",
            rot=-90)
    ch.panel("ytitle", (56, 80, 86, 470))
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    d0 = (dual0 - iso) / iso * 100
    d1 = (dual1 - iso) / iso * 100
    bars = [
        ("isolated (GPU0)", iso, C_BASE, None),
        ("simultaneous GPU0", dual0, C_ALT, f"{d0:+.1f}% vs isolated"),
        ("simultaneous GPU1", dual1, C_VAR2, f"{d1:+.1f}% vs isolated"),
        ("aggregate (DERIVED sum)", agg, C_GRAY,
         f"DERIVED sum \u2014 {dual0:.1f} + {dual1:.1f}"),
    ]
    slot = 804.0 / 4
    for bi, (lbl, v, color, note) in enumerate(bars):
        cx = 110 + (bi + 0.5) * slot
        bx = cx - 40
        top = scale.px(v)
        ch.rect(bx, top, 80, PLOT_Y1 - top, fill=color)
        ch.mark(p, bx, top, bx + 80, PLOT_Y1, f"{lbl} bar")
        ch.text(p, cx, top - 8, f"{v:,.1f}", fs=11, fill=C_TITLE,
                anchor="middle", bold=(bi == 3))
        if note:
            ch.text(p, cx, top - 24, note, fs=9.5, fill=C_NOTE,
                    anchor="middle")
        ch.text(p, cx, XTICK_Y, lbl, fs=9.5, fill=C_AXIS, anchor="middle")
    ch.text(p, 512, XTICK2_Y, "configuration", fs=11, fill=C_AXIS,
            anchor="middle")
    add_footer(ch, "chart09_instances.csv", "RC1-R20")
    return ch.finish()


# ============================================================== chart 9 =====
def chart_spec_width():
    rs = rows("chart10a_spec_width.csv")
    widths = ["2", "4", "6", "8"]
    wl_cols = [("conv", "conv_tps", C_BASE), ("struct", "struct_tps", C_ALT),
               ("prose", "prose_tps", C_VAR2)]
    ch = Chart(
        "spec-width",
        "Speculative width sweep \u2014 width is not monotonic",
        "Grouped bars show 2-run-mean decode tok/s for speculative widths "
        "2, 4, 6 and 8 across the conv, struct and prose fixtures (DEC4 "
        "campaign). Width 2 collapses far below the other widths (conv "
        "\u221238% vs width 8; the study's recorded headline is \u221240%; "
        "vermillion group): the engine auto-tuner split the GDN mixer at "
        "T=2 windows, costing about 12.5 ms per window \u2014 speculative width "
        "is not monotonic. Struct throughput peaks at width 8 (506.8 tok/s).",
    )
    add_header(ch, "decode tok/s by spec width \u00d7 workload \u00b7 labels: "
                   "0.1 tok/s")
    _w2r = next(r for r in rs if r["width"] == "2")
    _w8r = next(r for r in rs if r["width"] == "8")
    if f"{float(_w8r['struct_tps']):.1f}" not in ch.desc:
        raise SelfCheckError("chart10a: desc missing width-8 struct value")
    _gaps = [(float(_w2r[c]) - float(_w8r[c])) / float(_w8r[c]) * 100
             for c in ("conv_tps", "struct_tps", "prose_tps")]
    for _g, _lit in zip(_gaps, (38, 53, 31)):
        if abs(round(_g)) != _lit:
            raise SelfCheckError(
                f"chart10a: annotation deficit {_lit}% != computed {_g:.1f}%")
    add_notes(ch, [
        "Width-2 collapse vs width 8: conv \u221238% / struct \u221253% / "
        "prose \u221231% (study headline \u221240%); GDN-split trap "
        "(~12.5 ms/window)",
        "values: 2-run means (DERIVED) \u2014 raw per-run values in chart10a "
        "source notes; DEC4-FlashNext campaign",
    ])
    p = "plot"
    ch.panel(p, (60, 80, 930, 486))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    scale = LinScale("decode tok/s", 0, 550, PLOT_Y1, PLOT_Y0)
    vgrid(ch, p, 110, 914, scale, [0, 100, 200, 300, 400, 500],
          lambda v: f"{v:.0f}", 104, fs=10.5)
    ch.text(p, 76, 265, "decode tok/s", fs=11, fill=C_AXIS, anchor="middle",
            rot=-90)
    ch.panel("ytitle", (60, 80, 92, 486))
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    slot = 804.0 / 4
    for gi, wdt in enumerate(widths):
        row = None
        for r in rs:
            if r["width"] == wdt:
                row = r
        if row is None:
            raise SelfCheckError(f"chart10a: missing width {wdt}")
        gx = 110 + gi * slot + (slot - 154) / 2
        for ci, (wl, col, base_color) in enumerate(wl_cols):
            v = float(row[col])
            color = C_BAD if wdt == "2" else base_color
            bx = gx + ci * 53
            top = scale.px(v)
            ch.rect(bx, top, 48, PLOT_Y1 - top, fill=color)
            ch.mark(p, bx, top, bx + 48, PLOT_Y1, f"width{wdt}/{wl} bar")
            ch.text(p, bx + 24, top - 5, f"{v:.1f}", fs=8.5, fill=C_AXIS,
                    anchor="middle")
            ch.text(p, bx + 24, XTICK_Y, wl, fs=8.5, fill=C_AXIS,
                    anchor="middle")
        ch.text(p, 110 + (gi + 0.5) * slot, 464, f"width {wdt}", fs=11.5,
                fill=C_TITLE, anchor="middle", bold=True)
    ch.text(p, 512, 480, "speculative width", fs=10.5, fill=C_AXIS,
            anchor="middle")
    add_footer(ch, "chart10a_spec_width.csv",
               "RC1-R32 (DEC4 campaign)")
    return ch.finish()


# ============================================================ chart 10 =====
def chart_pcie():
    rs = rows("pcie-expert-reads.csv")
    colors = [C_BASE, C_ALT, C_GRAY]
    ch = Chart(
        "pcie-expert-reads",
        "Decode expert reads crossing PCIe \u2014 recorded ranges",
        "Horizontal range bars show the recorded share of decode expert reads "
        "crossing PCIe for three configuration families: final-scaling dual "
        "runs (22.8\u201337.5%), cache-experiment dual runs "
        "(65.7\u201374.7%) and the overall recorded range (12.6\u201374.7%, "
        "corrected per C7). A placement-policy confound is disclosed: "
        "placements differ across families, so this is not a clean GPU-count "
        "experiment. Single-GPU runs keep every expert resident "
        "(0% cross-GPU by construction) and are not plotted.",
    )
    add_header(ch, "% of decode expert reads crossing PCIe, by configuration "
                   "family (corrected per C7)")
    add_notes(ch, [
        "placement-policy confound: placement policies differ across families "
        "\u2014 not a clean GPU-count experiment",
        "single-GPU runs keep every expert resident (0% cross-GPU by "
        "construction) \u2014 not plotted",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (260, PLOT_Y0, 914, PLOT_Y1))
    def xpx(v):
        return 260 + v / 80 * 654
    # vertical gridlines + x tick labels
    for v in range(0, 81, 10):
        x = xpx(v)
        ch.line(x, PLOT_Y0, x, PLOT_Y1, stroke=C_GRID, sw=1)
        ch.text(p, x, XTICK_Y, f"{v}", fs=10, fill=C_AXIS, anchor="middle")
    ch.line(260, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    ch.text(p, 587, XTICK2_Y,
            "share of decode expert reads crossing PCIe (%)", fs=11,
            fill=C_AXIS, anchor="middle")
    row_y = [150, 240, 330]
    for ri, r in enumerate(rs):
        lo = float(r["share_min"])
        hi = float(r["share_max"])
        if ri >= len(row_y):
            raise SelfCheckError("pcie: more config rows than row slots")
        cy = row_y[ri]
        color = colors[ri % 3]
        ch.text(p, 70, cy + 4, r["config_family"], fs=11, fill=C_AXIS)
        x0, x1 = xpx(lo), xpx(hi)
        ch.rect(x0, cy - 13, x1 - x0, 26, fill=color)
        ch.line(x0, cy - 19, x0, cy + 19, stroke=C_AXIS, sw=1.5)
        ch.line(x1, cy - 19, x1, cy + 19, stroke=C_AXIS, sw=1.5)
        ch.mark(p, x0, cy - 19, x1, cy + 19, f"{r['config_family']} range")
        ch.text(p, x0, cy - 19 - 6, f"{lo:.1f}\u2013{hi:.1f}%", fs=9.5,
                fill=C_NOTE)
    add_footer(ch, "pcie-expert-reads.csv", "RC1-R10 (corrected per C7)")
    return ch.finish()


# ============================================================ chart 11 =====
def chart_concurrency():
    rq = rows("chart12_realworld_requests.csv")
    st = {}
    for r in rows("chart13_realworld_stats.csv"):
        st[r["metric"]] = r["value"]
    n_req = int(st["completed_requests"])
    n_tok = int(st["generated_tokens"])
    tps95 = float(st["aggregate_tps_over_95s"])
    tps_span = float(st["aggregate_tps_over_span"])
    reuse = float(st["weighted_cache_reuse_pct"])
    cached = int(st["cached_prompt_tokens"])
    fresh = int(st["fresh_prompt_tokens"])
    ttft = float(st["median_ttft_s"])
    pairs = int(st["overlapping_request_pairs"])
    span = max(float(r["done_offset_s"]) for r in rq)
    lanes = [("instance-a", 1), ("instance-a", 2),
             ("instance-b", 1), ("instance-b", 2)]
    lane_color = {"instance-a": C_BASE, "instance-b": C_ALT}
    ch = Chart(
        "concurrency-window",
        f"Concurrency window \u2014 {n_req} completions over {span:.1f} s "
        "(journal-verified)",
        f"A Gantt-style timeline of the journal-verified 94-second window: one "
        f"bar per completion ({n_req} total), bar length is decode duration, x "
        f"is done_offset_s, and color marks instance-a versus instance-b across "
        f"two request slots each. The stats panel records {n_tok:,} generated "
        f"tokens, aggregate {tps95:.1f} tok/s over the owner-reported 95 s "
        f"denominator ({tps_span:.1f} over the journal span), {reuse:.2f}% "
        f"weighted cache reuse, median TTFT {ttft:.2f} s and {pairs} overlapping "
        f"request pairs. Scope: observed concurrency is not configured capacity.",
    )
    add_header(ch, "one bar per completion: bar = decode duration \u00b7 x = "
                   "done_offset_s \u00b7 color = instance")
    add_legend(ch, "header", SUB_Y,
               [("instance-a", C_BASE, "rect"), ("instance-b", C_ALT, "rect")])
    add_notes(ch, [
        "provenance: counts/tokens/reuse/TTFT = journal-verified \u00b7 "
        "aggregates/overlap = derived \u00b7 95 s denominator = owner-reported",
        "observed concurrency \u2260 configured capacity (4 slots = ceiling; "
        "no scaling curve)",
    ])
    # timeline panel
    p = "timeline"
    ch.panel(p, (56, 80, 570, 470))
    ch.plot_area(p, (195, PLOT_Y0, 560, PLOT_Y1))
    # x position helper (axis range enforced in xpx)

    def xpx(v):
        if not (0 <= v <= 95):
            raise SelfCheckError(f"chart12: offset {v} outside axis range")
        return 195 + v / 95 * 365

    for v in range(0, 91, 10):
        x = xpx(v)
        ch.line(x, PLOT_Y0, x, PLOT_Y1, stroke=C_GRID, sw=1)
        ch.text(p, x, XTICK_Y, f"{v}", fs=10, fill=C_AXIS, anchor="middle")
    ch.line(195, PLOT_Y1, 560, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    ch.text(p, 377.5, XTICK2_Y, "done_offset_s (s from window start) \u00b7 bars <0.8 s at 3 px",
            fs=10.5, fill=C_AXIS, anchor="middle")
    lane_h = (PLOT_Y1 - PLOT_Y0) / 4
    for li, (unit, slot) in enumerate(lanes):
        cy = PLOT_Y0 + (li + 0.5) * lane_h
        ch.text(p, 70, cy + 3.5, f"{unit} \u00b7 slot {slot}", fs=10,
                fill=C_AXIS)
        if li:
            ch.line(195, PLOT_Y0 + li * lane_h, 560, PLOT_Y0 + li * lane_h,
                    stroke=C_GRID, sw=1)
    for r in sorted(rq, key=lambda r: (float(r["done_offset_s"]), r["unit"],
                                       int(r["slot"]))):
        done = float(r["done_offset_s"])
        dur = float(r["decode_dur_s"])
        unit = r["unit"]
        slot = int(r["slot"])
        if (unit, slot) not in lanes:
            raise SelfCheckError(
                f"concurrency: unknown lane {unit}/slot{slot}")
        li = lanes.index((unit, slot))
        cy = PLOT_Y0 + (li + 0.5) * lane_h
        x0 = xpx(max(0.0, done - dur))
        x1 = xpx(done)
        bw = max(3.0, x1 - x0)
        # keep every mark inside the plot area (zero-duration completions get
        # a 3 px legibility marker anchored at their done_offset)
        left = max(195.0, x1 - bw)
        ch.rect(left, cy - 13, max(3.0, x1 - left), 26, fill=lane_color[unit],
                stroke="#FFFFFF", sw=0.5)
        ch.mark(p, left, cy - 13, left + max(3.0, x1 - left), cy + 13,
                f"{unit}/slot{slot} completion @{done:.0f}s")
    # stats panel
    ps = "stats"
    ch.panel(ps, (570, 80, 930, 470))
    ch.text(ps, 585, 92, "window statistics", fs=12, fill=C_TITLE, bold=True)
    lines = [
        f"{n_req} completions \u2014 journal-verified",
        f"{n_tok:,} generated tokens \u2014 journal-verified",
        f"{tps95:.1f} tok/s aggregate \u2014 owner-reported 95 s",
        f"{tps_span:.1f} tok/s aggregate \u2014 journal span (derived)",
        f"{reuse:.2f}% cache reuse \u2014 derived ({cached:,}/{cached + fresh:,})",
        f"median TTFT {ttft:.2f} s (n={n_req}) \u2014 journal",
        f"{pairs} overlapping request pairs \u2014 derived",
    ]
    y = 120
    for ln in lines:
        ch.text(ps, 585, y, ln, fs=9.5, fill=C_AXIS)
        y += 21
    y += 12
    for ln in ["journal-verified: counts, tokens, reuse, TTFT, slots",
               "derived: aggregates, overlap counts, fresh tokens",
               "owner-reported: client-side 95 s denominator"]:
        ch.text(ps, 585, y, ln, fs=9, fill=C_NOTE)
        y += 16
    y += 12
    ch.text(ps, 585, y,
            "scope: completion aggregates \u2260 sustained decode throughput",
            fs=9, fill=C_NOTE)
    add_footer(ch, "chart12_realworld_requests.csv + "
                   "chart13_realworld_stats.csv",
               "F10")
    return ch.finish()


# ============================================================ chart 12 =====
def chart_gpu_power():
    rs = rows("gpu-power.csv")
    band = cap = temp = None
    for r in rs:
        if r["quantity"].startswith("sampled GPU power"):
            band = (float(r["value_min"]), float(r["value_max"]))
        elif r["quantity"].startswith("configured GPU power limit"):
            cap = float(r["value_min"])
        elif r["quantity"].startswith("peak GPU temperature"):
            temp = float(r["value_min"])
    if band is None or cap is None or temp is None:
        raise SelfCheckError("gpu-power: incomplete rows")
    ch = Chart(
        "gpu-power",
        "GPU power: sampled band vs configured limit",
        "A horizontal band shows the sampled GPU power range of 535\u2013572 W "
        "recorded during single-GPU 1M decode runs (~1 s GPU-telemetry "
        "sampling), against a dashed line for the configured 600 W power "
        "limit, which is a limit and never measured consumption. Peak sampled "
        "GPU temperature was 62 C in dual 1M runs. Scope: GPU telemetry only "
        "— not whole-system wall power; continuous whole-system AC wall "
        "telemetry (2026-10-27 → 2026-12-17) is published in the "
        "Whole-system AC wall-power category.",
    )
    add_header(ch, "sampled GPU power band vs configured power limit \u2014 "
                   "watts (W)")
    add_notes(ch, [
        "band = sampled GPU power during single-GPU 1M decode runs "
        "(~1 s gpu-monitor.csv sampling)",
        "telemetry records temperature but no clock/voltage fields "
        "(documented gap)",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (110, 160, 914, 430))

    def xpx(v):
        if not (500 <= v <= 620):
            raise SelfCheckError(f"gpu-power: {v} W outside axis range [500, 620]")
        return 110 + (v - 500) / 120 * 804

    for v in range(500, 621, 20):
        x = xpx(v)
        ch.line(x, 160, x, 430, stroke=C_GRID, sw=1)
        ch.text(p, x, XTICK_Y, f"{v}", fs=10, fill=C_AXIS, anchor="middle")
    ch.line(110, 430, 914, 430, stroke=C_AXIS, sw=1.2)
    ch.text(p, 512, XTICK2_Y, "GPU power (W)", fs=11, fill=C_AXIS,
            anchor="middle")
    # scope box (prominent)
    ch.panel("scope", (60, 88, 930, 148))
    ch.rect(70, 96, 850, 44, fill="#F9FAFB", stroke=C_GRAY, sw=1)
    ch.text("scope", 80, 122,
            "GPU telemetry only (~1 s sampling) — GPU-scoped, "
            "not whole-system wall power",
            fs=11, fill=C_AXIS, bold=True)
    # configured-limit line
    xcap = xpx(cap)
    ch.line(xcap, 160, xcap, 400, stroke=C_GRAY, sw=1.5, dash="6,4")
    ch.mark(p, xcap, 160, xcap, 400, "configured limit line")
    ch.text(p, 914, 152,
            f"configured limit {cap:.0f} W \u2014 NOT measured consumption",
            fs=9.5, fill=C_NOTE, anchor="end")
    # sampled band
    x0, x1 = xpx(band[0]), xpx(band[1])
    ch.rect(x0, 200, x1 - x0, 60, fill=C_BASE)
    ch.mark(p, x0, 200, x1, 260, "sampled power band")
    ch.text(p, x0, 190,
            f"sampled GPU power {band[0]:.0f}\u2013{band[1]:.0f} W "
            "(single-GPU 1M decode runs)", fs=10.5, fill=C_AXIS)
    # temperature note
    ch.text(p, 110, 290,
            f"peak sampled GPU temperature: {temp:.0f} \u00b0C (dual 1M runs)",
            fs=10.5, fill=C_NOTE)
    add_footer(ch, "gpu-power.csv", "RC1-S07")
    return ch.finish()


# ===================================================== campaign chart A =====
def chart_engine_version():
    rs = rows("engine-version.csv")
    b_rows = [r for r in rs if r["config"].startswith("B")]
    order = {"short": 0, "32768": 1, "250000": 2}
    b_rows.sort(key=lambda r: order.get(r["context"], 9))
    deltas = [(r["context"], float(r["conv_decode_delta_vs_a_pct"]))
              for r in b_rows]
    ch = Chart(
        "engine-version",
        "v0.7.0 decode regression caught before production adoption (DEC7)",
        "Bars show the v0.7.0 (config B) conversational decode delta versus "
        "the 0.6.2-dev baseline A by context: short \u221210.1%, 32K \u221229.6%, "
        "250K \u221217.3%. The regression is decode-only (B's prefill at 32K was "
        "+33% faster). v0.7.1 (config C) recovers to approximately A ±5%. "
        "v0.7.1 carries a separate open post-1M-context TTFT tail (+5.55 s, "
        "accepted/monitored, no fix claim — CMP7-006); this chart's scope is "
        "decode rate, not that latency tail. "
        "Draft acceptance 61\u201368% (B) vs 69\u201382% (A) as documented "
        "(CSV medians span wider \u2014 B 61\u201372%, A 68\u201382%; "
        "corrections C28). Caught by acceptance testing before production "
        "adoption.",
    )
    for _ctx, _v in deltas:
        if _v != 0 and f"\u2212{abs(_v):.1f}%" not in ch.desc:
            raise SelfCheckError(
                f"engine-version: desc missing delta {_v} from CSV")
    add_header(ch, "v0.7.0 conv decode delta vs baseline A (%) \u2014 decode-only "
                   "regression; v0.7.1 recovers")
    add_notes(ch, [
        "baseline A (0.6.2-dev + RadixArk) = 0%; comparisons baseline-conditional "
        "(A is +618 commits over v0.6.2)",
        "v0.7.1 (C) recovers to \u2248A \u00b15%; B prefill at 32K was +33% FASTER "
        "\u2014 the regression is decode-side",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    scale = LinScale("delta %", -35, 5, PLOT_Y1, PLOT_Y0)
    vgrid(ch, p, 110, 914, scale, [-30, -20, -10, 0],
          lambda v: f"{v:.0f}", 104, fs=10.5)
    ch.text(p, 70, 265, "conv decode delta vs A (%)", fs=11, fill=C_AXIS,
            anchor="middle", rot=-90)
    ch.panel("ytitle", (56, 80, 86, 470))
    y_zero = scale.px(0)
    ch.line(110, y_zero, 914, y_zero, stroke=C_AXIS, sw=1.2)
    ctx_labels = {"short": "short", "32768": "32K", "250000": "250K"}
    slot = 804.0 / len(deltas)
    for bi, (ctx, v) in enumerate(deltas):
        cx = 110 + (bi + 0.5) * slot
        bx = cx - 50
        y_val = scale.px(v)
        ch.rect(bx, y_zero, 100, y_val - y_zero, fill=C_BAD)
        ch.mark(p, bx, y_zero, bx + 100, y_val, f"{ctx} bar")
        ch.text(p, cx, y_val + 15, f"{v:+.1f}%", fs=11, fill=C_TITLE,
                anchor="middle", bold=True)
        ch.text(p, cx, XTICK_Y, ctx_labels.get(ctx, ctx), fs=10.5,
                fill=C_AXIS, anchor="middle")
    ch.text(p, 512, XTICK2_Y, "context (v0.7.0 config B vs baseline A)",
            fs=11, fill=C_AXIS, anchor="middle")
    add_footer(ch, "engine-version.csv", "CMP7-004")
    return ch.finish()


# ===================================================== campaign chart B =====
def chart_production_gate():
    rs = rows("production-gate.csv")
    uph = [r for r in rs if r["panel"] == "useful_per_hour"]
    order = {"A": 0, "B": 1, "C": 2, "D": 3, "CAND": 4}
    uph.sort(key=lambda r: order.get(r["config"], 9))
    ch = Chart(
        "production-gate",
        "Fastest candidate rejected at the production reliability gate (DEC8 q4opt)",
        "Bars show stream useful tasks/hour by q4opt config: A (production "
        "baseline) 2810.0, B 2363.0, C 3089.2 (fastest, +10% vs A), D 1983.4, "
        "CAND 2183.4. Candidate C (vermillion) was REJECTED at the "
        "tool-reliability gate: 0.833 (190/228 tool tasks) against a \u22650.95 "
        "threshold; overall 0.9333 (798/855) also below the gate. Production "
        "kept v0.7.1 + current packs; acceptance re-verified 14/14 twice.",
    )
    add_header(ch, "stream useful tasks/hour by config \u2014 C fastest (+10% vs A) "
                   "but REJECTED at the 0.95 reliability gate")
    add_notes(ch, [
        "C gate result: tool-class 0.833 (190/228) and overall 0.9333 (798/855), "
        "both < 0.95; deterministic refusals (templates tool01+tool12), not latency",
        "production kept v0.7.1 + current packs; acceptance re-verified 14/14 twice",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    scale = LinScale("useful/h", 0, 3400, PLOT_Y1, PLOT_Y0)
    vgrid(ch, p, 110, 914, scale, [0, 500, 1000, 1500, 2000, 2500, 3000],
          lambda v: f"{v:.0f}", 104, fs=10.5)
    ch.text(p, 70, 265, "useful tasks/hour", fs=11, fill=C_AXIS,
            anchor="middle", rot=-90)
    ch.panel("ytitle", (56, 80, 86, 470))
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    colors = {"A": C_BASE, "C": C_BAD}
    slot = 804.0 / len(uph)
    for bi, r in enumerate(uph):
        cx = 110 + (bi + 0.5) * slot
        bx = cx - 40
        v = float(r["value"])
        top = scale.px(v)
        color = colors.get(r["config"], C_GRAY)
        ch.rect(bx, top, 80, PLOT_Y1 - top, fill=color)
        ch.mark(p, bx, top, bx + 80, PLOT_Y1, f"{r['config']} bar")
        ch.text(p, cx, top - 8, f"{v:,.1f}", fs=10.5, fill=C_TITLE,
                anchor="middle", bold=(r["config"] == "C"))
        ch.text(p, cx, XTICK_Y, r["config"], fs=10.5, fill=C_AXIS,
                anchor="middle")
    ch.text(p, 512, XTICK2_Y,
            "config (A = production baseline; C = fastest, rejected at gate)",
            fs=11, fill=C_AXIS, anchor="middle")
    add_footer(ch, "production-gate.csv", "NGC-008 / NGC-009")
    return ch.finish()

# ============================================ campaign chart C (power) =====
def chart_power_comparisons():
    rs = rows("power-comparisons.csv")
    fam_order = ["flashnext", "fc1", "q4opt"]
    fam_lbl = {
        "flashnext": "FlashNext FC2 · v0.7.3",
        "fc1": "FC1 Qwen4 · v0.7.2",
        "q4opt": "q4opt · A v0.7.1 / C v0.7.3",
    }
    fam_win = {
        "flashnext": "~923–1005 s · 1-Hz integration",
        "fc1": "45.7 / 15.6 min · 1-Hz integration",
        "q4opt": "~904–958 s · busy power × wall",
    }
    cfg_lbl = {
        ("flashnext", "single"): "single",
        ("flashnext", "dual"): "dual · GPU0+1",
        ("fc1", "nvfp4"): "NVFP4",
        ("fc1", "mxfp8"): "MXFP8",
        ("q4opt", "prod_baseline"): "A (baseline)",
        ("q4opt", "v073_nvfp4"): "C (v0.7.3)",
    }
    ch = Chart(
        "power-comparisons",
        "GPU power by measurement family — DEC8 campaign averages (watts)",
        "Grouped bars of measured GPU-telemetry average power for three "
        "separate DEC8 measurement families; not a performance ranking. "
        "FlashNext FC2 (v0.7.3): single 364.0 W (GPU1, 1004.6 s; "
        "campaign-record-quoted — its 1-Hz telemetry was lost to a "
        "resumed-session overwrite), dual 647.0 W (GPU0+1 combined = "
        "473.7 + 173.3, 923.3 s, re-verified from shipped telemetry); "
        "the dual arm draws \u22481.78\u00d7 the single-arm power for "
        "\u22481.82\u00d7 the throughput (938.9 \u2192 1707.7 useful tasks/h; "
        "the campaign record quotes 1.77\u00d7/1.82\u00d7) \u2014 the one "
        "within-family power/throughput comparison. "
        "FC1 Qwen4 (v0.7.2, GPU1 1-Hz integration): NVFP4 567.6 W (45.7 min), "
        "MXFP8 471.4 W (15.6 min, ~8% lower throughput). q4opt (GPU1 "
        "busy power × wall; A = v0.7.1 production baseline, C = v0.7.3): "
        "production baseline A 529.4 W (958.3 s), v0.7.3 official NVFP4 "
        "C 554.2 W (904.3 s). GPU-telemetry scope only (NVIDIA monitoring "
        "tools, per card); whole-system wall power (AC input inclusive of "
        "both GPUs, CPU, platform, cooling, and PSU conversion losses) is "
        "a separate boundary — continuous whole-system AC wall telemetry "
        "(2026-10-27 → 2026-12-17) is published in the Whole-system "
        "AC wall-power category. "
        "The families "
        "differ in model, engine, window, and method — grouped for "
        "comparison, never ranked against one another.",
    )
    _vals = {(r["family"], r["config"]): float(r["value"]) for r in rs}
    for _key in (("flashnext", "single"), ("flashnext", "dual"),
                 ("fc1", "nvfp4"), ("fc1", "mxfp8"),
                 ("q4opt", "prod_baseline"), ("q4opt", "v073_nvfp4")):
        _lit = f"{_vals[_key]:.1f}"
        if _lit not in ch.desc:
            raise SelfCheckError(
                f"power-comparisons: desc missing CSV value {_lit} ({_key})")
    add_header(ch, "GPU telemetry scope · separate families (different models / engines / "
                   "windows / methods) — grouped, not ranked")
    add_notes(ch, [
        "FlashNext single 364.0 W campaign-record-quoted (1-Hz telemetry lost); 647.0 W dual = TWO cards (per-card average 473.7 W GPU0 + 173.3 W GPU1)",
        "dual re-verified 473.70+173.26=646.96; ≈1.78× power / ≈1.82× throughput (record quotes 1.77×); 600 W = per-card configured limit, not a system ceiling",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 482))
    ch.plot_area(p, (110, PLOT_Y0, 914, PLOT_Y1))
    scale = LinScale("W", 0, 700, PLOT_Y1, PLOT_Y0)
    vgrid(ch, p, 110, 914, scale, [0, 100, 200, 300, 400, 500, 600, 700],
          lambda v: f"{v:.0f}", 104, fs=10.5)
    ch.text(p, 70, 265, "GPU power (W)", fs=11, fill=C_AXIS,
            anchor="middle", rot=-90)
    ch.panel("ytitle", (56, 80, 86, 482))
    ch.line(110, PLOT_Y1, 914, PLOT_Y1, stroke=C_AXIS, sw=1.2)
    gw = 804.0 / 3
    bar_w = 64.0
    colors = [C_BASE, C_ALT]
    for gi, fam in enumerate(fam_order):
        gcx = 110 + (gi + 0.5) * gw
        members = [r for r in rs if r["family"] == fam]
        for bi, r in enumerate(members):
            bx = gcx - 70 + bi * (bar_w + 12)
            v = float(r["value"])
            top = scale.px(v)
            ch.rect(bx, top, bar_w, PLOT_Y1 - top, fill=colors[bi])
            ch.mark(p, bx, top, bx + bar_w, PLOT_Y1, f"{fam}/{r['config']} bar")
            bcx = bx + bar_w / 2
            ch.text(p, bcx, top - 8, f"{v:,.1f}", fs=10.5, fill=C_TITLE,
                    anchor="middle",
                    bold=(fam == "flashnext" and r["config"] == "dual"))
            ch.text(p, bcx, XTICK_Y, cfg_lbl[(fam, r["config"])], fs=9.5,
                    fill=C_AXIS, anchor="middle")
        ch.text(p, gcx, XTICK2_Y, fam_lbl[fam], fs=9.5, fill=C_AXIS,
                anchor="middle", bold=True)
        ch.text(p, gcx, 476, fam_win[fam], fs=8.5, fill=C_NOTE,
                anchor="middle")
    add_footer(ch, "power-comparisons.csv",
               "NGC-026 / NGC-014 / NGC-015 / NGC-007")
    return ch.finish()

def chart_ws_matched():
    rs = [r for r in rows("ws-matched-gpu-wall.csv")
          if r["classification"] == "matched" and r["wall_tw_w"]
          and r["gpu_combined_tw_w"]]
    if not rs:
        raise SelfCheckError("ws-matched: no matched rows")
    ch = Chart(
        "ws-matched",
        "Whole-system AC wall power vs combined GPU board power (matched windows)",
        "Time-weighted means over common-support campaign windows: AC wall "
        "power at the metered outlet against combined GPU board telemetry on "
        "the same supported span. Two short dual-int8 windows retain negative "
        "residuals (30 s wall-source vs 15 s GPU cadence aliasing); windows "
        "under 60 s are classified unavailable and omitted. Residual watts are "
        "the unattributed whole-platform remainder (CPU, RAM, motherboard, "
        "storage, cooling, PSU conversion losses, passive surge strip, "
        "sampling asynchrony) - never CPU power.",
    )
    add_header(ch, "AC wall power (W) vs combined GPU board power (W) - "
                   "common-support windows")
    add_notes(ch, [
        "AC wall = whole-system power at the metered wall outlet "
        "(30 s meter update cadence)",
        "GPU = combined per-card board telemetry over the same supported span",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (110, 120, 914, 430))

    def xpx(v):
        if not (0 <= v <= 750):
            raise SelfCheckError(f"ws-matched: {v} W outside x range")
        return 110 + v / 750 * 804

    def ypx(v):
        if not (0 <= v <= 1100):
            raise SelfCheckError(f"ws-matched: {v} W outside y range")
        return 430 - v / 1100 * 310

    for v in range(0, 751, 150):
        x = xpx(v)
        ch.line(x, 120, x, 430, stroke=C_GRID, sw=1)
        ch.text(p, x, XTICK_Y, f"{v}", fs=9.5, fill=C_AXIS, anchor="middle")
    for v in range(0, 1001, 200):
        y = ypx(v)
        ch.line(110, y, 914, y, stroke=C_GRID, sw=1)
        ch.text(p, 104, y + 3, f"{v}", fs=9.5, fill=C_AXIS, anchor="end")
    ch.line(110, 430, 914, 430, stroke=C_AXIS, sw=1.2)
    ch.line(110, 120, 110, 430, stroke=C_AXIS, sw=1.2)
    ch.text(p, 512, XTICK2_Y, "combined GPU board power (W)", fs=11,
            fill=C_AXIS, anchor="middle")
    ch.line(xpx(0), ypx(0), xpx(750), ypx(750), stroke=C_GRAY, sw=1,
            dash="6,4")
    ch.mark(p, xpx(0), ypx(0), xpx(750), ypx(750), "equal-power diagonal")
    ch.text(p, xpx(560), ypx(660), "AC wall = GPU board power", fs=8.5,
            fill=C_NOTE)
    colors = {"DEC5-QWEN4": C_BASE, "DEC7-ENGINE-PACK": C_ALT,
              "DEC8-NEXTGEN": C_VAR2}
    for r in rs:
        x = xpx(float(r["gpu_combined_tw_w"]))
        y = ypx(float(r["wall_tw_w"]))
        neg = bool(r["residual_w"]) and float(r["residual_w"]) < 0
        ch.circle(x, y, 4.5, C_BAD if neg else colors.get(r["campaign"], C_GRAY))
        ch.mark(p, x - 5, y - 5, x + 5, y + 5, f"point {r['window_ref']}")
        if neg:
            ch.text(p, x + 8, y - 8,
                    f"{float(r['residual_w']):+.1f} W retained "
                    "(cadence aliasing)", fs=8.5, fill=C_BAD)
    ch.circle(694, 136, 4, C_BASE)
    ch.text(p, 700, 140, "DEC5", fs=9, fill=C_AXIS)
    ch.circle(754, 136, 4, C_ALT)
    ch.text(p, 760, 140, "DEC7", fs=9, fill=C_AXIS)
    ch.circle(814, 136, 4, C_VAR2)
    ch.text(p, 820, 140, "DEC8", fs=9, fill=C_AXIS)
    add_footer(ch, "ws-matched-gpu-wall.csv",
               "whole-system AC correlation track")
    return ch.finish()


def chart_ws_sustained():
    rs = rows("ws-sustained-thresholds.csv")
    def _unit(sec):
        if sec < 60:
            return f"{sec:.0f} s"
        if sec < 3600:
            return f"{sec / 60:.1f} min"
        return f"{sec / 3600:.2f} h"

    if len(rs) != 5:
        raise SelfCheckError("ws-sustained: expected 5 threshold rows")
    ch = Chart(
        "ws-sustained",
        "Sustained load: unbroken qualifying runs vs 300 s merged clusters",
        "Log-scale comparison per threshold: the longest UNBROKEN run of "
        "qualifying samples (inter-sample gap <=45 s, reset on any "
        "below-threshold sample) against the longest 300 s merged cluster "
        "span. A merged cluster span is NOT uninterrupted operation; at "
        ">=1400 W the longest unbroken run is 15 s (two samples - one 30 s "
        "meter update scraped twice), i.e. peaks, never sustained. Scope: "
        "whole-system AC power at the metered wall outlet; sampled maxima "
        "are not instantaneous sub-second electrical transients.",
    )
    add_header(ch, "longest unbroken run vs longest merged cluster span "
                   "(seconds, log scale)")
    add_notes(ch, [
        "run = unbroken qualifying samples (gap <=45 s); cluster = 300 s "
        "merged span (not uninterrupted)",
        ">=800 W: longest run 3.06 h (736 samples), unattributed "
        "pre-campaign load",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (150, 110, 914, 430))
    lo, hi = math.log10(1), math.log10(40000)

    def xpx(v):
        if not (1 <= v <= 40000):
            raise SelfCheckError(f"ws-sustained: {v} s outside axis range")
        return 150 + (math.log10(v) - lo) / (hi - lo) * (914 - 150)

    for v in (1, 10, 100, 1000, 10000):
        x = xpx(v)
        ch.line(x, 110, x, 430, stroke=C_GRID, sw=1)
        ch.text(p, x, XTICK_Y, f"{v:,}", fs=9.5, fill=C_AXIS,
                anchor="middle")
    ch.line(150, 430, 914, 430, stroke=C_AXIS, sw=1.2)
    ch.text(p, 532, XTICK2_Y, "span (seconds, log scale)", fs=11,
            fill=C_AXIS, anchor="middle")
    band = (430 - 110) / 5
    for i, r in enumerate(rs):
        yb = 110 + i * band
        thr = r["threshold_w"]
        run = float(r["longest_unbroken_run_span_s"])
        clu = float(r["longest_merged_cluster_span_s"])
        ch.text(p, 144, yb + 20, f">= {thr} W", fs=10, fill=C_AXIS,
                anchor="end")
        ch.rect(xpx(1), yb + 8, xpx(run) - xpx(1), 20, fill=C_BASE)
        ch.mark(p, xpx(1), yb + 8, xpx(run), yb + 28,
                f"run {thr} W")
        rl = f"run {_unit(run)} " \
             f"({r['longest_unbroken_run_samples']} samples)"
        if xpx(run) + 6 + est_w(rl, 9) > 925:
            ch.text(p, xpx(run) - 6, yb + 22, rl, fs=9, fill="#FFFFFF",
                    anchor="end")
        else:
            ch.text(p, xpx(run) + 6, yb + 22, rl, fs=9, fill=C_AXIS)
        ch.rect(xpx(1), yb + 34, xpx(clu) - xpx(1), 20, fill=C_GRAY)
        ch.mark(p, xpx(1), yb + 34, xpx(clu), yb + 54, f"cluster {thr} W")
        clbl = f"merged cluster {_unit(clu)} (not uninterrupted)"
        if xpx(clu) + 6 + est_w(clbl, 9) > 925:
            ch.text(p, xpx(clu) - 6, yb + 48, clbl, fs=9, fill="#FFFFFF",
                    anchor="end")
        else:
            ch.text(p, xpx(clu) + 6, yb + 48, clbl, fs=9, fill=C_NOTE)
    add_footer(ch, "ws-sustained-thresholds.csv",
               "whole-system AC correlation track")
    return ch.finish()


def chart_ws_q4opt():
    rs = rows("ws-q4opt-efficiency.csv")
    if len(rs) != 2:
        raise SelfCheckError("ws-q4opt: expected 2 stream rows")
    ch = Chart(
        "ws-q4opt",
        "DEC8 q4opt workload efficiency: gross AC vs published GPU-scope net",
        "Gross whole-system AC energy per task (metered outlet, clamped "
        "step integration over [first_completion, last_completion)) against "
        "the published GPU-board net figure (idle floor subtracted). The two "
        "scopes are reported separately and never compared across scopes; "
        "no estimated AC idle floor is subtracted from the AC figures.",
    )
    add_header(ch, "Wh per task by stream and measurement scope")
    add_notes(ch, [
        "AC figures: gross whole-system power at the metered outlet "
        "(attempted / successful denominators)",
        "grey: published GPU-board integration (net, idle floor subtracted)"
        " - different scopes, never compared across scopes",
    ])
    p = "plot"
    ch.panel(p, (56, 80, 930, 470))
    ch.plot_area(p, (110, 120, 914, 430))

    def ypx(v):
        if not (0 <= v <= 0.35):
            raise SelfCheckError(f"ws-q4opt: {v} Wh outside axis range")
        return 430 - v / 0.35 * 310

    for v in (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        y = ypx(v)
        ch.line(110, y, 914, y, stroke=C_GRID, sw=1)
        ch.text(p, 104, y + 3, f"{v:.2f}", fs=9.5, fill=C_AXIS, anchor="end")
    ch.line(110, 430, 914, 430, stroke=C_AXIS, sw=1.2)
    ch.line(110, 120, 110, 430, stroke=C_AXIS, sw=1.2)
    ch.text(p, 512, XTICK2_Y, "Wh per task", fs=11, fill=C_AXIS,
            anchor="middle")
    keys = [("ac_gross_wh_per_attempted", C_BASE, "AC gross / attempted"),
            ("ac_gross_wh_per_successful", C_ALT, "AC gross / successful"),
            ("gpu_scope_net_wh_per_successful_published", C_GRAY,
             "GPU net / successful (published)")]
    for i, r in enumerate(rs):
        cx = 300 + i * 350
        for j, (key, color, lbl) in enumerate(keys):
            v = float(r[key])
            x = cx - 80 + j * 57
            ch.rect(x, ypx(v), 46, 430 - ypx(v), fill=color)
            ch.mark(p, x, ypx(v), x + 46, 430, f"bar {r['stream']} {key}")
            ch.text(p, x + 23, ypx(v) - 6, f"{v:.4f}", fs=9, fill=C_AXIS,
                    anchor="middle")
        ch.text(p, cx, XTICK_Y, f"stream {r['stream']} "
                                f"({float(r['ac_span_s']):.1f} s span)",
                fs=9.5, fill=C_AXIS, anchor="middle")
    for k, (lbl, color) in enumerate(
            [("AC gross / attempted", C_BASE),
             ("AC gross / successful", C_ALT),
             ("GPU net / successful (pub)", C_GRAY)]):
        lx = 495 + k * 140
        ch.rect(lx, 128, 10, 10, fill=color)
        ch.text(p, lx + 14, 137, lbl, fs=8, fill=C_AXIS)
    add_footer(ch, "ws-q4opt-efficiency.csv",
               "NGC-013/NGC-026 + AC track")
    return ch.finish()


def chart_ws_idle():
    rs = rows("ws-idle-coverage.csv")
    quant = [r for r in rs if r["unit"] == "W"]
    cov = next((r for r in rs if r["unit"] == "%"), None)
    if len(quant) < 4 or cov is None:
        raise SelfCheckError("ws-idle: incomplete rows")
    ch = Chart(
        "ws-idle",
        "Whole-system idle power distribution and record support",
        "Left: quantiles of qualified idle 2-hour windows (model-resident; "
        ">=7,080 s supported, max <250 W, GPU utilization <10%, VRAM coverage "
        ">=50%) plus the single non-overlapping bare-VRAM window (indicative "
        "only - insufficient for equivalence comparison). Right: share of the "
        "record span supported by stored samples (gap ledger entries >45 s). "
        "Scope: whole-system AC power at the metered wall outlet.",
    )
    add_header(ch, "idle window quantiles (W) and record support (%)")
    add_notes(ch, [
        "idle windows qualified on support, load ceiling, GPU utilization "
        "and VRAM coverage",
        "bare-VRAM evidence: one non-overlapping window - indicative only",
    ])
    p1, p2 = "idle", "cov"
    ch.panel(p1, (56, 80, 520, 470))
    ch.plot_area(p1, (110, 120, 520, 430))

    def x1px(v):
        if not (120 <= v <= 180):
            raise SelfCheckError(f"ws-idle: {v} W outside idle axis range")
        return 110 + (v - 120) / 60 * 410

    for v in (120, 130, 140, 150, 160, 170, 180):
        x = x1px(v)
        ch.line(x, 120, x, 430, stroke=C_GRID, sw=1)
        ch.text(p1, x, XTICK_Y, f"{v}", fs=9, fill=C_AXIS,
                anchor="end" if v == 180 else "middle")
    ch.line(110, 430, 520, 430, stroke=C_AXIS, sw=1.2)
    ch.text(p1, 315, XTICK2_Y, "idle power (W)", fs=10.5, fill=C_AXIS,
            anchor="middle")
    for i, r in enumerate(quant[:4]):
        y = 132 + i * 62
        v = float(r["value_min"])
        ch.rect(x1px(120), y, x1px(v) - x1px(120), 26,
                C_BASE if "bare" not in r["quantity"] else C_ALT)
        ch.mark(p1, x1px(120), y, x1px(v), y + 26, f"idle bar {i}")
        ch.text(p1, 112, y - 4, r["quantity"].replace("idle ", "")
                .split(" (")[0], fs=8.5, fill=C_AXIS)
        ch.text(p1, x1px(v) + 6, y + 17, f"{v:.2f} W", fs=9, fill=C_AXIS)
    ch.panel(p2, (540, 80, 930, 470))
    ch.plot_area(p2, (600, 120, 914, 430))

    def x2px(v):
        if not (99.0 <= v <= 100.0):
            raise SelfCheckError(f"ws-idle: {v}% outside support axis range")
        return 600 + (v - 99.0) / 1.0 * 314

    for v in (99.0, 99.5, 100.0):
        x = x2px(v)
        ch.line(x, 120, x, 430, stroke=C_GRID, sw=1)
        ch.text(p2, x, XTICK_Y, f"{v:.1f}", fs=9, fill=C_AXIS,
                anchor="middle")
    ch.line(600, 430, 914, 430, stroke=C_AXIS, sw=1.2)
    ch.text(p2, 757, XTICK2_Y, "record support (% of nominal span)", fs=10.5,
            fill=C_AXIS, anchor="middle")
    sup = float(cov["value_min"])
    ch.rect(x2px(99.0), 200, x2px(sup) - x2px(99.0), 40, fill=C_BASE)
    ch.mark(p2, x2px(99.0), 200, x2px(sup), 240, "supported share")
    ch.rect(x2px(sup), 200, x2px(100.0) - x2px(sup), 40, fill=C_BAD)
    ch.mark(p2, x2px(sup), 200, x2px(100.0), 240, "unsupported share")
    ch.text(p2, 757, 180, f"supported {sup:.3f}% of nominal span", fs=10,
            fill=C_AXIS, anchor="middle")
    ch.text(p2, 757, 262, "unsupported = gap-ledger entries >45 s "
            "(17 entries, 5,332.7 s)", fs=9, fill=C_NOTE, anchor="middle")
    add_footer(ch, "ws-idle-coverage.csv",
               "whole-system AC correlation track")
    return ch.finish()


# ---------------------------------------------------------------- registry ---
CHARTS = [
    ("decode-context.svg", chart_decode_context),
    ("cold-prefill.svg", chart_cold_prefill),
    ("spec-decode-short.svg", chart_spec_short),
    ("workload-context.svg", chart_workload_context),
    ("quantization.svg", chart_quantization),
    ("cold-warm-ttft.svg", chart_cold_warm),
    ("vram-peak.svg", chart_vram_peak),
    ("instance-scaling.svg", chart_instance_scaling),
    ("spec-width.svg", chart_spec_width),
    ("pcie-expert-reads.svg", chart_pcie),
    ("concurrency-window.svg", chart_concurrency),
    ("gpu-power.svg", chart_gpu_power),
    ("engine-version.svg", chart_engine_version),
    ("production-gate.svg", chart_production_gate),
    ("power-comparisons.svg", chart_power_comparisons),
    ("ws-matched.svg", chart_ws_matched),
    ("ws-sustained.svg", chart_ws_sustained),
    ("ws-q4opt.svg", chart_ws_q4opt),
    ("ws-idle.svg", chart_ws_idle),
]


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Render the docs/performance charts deterministically "
                    "from data/chart-data/*.csv")
    ap.add_argument("--check", action="store_true",
                    help="regenerate into a temp directory, byte-compare "
                         "against the committed SVGs, and run geometry "
                         "self-checks; exit 1 on any mismatch")
    args = ap.parse_args(argv)
    if args.check:
        tmp = tempfile.mkdtemp(prefix="charts-check-")
        try:
            failures = []
            for fname, fn in CHARTS:
                try:
                    svg = fn()
                except SelfCheckError as exc:
                    failures.append(f"{fname}: self-check failed: {exc}")
                    continue
                with open(os.path.join(tmp, fname), "w", encoding="utf-8",
                          newline="\n") as f:
                    f.write(svg)
                committed = os.path.join(HERE, fname)
                if not os.path.exists(committed):
                    failures.append(f"{fname}: no committed SVG to compare")
                    continue
                with open(committed, "rb") as f:
                    a = f.read()
                with open(os.path.join(tmp, fname), "rb") as f:
                    b = f.read()
                if a != b:
                    failures.append(f"{fname}: byte mismatch vs committed SVG")
            if failures:
                print("CHECK FAILED:", file=sys.stderr)
                for item in failures:
                    print("  " + item, file=sys.stderr)
                return 1
            print(f"OK: {len(CHARTS)} charts byte-identical; geometry "
                  "self-checks passed")
            return 0
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    for fname, fn in CHARTS:
        try:
            svg = fn()  # light geometry self-checks run inside finish()
        except SelfCheckError as exc:
            print(f"chart {fname}: {exc}", file=sys.stderr)
            return 2
        with open(os.path.join(HERE, fname), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write(svg)
        print(f"wrote {fname}")
    print(f"OK: rendered {len(CHARTS)} charts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
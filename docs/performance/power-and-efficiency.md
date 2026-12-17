# Power and operating economics

Primary metric: **power consumption in watts**. This chapter leads
with what was measured in watts and states exactly its scope (benchmark
energy figures are GPU-scoped; whole-system AC wall telemetry was recorded
continuously from 2026-10-27 through 2026-12-17 and is published in the
Whole-system AC wall-power category with explicit scope labels), keeps energy figures scoped and defined, and
gives illustrative operating costs at configurable rates. Every figure
carries its measurement scope; no figure crosses its scope boundary.

## 1. What exists, what does not (read first)

| Measurement class | Available for the campaign era? | Notes |
|---|---|---|
| Measured complete-system **wall power** (wall meter) | YES — recorded continuously 2026-10-27 → 2026-12-17; correlation retrospective | Whole-system electrical telemetry was recorded continuously across the full campaign era; benchmark harnesses did not natively log wall telemetry, so wall correlation is retrospective. Its measurement boundary is **AC input at the wall outlet** — inclusive of both GPUs, CPU, motherboard/chipset, system RAM, storage, cooling/fans, PSU conversion losses, and all other powered internal hardware — categorically distinct from per-card GPU telemetry (NVIDIA monitoring tools). No wall-meter figure is in any campaign artifact; published whole-system findings live in the [Whole-system AC wall-power](categories/16-whole-system-ac-wall-power.md) category; this track's benchmark energy figures remain GPU-scoped. |
| **GPU telemetry** power (individual cards) | YES | ~1 s sampling of util/mem/temp/power per card (`gpu-monitor.csv`); peak values per run (`peak-gpu.txt`). |
| Configured GPU power **limit** | YES (it is a configuration) | 600 W per card; printed in every bench footer. **A limit is not consumption.** |
| Integrated energy measurements (whole-system kWh counter on the load) | YES — recorded continuously; internal reconciliation published | A cumulative whole-system energy counter exists; its internal reconciliation against integrated wall power is published in the Whole-system AC wall-power category (aggregate difference 0.241% — internal consistency between two signals from the same meter, not external lab calibration). Per-run **GPU** power integration does exist in the campaign artifacts, but only for the later DEC8 campaign (1-Hz telemetry scope — NGC-013/014/015 gross/net Wh per stream and busy-power × wall); earlier campaigns (RC1/DEC7 era) have sampled GPU-telemetry bands and computed J/token records only (sections 2 and 4). |
| PSU nameplate / UPS rated capacity | Configuration facts | Planning inputs only — never presented as measured draw. |

Consequences, stated as rules this chapter follows:

- GPU telemetry is **never** equated with total wall power. Campaign
  instrumentation did not measure whole-system draw; continuous
  whole-system AC wall telemetry (2026-10-27 → 2026-12-17) is published
  separately in the Whole-system AC wall-power category with scope labels
  and is never folded into any figure here.
- A configured 600 W limit is **never** presented as measured GPU
  consumption.
- Combined GPU limits are **never** presented as measured system draw.
- No remembered or owner-reported "peak wall power" is used as
  experiment-specific evidence.
- Watts are **not** derived from J/token figures unless the matching
  throughput measurement, timing window, measurement scope, and
  denominator are established (section 4's definitional question is
  exactly why).

**Wall power — recorded continuously 2026-10-27 → 2026-12-17; correlation
retrospective.**
Historical whole-system electrical telemetry was recorded continuously
through the campaign era. Its measurement boundary is whole-system **AC
input at the wall outlet** — inclusive of both RTX 5090 GPUs, CPU,
motherboard/chipset, system RAM, storage, cooling/fans, PSU conversion
losses, and all other powered internal hardware — categorically distinct
from the per-card GPU-only telemetry (NVIDIA monitoring tools) behind every
published figure in this chapter. Benchmark harnesses did not natively log
wall telemetry, so wall correlation is retrospective. Published
whole-system findings (qualified idle power, matched GPU-vs-wall windows,
sustained runs vs merged clusters, sampled peaks, dual-scope workload
efficiency, and energy-counter reconciliation) live in the
[Whole-system AC wall-power](categories/16-whole-system-ac-wall-power.md)
category, where gross consumption is distinguished from incremental consumption above idle. Rules retained: (1) every power figure in this chapter remains
**GPU-telemetry scope**, (2) owner recollection is **not** treated as
independently recorded historical telemetry, and (3) no electricity-cost
figure is estimated or published anywhere.

## 2. Measured GPU power (watts, GPU-telemetry scope)

| Figure | Value | Scope | Source |
|---|---|---|---|
| Sampled GPU power during single-GPU 1M decode runs | **535–572 W** | GPU telemetry, ~1 s sampling | campaign `gpu-monitor.csv`; RC1-S07 |
| Observed vs configured cap during 1M runs | below the 600 W cap; peak temp 62 °C (dual 1M) | GPU telemetry | `peak-gpu.txt`; RC1-S07 |
| Configured GPU power limit | 600 W per card (LIMIT, not consumption) | configuration | bench footers; RC1-S07 |
| Telemetry fields | util/mem/temp/power at ~1 s — **no clock/voltage fields** | documented gap | LIMITATIONS §2.4 |

Chart: [`charts/gpu-power.svg`](charts/gpu-power.svg) (range plot,
scope-labeled).

What the telemetry supports: the sampled band (535–572 W) is well below
the configured cap during the recorded heavy runs; sustained power
throttling is not evidenced; clock drops can be neither confirmed nor
refuted (no clock telemetry — documented gap, not a conclusion).

What it does not support: any whole-system figure; any per-card
attribution finer than recorded (the 535–572 W band is stated for
single-GPU 1M decode runs; dual-run per-card splits are recorded in the
campaign artifacts but are not headline figures here); any idle-power
figure (campaign-era idle sampling was not part of the benchmark
protocol).

### Later-campaign (DEC8) GPU power records — 1-Hz integration, defined metric

The next-generation comparison campaign (2026-12-08→13) recorded GPU power
with an explicit metric, which makes these the cleanest campaign-era watt
figures in the evidence base. Scope is **GPU telemetry** in every row
(GPU1, or GPU0+1 for the dual arm) — never whole-system wall power:

| Record | GPU power | Window | Metric / scope | Source |
|---|---|---|---|---|
| FC1 A-stream (NVFP4) | **567.6 W avg** (max 603.9 W) | 45.7 min | GPU1 1-Hz power integration over the stream wall window; GPU0 production power excluded (shared load); arms differ in slot count (4 vs 2) and expert placement (limitations §2.22) | NGC-014 |
| FC1 B-stream (MXFP8) | 471.4 W avg (max 605.6 W) | 15.6 min | same metric; owner-shortened window; same slot/placement asymmetry vs the A-stream (limitations §2.22) | NGC-014 |
| q4opt A (production baseline) | 529.4 W avg | 958.3 s | GPU1 busy power × wall | NGC-026 |
| q4opt C (v0.7.3 + official NVFP4) | 554.2 W avg | 904.3 s | GPU1 busy power × wall | NGC-026 |
| FC2 FlashNext single (C) | 364 W avg | 1004.6 s | GPU1 integration | NGC-015 |
| FC2 FlashNext dual (D) | 473.7 + 173.3 W (GPU0 + GPU1) | 923.3 s | both cards integrated; ≈1.78× the single-arm power for ≈1.82× the throughput (see note below) | NGC-015 |

Chart: [`charts/power-comparisons.svg`](charts/power-comparisons.svg) plots
these campaign-average wattages as grouped bars by measurement family. The
families differ in model, engine, window, and method, so they are grouped
for comparison and never ranked against one another; every bar is
GPU-telemetry scope (GPU1, or GPU0+1 for the FlashNext dual arm). These
campaign figures exclude whole-system wall power; continuous whole-system AC wall telemetry (2026-10-27 → 2026-12-17) is published separately in the Whole-system AC wall-power category with explicit scope labels.

The FlashNext power/throughput relationship is the one within-family
comparison the chart carries: the dual arm draws ≈1.78× the single-arm
power (647.0 / 364.0 = 1.7775, rounded to two decimals) for ≈1.82× the
throughput (1707.7 / 938.9 = 1.8188). The campaign record quotes "1.77×
power for 1.82× throughput"; the 1.77× figure is consistent with
truncation of 1.7775 — the correctly rounded ratio is 1.78×. Scope of
verification: the dual-arm averages were independently re-verified from
the shipped 1-Hz telemetry (473.70 + 173.26 = 646.96 W); the single-arm
telemetry was lost when the resumed FC2 monitoring session overwrote the
sampler file (the first chain aborted before its telemetry was
preserved), so the 364 W single-arm average is carried as a
campaign-record figure.

Net energy subtracts a **20 W idle floor** (a labeled estimate from
W1-observed idle 17.1–25.3 W on the same GPU; no in-window bare-idle
reference exists). The configured 600 W cap is never presented as
consumption. Note: recorded above-cap samples are flagged, not reconciled
— the DEC8 FC1 sampled maxima (603.9 / 605.6 W) and six DEC7
telemetry-window maxima (602.68–609.3 W, t09_windows) sit a few watts
above the nominal 600 W limit; the campaign records do not explain the
small excess (instantaneous sampling against a configured limit is the
plausible reading, but that is inference, not a recorded explanation).

**Window reconciliation and independent re-run.** The "45 min" / "15
min" window labels are rounded; the recorded integration windows are
**A 45.7 min, B 15.6 min** (campaign caveat, 18 §7; corroborated by the
19 §7 wall times 2742.9 s / 937.3 s). Gross energy reconciles with
average power × the actual window: 567.6 W × 45.7/60 = 432.3 Wh ≈ the
recorded 432.5 Wh, and 471.4 W × 15.6/60 = 122.6 Wh ≈ 122.7 Wh. Using
the nominal 45 min instead yields 425.7 Wh; the ≈6.8 Wh gap to the
recorded gross is mostly the 0.7 min window-label rounding (567.6 W ×
0.7/60 ≈ 6.6 Wh) plus ≈0.2 Wh of gross-recording residual — **not** a
measurement error, a different sampling window, or a different averaging
method.

(Inline references like "18 §7" / "19 §7" cite the source study's campaign
documents; those documents do not ship here — the convention is explained
in [`README.md`](README.md), "How to inspect the evidence".)

The 1-Hz integration was independently re-run from the shipped campaign
telemetry (read-only). It reproduces the
published averages and maxima — A: 567.55 W → 567.6 W, max 603.9 W
exact; B: 471.45 W → 471.4 W, max 605.6 W exact — and the gross
energies (432.43 → 432.5 Wh; 122.75 → 122.7 Wh) within the rounding of
the published figures. The **net-energy residuals are labelled
unresolved, not attributed to a mechanism**:

- A arm: recorded idle subtraction 432.5 − 417.0 = 15.5 Wh (±0.1 Wh
  from published-figure rounding) vs the flat 20 W × window model 15.2
  Wh — a ≈0.3 Wh excess that rounding cannot explain.
- B arm: 122.7 − 117.6 = 5.1 vs 5.2 Wh modelled — inside the ±0.1 Wh
  rounding band.
- A per-sample clamped-floor reading (max(P − 20 W, 0) per sample) is
  **excluded as an explanation**: each sample subtracts min(P, 20 W) ≤
  20 W, so per-sample application can only move net energy ABOVE the
  flat-model value — yet the recorded A net (417.0 Wh) sits below every
  recomputable bound (≈417.2 Wh).
- FC2 dual arm (both cards): recorded net 157.2 Wh matches neither the
  two-card 20 W floor model (155.6 Wh) nor a single 20 W floor (160.7
  Wh); every in-window sample exceeds 20 W on both cards, so per-sample
  application equals the flat model there.

The original integration script and exact window bounds were not
preserved in the shipped evidence, so the residuals cannot be resolved
from the available artifacts. Candidate contributors (window-bounds
approximation; the exact floor value within the recorded W1-observed
17.1–25.3 W band) are not distinguishable; no mechanism is claimed.

These records support per-configuration GPU-power comparison at equal
scope (the DEC8 energy chain below). They do not support a whole-system
figure, an idle-power figure, or a perf-per-watt chart with the precision
a chart would imply.

## 3. Performance per watt (GPU-scope, derived — why there is no chart)

A performance-per-watt figure requires a per-run power attribution that
the campaign telemetry does not provide (the sampled band is workload-
window-scoped, not per-configuration). What can be stated honestly, with
explicit assumptions:

| Basis | Computation | Result | Scope label |
|---|---|---|---|
| Struct 1M decode rate vs sampled band | 543 tok/s ÷ (535–572 W) | **0.95–1.01 tok/s per watt** | DERIVED; GPU telemetry only; decode-phase rate; assumes the sampled band applies to this workload window (approximate attribution) |
| Conv 1M decode rate vs sampled band | 241 tok/s ÷ (535–572 W) | 0.42–0.45 tok/s per watt | same labels |

These are **not** a performance-per-watt benchmark suite: no idle-power
denominator, no whole-system numerator, no per-configuration attribution.
A reliable perf-per-watt chart was therefore deliberately NOT generated —
the data does not support the precision a chart would imply. This is a
documented absence, not an oversight. (The campaign-era monitoring stack
that could support better figures post-dates the campaigns and cannot
retro-fit them.)

## 4. Energy figures (campaign records, with recovered metric definitions)

Two energy families exist in the evidence base, and they must not be
conflated. Both are **GPU-scope** (GPU telemetry; never whole-system):

**DEC8 (nextgen campaign) — Wh-per-task records with a defined metric.**
These carry an explicit metric definition, so they are the cleaner
energy-efficiency evidence:

| Record | Energy metric | Value | Scope / definition | Source |
|---|---|---|---|---|
| FC1 A vs B (v0.7.2, NVFP4 vs MXFP8) | net Wh per useful task | A 0.1759; B 0.1576 (**−10.4%**, MXFP8's only measured win) | GPU1 1-Hz integration over the stream wall window; net = gross − 20 W idle floor (labeled estimate); unequal windows (45.7 vs 15.6 min) | NGC-014 |
| FC1 A vs B | net useful tasks per kWh | A 5,685; B 6,346 (+11.6%) | campaign-recorded reciprocal (of unrounded Wh/task) | NGC-014 |
| FC2 FlashNext single vs dual (v0.7.3) | net Wh/task | single 0.370; dual 0.359 (**−3%**, ≈energy-neutral) | GPU1 (single) / GPU0+1 (dual) integration; net-energy residuals labelled unresolved (§2); campaign record: "1.77× power for 1.82× throughput" (≈1.78× rounded) | NGC-015 |
| q4opt A/B/C/D/CAND (v0.7.3) | Wh per successful task | A 0.188; B 0.218; C **0.179 (best)**; D 0.235; CAND 0.233 | GPU1 busy power × wall; corrected 2026-12-12 per owner directive to Wh ÷ successful-task counts | NGC-013 |
| W1 historical (v0.7.1 window) | energy per useful task / per 1M-req | B vs A: −29.2% / −21.0% | campaign historical record | NGC-025 |

The q4opt KV subtest's power figures are explicitly **not comparable**
(workload mix differs) and are excluded from the chain.

**DEC7 (v0.7.1 comparison campaign) — J/token chain, definition now
recovered from the campaign records.** Configurations A→C→D of case
study 2: 126.58 → 102.36 → 79.59 J/token (**−37.1%** chain, A→D),
GPU-level scope. The intermediate 102.36 (config C) is a campaign-record
figure: the shipped dataset carries the A/D endpoints (M148/M149) and the
derived delta (M150) but no dedicated row for the intermediate (flagged,
C29 convention). The metric definition was recovered verbatim from the
campaign's energy record and its independent verification:

> method: **"window-avg GPU0 power x wall / completion_tokens,
> 1M-context cells, 1 Hz telemetry"** — GPU power only, not total system
> power.

> **Sampling-label correction (C33).** The "1 Hz telemetry" above is quoted
> verbatim from the campaign record and is the sampler's *configured*
> interval. The Phase 6J recovery re-verification measured the *observed*
> median sampling gap in the retained DEC7 telemetry files at **1.825 s**
> (≈0.548 Hz): the sampler sleeps its 1.0 s interval and then pays ≈0.82 s
> of per-iteration subprocess overhead before the next sample. This does
> **not** change the J/token arithmetic below — the numerator multiplies
> window-average GPU0 power by the client-measured **wall** time, not by a
> sample count, so the sampling label never entered the formula. It does
> affect anyone recomputing window energy from sample counts: use the
> observed 1.825 s interval, not 1 s/sample (assuming 1 s/sample understates
> window energy by ≈1.825×). Window-average power itself is unbiased —
> sampling was near-uniform, and time-weighted means differ from sample
> means by +0.08–0.38%. See [`corrections.md`](corrections.md) C33.

- **Numerator:** window-average GPU0 power (1 Hz telemetry) × client
  wall time, over the FULL request window (prefill + decode).
- **Denominator:** `completion_tokens` — **generated tokens only** (not
  prompt, not processed).
- **Cells:** 9 per config (3 workloads × 3 reps) at 1M context; config B
  omitted (no 1M cells by design).
- **Scope:** GPU0 telemetry only; independently recomputed from frozen
  artifacts (exact match; "no inflated or fabricated figures found").

**Why the figures are large, and the critical caveat.** The order-of-
magnitude check that flagged this chain during integration is now
explained by the definition: at 1M context the request window is
**prefill-dominated** (config A ~88 s prefill vs 0.4–2.5 s decode;
config D ~53 s vs 0.3–2.1 s), while the denominator counts only the
few generated tokens. A representative cell — 547.8 W × 88.5 s =
48,480 J ÷ 199 completion tokens = 243.62 J/tok — shows the arithmetic:
a ~48 kJ prefill-dominated window divided by a ~200-token completion
yields hundreds of J/tok, not the ~1 J/tok a decode-rate reading would
suggest. The per-cell range is **62–360 J/tok** (generation-length
dependent). Consequently the campaign's own verification states the
−37.1% A→D delta **"primarily reflects D's faster 1M prefill … must
not be read as 'decode energy efficiency −37%'"**; decode-only energy
is not separately resolvable at 1 Hz.

**Guardrails for re-use.** (1) Quote the definition with any value —
the denominator (completion tokens) and window (prefill-dominated 1M
request) are the whole story. (2) Do not read the −37% as a decode-
efficiency improvement. (3) GPU-scope only; no whole-system figure.
(4) No conversion of these J/token values into watts in this repository
(the window/denominator chain does not support it). (5) The −37.1%
direction is arithmetic over the recorded values
((126.58 − 79.59)/126.58 = 37.1%) and stands as a recorded comparison
with the prefill caveat attached. See
[`corrections.md`](corrections.md) (energy-figure investigation —
resolved).

Valid identities, for readers who want to do their own arithmetic (all
require established scope + window + denominator before use):

```
average watts        = energy in joules / elapsed seconds
average watts        = joules per token × tokens per second
tokens/s per watt    = tokens per second / average watts
energy (kWh)         = average watts × hours / 1000
energy per 10⁶ tokens (kWh) = joules per token × 1,000,000 / 3,600,000
operating cost       = energy (kWh) × electricity rate
```

Keep workload timing windows consistent; distinguish generated tokens
from prompt tokens and total processed tokens (the three denominators
above differ by orders of magnitude on this platform's workloads).

## 5. Illustrative operating costs

**These rates are illustrative** ($0.10 / $0.15 / $0.20 / $0.30 per kWh) —
they are not the owner's actual utility rates, and no utility-account
information appears in this repository. **Every figure below is GPU-
telemetry scope**: it excludes CPU, board, storage, fans, and PSU
conversion losses (whole-system draw is not part of these figures; continuous
whole-system AC wall telemetry — 2026-10-27 → 2026-12-17 — is published in
the Whole-system AC wall-power category; see section 1). They are planning illustrations, not bills.

Basis: sampled GPU power band 535–572 W (single-GPU 1M decode runs,
section 2). Sustained-load scenarios assume the band persists for the
whole window — a deliberate worst-case-style illustration for GPU draw;
label it so when reusing.

| Scenario | Energy (band) | $0.10/kWh | $0.15/kWh | $0.20/kWh | $0.30/kWh |
|---|---|---|---|---|---|
| 1 hour sustained | 0.535–0.572 kWh | $0.054–0.057 | $0.080–0.086 | $0.107–0.114 | $0.161–0.172 |
| 8 h/day × 30-day month | 128.4–137.3 kWh | $12.84–13.73 | $19.26–20.59 | $25.68–27.46 | $38.52–41.18 |
| 24 h × 30-day month | 385.2–411.8 kWh | $38.52–41.18 | $57.78–61.78 | $77.04–82.37 | $115.56–123.55 |

Per-million-generated-tokens illustration (decode-dominated workload,
explicit assumptions: struct 1M decode rate 543 tok/s; sampled band
applies; generated tokens only — prompt/prefill energy excluded):

| Rate | Cost per 10⁶ generated tokens |
|---|---|
| $0.10/kWh | $0.027–0.029 |
| $0.15/kWh | $0.041–0.044 |
| $0.20/kWh | $0.055–0.059 |
| $0.30/kWh | $0.082–0.088 |

(10⁶ tokens ÷ 543 tok/s = 1,841.6 s; 535–572 W × 1,841.6 s =
985.3–1,053.4 kJ = 0.2737–0.2926 kWh. Prefill-inclusive requests,
prompt-token denominators, and whole-system scope all change these
numbers — state the denominator whenever you reuse them.)

**Do not** extrapolate the sustained band as typical monthly consumption
without the labeling above: the band is from heavy decode runs; idle and
mixed-load windows were not characterized in the campaign era.

## 6. Capacity-planning implications

Generic implications for readers planning similar hardware (no
site-specific electrical installation advice is given or implied;
qualified-electrician territory stays with qualified professionals):

- **PSU sizing**: size for the sustained load class, not burst — as
  generic guidance only (hardware-reference §8). This repository cannot
  supply the number: every figure here is per-card GPU telemetry and
  whole-system draw is not part of this repository's per-card figures
  (continuous whole-system AC wall telemetry — 2026-10-27 → 2026-12-17 — is
  published in the Whole-system AC wall-power category), so PSU headroom must come from your own whole-system
  measurement, not from these charts or the configured 600 W cap.
- **UPS planning**: runtime scales inversely with sustained draw; the
  platform's UPS-driven shutdown policy (battery-only, two-strike
  confirmation) is documented in
  [`../operations/backup-and-power.md`](../operations/backup-and-power.md).
  Size UPS load against your own measured **whole-system** sustained draw —
  never against nameplate sums, and never against the GPU-telemetry
  figures in this repository, which omit CPU, board, storage, fans, and
  PSU conversion losses.
- **Cooling**: sustained inference is hours-at-load; airflow and card
  spacing are capacity inputs (hardware-reference §8). Campaign-era
  telemetry showed temps ≤62 °C with no clock records — if you measure,
  capture clocks and temperatures during runs (the gap this repository
  documents is the lesson).
- **Long-running workloads**: the 24 h column above is the planning
  shape for always-on serving; the GPU-scope exclusion means whole-system
  cost is higher — measure your own wall draw before quoting totals.
- **Performance per dollar of electricity**: at the illustrative rates,
  the per-million-token energy cost (section 5) is small relative to
  hardware amortization for most self-hosting workloads; the engineering
  value of the energy chain is in comparing configurations at equal scope
  (the DEC7 A→C→D chain), not in absolute cost claims.

## 7. Evidence references

- [`data/evidence-index.csv`](data/evidence-index.csv):
  RC1-S07 (GPU telemetry record), RC1-S08 (driver/telemetry boundary),
  NGC campaign rows (DEC8 energy records).
- [`data/measurements.csv`](data/measurements.csv): power/
  energy measurement rows with scope labels and derivations.
- Chart: gpu-power (range plot; scope-labeled).
- [`corrections.md`](corrections.md): energy-figure investigation
  note.
- [`limitations.md`](limitations.md) §2.4 (no clock/throttle
  telemetry), §6.5 (power scope conventions).
# Case study 4 — Quantization, speculative decoding, and efficiency

## Executive summary

Four efficiency questions, answered with ABBA-designed comparisons where
repeats existed, negative results preserved, and every headline tied to
its workload:

1. **Calibrated NVFP4 expert scales beat the standard pack**: decode conv
   542→608 tok/s (**+12.2%**) via draft acceptance 69.9→75.6%; prefill
   unchanged. (Caveat: the standard pack's conversion provenance is
   unrecorded.)
2. **DQ8 (Q8_0 dense) is a decode loss, not a free upgrade**: −15.8% conv
   / −15.2% prose / −3.7% struct vs DQ6, prefill unchanged, +324 MiB
   load. Acceptance drops — a distribution-change signal, not a quality
   score.
3. **fp16 KV costs 8–10% decode / 5.4–5.9% prefill** vs int8, with an
   auto-sizing confound disclosed; int8 KV stays the production choice
   for the 1M-context budget (decision record 003).
4. **Speculative decoding is workload-conditional**: DFlash2 spec-8 (DEC5)
   reaches **3.42× plain on highly-draftable structured prompts**
   (acceptance 95.4%) but only 1.4–1.6× on conv/prose; at 1M context the
   struct gap over MTP widens overall (non-monotonic; dip at 500K) to **+73%**
   (545 vs 315 tok/s, DEC5). The negative companion (DEC4): **width 2
   collapses** −31…−53% per workload (study headline: −40%) via an engine
   auto-tuner trap — spec width is not monotonic.

Plus the campaign-era efficiency chain (DEC7): energy per completion
token 126.58 → 102.36 → 79.59 J/token across configurations A→C→D
(**−37.1%**, GPU-scope, **prefill-dominated** — the recovered metric
definition means it must NOT be read as decode energy efficiency; see
[`../power-and-efficiency.md`](../power-and-efficiency.md) §4 and
[`../corrections.md`](../corrections.md)), and the **MXFP8 rejection** —
figures from two distinct comparison contexts, never combined: mean-decode
**−24.1% vs NVFP4** (FC1 comparison) and 250K-conversational **−71.6%
RAM-expert collapse** (q4opt decision register), plus identity failures,
98.1% VRAM utilization, and coexistence-infeasibility at 128 GiB system
RAM.

The through-line: **the highest-performing setting on one workload is
often the wrong setting on another** — acceptance mechanics, draftability,
expert-cache behavior, and system-RAM coexistence all move differently
per workload class.

## Engineering question

Which quantization, KV-precision, and speculative-decoding settings
should the production lanes run, given (a) measured decode/prefill
deltas, (b) acceptance mechanics, (c) memory and coexistence constraints,
and (d) workload diversity (conversational / structured / prose)? Decision
criteria: per-workload deltas with ABBA repeats; memory footprint;
coexistence feasibility at 128 GiB; negative-result exposure.

## Motivation

The platform serves heterogeneous workloads on one model family:
conversational, structured (tool/output-shaped), and prose. Each axis
(quantization format, KV precision, speculative drafter/width) interacts
with draftability and expert-cache behavior differently per workload. The
campaign design question was therefore not "what is fastest" but "what is
fastest *per workload class*, with what failure modes, inside the memory
budgets that actually exist" — 32 GiB VRAM per card and 128 GiB system
RAM with a hard OS floor.

## Hardware and software environment

- Reference workstation: 2× RTX 5090 (32,607 MiB each); Threadripper PRO
  5955WX; **128 GiB DDR4** (the coexistence budget of decision record
  006); PCIe Gen4 x16, no NVLink; driver 620.70.06.
- Engine: basalt 0.6.2 @ `0b31983148` (DEC5 era); DEC7/DEC8 eras per
  case study 2.
- Model: Qwen4-35B-A3B family; packs: calibrated RadixArk NVFP4
  (`d8766aa8…`), standard NVFP4 (`40f7b2c0…`, provenance gap), DQ8
  (`48994d84…`); drafters: DFlash2 (external 395M), built-in MTP;
  KV: engine `--kv int8|fp16` (source checkpoint KV unquantized; engine
  quantizes at runtime; precision never explicitly logged — byte-signature
  identified).
- Full provenance: [`../hardware-and-software.md`](../hardware-and-software.md).

## Hypothesis / decision criteria

- Calibrated expert scales should raise draft acceptance (better-calibrated
  4-bit weights → more accepted draft tokens) → decode gains; the effect
  should show up in acceptance telemetry, and the acceptance-based
  prediction should roughly match the measured decode delta.
- DQ8 (more precise dense projections) should be neutral-to-positive; a
  decode loss would indicate the dense path is not the bottleneck (and
  would shift acceptance/draft mechanics).
- fp16 KV should cost bandwidth (2× KV bytes) on both prefill and decode,
  with the per-token decomposition exact (9,920 B quantized doubles;
  2,269 B invariant state constant).
- Speculative width should not be monotonic (auto-tuner interactions);
  acceptance should track draftability.
- A candidate format (MXFP8) is adoptable only if decode, identity
  behavior, VRAM, and 128 GiB coexistence all hold.

## Experimental design

- **ABBA×2 interleaving** for the calibration, DQ6/DQ8, and KV studies
  (2 passes per arm; mean±sd; representative-run labeling per C15).
- **Speculative comparison** on identical fixtures within directories
  (plain / MTP / DFlash2 spec-8; 2-pass means ± recorded sd; acceptance +
  draft-length telemetry per workload).
- **Depth ladder** for speculative configs (32K/250K/500K/1M; DFlash2 vs
  MTP controls).
- **DEC4 width/depth sweeps** (separate campaign, FlashNext model —
  labeled, never spliced with DEC5): spec width 2/4/6/8; MTP depth 4/6/8.
- **DEC8 MXFP8 evaluation**: decode comparisons, identity checks, VRAM
  utilization, and the 128 GiB coexistence math (peak-demand sum vs
  MemAvailable floor).
- **Energy chain** (DEC7/DEC8): per-configuration energy/token figures,
  GPU-scope, with the recovered metric definition documented
  in [`../corrections.md`](../corrections.md).

## Baselines

Each comparison carries its own baseline, labeled per figure:
calibration study baseline = standard pack arm; DQ8 baseline = DQ6 arm;
KV baseline = int8 arm; speculative baselines = plain (short context) and
MTP (at depth); MXFP8 baselines = NVFP4 (FC1 comparison context) and the
q4opt register's 250K conversational comparison. **Baselines from
different comparison contexts are never combined into one delta.**

## Results

### Quantization (DEC5, ABBA×2)

| Comparison | Conv | Struct | Prose | Prefill | Memory |
|---|---|---|---|---|---|
| Calibrated vs standard NVFP4 | 542→608 (**+12.2%**) | +0.9% | +2.5% | unchanged | same load class |
| DQ6 → DQ8 | 608→512/513 (**−15.8%**) | −3.7% | −15.2% | unchanged | +324 MiB (19.4→19.7 GiB) |
| KV int8 → fp16 | 608→551 (−9.4%) | −7.9% | −9.9% (450–451) | −5.4…−5.9% | per-slot 128.9% of int8 (+28.9%); per-token ratio 1.814 |

- Calibration mechanism: acceptance conv 69.9→75.6%, draft length
  1.96→2.28; expected accepted tokens/step = 1 + draft_len × accept →
  2.37→2.72 = **+14.8% predicted vs +12.2% measured** — a post-hoc
  consistency check (DERIVED, not pre-registered).
- DQ8 acceptance drops (conv 75.6→68.8) — distribution-change signal;
  DQ8 conv generated-length instability between passes (1084/1005)
  disclosed.
- KV fp16: acceptance drops (75.6→72.7); **confound** — fp16 runs'
  engine auto-sizing also shifted the RAM expert complement
  (14.92→17.31 GiB) and lending policy (85%/84%→90%/99%), so decode/
  prefill deltas conflate KV bandwidth with cache placement.
- KV accounting: per-slot fp16 = 128.9% of int8 at 262,144 context
  (percent-of-baseline phrasing; +28.9% increase); per-token totals exact:
  12,189 vs 22,109 B/token, ratio 1.814 = (2×9,920 + 2,269)/(9,920 +
  2,269). See [`../corrections.md`](../corrections.md) C22.

Evidence: RC1-R25, RC1-R26, RC1-R27, RC1-R24.

### Speculative decoding (DEC5 short context; DEC4 sweeps)

| Config | Conv | Struct | Prose | Acceptance (conv/struct/prose) |
|---|---|---|---|---|
| plain (no spec) | 337 ±10 | 338 ±2 | 336 ±11 | — |
| MTP (built-in) | 508 ±19 | 684 ±4 | 477 ±19 | 68.2 / 75.3 / 63.4% |
| DFlash2 spec-8 | 524 ±27 | **1,155 ±14** | 474 ±20 | 69.3 / **95.4** / 64.6% |

- Struct: **3.42× plain** (1,155/338 = 3.417, DERIVED). Workload-
  conditional range across pairings: 1.41× (prose/plain) to 3.42×
  (struct/plain). "Struct" fixtures are highly draftable — the 3.4× is a
  ceiling on draftable workloads, not a general decode rate.
- At depth (DFlash2 vs MTP, single GPU): struct gap widens overall but
  non-monotonically — +62% at 32K (1,124 vs 694), +67% at 250K (1,080 vs
  647), +65% at 500K, **+73% at 1M (545 vs 315)**; DFlash2 struct
  acceptance 94.0–95.2% at all depths vs MTP 70.9–78.1%.
- **Width-2 collapse (DEC4, FlashNext campaign):** 245.7/235.9/225.9 tok/s
  at `--spec 2` vs ~398/507/329 at width 8 — **−40%**. Mechanism recorded
  verbatim in the run's engine log: auto-tuner chose a GDN-mixer split at
  T=2 windows, shrinking the expert cache 9512→9206 slots and staging
  168 MiB of GDN state to the peer per request (~12.5 ms/window). Width 4
  best conv/prose (406–410); width 8 best struct (506–508).
- DEC4 MTP depth sweep (spec 8): depth 4 best conv / worst struct; depth 8
  best struct / worst conv; deltas ±5% (cold probe, not steady-state).

Evidence: RC1-R13/R14/R15, RC1-R05..R09, RC1-R12, RC1-R32/R33.

### MXFP8 rejection (DEC8; two comparison contexts, never combined)

Two performance figures come from **distinct comparison contexts and are
never combined into one delta**:

- **Mean-decode −24.1% vs NVFP4** (FC1, v0.7.2, 2026-12-11): ladder
  means over 18 cells — NVFP4 arm 632.7 vs MXFP8 arm 480.0 tok/s;
  worst cell 250k/conv −50.1%. Arms differ in slot count and expert
  placement (NVFP4 4 slots; MXFP8 2 slots experts-to-RAM); windows were
  unequal (45.7 vs 15.6 min, owner directive), widening MXFP8 statistics.
- **250K-conversational −71.6% RAM-expert collapse** (q4opt W2, v0.7.3,
  2026-12-12): D vs C — short −25.7%, 128k −32.2%, 250k −71.6% (C 578.0
  vs D 164.3 tok/s conv). This is a different engine/slot/window from
  FC1's −50.1% worst cell.

The full rejection bundle (FC1): prefill −35.5% mean; TTFT +30–88%;
concurrency −37…−57% (32k/n4 −70% with a slot caveat); useful/h −7.9%;
1M decode −21…−36%; RSS +70.7%; MemAvailable floor 18.2 GiB (3.2 GiB
margin); VRAM 98.1% (31.39 GiB max of 32 GiB — 33.2 GB experts force
PCIe/RAM streaming); **identity fails at ALL sizes (2/4/8)** — output
non-reproducibility recorded alongside the long-context collapse.

**Coexistence-infeasible at 128 GiB** (decision record 006): the
E-phase partial-load peak demand was 114.6 GiB against a 13.4 GiB
MemAvailable floor (full-load soak deferred before full load — a
conservative lower bound); the FC1 B-alone + FlashNext estimate was
≈147 GiB peak vs ≈117 GiB available. 256 GiB was projected to resolve
it (theoretical projection, not measured).

**Honest counterweights (recorded, not hidden).** MXFP8's one measured
win: −10.4% energy per useful task (0.1576 vs 0.1759 Wh). A small-n
tool-class quality gain (+6.4 pp: 0.990 n=204 vs 0.926 n=660, CIs
disjoint but small-n; overall +1.72 pp marginal, CIs overlap) and an
upstream KLD −45% (0.0390 vs 0.0711) that the task fixtures did not
discriminate. The campaign's framing: MXFP8 is "a fidelity option for
quality-critical single-request work where RAM/VRAM headroom exists" —
not a fit for this platform's workload mix at 128 GiB.

Evidence: NGC-001, NGC-002, NGC-003, NGC-004, NGC-005, NGC-006. The
per-figure comparison-context labels are mandatory wherever these
numbers appear.

### Energy chain (DEC7/DEC8; GPU-scope)

Two energy families exist; they are **never combined** (different
metric families, campaigns, and scopes — both GPU-scope):

- **DEC8 (nextgen campaign) — Wh-per-task records, defined metric.**
  q4opt Wh per successful task: A 0.188 / B 0.218 / **C 0.179 (best)** /
  D 0.235 / CAND 0.233 (GPU1 busy power × wall; corrected 2026-12-12 to
  Wh ÷ successful-task counts). FC1 net Wh per useful task: NVFP4 0.1759
  vs MXFP8 0.1576 (MXFP8's one measured win, −10.4%). FC2 FlashNext
  single vs dual: 0.370 vs 0.359 Wh/task (−3%, ≈energy-neutral). The
  q4opt KV subtest's power figures are not comparable (workload mix
  differs) and are excluded.
- **DEC7 (v0.7.1 comparison campaign) — J/token chain, definition
  recovered.** Configurations A→C→D per that campaign's records:
  126.58 → 102.36 → 79.59 J/token (**−37.1%** chain), GPU-level scope.
  The recovered metric definition: "window-avg GPU0 power × wall /
  completion_tokens, 1M-context cells, 1 Hz telemetry" — denominator =
  generated tokens, window = the full prefill-dominated 1M request. The
  chain is GPU-scope energy per token by construction (GPU0 telemetry ×
  client wall time); whole-system wall power — AC input at the wall,
  inclusive of both GPUs, CPU, platform, cooling, and PSU conversion
  losses — is a separate boundary: that telemetry was recorded
  continuously from 2026-10-27 through 2026-12-17; benchmark harnesses did
  not natively log wall telemetry, so wall correlation is retrospective
  (Whole-system AC wall-power category).
  (C33: the "1 Hz" in that definition is the sampler's *configured*
  interval; the *observed* median gap in the retained DEC7 telemetry is
  1.825 s. The formula uses client-measured wall time, so the label never
  entered the arithmetic — but recomputing window energy from sample
  counts must use 1.825 s, not 1 s/sample. See
  [`../corrections.md`](../corrections.md) C33.)

**Why the DEC7 chain is large, and its caveat.** An order-of-magnitude
check initially flagged 79.6–126.6 against naive readings (~0.88–2.66
J/tok decode-scope; ~0.05 J/tok prefill-scope). The recovered definition
explains it: at 1M the request window is prefill-dominated (config A
~88 s prefill vs 0.4–2.5 s decode), so a ~48 kJ window divided by a
~200-token completion yields hundreds of J/tok (per-cell range 62–360;
a representative cell is 547.8 W × 88.5 s = 48,480 J ÷ 199 completion
tokens = 243.62 J/tok). The campaign's own verification states the
−37.1% delta "primarily reflects D's faster 1M prefill … must not be
read as 'decode energy efficiency −37%'". Full treatment (both
families, with definitions): [`../power-and-efficiency.md`](../power-and-efficiency.md) §4.

Charts: [`../charts/quantization.svg`](../charts/quantization.svg),
[`../charts/spec-decode-short.svg`](../charts/spec-decode-short.svg),
[`../charts/workload-context.svg`](../charts/workload-context.svg),
[`../charts/spec-width.svg`](../charts/spec-width.svg).

## Interpretation

- **Acceptance is the mechanism, not a side effect.** The calibrated-pack
  gain (+12.2%) is explained by acceptance mechanics (69.9→75.6% × draft
  length); the post-hoc prediction (+14.8%) brackets the measurement. The
  DQ8/KV acceptance drops are distribution-change signals — they say the
  token distribution moved, not that quality moved (quality was not
  measured at n=1 separation).
- **Dense-projection precision is not the bottleneck.** DQ8's −15.8% conv
  (representative one-pass 608→512; the dataset mean 512.5 gives −15.7%)
  decode with unchanged prefill and +324 MiB shows the extra dense
  precision bought nothing on this workload class and cost draft
  mechanics — a clean negative result for "more precision = better".
- **KV precision is a capacity-vs-bandwidth trade.** int8 KV keeps 1M
  context feasible (case study 3) and wins 8–10% decode; fp16 KV's byte
  math is exact (1.814 ratio), but its measured cost carries an
  auto-sizing confound — the honest statement is "fp16 KV cost the
  measured deltas, conflated with cache-placement shifts".
- **Speculative decoding pays where drafts land.** 95.4% struct acceptance
  vs 64.6% prose explains the 3.42×/1.4× spread. The width-2 collapse
  proves the auto-tuner can pick a pathological layout — width tuning
  needs workload-class awareness and expert-cache side-effect monitoring.
- **Coexistence is a hard constraint, not a footnote.** MXFP8's
  114.6 GiB peak demand vs a 13.4 GiB floor killed the format on a
  128 GiB host regardless of its other numbers; the planning method
  (sum peaks → subtract floor → compare) is decision record 006's
  institutionalized lesson.

## Competing explanations

- *"Calibrated packs are universally faster."* The measured gains are
  conv-focused (+12.2%); struct +0.9% (+10 tok/s) and prose +2.5%
  (+12 tok/s) are small in relative terms but sit 5–10× the study's
  ±1–2 tok/s ABBA repeat band — outside it, not within. The pack change
  moved
  acceptance mechanics, not every workload equally.
- *"DQ8's loss is a quality win in disguise."* No quality measurement
  exists at n=1 separation (F7: variants not separated); acceptance drops
  are distribution signals. Do not read the speed loss as quality gain or
  vice versa.
- *"fp16 KV costs exactly the byte ratio."* The per-token math is exact
  (1.814), but the measured decode/prefill deltas carry the auto-sizing
  confound; the bandwidth explanation is plausible, not isolated.
- *"3.42× means speculative decoding is worth 3× everywhere."* It is a
  workload-conditional ceiling on highly-draftable structured prompts;
  conv/prose gains are 1.4–1.6×, and acceptance instrumentation is
  engine-reported, not externally validated.
- *"MXFP8's −24.1% is the whole story."* The format was rejected on a
  bundle: two distinct-context performance figures, identity failures,
  98.1% VRAM, and infeasible coexistence. Quoting one figure without the
  others misrepresents the decision.

## Limitations

- ABBA repeats = 2 passes/arm (mean±sd of 2); no confidence intervals
  beyond ±sd; most long-context runs single-pass (LIMITATIONS §5.1).
- The calibration study's "standard" arm has unrecorded conversion
  provenance (hash pinned by audit recomputation only) — the comparison
  is real, the baseline's route is unknown.
- Accuracy separation between quantization variants was NOT established
  (n=1/cell, exploratory); the flash-next accuracy column is
  triple-confounded and invalid for quantization claims.
- KV precision identity rests on byte signatures (never explicitly
  logged).
- DEC4 width/depth figures are a different campaign (model, engine,
  drafter, topology) — labeled, never spliced.
- MXFP8 figures come from distinct comparison contexts; combining them
  into one delta is prohibited.
- Energy figures are GPU-scope with the recovered metric definition
  (above); the 0.359/0.370 Wh figures are DEC8 campaign records.
- Speculative acceptance telemetry is engine-reported; draft sampling
  temperature alternates 0.6/0 per test (recorded), which affects
  reproduction spread (e.g. conv acceptance 67.2 vs 69.1 between the two
  1M directories).

## Operational consequences

- Production runs **calibrated NVFP4 + int8 KV + DFlash2 width 8**
  (decision records 003/004), with acceptance rates and the width-2
  negative result published next to any throughput figure.
- Draftable-workload serving (structured outputs, tool schemas) is where
  speculative decoding pays; size expectations per workload class, not
  per engine feature.
- Dense-projection precision upgrades (DQ8-class) are not free: measure
  decode deltas and acceptance shifts before adoption.
- Any candidate format must pass the **coexistence math** (decision
  record 006) on the actual RAM budget — 128 GiB with an explicit OS
  floor — before throughput numbers matter.
- Energy-per-token comparisons require consistent scope (GPU vs wall)
  and a documented metric definition; the recovered definition ships
  publicly rather than being smoothed over.

## Decision

Ship calibrated NVFP4 experts + Q6_K dense + int8 KV + DFlash2 spec-8 on
the production lanes; reject DQ8 (decode loss), fp16 KV (bandwidth cost +
confound), MXFP8 (performance + identity + capacity bundle), and
speculative width 2 (collapse); treat width 8 as the struct-optimal and
width 4 as the conv/prose-optimal tradeoff point per DEC4 evidence, with
production choosing width 8 (decision record 004) and publishing the
negative result alongside.

## Conditions that would justify retesting

- A newer engine era (the DEC5 evidence is 0.6.2-era; DEC7/DEC8 changed
  engine builds and packs).
- A quality/accuracy study with paired statistics at adequate n (the
  current accuracy evidence cannot separate variants).
- Larger ABBA repeat counts (2 passes/arm supports mean±sd, little more).
- Whole-system energy analysis to turn GPU-scope energy figures into
  system-level efficiency claims — wall-power telemetry (whole-system
  AC input, a boundary distinct from the GPU-scoped telemetry above) was
  recorded continuously from 2026-10-27 through 2026-12-17; benchmark
  harnesses did not natively log wall telemetry, so wall correlation is
  retrospective (Whole-system AC wall-power category); whole-system results
  must distinguish gross
  consumption from incremental consumption above idle.
- A coexistence budget change (256 GiB-class host) re-opening MXFP8-class
  formats — the capacity rejection would need re-derivation, and the
  performance/identity figures re-measured in a single comparison
  context.
- Decode-only energy resolution at 1 Hz (the recovered J/token
  definition remains prefill-dominated; decode-only energy is not
  separately resolvable at 1 Hz — power-and-efficiency.md §4).

## Direct evidence references

- [`../data/evidence-index.csv`](../data/evidence-index.csv):
  RC1-R13/R14/R15, RC1-R24/R25/R26/R27, RC1-R32/R33, RC1-R05..R12,
  NGC campaign rows (MXFP8, energy chain, FlashNext dual).
- [`../data/measurements.csv`](../data/measurements.csv):
  metric-level rows for every figure above.
- Decision records
  [003](../../decision-records/003-kv-int8-for-1m-context.md),
  [004](../../decision-records/004-speculative-decoder-selection.md),
  [006](../../decision-records/006-128gb-coexistence-budget.md).
- [`../negative-results.md`](../negative-results.md) §1 (width-2 collapse),
  §3 (quantization/capacity rejections).
- [`../power-and-efficiency.md`](../power-and-efficiency.md) (energy
  chain, scope discipline, cost examples).
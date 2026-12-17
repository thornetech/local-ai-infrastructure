# Case study 2 — Production reliability versus peak throughput

## Executive summary

The next-generation campaign (2026-12-08→13) measured candidate engine
builds and model packs against the conservative production configuration
(config A: engine v0.7.1 + the RadixArk NVFP4 pack). The candidates were
faster on nearly every measured axis. The fastest configuration to reach
the tool-reliability gate — candidate **C** (engine v0.7.3 + the engine
author's public NVFP4 pack) — measured **3,089.2 useful tasks/hour
(+10% vs A)**, 128K conversational decode **+45.3%**, prefill
**+55–60% (campaign record)**, 1M TTFT **70.2 → 42.6 s**, and the best energy per
successful task (0.179 Wh) — and then **failed the production
tool-reliability gate: 0.833 (190/228 tool tasks) against a ≥0.95
threshold**, with deterministic "no tools available" refusals. A second
disqualifier: the v0.7.3-era 1M-structured collapse (24.1 vs 137.6
tok/s).

**Decision: the fastest candidate was rejected. Production kept engine
v0.7.1 with the then-current packs on both lanes, and acceptance was
re-verified 14/14 — twice.** The central engineering lesson: raw token
throughput is not useful completed work. A serving configuration that
refuses or derails on tool results is not "faster" for a tool-using
agent workload — it is broken for the actual workload.

The decision went against the biggest measured advantage in the evidence
base, and the evidence for the rejection ships alongside the evidence for
the speed.

## Engineering question

Adopt the fastest measured configuration into production, or retain the
conservative build? What governs the decision — tokens per second, useful
tasks per hour, reliability acceptance, energy, or a precedence among
them?

## Motivation

Production consumers on this platform are **tool-using agents**: serving
configurations are called through tool-result handling loops where a
refusal ("no tools available") or a derailed tool call corrupts the
completed work, no matter how fast the tokens arrived. The q4opt campaign
had just measured real advantages for the newer engine + pack candidate C
(+10% useful tasks/hour; the best energy per successful task, 0.179 Wh),
so the decision could not be made on intuition; it needed a gate, a
measured score, and a documented disposition. (The earlier DEC7 campaign
had measured a −37.1% energy-per-token chain across its own A→C→D
configs — a prefill-dominated figure that is not a decode-efficiency
claim; see [`../power-and-efficiency.md`](../power-and-efficiency.md) §4.)
The DEC7 upgrade campaign had already established the pattern: a version
regression (0.7.0) was caught by acceptance testing before production
adoption, and the conservative configuration was retained with
re-verified acceptance.

## Hardware and software environment

- Reference workstation (unchanged across the campaign): 2× RTX 5090
  (PCIe Gen4 x16, no NVLink); Threadripper PRO 5955WX; 128 GiB DDR4;
  dedicated NVMe storage; driver 620.70.06.
- Engine versions under test: basalt v0.7.1 (production baseline),
  v0.7.2 / v0.7.3 (candidates); the earlier DEC7 campaign covered
  0.6.2-dev / 0.7.0 / 0.7.1 version comparisons and the 0.6.2-dev→0.7.1
  upgrade acceptance records.
- Model packs (DEC8 q4opt, campaign-local labels): A = v0.7.1 + RadixArk
  NVFP4 (production baseline); B = v0.7.3 + RadixArk NVFP4 (engine-only
  delta); C = v0.7.3 + the engine author's public NVFP4 pack (the
  recommended winner, later production-disqualified); D = v0.7.3 + the
  engine author's MXFP8 pack (rejected on performance + identity +
  capacity — case study 4); CAND = v0.7.3 + an updated RadixArk
  conversion (rejected). DEC7's own A/C/D letters are a different scheme
  (corrections C26).
- Production topology: independent serving lanes, one full-model server
  per GPU (decision record 001); the campaign did not change production
  topology.
- Full provenance: [`../hardware-and-software.md`](../hardware-and-software.md);
  campaign rows CMP7-nnn / NGC-nnn in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).

## Hypothesis / decision criteria

Hypothesis (from the campaign design): newer engine builds and the newer
pack will measure faster on decode, prefill, TTFT, and energy-per-token.
Decision criteria, in the precedence the production owner set:

1. **Tool-reliability acceptance gate (hard):** ≥ 0.95 on the
   tool-reliability acceptance suite. A candidate failing the gate is not
   adoptable regardless of speed.
2. Useful completed work: useful tasks/hour (completed, correct work
   including tool-use outcomes) — not raw tokens/second.
3. Throughput/latency improvements (decode, prefill, TTFT) as secondary.
4. Energy-per-token as a supporting axis (GPU-scope figures only).
5. Rollback cost: pre-change snapshots + acceptance re-verification must
   be cheap (they were).

## Experimental design

- **Version comparison (DEC7):** engine 0.6.2-dev / 0.7.0 / 0.7.1 on the
  production workloads; acceptance records per lane (upgrade campaign:
  14/14 acceptance documented for the 0.7.1 promotion; the 0.7.0
  regression was caught before production adoption).
- **Candidate comparison (DEC8 q4opt):** five configurations (A production
  baseline, B engine-only delta, C pack+engine candidate, D MXFP8 format
  candidate, CAND updated conversion) across a decode ladder (short..250k
  × conv), TTFT ladder, prefill, 1M probes (n=1, variance-flagged), a
  900 s useful-tasks stream (conc 4, seed 20261208), Wh-per-task energy
  records, and identity checks — with independent validator re-derivation
  (80/80 checks per config for W1/W2; 19/19 matched-stream; counts with
  NGC-012).
- **Gate:** the tool-reliability acceptance suite (threshold ≥ 0.95)
  applied to candidates that reached it; C's gate run recorded
  deterministic "no tools available" refusals on tool-result prompts.
- **Production interaction:** production was restored to A after the
  rejection and re-verified **14/14 acceptance, twice** (rollback
  artifacts and re-verification were cheap by design).
- **Scope discipline:** the 1.93× two-instance figure and the dual-GPU
  expert-split figures belong to earlier eras/campaigns and are NOT part
  of this decision; DEC8 dual figures exist only for the FlashNext model
  family (case study 1, later-era section).

## Baselines

Baseline A = the conservative production stack: engine v0.7.1 with the
then-current RadixArk NVFP4 pack (the production-lane configuration).
Every candidate figure is reported against A (and, where recorded,
against each other — the engine-only delta (B vs A) and the pack delta
(C vs B) are decomposed separately so the gain's source is visible).

## Results

### The DEC7 v0.7.1-comparison campaign (context: the pattern was set here)

Campaign-local config labels (DEC7's own letters — **not** the DEC8 q4opt
letters; see [`../corrections.md`](../corrections.md) C26):

| Config | Engine | Pack | Slots |
|---|---|---|---|
| A | 0.6.2-dev @ `0b31983148e9` | RadixArk NVFP4 (`d8766aa8`) | 2 |
| B | v0.7.0 @ `bf55f01d0fca` | RadixArk NVFP4 | 2 |
| C | v0.7.1 @ `7f065b409ba3` | RadixArk NVFP4 | 2 |
| D | v0.7.1 @ `7f065b409ba3` | official engine-author pack (`82d6bdee`) | 2 |
| A8/C8/D8 | as A/C/D | as A/C/D | 8 |

Baseline caveat (verbatim): A is 0.6.2-DEV (+618 commits over v0.6.2),
not the exact "main before 0.7.0" point — comparisons are
baseline-conditional.

- **v0.7.0 (B) decode regression confirmed:** conv/short −10.1%,
  conv/32K **−29.6%**, conv/250K −17.3% vs A; acceptance 61–68% vs A
  69–82% (documented ranges; the CSV medians span wider — B 61–72%,
  A 68–82%; see corrections C28). The regression is **decode-only**: B's
  prefill at 32K was +33% *faster* (23,710 vs 17,860 tok/s). Matches the
  upstream 0.7.0 known issue (claimed a few %–12%; observed up to ~30%
  at 32K on this baseline). v0.7.1 (C) recovers it (≈A ±5%).
- **v0.7.0 long-prompt tail-loss defect:** FAIL at 2048/4096/8192/16384/
  32768; PASS at 512/1024 (upstream ~2K tail-loss signature). The hc8
  pack IS affected via the row-scale overwrite path. Forensics preserved
  (bug intro `8d0062afc`; fix `97c10413` in v0.7.0..v0.7.1; A predates
  intro). B's long-context outputs were marked UNSUITABLE for
  useful-work comparisons; B performance rates remained reportable.
- **v0.7.1 post-1M-context TTFT-tail anomaly (open, mechanism probed):**
  a 1M-context request leaves a **+5.5 s TTFT tail** on the *next*
  short request (probe median +5.55 s, reproducible both rounds); a
  250K request triggers nothing (−0.01/−0.05 s). It is 1M-context-
  specific post-request admission/cleanup latency on 0.7.1; throughput
  is unaffected (a latency tail, not a rate regression). Carried as an
  accepted, monitored cost. **No fix claim exists.**
- **1M TTFT chain (A→C→D):** 88.2 → 69.2 → 53.5 s (**−39% combined**;
  CSV medians 88.237 / 69.22 / 53.468) — engine-era gain (A→C) plus
  pack gain (C→D).
- **Energy-per-token chain (A→C→D):** 126.58 → 102.36 → 79.59 J/token
  (**−37.1%**). Definition recovered from the campaign records:
  "window-avg GPU0 power x wall / completion_tokens, 1M-context cells,
  1 Hz telemetry" — GPU-level only; denominator = generated tokens;
  window = the full prefill-dominated 1M request. **The −37.1% primarily
  reflects D's faster 1M prefill and must NOT be read as decode energy
  efficiency** (campaign verification, verbatim). Full treatment:
  [`../power-and-efficiency.md`](../power-and-efficiency.md) §4.
  (C33: the "1 Hz" in that definition is the sampler's *configured*
  interval; the *observed* median sampling gap in the retained DEC7
  telemetry is 1.825 s. The formula multiplies window-average power by
  client-measured wall time, so the label never entered the arithmetic;
  recomputing window energy from sample counts must use 1.825 s, not
  1 s/sample. See [`../corrections.md`](../corrections.md) C33.)
- **D vs C (official pack fastest in DEC7):** decode +4–17% vs C;
  struct/32K +39.3% (acceptance 100%, draft length 5.9); prefill +30–57%
  vs C. D was a bench configuration — no production adoption decision
  was recorded on D in DEC7.
- **Upgrade acceptance:** Phase C (research lane, config C, 4 slots):
  **14/14 PASS, verdict ACCEPT, 2026-12-08** (14 checks: health; models;
  identity/GPU placement; slots; inference; reasoning differentiation;
  tools incl. coding/research isolated fixtures 3/3; vision 6/6;
  four-slot behavior; continuity/independence; client compatibility;
  perf sanity decode 549.1 t/s ≥ 530 threshold; +2 more). Phase B
  (2026-12-07): 13 checks ALL PASS with one caveat (official-pack
  tool-result follow-up ignores the result — pack-specific). Production
  probe 685.9 t/s = 99.5% of the D baseline 689.5.
- **Validator/cell counts (DEC7):** 45/45 throughput grid for EACH of
  A, C, D (3 reps × 3 workloads × 5 contexts, zero request errors,
  pass-2 bias ≤0.6%); 27/27 for B (500K/1M skipped by design); 24/24
  offered concurrency per config; C8/D8 24/24 active 8-slot; A8 21/24
  (interrupted attempt, documented, not rerun); retrieval 3/3 per config;
  burst 16/16; image 6/6. Independent re-derivation recomputed
  energy/throughput/concurrency medians and correctness verdicts from
  frozen artifacts — all match; "no inflated or fabricated figures
  found."
- **8-slot active concurrency (D8):** short n=1 → n=8 aggregate 383.0 →
  1,305.75 tok/s (**3.4×**), TTFT 0.404 → 0.842 s; 32K/64K aggregate
  flat across slots. 8-slot variants measure ACTIVE slots (2-slot
  configs measure OFFERED concurrency, levels beyond 2 queue). VRAM:
  documented claim "28.5–30.6 GiB"; telemetry CSV exact peaks 28,894–
  30,554 MiB = 28.2–29.8 GiB (corrections C27).

Evidence: CMP7-001 … CMP7-016.

### Candidate measurements (DEC8 q4opt — verified against campaign records)

| Axis | A (production: v0.7.1 + RadixArk NVFP4) | C (v0.7.3 + official NVFP4) | Delta |
|---|---|---|---|
| 128k conv decode | 451.5 tok/s | 656.2 tok/s | **+45.3%** |
| 250k conv decode | 463.5 tok/s | 578.0 tok/s | +24.7% |
| 32k conv decode | 549.2 tok/s | 677.9 tok/s | +23.4% |
| short conv decode | 622.6 tok/s | 713.7 tok/s | +14.6% |
| Prefill (≥8k, conv) | 13.4k–21.6k tok/s | 18.5k–33.5k tok/s | **+55–60% (campaign record)** |
| TTFT 128k / 250k (conv) | 6.173 / 12.731 s | 3.914 / 7.778 s | **−36.6% / −38.9%** |
| 1M conv decode (n=1) | 250.0 tok/s | 511.5 tok/s | +105% (n=1, variance-flagged) |
| 1M TTFT | 70.2 s | 42.6 s (best of set) | — |
| Stream useful tasks/hour | 2,810.0 | **3,089.2** | **+10%** (+31% vs B 2,363.0) |
| Energy per successful task (GPU-scope) | 0.188 Wh | **0.179 Wh (best of set)** | — |
| Pack footprint | 46.2 GB | 34.4 GB | −25.6% |
| Tool-reliability gate | production acceptance records (14/14) | **0.833 < 0.95 — FAILED** | 190/228 tool tasks |

The +55–60% prefill delta is the campaign record's per-depth pairing; the
shipped range endpoints (13.4k–21.6k vs 18.5k–33.5k tok/s) pair at +38–55%
(low-vs-low / high-vs-high) — range-vs-range has no single ratio, and the
recorded figure is not recomputable from the shipped ranges alone.

Gain decomposition (conv decode): the engine-only delta (B vs A) was
depth-dependent — 128k +28.4%, 64k +12.5%, 8k +7.2%, short +1.6%,
32k −1.5%, 250k +2.1% — while the pack delta (C vs B) carried the
long-context gains (32k +25.3%, 250k +22.2%, 8k +18.7%, 128k +13.2%,
short +12.8%). Percentages are campaign-record figures; recomputation
from the staged median rows can differ in the last digit (the A-arm 32k
denominator 549.2 tok/s is a campaign-record value, cf. M125's recorded
baseline). Neither component alone reproduces C's full profile.

Known recorded tradeoff: C regressed short-prompt TTFT (+0.55 s:
0.67→1.23 s), which dropped the short/n1 concurrency aggregate −29%
(batch n4 +44%) — recorded in the campaign, not hidden.

The DEC8 energy figures are **GPU-scope Wh-per-task records** with a
defined metric (see [`../power-and-efficiency.md`](../power-and-efficiency.md)).
The DEC7 J/token chain (126.58 → 102.36 → 79.59, −37.1%) belongs to the
earlier v0.7.1-comparison campaign and is reported separately below —
the two energy families are never combined. Evidence: NGC-008, NGC-013.

### Gate outcome

The Phase-1 production gate (2026-12-13) applied the tool-reliability
acceptance suite to candidate C: **190/228 tool tasks = 0.833** against
the **≥0.95** threshold — below the gate and below the 0.926 tool-class
hold-band floor (C's own in-window bench tool class, ~15/204 failures
recorded in the W2 stream): a decisive FAIL, not a HOLD. Overall
**798/855 = 0.9333** is also below the ≥0.95 task-accuracy gate, but the
0.926 hold-band floor is a tool-class criterion and does not apply to the
overall score (0.9333 > 0.926).
The 0.926 floor value corresponds to candidate C's recorded in-window
W2 bench tool-class score (NGC-008, ~15/204 failures); the Phase-1 gate
suite is a different composition (228 tool tasks, NGC-009), so the
in-window 0.926 and the gate 0.833 are not directly comparable — the
gate verdict rests on 0.833 against the ≥0.95 threshold alone. See the
hold-band definition in [`hardware-and-software.md`](../hardware-and-software.md).
The 38 failures
were **deterministic**: all from task templates `tool01` + `tool12`,
recurring across every fixture cycle, with identical refusal text
("I don't have any tools available in this conversation…"). Not a
latency/timeout artifact: failure latency median 473.3 s ≈ pass
477.2 s; failures generated 46 tokens.

A second disqualifier: the **1M-struct collapse on v0.7.3** — production
confirmation 24.1 tok/s median over 3 reps vs 137.6 for the v0.7.1
baseline; the campaign ladder (n=1, variance-flagged) showed it across
all v0.7.3 configs (B 23.2 / C 21.7 / D 21.7 vs A 137.6 — ladder-probe
figures are retained campaign records; the B-arm 1M value is a
campaign-record citation, not a published measurement row) — a known
v0.7.3-era regression surface for structural workloads at 1M context.

Candidate D (MXFP8) was rejected at the bench stage on performance +
identity + capacity grounds (case study 4) — it never reached the
production gate. The headline concerns C, the fastest configuration
that reached the gate. Evidence: NGC-009, NGC-010.

### Production outcome

Production retained the **v0.7.1 stack on both GPUs** (one lane unchanged;
the other restored + minimal-acceptance verified). Production was
restored after the candidate evaluation and **acceptance re-verified
14/14 — twice** (the post-stream acceptance of 2026-12-12 and the
Phase-1 re-run of 2026-12-13; these DEC8 records are distinct from the
DEC7 upgrade-acceptance records above). The campaign was closed
2026-12-12 and finalized 2026-12-13 with "no further benchmarking
authorized or performed"; rollback artifacts and re-verification were
cheap by design. Evidence: NGC-011.

Charts: [`../charts/engine-version.svg`](../charts/engine-version.svg),
[`../charts/production-gate.svg`](../charts/production-gate.svg) (campaign
figures; comparison-context labels travel with each number).

## Interpretation

- **Raw token throughput ≠ useful completed work.** A configuration can
  win every tokens-per-second axis and still deliver less useful work if
  it refuses tool results. The useful-tasks/hour metric (completed,
  correct work including tool-use outcomes) is the production-relevant
  quantity; the gate operationalizes it.
- **The gate did its job in both directions.** It caught the 0.7.0
  regression before production adoption (DEC7 era), and it caught the
  fastest DEC8 candidate at 0.833. A gate that only ever passes is
  theater; this one rejected the biggest measured advantage in the
  evidence base.
- **The rejection was workload-class-specific, not anti-progress.** The
  campaign documented that C's failure mode was tool-result handling;
  the per-lane mix alternative (candidate on one lane, conservative on
  the other) was considered and not adopted because splitting production
  across reliability classes complicates the very isolation the lane model
  exists for.
- **Energy advantages were real and are recorded, not hidden.** The
  −37% GPU-scope energy chain shipped in this repository even though the
  energy-efficient candidate was not adopted — honesty about the rejected
  option's strengths is part of the decision record.

## Competing explanations

- *"C failed because of a flaky suite."* The recorded failure mode was
  deterministic ("no tools available" refusals), and the score (0.833)
  sat far below the 0.95 threshold — not a borderline statistical miss.
- *"The gate is overfitted to one workload."* Partially true by design:
  the gate encodes the production workload class (tool-using agents).
  That is the point of a production gate; the limitation section carries
  the sample-size caveat so readers can weigh the suite's breadth.
- *"Speed should win when it's +10% useful work."* The measured +10% came
  with a deterministic tool-refusal failure mode; for the actual
  production consumers, refused tool calls destroy more value than the
  throughput adds. The decision criterion precedence was set before the
  results (gate first), which is what makes the outcome a decision rather
  than a rationalization.
- *"B was an engine-only change — why not just upgrade the engine?"*
  The engine-only delta was depth-dependent (128k +28.4% but 32k −1.5%,
  250k +2.1%), and every v0.7.3 config carried the 1M-struct collapse
  (B 23.2 / C 21.7 / D 21.7 vs A 137.6, campaign n=1 — B is a retained
  campaign-record citation; production
  confirmation 24.1 median). The v0.7.3 era was disqualified for
  production independently of the pack question.

## Limitations

- **Sample sizes:** the 14/14 acceptance suite is small (14 checks);
  the production gate suite is 228 tool tasks (855 checks overall) —
  recorded with the campaign rows. **A small acceptance suite is not
  proof of general model reliability** — it is a production gate for the
  workload class it encodes. Passing 14/14 twice means the production
  configuration met the gate repeatedly, not that the model is
  universally reliable. The 1M probes were n=1 in-campaign (variance
  flagged); the production 1M-struct confirmation used 3 reps.
- The scoring methodology for useful tasks/hour and the gate suite
  composition are campaign-internal artifacts; this repository carries
  the recorded figures and their scope, not the private reviewer
  correspondence.
- Single host, campaign-era engine builds; no cross-platform replication.
- Energy figures are GPU-scope; the DEC7 J/token metric definition is
  recovered and is prefill-dominated (not a decode-efficiency claim),
  documented in [`../corrections.md`](../corrections.md) and
  [`../power-and-efficiency.md`](../power-and-efficiency.md).
- D (MXFP8) was rejected at the bench stage, so no gate disposition
  applies to it; the DEC7-era "fastest TTFT/energy" D is a different
  campaign's label (corrections C26).
- Validator re-derivation counts (evaluator outputs) cover the campaign's
  computed fields; they are not an independent audit of the engine itself.

## Operational consequences

- **Precedence is policy:** gate → useful work → throughput → energy.
  Writing the precedence down before results arrive is what kept the
  decision from becoming a speed rationalization.
- **Rollback must be cheap by construction:** pre-change snapshots +
  acceptance re-verification made "reject the candidate" a low-cost
  decision (change control:
  [`../../operations/service-management.md`](../../operations/service-management.md)).
- **Version regressions are caught pre-adoption:** the 0.7.0 experience
  (decode regression + tail-loss defect) established acceptance testing
  as a promotion requirement, not a post-incident activity.
- **Open anomalies stay open:** the v0.7.1 +5.5 s TTFT-tail anomaly is
  documented as reproducible and unfixed; it is not papered over in the
  production-retention narrative.

## Decision

Retain **v0.7.1 + current packs on both lanes**; reject candidate C at
the 0.833 < 0.95 gate; consider-and-reject the per-lane mix; re-verify
acceptance 14/14 twice after restoration. Decision record:
[005-production-gate-beats-peak-throughput](../../decision-records/005-production-gate-beats-peak-throughput.md).

## Conditions that would justify retesting

- A fixed tool-result handling path in a newer engine era (the gate
  failure mode is specific and addressable).
- A broader reliability suite (the current suite is small; a paired,
  larger sample would strengthen any future gate score).
- Recorded gate disposition for D (the evidence gap named above).
- Production workload change: if tool-use ceased to dominate the
  workload class, the gate's precedence would need re-negotiation.
- Whole-system energy analysis — wall-power telemetry (whole-system AC
  input, a boundary distinct from the GPU-scoped figures above) was
  recorded continuously from 2026-10-27 through 2026-12-17; benchmark
  harnesses did not natively log wall telemetry, so wall correlation is
  retrospective (Whole-system AC wall-power category). The GPU-scope
  figures above cannot support a whole-system efficiency claim, and any
  whole-system result must distinguish
  gross consumption from incremental consumption above idle.

## Direct evidence references

- [`../data/evidence-index.csv`](../data/evidence-index.csv):
  CMP7-nnn (DEC7 campaign rows), NGC-nnn (DEC8 campaign rows),
  RC1-R25..R27 (quantization context for pack comparisons).
- Decision record
  [005](../../decision-records/005-production-gate-beats-peak-throughput.md)
  (configuration labels A/C/D and dispositions).
- [`../negative-results.md`](../negative-results.md) §4 (faster
  configurations rejected for reliability).
- Charts: engine-version, production-gate (campaign figures with
  comparison-context labels).
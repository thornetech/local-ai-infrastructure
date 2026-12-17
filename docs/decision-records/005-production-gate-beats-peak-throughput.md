# 005 — Production reliability versus peak throughput

Status: adopted (historical reference deployment). Evidence era: 2026
campaign era (Dec-2026 next-generation comparison), single host,
engine-specific. **This record's central lesson: the fastest
configuration to reach the production gate was rejected after failing
the reliability acceptance threshold.**

## Context

The next-generation campaign measured candidate engine builds and model
packs against the conservative production configuration (engine v0.7.1
with the then-current packs on both lanes). Candidates were faster on
nearly every axis — decode, prefill, time-to-first-token, and energy per
token. Production consumers are tool-using agents: a serving configuration
that refuses or derails on tool results is not "faster," it is broken for
the actual workload.

## Problem statement

Adopt the fastest measured configuration into production, or retain the
conservative build? What governs the decision?

## Constraints

- Production workload includes tool-using agents; tool-result handling
  reliability is a hard requirement, not a nice-to-have.
- A tool-reliability acceptance gate existed with threshold **≥ 0.95**.
- Rollback artifacts and acceptance re-verification were cheap (the
  campaign preserved pre-change snapshots and re-verified production
  acceptance twice).
- Candidate energy/throughput advantages were real and measured; ignoring
  them would be dishonest too.

## Alternatives considered

1. **Adopt candidate C (fastest): engine v0.7.3 + the engine author's
   public pack.** Measured advantages (DEC8 q4opt): stream 3089.2 useful
   tasks/h (**+10%** vs A); 128K conversational +45.3%; prefill +55–60%
   (the campaign record's per-depth pairing, not recomputable from the
   shipped range endpoints — M128);
   1M time-to-first-token 70.2 → 42.6 s (A→C); energy 0.179 Wh per
   successful task (best of set, GPU-scope). (The earlier DEC7
   v0.7.1-comparison campaign measured its OWN A→C→D chains — 1M TTFT
   88.2 → 69.2 → 53.5 s and energy 126.58 → 102.36 → 79.59 J/token
   (−37.1%, GPU-scope, prefill-dominated: NOT a decode-efficiency claim)
   — under DEC7's campaign-local letters; those chains are not DEC8's and
   are reported separately in the performance track.)
   **Gate result: 0.833 < 0.95** — deterministic "no tools available"
   refusals on tool-result prompts; a second Phase-1 disqualifier was the
   v0.7.3-era 1M-structured decode collapse (24.1 vs 137.6 tok/s,
   NGC-010/M119). Rejected.
2. **Per-lane mix (candidate on one lane, conservative on the other).**
   Not adopted: the gate failure was workload-class-specific, and
   splitting production across reliability classes complicates the very
   isolation the lane model exists for. Recorded as considered.
3. **Retain v0.7.1 + current packs on both lanes (adopted).** Production
   restored and re-verified **14/14 acceptance, twice**.

Campaign-internal configuration labels used below: **A** = the
conservative production configuration (engine v0.7.1 with then-current
packs); **C** = the q4opt winner (engine v0.7.3 with the engine author's
public pack) — the configuration that reached the tool-reliability gate;
**D** = the engine author's MXFP8 pack variant in DEC8 — rejected at the
bench stage on performance + identity + capacity grounds (case study 4),
so a gate disposition does not apply to it. (The "fastest on
time-to-first-token and energy" description belongs to DEC7's D, a
different campaign under different campaign-local letters.) The headline
concerns C, the fastest configuration that reached the gate.

## Evidence available

- measured-historical: gate score 0.833 vs threshold 0.95; deterministic
  refusal mode preserved in campaign artifacts.
- measured-historical: candidate advantages as listed above (throughput,
  TTFT, energy). The energy range 79.6–126.6 J/token spans packs and
  configurations and is GPU-scope only; no whole-system wall power figure
  is attributed to those runs (wall-power telemetry — whole-system AC
  input, a boundary distinct from GPU telemetry — was recorded continuously
  from 2026-10-27 through 2026-12-17, and harnesses did not natively log it,
  so correlation is retrospective (Whole-system AC wall-power category).
- measured-historical (earlier in the same campaign chain): engine v0.7.0
  showed a **−29.6% decode regression** (conv/32K) and a long-prompt
  tail-loss bug, both caught by controlled comparison *before* production
  adoption; v0.7.1 recovered the regression (±5%). The same gate-and-compare
  discipline that rejected candidate C also caught upstream-quality bugs.
- independently re-derived: campaign evaluator outputs re-derived
  (80/80 per-config W1/W2 + 71/71 W3 + 19/19 matched-stream validator
  checks) — the numbers behind the rejection are as audited as the
  numbers behind the adoption.

## Decision

**The reliability gate governs adoption.** The fastest configuration to
reach the gate stayed out of production; the conservative build was
retained and re-verified.
Speed claims never override a failing acceptance gate, however measured
they are.

## Consequences

- Positive: production reliability preserved for tool-using consumers; a
  documented judgment precedent for future candidates; upstream-quality
  bug detection via the same controlled-comparison discipline.
- Negative: deliberate throughput and energy headroom left unused until a
  candidate passes the gate; the gate must be maintained and re-run per
  candidate (maintenance cost).
- Cultural: "fastest ≠ best for production" is now a recorded precedent,
  not an opinion.

## Limitations

- The 0.95 threshold and the tool-reliability evaluation are
  owner-defined judgments; the record documents them, it does not
  universalize them.
- Energy figures are GPU-scope only.
- Candidate advantages were measured on the campaign's workload mix; a
  different mix would re-rank candidates.

## Conditions that would justify revisiting

- A candidate passes the tool-reliability gate with evidence (then the
  throughput/energy case is legitimately back on the table).
- The production workload stops being tool-dependent, making the gate
  moot for the actual workload.
- The engine fixes the deterministic refusal mode upstream (re-run the
  gate before trusting the fix).
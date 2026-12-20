# Proposed matched benchmark campaign plan (planning only)

**Status: PROPOSAL — NOT EXECUTED.** This document is a prioritized
research plan prepared during the 2026-12-20 research-integrity pass.
No physical GPU campaign has been launched, no production service has
been touched, and nothing here is authorized to run without separate
owner authorization. Every estimate below is a planning estimate, not a
measurement.

The plan closes the evidence gaps the external review identified:
unmatched concurrency comparison ([MGG-006](case-studies/muse-glimmer-vs-qwen4.md)),
nominal-vs-actual context accounting, suite-size mismatches in
reliability comparisons, single-repetition uncertainty, uncontrolled
power-limit comparisons, and reproducibility for external parties.

## Priorities

| # | Campaign | Priority | Closes |
|---|---|---|---|
| P1 | Matched Muse-vs-Qwen4 concurrency sweep | **P0** | review finding B |
| P2 | Matched long-context retrieval + first reasoning probe | **P0** | review finding C |
| P3 | Identical tool-reliability suite across models | **P1** | review finding E |
| P4 | Repeated trials + uncertainty reporting (default for all future runs) | **P1** | review finding F |
| P5 | Comparable power-limit experiments | **P2** | review finding D |
| P6 | Energy per successful task (defined metric) | **P2** | power chapter |
| P7 | Portable OpenAI-compatible benchmark harness | **P2** | reproducibility |
| P8 | External reproduction on other hardware | **P3** | reproducibility |
| P9 | Formal versioned public research release | **P3** | publication |

## P1 — Matched Muse-vs-Qwen4 concurrency sweep (P0)

**Question.** At MATCHED offered concurrency, how do the dense
Muse-Glimmer-1.5-30B and the MoE Qwen4-35B-A3B (stock and soup_a050)
compare on aggregate/per-request throughput, latency, completion
reliability, VRAM, and power?

**Design.** Levels c = 1, 2, 4, 8, 16, 32, 64 for BOTH models (the
current record tests Qwen4 only at c=1 and c=4 because its server was
configured `--max-running 4` — a configured limit, not an architectural
ceiling). Same engine build, same flags apart from the model's own
KV/spec configuration, same fixtures, same seed, fixed per-request
completion length. Record per level: aggregate throughput, per-request
throughput, TTFT, end-to-end latency percentiles (p50/p95/p99),
completion rate, failure counts, peak VRAM, GPU power at 1-second
cadence (retained window per level), and configured power limit. ≥3
repetitions per cell (P4).

**Configurations.** 2 models × 3 KV/spec arms (int8/spec-16,
nvfp4/spec-16, int8/spec-0) × 7 levels × 3 reps = 126 cells; the
matched-comparison subset is the int8/spec-16 and nvfp4/spec-16 arms.

**Estimated runtime / occupancy.** ~3–4 GPU-hours; one card per model
(two cards, research lane only) or sequential single-card.
**Storage.** ~50–100 MB of JSON/CSV logs.
**Production impact.** None if the research-lane pattern holds
(serving lane stopped for the window, restored after; GPU 0 production
serving untouched).
**Research value.** HIGH — converts "demonstrated capability" into a
controlled comparison; the only way the high-concurrency question can
be answered fairly.

## P2 — Matched long-context retrieval + reasoning probe (P0)

**Question.** Do the models' long-context advantages hold for
retrieval AND for reasoning at depth, with actual tokenized lengths
recorded?

**Design.** Identical needle-in-a-haystack suite for both models at
32K/128K/256K/512K nominal targets, recording the ACTUAL tokenized
prompt length per run (the 512K target must be reported with its real
token count, e.g. the 420,762-token prompt already recorded for one
arm), plus a first-of-kind reasoning probe at each depth (multi-hop
over the needles; the repository currently states that NO
million-token reasoning evaluation exists). Same engine, fixtures,
seed, ≥3 reps (P4).

**Estimated runtime / occupancy.** ~4–6 GPU-hours (prefill-dominated;
512K cells are minutes each). **Storage.** ~30 MB.
**Production impact.** None (research lane). **Research value.** HIGH —
closes the retrieval-only gap and the nominal-vs-actual accounting gap
simultaneously.

## P3 — Identical tool-reliability suite across models (P1)

**Question.** Under ONE defined tool-use suite, how do the models
compare — with harness-related failures separated from model-related
failures?

**Design.** Run the production-gate tool-class suite (or a versioned
superset) against both models on the same engine/flags, recording
per-probe results with the harness-vs-model distinction the 2026-12-20
integration introduced (case-sensitive lookups and keyword-list misses
are harness artifacts; refusals and markup leaks are model artifacts).
Publish the suite definition with the results. This also resolves the
current asymmetry: the Muse campaign recorded a Muse-only probe
corpus, so no cross-model tool comparison exists.

**Estimated runtime / occupancy.** ~6–10 GPU-hours (228+ tasks × 2
models × reps, served). **Storage.** ~20 MB. **Production impact.**
None. **Research value.** HIGH — suite identity is the precondition for
any reliability comparison (the 228-task gate, the 7-probe suite, and
the 16-task suite are different instruments and are never compared
across each other).

## P4 — Repeated trials + uncertainty reporting (P1)

**Question.** How much run-to-run variance sits behind every headline?

**Design.** ≥3 repetitions per cell as the default for all future
campaigns; retain per-repetition rows (the `repetitions.csv` pattern
already shipped for the DEC7 grid); record sd where the source
retained it; report ranges instead of point estimates where n is small.
No confidence intervals from insufficient sampling (the dataset's
existing derivation rules apply).

**Estimated runtime / occupancy.** ~2–3× the single-rep cost of
whatever campaign it attaches to. **Production impact.** None.
**Research value.** HIGH — turns single-run figures into bounded ones.

## P5 — Comparable power-limit experiments (P2)

**Question.** How do the throughput/power results change when the
CONFIGURED power limit is matched across compared arms?

**Design.** Re-run the power-sensitive cells of P1/P3 at a matched
configured limit (e.g., both arms at 400 W or both at 600 W), keeping
the configured limit and the measured GPU telemetry strictly separate
in the records — a configured limit is never described as measured
consumption, and sampled peaks above the limit are flagged, not
reconciled. Whole-system AC wall power remains a separate scope
(retrospective correlation per the published boundary); this campaign
records GPU telemetry natively.

**Estimated runtime / occupancy.** ~2–3 GPU-hours. **Storage.** ~20 MB.
**Production impact.** None (power limits are per-run service
configuration, reverted after). **Research value.** MEDIUM-HIGH — the
upstream-reference comparison currently differs on configured power
limit among other axes; matched-limit runs make the power story
controlled.

## P6 — Energy per successful task (P2)

**Question.** Energy per SUCCESSFUL task (defined metric) across
configurations, beside the published GPU-scope net figures.

**Design.** Derive from P1/P3/P4 records: gross GPU-scope energy
(telemetry × wall time) and Wh per successful task with the metric
definition attached (the DEC8 pattern). Illustrative operating costs
stay labeled illustrative; no electricity-cost claims.

**Estimated runtime / occupancy.** derivation-only over P1/P3 data
(~0 GPU-hours if attached; ~1 GPU-hour standalone). **Production
impact.** None. **Research value.** MEDIUM.

## P7 — Portable OpenAI-compatible benchmark harness (P2)

**Question.** Can an external party reproduce the headline figures on
their own hardware with a standard interface?

**Design.** A harness that drives any OpenAI-compatible serving
endpoint (chat completions + streaming for TTFT), with a recorded
configuration manifest (engine, version, pack, KV/spec, limits,
hardware, fixtures, seed, reps) and an output schema that ingests
deterministically into the canonical CSV format (the
`integrate_recent_campaigns.py` pattern). Fixture set published with
the harness.

**Estimated runtime / occupancy.** development-only (~1–2 engineer-days;
no GPU time beyond smoke runs). **Storage.** negligible.
**Production impact.** none (development on the research lane).
**Research value.** HIGH — the reproducibility precondition for P8.

## P8 — External reproduction on other hardware (P3)

**Question.** Which findings are platform-specific?

**Design.** A partner run of the P1 subset + P3 suite on a different
GPU class via the P7 harness; results published with full hardware
disclosure and NEVER spliced into this repository's dataset (different
platform = different evidence class; the dataset's era/platform rules
apply).

**Estimated runtime / occupancy.** partner-side; ~4–8 GPU-hours.
**Production impact.** none. **Research value.** MEDIUM — generalization
evidence, published as its own record set.

## P9 — Formal versioned public research release (P3)

**Question.** When is the dataset formally versioned?

**Design.** After P1–P3 land (or at owner discretion): tag the dataset
(e.g., v0.2.0), version the CHANGELOG release line, publish the
dataset manifest (row counts, campaign list, schema version), and note
the regeneration hashes. The repository currently ships an untagged
public line; this formalizes it.

**Production impact.** none. **Research value.** MEDIUM — citation and
reproducibility hygiene.

## Boundaries (standing)

- No physical GPU campaign runs, and no production service is modified,
  restarted, or reconfigured, without separate explicit owner
  authorization.
- Training-derived content never enters the repository (privacy rule:
  aggregate metrics only).
- All new records follow the existing schema: separate weight and
  KV-cache quantization dimensions; nominal-vs-actual context
  accounting; configured-vs-measured power accounting; harness-vs-model
  failure attribution; era-disjointness (no cross-campaign splicing).
- Estimates above are planning figures; actuals are recorded per
  campaign and corrected like any other figure if wrong.
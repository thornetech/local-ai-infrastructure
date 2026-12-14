# Benchmark evidence track — boundary document

**Status: boundary document + integrated evidence track + CPU-only
fixture-mode runner.** The sanitized benchmark evidence track is
integrated into this repository at [`../docs/performance/`](../docs/performance/README.md)
(findings, methodology, hardware/software provenance, power and
operating economics, limitations, negative results, corrections history,
four case studies, the machine-readable dataset under `data/`, and
regenerated charts under `charts/`). This document remains the boundary:
what the source study measured, what can and cannot be reproduced, and
the rules the integration follows.

The CPU-only **fixture-mode runner** ([`harness/`](harness/README.md)) is
new work: synthetic data only, deterministic, and explicitly **not** a
benchmark harness or a port of the source study's tooling. It demonstrates
the shape of the result-processing pipeline without hardware and without
any measured data. Measured performance figures live only in the
evidence track (`../docs/performance/data/`), strictly separated from the
synthetic fixtures and sample output.

The sanitized evidence track was integrated into this repository by
owner decision (no separate benchmark repository for the initial
release). Every headline figure in the integrated track carries its
limitation counterpart and verification level; the reproduction surface
is [`../docs/reproducing.md`](../docs/reproducing.md) plus the synthetic
fixture-mode runner under `harness/`.

## What the source study measured

The historical evidence base is a set of benchmark campaigns on the
reference workstation (sanitized identifier class: "the reference
workstation"; see `docs/hardware-reference.md`), summarized here at
category level:

- **Campaign generations**: serving-log captures; an engine micro-campaign
  (with null/invalid results honestly preserved); the main model campaign
  audited into the "RC1" study release; an engine/pack comparison campaign;
  and a next-generation GPU comparison campaign with independent
  re-derivation of evaluator outputs.
- **The RC1 study** (release-candidate-1 designation): 78 verified result
  rows with per-row source references and verification levels; 14 charts;
  FINDINGS / LIMITATIONS / NEGATIVE_RESULTS / REPRODUCING documents;
  recorded self-corrections; a sha256 release manifest. It was prepared
  for publication and **never published**; owner approval gates
  publication.
- **Headline findings** (integrated at [`../docs/performance/findings.md`](../docs/performance/findings.md);
  evidence classes from the read-only infrastructure assessment
  (2026-12-13; class table in `../docs/hardware-reference.md`); caveats
  travel with each):
  1. 1M-token context on a single 32 GiB card (cold prefill ~11.5k
     tok/s; int8 KV sizing; retrieval-only quality caveat).
  2. Speculative-decoding selection (up to 3.42× on structured prompts at
     95.4% acceptance; width-2 collapse published alongside).
  3. The dual-GPU PCIe expert-split tradeoff (prefill up to 1.8× at
     ≥250K vs decode regression 2.4–32.8% at 32K–500K; mechanism
     quantified; placement-policy confound disclosed).
  4. Two-independent-instance aggregate throughput (1.93×; short-output
     scope; not continuous batching).
  5. Quantization and energy chains (calibrated NVFP4 decode gain; MXFP8
     rejection with mechanism and labeled comparison contexts; the DEC7
     J/token chain 126.58→102.36→79.59 (−37.1%) is GPU-scope and
     prefill-dominated — not a decode-efficiency claim; see
     `../docs/performance/power-and-efficiency.md` §4).
  6. The production-gate decision (fastest configuration rejected at a
     0.833 < 0.95 tool-reliability gate) — judgment evidence, decision
     record 005.
- **Findings that will NOT ship as performance claims**: cross-engine
  comparisons (no head-to-head data exists on this platform); tensor-
  parallel performance (zero local measurements — record 002); anything
  derived from conversation traffic (private-evidence class, excluded
  entirely).

## What can and cannot be independently checked

From the source study's reproduction document (summarized; the verbatim
honesty statement and environment requirements are carried in
`docs/reproducing.md`):

| Component | Reproducibility |
|---|---|
| Accuracy evaluation (client, graders, params) | Reproducible from the study's published scripts; the advanced suite generator survives only in shell history and some suite hashes are not recorded (limitations §4, items 3–4) |
| Chart/data pipeline | Reproducible (Python 3 + a Chromium binary) |
| Cache / concurrency / retrieval experiments | Reproducible (exact server args recorded) |
| Throughput runs (engine bench binaries) | **Partially**: harness binaries live in the engine repo; per-run configs reconstructable from engine logs; some flags not recoverable |
| Engine sweeps (earliest campaign) | **Partially**: flags recorded only as directory names for some sweeps |

The governing verbatim statement (from the source study, carried in
`docs/reproducing.md`): **"full reproduction is NOT claimable for most
experiments."** Launch arguments were recorded only for a subset of
experiments; the rest must be reconstructed from engine-log lines. Any
integration of these results must preserve that statement and the
per-finding verification levels.

**The source study ships no serving/performance harness.** Its published
scripts are chart/data/accuracy pipelines plus an evaluation client that
requires a live server. The CPU-only fixture runner in this repository
([`harness/fixture_runner.py`](harness/fixture_runner.py)) is **new
work**, not a port of the study's tooling; it processes synthetic fixture
records only, and this document does not claim it measures anything.

## Hardware and software dependencies

Re-attempting the historical measurements requires the reference-era
stack: the reference-era engine builds (public repo commits recorded in
the source study), reference-class hardware (2× 32 GiB consumer GPUs on
PCIe Gen4 x16 without NVLink; AVX-2-class CPU; ~128 GiB system RAM), the
reference packs (public upstream checkpoint + drafter, rebuilt via the
engine's converter), the recorded power-limit and ulimit conditions, and
a container runtime for the coding sandbox. The verbatim environment
requirements list is in `docs/reproducing.md`.

## Historical version boundaries

Every historical figure is era-bound. Boundaries that matter (full list
in `docs/reproducing.md`):

- Engine era: dual-GPU evidence for the current model family predates the
  newest engine era; a newer-era dual retest was skipped; newer-era dual
  figures exist only for a different model family.
- Campaign disjointness: early campaigns differ in model, engine build,
  drafter, and topology; no cross-campaign throughput comparison is
  meaningful.
- Driver boundary: recorded runs post-date the platform's driver
  migration; earlier runs have unrecorded driver state.
- Model-file boundary: one campaign crosses a pack change mid-campaign;
  comparisons crossing it compare different model files.
- Correction history: headline ranges were corrected during audit; the
  integration uses corrected ranges and ships the correction trail at
  `../docs/performance/corrections.md`.

## Limitations of single-host measurements

- One machine; headline campaigns single-night and single-boot-window;
  no multi-day replication.
- Acceptance instrumentation engine-reported, not externally validated.
- Only successful runs became headlines; negative/aborted experiments are
  preserved separately (and one platform fault remains **undiagnosed**).
- Campaign-era telemetry lacked GPU clock/throttle records and
  engine-level metrics; gaps cannot be retro-fitted.
- n=1 accuracy cells are exploratory; grader corrections are published
  both ways.

These limitations ship **next to** every headline figure in the
integration. A figure without its limitation counterpart will not be
integrated.

## Synthetic fixtures vs measured performance results

- **Synthetic fixtures** (in this repository today:
  `examples/scripts/fixtures/`): kilobyte-scale fake inputs that exercise
  code paths deterministically. They prove script behavior; they say
  nothing about performance.
- **Measured results** (historical evidence): campaign-era measurements
  on the reference platform with the caveats above.
- **The fixture-mode runner** (ships today,
  [`harness/fixture_runner.py`](harness/fixture_runner.py)): a CPU-only
  runner producing deterministic synthetic output so readers can see the
  shape of the analysis without hardware. New work; it operates on
  `SYNTHETIC-FIXTURE` records only, ships committed sample output under
  [`sample-output/`](sample-output/README.md), and contains no measured
  results. The spot-check procedure tying headline numbers to study
  result rows ships in `../docs/reproducing.md` (§Spot-check procedure)
  over the integrated `../docs/performance/data/` datasets.

## Provenance rules for the integration

- Vendor performance tables published by upstream engine projects are
  **other machines' data**; they are reference context, never
  owner-measurement evidence.
- Bundled outputs from foreign machines (e.g., datacenter-class GPUs the
  reference platform does not have) are excluded.
- Conversation-derived evidence is excluded entirely.
- Chart and diagram generation bakes identifiers into footers and
  generated strings: the integration regenerates such artifacts with
  approved placeholder identifiers and audits rendered output, not only
  source labels.
- Every published number carries: source-artifact reference, verification
  level, and its limitation counterpart.

## Publication status

This repository is private; public publication and any release of the
evidence track are separate owner decisions. Any such release will follow
the repository's disclosure-audit and review gates before anything leaves
this machine.
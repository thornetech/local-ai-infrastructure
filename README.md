# local-ai-infrastructure

A reference architecture and evidence-backed benchmark research track for
self-hosted AI inference on a single Linux workstation. It covers
isolated per-GPU serving lanes, loopback-only endpoints, hardened
systemd service management, and capacity planning with real arithmetic —
plus five campaign generations of measured results on a dual-GPU
workstation, audited into a machine-readable evidence dataset where
every headline number traces to a cited artifact.

Written for systems administrators, infrastructure engineers, and
experienced self-hosted AI operators who want a deployable pattern,
honest measured tradeoffs, and an audit trail — not a sales pitch.

> **What this is not:** not a product, not a hosted service, not a client
> engagement, and not a claim that any configuration here is universally
> optimal. The inference engines discussed are third-party projects (see
> [Attribution](#attribution)); the work documented here is deployment,
> configuration, measurement, and operations.

## The project in sixty seconds

| | |
|---|---|
| **What it provides** | A deployable two-lane serving pattern (one GPU per lane; independent failure, restart, and change domains) plus the measured evidence and engineering decision records behind each choice |
| **Engineering problem addressed** | Running production-shaped self-hosted inference on consumer-class hardware without pooled-VRAM illusions, unmeasured claims, or unrehearsed recovery |
| **What was deployed and measured** | 2× RTX 5090 (32 GiB each, PCIe Gen4 x16, no NVLink); the third-party basalt engine (v0.6.x–v0.7.x eras) serving ~35B-class MoE packs (Qwen4-35B-A3B-class NVFP4 on the DEC5/DEC7/DEC8 q4opt track) plus a FlashNext model family (DEC1 historical record, attribution inferred; DEC4; DEC8 FC1/FC2 windows) — see Attribution and the campaign record; five benchmark campaign generations (2026-12); 95 evidence records carrying 154 measurements |
| **What makes it distinctive** | The fastest configuration to reach the reliability gate (candidate C) was **rejected** at it; candidate D's separate bench-stage disposition is recorded in decision record 005; negative results, rejected configs, and one undiagnosed fault are preserved; every figure carries its scope, derivation, and limitation counterpart |
| **Run it without expensive hardware** | `./scripts/check` — the full quality gate, CPU-only, no models, no network (below) |
| **Where the evidence lives** | [`docs/performance/`](docs/performance/README.md) — dataset, charts, case studies, methodology, corrections |

## The decision that defines the project

**The fastest configuration to reach the reliability gate was rejected —
because it failed the established reliability requirement.**

The December 2026 next-generation campaign measured candidate engine/pack
configurations against the conservative production baseline over a
900-second mixed-tool workload stream (concurrency 4, fixed seed). The
underlying figures, with their comparison populations and thresholds:

- Candidate C measured **+10% useful tasks/hour** over production baseline
  A — 3,089.2 vs 2,810.0 useful tasks/hour on the same stream window —
  and was **rejected** at the production gate.
- Gate population and threshold: tool-class reliability **0.833
  (190/228 tool tasks)** against a **0.95** threshold. The failures were
  deterministic "no tools available" refusals, not latency (failure
  median 473.3 s vs pass median 477.2 s). Overall task accuracy, 0.9333
  (798/855 tasks), also sat below the same 0.95 gate.
- Production kept the conservative configuration (engine v0.7.1 with the
  then-current packs) and re-verified acceptance **14/14, twice**.

A small acceptance suite is a production gate, not proof of general
reliability — and that distinction is part of the record, not a caveat
bolted on afterward. Production consumers were tool-using agents: a
configuration that refuses tool results is not "faster," it is broken for
the actual workload.

Full analysis:
[case study](docs/performance/case-studies/production-gate-case-study.md)
· [decision record 005](docs/decision-records/005-production-gate-beats-peak-throughput.md)
· chart: [production-gate.svg](docs/performance/charts/production-gate.svg).

## Architecture

![Reference architecture: a Linux host boundary contains an optional UI
layer that talks over loopback to two systemd serving lanes; lane A is
pinned to GPU 0 (endpoint 127.0.0.1:8081) and lane B to GPU 1 (endpoint
127.0.0.1:8082). Below them: per-GPU VRAM budgets, system RAM used for
expert tiering, and dedicated NVMe model storage. A dashed monitoring box
marks a separate project boundary.](docs/diagrams/reference-architecture.svg)

One serving lane per GPU. Each lane is a separate process tree with its
own service user, sandboxing, restart policy, concurrency budget, model
pack, and VRAM budget; lanes fail, restart, and upgrade independently.
GPUs are never pooled: consumer cards in this class have no NVLink, and
the measured evidence (below) shows that splitting a model across PCIe is
a tradeoff with a measured decode cost, not free capacity. Full
explanation, including the written equivalent of the diagram:
[`docs/architecture.md`](docs/architecture.md).

## Selected measured findings

Five campaign generations (2026-12-01 → 2026-12-13) on the reference
workstation, audited into an evidence dataset where every headline traces
to an evidence ID with its verification level (seven classes defined in
the [dataset schema](docs/performance/data/schema.md); headline classes:
MEASURED / HISTORICALLY DOCUMENTED / INDEPENDENTLY RE-DERIVED),
derivation, and limitation counterpart. Campaign-generation labels are
defined in the [campaign record](docs/performance/hardware-and-software.md):
the five campaigns are DEC1, DEC4, DEC5, DEC7, DEC8; FC1/FC2 and q4opt
are DEC8 sub-streams that also appear in the findings. Scopes are
historical and single-host; full statements in
[`docs/performance/findings.md`](docs/performance/findings.md).

- **Production reliability beat peak throughput** — the featured
  decision above (fastest gate-reaching candidate, C, rejected at the
  tool-reliability gate; acceptance re-verified twice). Full analysis:
  [case study](docs/performance/case-studies/production-gate-case-study.md)
  · decision record 005.
- **Dual-GPU expert splitting is a prefill-oriented PCIe tradeoff, not
  free capacity.** Up to ~1.8× prefill at ≥250K context against 2.4–32.8%
  decode regressions; mechanism measured (12.6–74.7% of decode expert
  reads cross PCIe). Placement-policy confound disclosed: this is not a
  clean GPU-count experiment, and expert splitting is **not** tensor
  parallelism — no tensor-parallel measurements exist on this platform
  and none are claimed.
  [Case study](docs/performance/case-studies/dual-gpu-pcie-tradeoff.md)
  · decision records 001/002.
- **1M-token context fits one 32 GiB card.** ~11.5k tok/s cold prefill
  (87.3 s client wall, cache-miss verified), int8 KV at 12,189 B/token
  (hybrid attention), peak VRAM 31,358–31,418 MiB of 32,607 (3.6–3.8%
  headroom — measured, not guaranteed). Quality at 1M is **retrieval
  only**; no million-token reasoning evaluation exists.
  [Case study](docs/performance/case-studies/one-million-context-single-gpu.md)
  · decision record 003.
- **Speculative decoding is workload-conditional.** Up to 3.42× on
  highly-draftable structured prompts at 95.4% acceptance; 1.4–1.6× on
  conversational/prose fixtures; a width-2 configuration collapsed
  −31…−53% per workload into an engine auto-tuner trap (study headline:
  −40%). The collapse and the wins ship together.
  [Case study](docs/performance/case-studies/quantization-and-efficiency.md)
  · decision record 004 ·
  [negative results](docs/performance/negative-results.md).
- **Quantization tradeoffs are measured, not theoretical.** Calibrated
  NVFP4 expert scales beat the standard pack; DQ8/MXFP8 arms were
  rejected with recorded mechanism; fp16 KV costs 8–10% decode /
  5.4–5.9% prefill vs int8 — int8 stays the production choice for the
  1M-context budget.
  [Case study](docs/performance/case-studies/quantization-and-efficiency.md).
- **Negative results and nulls are first-class evidence.** CPU worker
  scaling 8→31: zero effect. CCD pinning: verified active, zero effect.
  P2P head transport: ~2× at the microbenchmark, **zero** end-to-end
  gain. One 7× throughput collapse remains **undiagnosed** (diagnostics
  contain no fault evidence) and is recorded as such. The v0.7.0
  long-prompt tail-loss defect is preserved with its forensics.
  [negative-results.md](docs/performance/negative-results.md).

![Decode throughput by context: single-GPU versus dual-GPU expert split
(conv/struct/prose fixtures, 2026-12-05 campaign era). Dual-GPU trails
single-GPU decode at matched depths below 1M; at 1M the families are near
parity and struct favors dual (242/601/212 dual vs 241/543/215 single);
the placement-policy confound travels with this chart.](docs/performance/charts/decode-context.svg)

## Power and efficiency — watts first

The primary presentation is **measured GPU power in watts**, with
the measurement scope on every figure. Power figures and energy figures
are never interchanged; GPU telemetry is never equated with whole-system
wall power.

| Figure | Value | Scope |
|---|---|---|
| Sampled GPU power, single-GPU 1M decode runs | **535–572 W** | GPU telemetry, ~1 s sampling |
| Measured DEC8 campaign averages (six records) | **364–647 W** across configuration families | GPU telemetry, 1-Hz integration (GPU1, or GPU0+1 for the FlashNext dual arm) |
| Configured GPU power limit | 600 W per card | a LIMIT — never presented as consumption |
| FlashNext dual vs single | ≈1.78× power for ≈1.82× throughput; ≈energy-neutral per task (0.359 vs 0.370 Wh/task) | GPU0+1 vs GPU1 telemetry; campaign record quotes 1.77×/1.82× (truncation) |

What does **not** exist for the campaign era, stated rather than
estimated: whole-system wall power (no wall meter was connected to any
benchmark run), integrated whole-system energy, and GPU
clock/throttle telemetry. The DEC8 energy records (Wh/task, and the
DEC7 J/token chain with its recovered **prefill-dominated** definition —
never read as decode efficiency) are kept strictly separated from the
watt figures. Net-energy residuals that the shipped telemetry cannot
reconcile are labelled unresolved, not attributed to a mechanism.

[Power and operating economics](docs/performance/power-and-efficiency.md)
· chart: [power-comparisons.svg](docs/performance/charts/power-comparisons.svg)
· watt-range chart: [gpu-power.svg](docs/performance/charts/gpu-power.svg).

## Run it today — no GPU, no models, no network

Everything needed to validate this repository runs CPU-only (bash,
Python 3 standard library, git; Docker Compose / systemd tooling are
optional for the example dry-runs):

```sh
git clone <repository-url>
cd local-ai-infrastructure
./scripts/check
```

That one command runs the structural validators, example dry-runs
against synthetic fixtures, the disclosure audit, and the negative
controls. The negative controls prove the validators reject synthetic
defects — a green gate means the checks work, not merely that files
exist. Optional checks may report an honest SKIPPED with a stated reason
when tooling is missing; exit code 0 on success.

Reading this on a code-hosting site without cloning? `./scripts/check`
from the repository root is the same command.

The CPU-only
[fixture runner](bench/harness/README.md) demonstrates the
benchmark-result pipeline (throughput, percentage changes, efficiency
metrics, a reliability gate that rejects a faster candidate) on clearly
labeled synthetic data:

```sh
python3 bench/harness/fixture_runner.py report
```

The fixture runner is new repository functionality — not the historical
harness — and contains no measured results. **It does not reproduce the
historical GPU experiments**; those required the reference-era stack
([reproduction boundary](docs/reproducing.md)).

## Supported deployment modes

| Mode | Status | Notes |
|---|---|---|
| CPU-only validation | implemented, validated by this repo's gate | quality gate, example dry-runs, disclosure audit; no inference |
| Single-GPU serving | documented reference pattern | guide + single-lane template; adapt and validate on your hardware |
| Multi-GPU independent lanes | documented pattern + historical evidence | per-GPU isolation with measured tradeoffs; not a plug-and-play recipe |

## Engineering decisions

Six decision records document the engineering judgments, with evidence
classes and
revisit conditions:

1. [Independent GPU serving lanes](docs/decision-records/001-two-lanes-one-gpu-each.md)
   — capacity through isolation, not parallelism.
2. [Expert placement versus tensor parallelism](docs/decision-records/002-expert-split-not-tensor-parallel.md)
   — measured PCIe tradeoffs; TP evaluated and rejected with zero local data.
3. [KV-cache precision and long-context capacity](docs/decision-records/003-kv-int8-for-1m-context.md)
   — int8 KV makes 1M-token context fit a single 32 GiB card; retrieval-only caveat attached.
4. [Speculative decoding selection](docs/decision-records/004-speculative-decoder-selection.md)
   — up to 3.42× on structured prompts at 95.4% acceptance; the width-2 collapse published alongside.
5. [Production reliability versus peak throughput](docs/decision-records/005-production-gate-beats-peak-throughput.md)
   — the fastest configuration to reach the production gate was rejected
     for failing a tool-reliability gate.
6. [System-memory coexistence and capacity planning](docs/decision-records/006-128gb-coexistence-budget.md)
   — measured coexistence infeasibility at 128 GiB and the planning method it produced.

## Repository navigation

| You want to… | Go to |
|---|---|
| Understand the deployment pattern | [`docs/architecture.md`](docs/architecture.md) — lanes, isolation, budgets, failure boundaries, change management |
| Validate the repository (CPU-only) | [`./scripts/check`](scripts/check) · [fixture runner](bench/harness/README.md) |
| Adapt the serving lane | [`examples/systemd/`](examples/systemd/README.md) — hardened unit template, directive-by-directive explanations, rollback |
| Adapt the UI layer | [`examples/docker/`](examples/docker/README.md) — version-pinned compose example, network model explained |
| Copy operations patterns | [`examples/scripts/`](examples/scripts/README.md) — backup planning, model inventory + checksums, restore rehearsal, power monitoring, shutdown decisions (all dry-run by default) |
| Run service management, GPU allocation, troubleshooting | [`docs/operations/`](docs/operations/service-management.md) — change control, lane assignment, backup/power policy, symptom→cause structures |
| See the whole workflow end-to-end | [`docs/operations/worked-example.md`](docs/operations/worked-example.md) — a ~10–15 minute operator walkthrough with real CPU-only fixture output |
| Integrate monitoring | [`docs/operations/monitoring-integration.md`](docs/operations/monitoring-integration.md) — metric catalog, verified-vs-instrumented gaps, and the label-hygiene contract |
| Plan capacity on hardware you own | [`docs/hardware-reference.md`](docs/hardware-reference.md) — worked example + generalizable method; evidence classes on every figure |
| Read the benchmark research | [`docs/performance/`](docs/performance/README.md) — findings, case studies, charts, dataset |
| Check what can and cannot be reproduced | [`docs/reproducing.md`](docs/reproducing.md) — two reproduction surfaces, kept strictly separate; boundary rules: [`bench/README.md`](bench/README.md) |
| Inspect the evidence | [`data/evidence-index.csv`](docs/performance/data/evidence-index.csv) · [`data/measurements.csv`](docs/performance/data/measurements.csv) · [`data/schema.md`](docs/performance/data/schema.md) |
| Check correction history | [`docs/performance/corrections.md`](docs/performance/corrections.md) — the study's self-corrections and this integration's reconciliation notes |
| Check repo policies | [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md) |

## Hardware context

The reference platform is a **worked example, not a recommendation**:
AMD Threadripper PRO 5955WX (16 cores/32 threads, no AVX-512), 128 GiB
DDR4 (DIMM population owner-reported, not independently verified),
2× RTX 5090 32 GiB (no NVLink; PCIe Gen4 x16 platform ceiling),
dedicated 1 TB NVMe model storage, UPS with monitored shutdown policy.
Every figure carries its evidence class (measured-historical /
verified-at-assessment / theoretical / illustrative / owner-reported),
and the capacity-planning method generalizes to hardware much cheaper
than the reference: [`docs/hardware-reference.md`](docs/hardware-reference.md).

## Evidence and methodology

- **Dataset:** 95 evidence records → 154 measurement rows; every derived
  value carries its arithmetic in a `derivation` column; synthetic and
  measured data are strictly separated by directory, labeling, and
  validator checks.
- **Methodology:** harness discipline, ABBA ordering, the cache-artifact
  rule, and the statistics limits ship with the numbers:
  [`docs/performance/methodology.md`](docs/performance/methodology.md).
- **Charts:** 15 SVGs regenerate deterministically from committed CSVs
  (byte-identical across runs; gate-enforced), Okabe-Ito colorblind-safe
  palette, accessible titles/descriptions:
  [`docs/performance/charts/`](docs/performance/charts/README.md).
- **Correction history is public:** the source study's self-corrections
  and later reconciliation notes ship in full
  ([`corrections.md`](docs/performance/corrections.md)).
- **Reproduction boundary:** the repository's executable content is
  CPU-only reproducible today; the historical GPU experiments are not —
  "full reproduction is NOT claimable for most experiments" is the
  source study's own statement, carried verbatim in
  [`docs/reproducing.md`](docs/reproducing.md); the evidence-track
  boundary rules live in [`bench/README.md`](bench/README.md).

## Limitations

- Historical evidence is single-host, campaign-era, and engine-specific;
  every figure carries its caveats by reference.
- 1M-context quality evidence is retrieval-only; no long-context
  reasoning evaluation exists.
- No tensor-parallel measurements exist on the reference platform; none
  is claimed.
- One historical platform fault remains undiagnosed and is recorded as
  such.
- Campaign-era power figures are GPU telemetry only; no whole-system
  wall-power measurement exists for the campaign era, and none is
  estimated.
- The reference platform's DIMM configuration is owner-reported, not
  independently verified.
- This repository is privately maintained; public publication is a
  separate owner decision.

## Attribution

- The inference engine referenced in examples and decision records
  (basalt) is third-party work: [jesdga95/basalt](https://github.com/jesdga95/basalt),
  a fork of [Strata](https://github.com/Niko1221/Strata) by its respective
  authors. The repository owner did not author the engine. The owner's
  contributions are deployment, configuration, measurement, integration,
  administration, and operations.
- Upstream model checkpoints and drafter artifacts are referenced by
  public identifier with attribution; no engine source code or model
  files are redistributed here.
- Third-party project names and trademarks belong to their respective
  owners.

## License

MIT. Copyright (c) 2026 Austin Thorne. See [LICENSE](LICENSE).

## Authorship and AI assistance

Documentation and code in this repository were developed with AI
assistance under the direction of the repository owner. All engineering
decisions, acceptance gates, rejections, and priorities are the owner's
and are recorded as such. Every published number traces to a cited
artifact; negative results, self-corrections, and unresolved faults are
preserved rather than polished away.
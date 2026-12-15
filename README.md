# Local AI Infrastructure & Inference Benchmarks

Measured AI inference performance, GPU scaling, power consumption, and
production reliability on a **dual RTX 5090 Linux workstation** — five
benchmark campaign generations (2026-12) reconciled into a machine-readable
evidence dataset where every headline number traces to a cited artifact,
with its scope, derivation, and limitation counterpart.

This is the public research track of `local-ai-infrastructure`: a deployable
two-lane serving reference architecture **plus** the measured evidence and
engineering decision records behind each choice. The inference engine
(basalt) is third-party work; the contribution documented here is deployment,
configuration, measurement, integration, administration, and operations —
not engine development (see [Attribution](#attribution)).

> **What this is not:** not a product, not a hosted service, not a client
> engagement, and not a claim that any configuration here is universally
> optimal. The historical evidence is single-host, campaign-era, and
> engine-specific. The CPU-only fixture runner is new repository
> functionality on clearly labeled **synthetic** data and is strictly
> separated from measured results ([reproduction boundary](docs/reproducing.md)).

## The research at a glance

| Aspect | Detail |
|---|---|
| **Hardware tested** | 2× NVIDIA RTX 5090 (32 GiB each, PCIe Gen4 x16 negotiated per GPU, **no NVLink**, patched/enabled PCIe peer-to-peer between the cards — non-stock); AMD Threadripper PRO 5955WX (16 cores / 32 threads, Zen 3, no AVX-512); 128 GB DDR4 ECC, quad-channel (4 × 32 GB DIMMs, owner-confirmed); Supermicro M12SWA-TF; dedicated NVMe model storage |
| **Software evaluated** | basalt inference engine across the v0.6.0 → v0.7.3 eras (third-party; production pin v0.7.1); Qwen4-35B-A3B NVFP4 model packs (calibrated RadixArk, standard, DQ8) and a FlashNext model family; Ubuntu 26.04.1, kernel 7.0.0-44-generic, NVIDIA driver 620.70.06, CUDA runtime 13.4 / driver API 13.5 |
| **What was measured** | decode & prefill throughput vs context depth (short → 1M tokens), single vs dual GPU, independent-instance scaling, speculative decoding, quantization & KV-cache precision, GPU power in watts, energy per task, and production task reliability |
| **Scale of the evidence** | 5 campaign generations · 95 evidence records · 156 measurements · 15 charts · 4 case studies · 6 decision records |
| **Why it matters** | It answers — with measurements, not vibes — whether a second consumer GPU helps local inference, where splitting a model across PCIe hurts, what 1M-token context really costs, how many watts it draws, and why the *fastest* candidate was rejected for production |
| **Complete research** | [`docs/performance/`](docs/performance/README.md) — the benchmark landing page: findings, case studies, charts, dataset, methodology, power, limitations |
| **Reproduce without expensive hardware** | `./scripts/check` — the full CPU-only quality gate (no models, no network); details [below](#run-it-today--cpu-only-no-gpu-no-models-no-network) |

## Benchmark navigation

| You want to… | Go to |
|---|---|
| Read the whole research track as one page | [`docs/performance/`](docs/performance/README.md) |
| See headline findings F1–F10 | [`docs/performance/findings.md`](docs/performance/findings.md) |
| Inspect the raw dataset | [`data/measurements.csv`](docs/performance/data/measurements.csv) · [`data/evidence-index.csv`](docs/performance/data/evidence-index.csv) · [`data/schema.md`](docs/performance/data/schema.md) |
| Browse the charts | [`docs/performance/charts/`](docs/performance/charts/README.md) |
| Explore the dataset interactively | [`docs/performance/explorer/`](docs/performance/explorer/README.md) — filter, inspect, guarded-compare, and download the measurements (static, no backend) |
| Read a decision-focused case study | [dual-GPU PCIe](docs/performance/case-studies/dual-gpu-pcie-tradeoff.md) · [1M context](docs/performance/case-studies/one-million-context-single-gpu.md) · [production gate](docs/performance/case-studies/production-gate-case-study.md) · [quantization & efficiency](docs/performance/case-studies/quantization-and-efficiency.md) |
| Check power & operating economics | [`docs/performance/power-and-efficiency.md`](docs/performance/power-and-efficiency.md) |
| See what failed, and what cannot be claimed | [`negative-results.md`](docs/performance/negative-results.md) · [`limitations.md`](docs/performance/limitations.md) |
| Check the correction history | [`docs/performance/corrections.md`](docs/performance/corrections.md) |

## Tested hardware and software

The reference platform is a **worked example, not a recommendation**. Every
figure carries its evidence class (measured-historical / verified-at-
assessment / theoretical / illustrative / owner-reported).

- **CPU / board:** AMD Threadripper PRO 5955WX (16C/32T, Zen 3, no AVX-512 —
  the engine warned "expert kernels run on AVX-2" in every run); Supermicro
  M12SWA-TF.
- **Memory:** 128 GB DDR4 ECC, quad-channel (4 × 32 GB DIMMs) — owner-confirmed
  installed configuration; the processor's supported channel count is not the
  installed configuration. Memory frequency is not stated in the retained
  evidence and is therefore not claimed.
- **GPUs:** 2× NVIDIA RTX 5090, 32,607 MiB recorded capacity each; PCIe Gen4
  x16 negotiated per GPU; **no NVLink** (GPU0↔GPU1 share a NUMA node via PCIe
  host bridges); **patched/enabled PCIe peer-to-peer between the two cards**
  (owner-confirmed, non-stock — see the hardware reference and methodology).
  Two cards are **two independent 32 GiB budgets**, not a unified 64 GiB pool.
- **Host software (campaign era):** Ubuntu 26.04.1, kernel 7.0.0-44-generic;
  NVIDIA driver 620.70.06 (all recorded benchmark runs post-date the
  615.71.09 → 620.70.06 migration; the DEC1 historical runs have unrecorded
  driver state); CUDA runtime 13.4 / driver API 13.5.
- **Engines & models:** basalt v0.6.0–v0.7.3 eras; Qwen4-35B-A3B NVFP4 packs
  and a FlashNext family. Full campaign-to-environment map, era boundaries,
  launch configurations, and the do-not-splice rules:
  [`docs/performance/hardware-and-software.md`](docs/performance/hardware-and-software.md).
  Capacity-planning method: [`docs/hardware-reference.md`](docs/hardware-reference.md).

## Selected benchmark findings

Scopes are historical and single-host; full statements and per-number
evidence IDs are in [`docs/performance/findings.md`](docs/performance/findings.md).

- **Production reliability beat peak throughput.** The fastest configuration
  to reach the reliability gate (candidate C) was **rejected** at it — the
  defining decision below.
- **Dual-GPU expert splitting is a prefill-oriented PCIe tradeoff, not free
  capacity.** Up to ~1.8× prefill at ≥250K context against decode
  regressions of 10.8–32.8% on the shipped peer ladder at 32K–500K (the
  study-recorded range extends to a 2.4% floor not itemized in the shipped
  dataset, findings.md F3); mechanism measured (12.6–74.7% of decode expert reads cross
  PCIe). Placement-policy confound disclosed; expert splitting is **not**
  tensor parallelism — no tensor-parallel measurements exist on this platform
  and none are claimed.
- **1M-token context fits one 32 GiB card.** ~11.5k tok/s cold prefill
  (87.3 s client wall, cache-miss verified), int8 KV at 12,189 B/token, peak
  VRAM 31,358–31,418 MiB of 32,607 (3.6–3.8% headroom — measured, not
  guaranteed). Quality at 1M is **retrieval only**; no million-token reasoning
  evaluation exists.
- **Two independent instances beat one big model for the measured workload:**
  1.93× aggregate decode (1,691.3 vs 878.0 tok/s) on a short-output 128K
  retrieval task — not continuous batching, not sustained long-form generation.
- **Speculative decoding is workload-conditional.** Up to 3.42× on highly-
  draftable structured prompts at 95.4% acceptance; 1.4–1.6× on
  conversational/prose fixtures; a width-2 configuration collapsed −31…−53%
  per workload into an engine auto-tuner trap (study headline: −40%).
- **Quantization tradeoffs are measured, not theoretical.** Calibrated NVFP4
  expert scales beat the standard pack; DQ8/MXFP8 arms were rejected with
  recorded mechanism; fp16 KV costs 8–10% decode / 5.4–5.9% prefill vs int8.
- **Negative results and nulls are first-class evidence.** CPU worker scaling
  8→31: zero effect. CCD pinning: verified active, zero effect. P2P head
  transport: ~2× at the microbenchmark, **zero** end-to-end gain. One 7×
  throughput collapse remains **undiagnosed** and is recorded as such.

## Single GPU vs dual GPU — the tradeoff in one chart

![Decode throughput by context: single-GPU versus dual-GPU expert split
(conv/struct/prose fixtures, 2026-12-05 campaign era). Dual-GPU trails
single-GPU decode at matched depths below 1M; at 1M the families are near
parity and struct favors dual (242/601/212 dual vs 241/543/215 single); the
placement-policy confound travels with this chart.](docs/performance/charts/decode-context.svg)

Below 1M, splitting one model across both GPUs over PCIe Gen4 x16 (no NVLink)
usually **costs** decode throughput while helping prefill at long context. The
mechanism is measured: a large share of decode-time expert reads cross PCIe
for the remote share. This is a placement-policy-confounded experiment, not a
clean GPU-count comparison, and it is **not** tensor parallelism. When the
workload is independent rather than one shared model, running **one server per
GPU** is the better scaling path (1.93× aggregate, short-output scope).
Full analysis: [case study 1](docs/performance/case-studies/dual-gpu-pcie-tradeoff.md)
· decision records [001](docs/decision-records/001-two-lanes-one-gpu-each.md) / [002](docs/decision-records/002-expert-split-not-tensor-parallel.md).

## Power consumption and efficiency — watts first

The primary presentation is **measured GPU power in watts**, with the
measurement scope on every figure. Power figures and energy figures are never
interchanged; GPU telemetry is never equated with whole-system wall power.

| Figure | Value | Scope |
|---|---|---|
| Sampled GPU power, single-GPU 1M decode runs | **535–572 W** | GPU telemetry, ~1 s sampling |
| FlashNext dual vs single (DEC8 FC2) | **≈1.78× power for ≈1.82× throughput**; ≈energy-neutral per task (0.359 vs 0.370 Wh/task) | dual 473.7 + 173.3 W (GPU0+1) vs single 364 W (GPU1); campaign record quotes 1.77×/1.82× (truncation) |
| FC1 campaign averages (DEC8) | A-stream (NVFP4) **567.6 W** avg / B-stream (MXFP8) **471.4 W** avg | GPU1 1-Hz integration, 45.7 / 15.6-min windows; arms differ in slot count (4 vs 2) and expert placement (limitations §2.22) |
| q4opt busy power (DEC8) | C **554.2 W** / A **529.4 W** avg | GPU1 busy power × wall |
| Configured GPU power limit | 600 W per card | a LIMIT — never presented as consumption |

What does **not** exist for the campaign era, stated rather than estimated:
whole-system wall power (no wall meter was connected to any benchmark run),
integrated whole-system energy, and GPU clock/throttle telemetry. These
figures are GPU telemetry — **do not** use them for PSU sizing, circuit
loading, or UPS capacity. Net-energy residuals the shipped telemetry cannot
reconcile are labelled unresolved, not attributed to a mechanism.
Full treatment: [power-and-efficiency.md](docs/performance/power-and-efficiency.md)
· charts: [power-comparisons.svg](docs/performance/charts/power-comparisons.svg)
· [gpu-power.svg](docs/performance/charts/gpu-power.svg).

## The decision that defines the project

![Production gate: candidate C measured ~+10% useful tasks/hour over the
production baseline but was rejected because its tool-class reliability
(0.833) and overall accuracy (0.9333) both sat below the 0.95 gate.](docs/performance/charts/production-gate.svg)

**The fastest configuration to reach the reliability gate was rejected —
because it failed the established reliability requirement.**

The December 2026 next-generation campaign measured candidate engine/pack
configurations against the conservative production baseline over a 900-second
mixed-tool workload stream (concurrency 4, fixed seed):

- Candidate C measured **+10% useful tasks/hour** over production baseline A
  — 3,089.2 vs 2,810.0 useful tasks/hour on the same stream window — and was
  **rejected** at the production gate.
- Gate population and threshold: tool-class reliability **0.833 (190/228 tool
  tasks)** against a **0.95** threshold. The failures were deterministic "no
  tools available" refusals, not latency (failure median 473.3 s vs pass
  median 477.2 s). Overall task accuracy, 0.9333 (798/855 tasks), also sat
  below the same 0.95 gate.
- Production kept the conservative configuration (engine v0.7.1 with the
  then-current packs) and re-verified acceptance **14/14, twice**.

A small acceptance suite is a production gate, not proof of general
reliability — and that distinction is part of the record. Production consumers
were tool-using agents: a configuration that refuses tool results is not
"faster," it is broken for the actual workload.
Full analysis: [case study 2](docs/performance/case-studies/production-gate-case-study.md)
· [decision record 005](docs/decision-records/005-production-gate-beats-peak-throughput.md).

## Complete benchmark research index

The research track is self-contained under
[`docs/performance/`](docs/performance/README.md):

| Document | Contents |
|---|---|
| [findings.md](docs/performance/findings.md) | Headline findings F1–F10 with verification levels and evidence IDs |
| [methodology.md](docs/performance/methodology.md) | Measurement classes, harness discipline, ABBA ordering, cache-artifact rule, statistics limits |
| [hardware-and-software.md](docs/performance/hardware-and-software.md) | Campaign-era provenance: engines, models, packs, drivers, launch configs, era boundaries |
| [power-and-efficiency.md](docs/performance/power-and-efficiency.md) | Power in watts (GPU-telemetry scope), energy figures with metric definitions, illustrative operating costs |
| [limitations.md](docs/performance/limitations.md) | Scope, measurement, comparability, attribution, and statistical limits |
| [negative-results.md](docs/performance/negative-results.md) | Preserved failures, nulls, and the undiagnosed platform fault |
| [corrections.md](docs/performance/corrections.md) | The study's self-corrections (C1–C21) and integration reconciliation (C22–C32) |
| [case-studies/](docs/performance/case-studies/) | Four decision-focused engineering case studies |
| [data/](docs/performance/data/) | Machine-readable sanitized dataset (evidence index + measurements + chart series) |
| [charts/](docs/performance/charts/) | Deterministically regenerated SVG visualizations + generator |

## Infrastructure architecture

![Reference architecture: a Linux host boundary contains an optional UI
layer that talks over loopback to two systemd serving lanes; lane A is
pinned to GPU 0 (endpoint 127.0.0.1:8081) and lane B to GPU 1 (endpoint
127.0.0.1:8082). Below them: per-GPU VRAM budgets, system RAM used for
expert tiering, and dedicated NVMe model storage. A dashed monitoring box
marks a separate project boundary.](docs/diagrams/reference-architecture.svg)

One serving lane per GPU. Each lane is a separate process tree with its own
service user, sandboxing, restart policy, concurrency budget, model pack, and
VRAM budget; lanes fail, restart, and upgrade independently. GPUs are never
pooled: consumer cards in this class have no NVLink, and the measured evidence
shows that splitting a model across PCIe is a tradeoff with a measured decode
cost, not free capacity. Full explanation, including the written equivalent
of the diagram: [`docs/architecture.md`](docs/architecture.md).

## Run it today — CPU-only, no GPU, no models, no network

Everything needed to validate this repository runs CPU-only (bash, Python 3
standard library, git; Docker Compose / systemd tooling are optional for the
example dry-runs):

```sh
git clone <repository-url>
cd local-ai-infrastructure
./scripts/check
```

That one command runs the structural validators, example dry-runs against
synthetic fixtures, the disclosure audit, and the negative controls. The
negative controls prove the validators reject synthetic defects — a green gate
means the checks work, not merely that files exist. Optional checks may report
an honest SKIPPED with a stated reason when tooling is missing; exit code 0 on
success. Reading this on a code-hosting site without cloning? `./scripts/check`
from the repository root is the same command.

The CPU-only [fixture runner](bench/harness/README.md) demonstrates the
benchmark-result pipeline (throughput, percentage changes, efficiency metrics,
a reliability gate that rejects a faster candidate) on clearly labeled
**synthetic** data:

```sh
python3 bench/harness/fixture_runner.py report
```

The fixture runner is new repository functionality — not the historical
harness — and contains no measured results. **It does not reproduce the
historical GPU experiments**; those required the reference-era stack
([reproduction boundary](docs/reproducing.md)).

## Operational documentation

| Topic | Document |
|---|---|
| Service management, change control | [`docs/operations/service-management.md`](docs/operations/service-management.md) |
| GPU allocation across lanes | [`docs/operations/gpu-allocation.md`](docs/operations/gpu-allocation.md) |
| Backup & power policy | [`docs/operations/backup-and-power.md`](docs/operations/backup-and-power.md) |
| Symptom → cause troubleshooting | [`docs/operations/troubleshooting.md`](docs/operations/troubleshooting.md) |
| End-to-end operator walkthrough | [`docs/operations/worked-example.md`](docs/operations/worked-example.md) |
| Monitoring integration contract | [`docs/operations/monitoring-integration.md`](docs/operations/monitoring-integration.md) |
| Hardened systemd serving-lane example | [`examples/systemd/`](examples/systemd/README.md) |
| Version-pinned UI-layer compose example | [`examples/docker/`](examples/docker/README.md) |
| Conservative operations scripts (dry-run by default) | [`examples/scripts/`](examples/scripts/README.md) |

## Limitations

- Historical evidence is single-host, campaign-era, and engine-specific;
  every figure carries its caveats by reference.
- 1M-context quality evidence is retrieval-only; no long-context reasoning
  evaluation exists.
- No tensor-parallel measurements exist on the reference platform; none is
  claimed. No measured PCIe Gen5 comparison exists (the platform is Gen4 x16).
- No multi-day replication exists; no whole-system wall-power measurement
  exists for the campaign era, and none is estimated.
- One historical platform fault remains undiagnosed and is recorded as such.
- The reference platform's DIMM configuration (quad-channel, 4 × 32 GB DDR4
  ECC) is owner-confirmed; memory frequency is not claimed (not in retained
  evidence). The patched/enabled PCIe peer-to-peer configuration is
  owner-confirmed and non-stock; results may differ on an unmodified
  installation.

## Attribution

- The inference engine referenced in examples and decision records (basalt)
  is third-party work: [jesdga95/basalt](https://github.com/jesdga95/basalt),
  a fork of [Strata](https://github.com/Niko1221/Strata) by its respective
  authors. The repository owner did not author the engine. The owner's
  contributions are deployment, configuration, measurement, integration,
  administration, and operations.
- Upstream model checkpoints and drafter artifacts are referenced by public
  identifier with attribution; no engine source code or model files are
  redistributed here.
- Third-party project names and trademarks belong to their respective owners.

## License

MIT. Copyright (c) 2026 Austin Thorne. See [LICENSE](LICENSE).

## Authorship and AI assistance

Documentation and code in this repository were developed with AI assistance
under the direction of the repository owner. All engineering decisions,
acceptance gates, rejections, and priorities are the owner's and are recorded
as such. Every published number traces to a cited artifact; negative results,
self-corrections, and unresolved faults are preserved rather than polished
away.
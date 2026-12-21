# Local AI Infrastructure & Inference Benchmarks

[![CI](https://github.com/thornetech/local-ai-infrastructure/actions/workflows/ci.yml/badge.svg)](https://github.com/thornetech/local-ai-infrastructure/actions/workflows/ci.yml)
[![Pages](https://github.com/thornetech/local-ai-infrastructure/actions/workflows/pages.yml/badge.svg)](https://github.com/thornetech/local-ai-infrastructure/actions/workflows/pages.yml)

![Rendered public dashboard: hero statistics, sidebar section navigation, and evidence-linked chart cards over the 3,212-measurement benchmark dataset](docs/screenshots/dashboard-hero.png)

A dual-GPU Linux inference platform built to evaluate how hardware
configuration, model optimization, concurrency, and operational
safeguards affect inference workloads, documented as a deployable
two-lane serving reference architecture plus the measured evidence
behind every choice.

This project documents the architecture, deployment practices, and
engineering decisions behind a self-hosted inference environment using
two RTX 5090 GPUs. Five benchmark campaign generations plus three
v0.8.0-era campaigns (2026-12-18→20) produced 3,212 measurements
covering throughput, time-to-first-token latency, memory
capacity, GPU power in watts, and production task reliability,
reconciled into a machine-readable dataset where each headline number
traces to a cited artifact with its scope, derivation, and limits. The
research inventory also preserves earlier historical work from the
pre-basalt NInfer era.

**Interactive dashboard:** [thornetech.github.io/local-ai-infrastructure](https://thornetech.github.io/local-ai-infrastructure/):
the chart-first research view of the same dataset (46 visualizations: GPU
scaling, context scaling, concurrency, power in watts, whole-system AC power, reliability, and the recent v0.8.0 → v0.10.0 campaign eras).
Offline copy: [`docs/performance/dashboard/`](docs/performance/dashboard/README.md).

**Interactive explorer:** [thornetech.github.io/local-ai-infrastructure/explorer](https://thornetech.github.io/local-ai-infrastructure/explorer):
filter, inspect, compare (2–4 configurations), and download the
3,212-measurement benchmark dataset across every campaign era —
multi-select filters, research paths, URL-shareable state, CSV/JSON
export (single static page). Offline copy:
[`docs/performance/explorer/`](docs/performance/explorer/README.md).

## 30-second tour

1. **Topology** — [reference architecture](docs/diagrams/reference-architecture.svg):
   one systemd serving lane per GPU, independent VRAM budgets, no PCIe model split.
2. **Signature finding** — [production gate beats peak throughput](docs/performance/case-studies/production-gate-case-study.md):
   the fastest candidate measured +10% useful tasks/hour and was rejected at
   the 0.95 tool-class reliability gate.
3. **The data** — [interactive explorer](https://thornetech.github.io/local-ai-infrastructure/explorer/):
   start from a featured research path (Muse Glimmer vs Qwen4, single vs dual
   GPU, quantization packs, power & efficiency) or filter all 3,212
   measurements.

## Architecture

![Reference architecture: an optional UI layer talks over loopback to two
systemd serving lanes, one pinned per GPU (127.0.0.1:8081 / :8082); below
them per-GPU VRAM budgets, system RAM for expert tiering, and dedicated
NVMe model storage; a dashed box marks the separate monitoring boundary.
](docs/diagrams/reference-architecture.svg)

One serving lane per GPU: a separate process tree with its own service
user, sandboxing, restart policy, concurrency budget, model pack, and VRAM
budget. Lanes fail, restart, and upgrade independently. GPUs are not
pooled: consumer cards in this class have no NVLink, and splitting a
model across PCIe has a measured decode cost. Full explanation:
[`docs/architecture.md`](docs/architecture.md).

## Selected engineering findings

Scopes are historical and single-host; full statements and per-number
evidence IDs are in [`docs/performance/findings.md`](docs/performance/findings.md).

- **Production reliability beat peak throughput.**
  The fastest candidate to reach the reliability gate measured **+10%
  useful tasks/hour** over baseline (3,089.2 vs 2,810.0 useful tasks, same
  900-second mixed-tool stream) and was **rejected** at the 0.95 tool-class
  gate (0.833, 190/228 tool tasks); the failures were deterministic tool
  refusals, not latency. Production kept the conservative configuration.
  [Case study](docs/performance/case-studies/production-gate-case-study.md) ·
  [record 005](docs/decision-records/005-production-gate-beats-peak-throughput.md)
- **Dual-GPU expert splitting is a prefill-oriented PCIe tradeoff.** Up to
  ~1.8× prefill at ≥250K context against 10.8–32.8% decode regressions on
  the shipped ladder (corrected study range 2.4–32.8%, config-dependent;
  findings F3); 12.6–74.7% of decode expert reads cross PCIe. Placement-
  policy confound disclosed; expert splitting is **not** tensor
  parallelism, and no tensor-parallel measurements exist on this platform.
  [Case study](docs/performance/case-studies/dual-gpu-pcie-tradeoff.md) ·
  [record 002](docs/decision-records/002-expert-split-not-tensor-parallel.md)
- **Two independent instances outperformed one shared-model instance for
  the measured workload:** 1.93× aggregate decode (1,691.3 vs 878.0 tok/s)
  on a short-output 128K retrieval task — not continuous batching, not
  sustained long-form generation; two independent instances of the SAME
  model vs ONE of that model (findings F4), not tensor parallelism and not
  a model split across GPUs.
  [Record 001](docs/decision-records/001-two-lanes-one-gpu-each.md)
- **1M-token context fits one 32 GiB card.** ~11.5k tok/s cold prefill
  (cache-miss verified), int8 KV at 12,189 B/token, peak VRAM
  31,358–31,418 MiB of 32,607 (3.6–3.8% headroom). The 996,223-token
  reproduction prompt and the exact 10⁶ fixture are distinct recorded
  identities (findings F1). Quality at 1M is **retrieval only**; no
  million-token reasoning evaluation exists.
  [Case study](docs/performance/case-studies/one-million-context-single-gpu.md)
- **Speculative decoding is workload-conditional.** Up to 3.42× on highly
  draftable structured prompts at 95.4% acceptance; 1.4–1.6× on
  conversational/prose fixtures; a width-2 configuration collapsed
  −31…−53% per workload into an engine auto-tuner trap.
  [Record 004](docs/decision-records/004-speculative-decoder-selection.md)

### Recent single-GPU studies (`v0.8.0` – `v0.10.0`)

- **Basalt `v0.8.0` & RadixArk section isolation:** +5–9% decode and −2.7 GiB VRAM on the same pack; `official-nvfp4` reaches 39.5k prefill / 1,354 struct decode (`6/7` tool probe), and section-transplant isolation proves the `P2` refusal is a code × layout-rounding interaction. [Report](docs/performance/basalt-v0.8.0-single-gpu.md)
- **Domain-adapted DFlash2 & model soup (`v0.10.0`):** Low-LR (`5e-5`) warm-start fine-tuning + 50/50 weight interpolation (`soup_a050`) verified 5/5 byte-identical lossless; `v0.10.0` + `soup_a050` hits 695.7 conv / 1,432.7 struct / 539.0 prose tok/s (the Phase-2 full-training arm was a negative result — warm-start forgetting, not promoted). [Case study](docs/performance/case-studies/dflash2-domain-adaptation.md)
- **Muse Glimmer 1.5 30B vs Qwen4-35B-A3B (`v0.10.0`):** dense 30B NVFP4
  (`19–20 GiB` VRAM; `1,810.9` agg tok/s at `c=64`, Muse configured
  `--max-running 64`; Qwen4 untested above its `--max-running 4`, so no
  comparative winner is declared) vs MoE 35B-A3B (`2.8×` prefill, `3×`
  task latency, `4.9–7.1×` long-context retrieval).
  [Case study](docs/performance/case-studies/muse-glimmer-vs-qwen4.md)
- **GPU power is reported in watts, scoped per figure.** Sampled
  single-GPU 1M decode runs: 535–572 W (GPU telemetry, ~1 s sampling); the
  configured 600 W per-card limit is never presented as consumption, and
  GPU telemetry is never equated with whole-system wall power. Whole-system
  AC wall telemetry (2026-10-27→12-17, 99.878% of span supported) is
  retrospective correlation, published with explicit scope labels; no
  electricity-cost figures are published.
  [Power & efficiency](docs/performance/power-and-efficiency.md)

Negative results are published alongside the findings: CPU worker scaling
8→31 and CCD pinning had zero measured effect; P2P head transport gained
~2× at the microbenchmark but **zero** end-to-end; one 7× throughput
collapse remains **undiagnosed**
([negative-results.md](docs/performance/negative-results.md)).

## The tradeoff in one chart

![Decode throughput by context: single-GPU versus dual-GPU expert split
(conv/struct/prose fixtures, 2026-12-05 campaign era). Dual-GPU trails
single-GPU decode at matched depths below 1M; at 1M the families are near
parity and struct favors dual (242/601/212 dual vs 241/543/215 single); the
placement-policy confound applies to this comparison.](docs/performance/charts/decode-context.svg)

Below 1M, splitting one model across both GPUs over PCIe Gen4 x16 (no
NVLink) usually **costs** decode throughput while helping prefill at long
context. When the workload is independent rather than one shared model,
running **one server per GPU** is the better scaling path (1.93×
aggregate, short-output scope).

## Reference hardware and research scope

The reference platform is a **worked example, not a recommendation**. It
is not a product or a hosted service, and no configuration here is claimed
to be universally optimal. The historical evidence is single-host,
campaign-era, and engine-specific. Every figure carries an evidence class:
measured-historical, verified-at-assessment, theoretical, illustrative, or
owner-reported.

- **Platform:** Supermicro M12SWA-TF; AMD Threadripper PRO 5955WX (16C/32T,
  Zen 3, no AVX-512); 128 GB DDR4 ECC RDIMM quad-channel (4 × 32 GB
  Kingston KSM32RD8/32MFR, 3200 MT/s configured per current inspection);
  2× NVIDIA RTX 5090, 32 GiB each, PCIe Gen4 x16 per GPU, **no NVLink**.
  Two cards are two independent 32 GiB budgets, not a unified 64 GiB pool.
- **Non-stock configuration:** patched/enabled PCIe P2P between the two
  cards and LACT VRAM-overclock plus custom fan-curve tuning. Inspection
  clock readings are spot values, not sustained benchmark clocks; no
  stock-performance claim is made, and results may differ on an
  unmodified installation. Current inspection, owner-confirmed history,
  and campaign-era evidence are kept distinct. Full provenance and era
  boundaries:
  [`hardware-and-software.md`](docs/performance/hardware-and-software.md).
- **Software evaluated:** basalt engine v0.6.0 → v0.7.3 eras (third-party;
  production pin v0.7.1); Qwen4-35B-A3B NVFP4 packs (calibrated RadixArk,
  standard, DQ8) and a FlashNext model family; Ubuntu 26.04.1, kernel
  7.0.0-44-generic, NVIDIA driver 620.70.06, CUDA runtime 13.4.
- **Evidence scale:** ~100 experiment directories · ~350+ cells · ~430+
  invocations · ≥14,300 token-accounted requests · ≥212M prompt tokens
  (one campaign, verified floor) · ~44,460 retained telemetry samples ·
  five campaign generations with retained measurements plus three
  v0.8.0-era campaigns (2026-12-18→20) (plus the pre-basalt NInfer era;
  nine eras total). Counting units and full extent:
  [`inventory.md`](docs/performance/inventory.md).

Dataset: **4497 measurements** · **177 evidence records** · **19 charts** · **24 chart datasets** · **17 telemetry windows** · **1220 repetition records** · **442 historical-reference records** · **16 research categories**

## The 16 research categories

Each category is a generated, evidence-backed result table set: question,
configuration, methodology, tables, charts, interpretation, limitations,
evidence references, and downloadable sanitized measurements.

<details>
<summary>All 16 research categories (generated, evidence-backed)</summary>

[01 model & engine](docs/performance/categories/01-model-engine-comparisons.md) ·
[02 decode throughput](docs/performance/categories/02-decode-throughput.md) ·
[03 prefill throughput](docs/performance/categories/03-prefill-throughput.md) ·
[04 single vs dual GPU](docs/performance/categories/04-single-vs-dual-gpu.md) ·
[05 context scaling](docs/performance/categories/05-context-length-scaling.md) ·
[06 quantization](docs/performance/categories/06-quantization.md) ·
[07 speculative decoding](docs/performance/categories/07-speculative-decoding.md) ·
[08 concurrent serving](docs/performance/categories/08-concurrent-serving.md) ·
[09 GPU power](docs/performance/categories/09-gpu-power-consumption.md) ·
[10 VRAM & memory](docs/performance/categories/10-vram-and-system-memory.md) ·
[11 quality & reliability](docs/performance/categories/11-quality-and-reliability.md) ·
[12 upgrade regressions](docs/performance/categories/12-engine-upgrade-regressions.md) ·
[13 CPU & system tuning](docs/performance/categories/13-cpu-and-system-tuning.md) ·
[14 P2P & PCIe](docs/performance/categories/14-p2p-and-pcie.md) ·
[15 negative & inconclusive](docs/performance/categories/15-negative-inconclusive.md) ·
[16 whole-system AC wall power](docs/performance/categories/16-whole-system-ac-wall-power.md)

</details>

## Validate the repository (CPU-only: no GPU, no models, no network)

Prerequisites: **bash, Python 3 (standard library only; no third-party
packages), git**. Optional tooling (shellcheck, systemd-analyze, docker
compose) upgrades specific checks; when missing, the gate reports
`SKIPPED` with the reason.

```sh
git clone https://github.com/thornetech/local-ai-infrastructure.git
cd local-ai-infrastructure
./scripts/check
```

One command: structural validators, example dry-runs against synthetic
fixtures, the disclosure audit, and negative controls that prove the
validators reject synthetic defects. Exit code 0 on success.

The CPU-only [fixture runner](bench/harness/README.md) demonstrates the
benchmark-result pipeline (throughput, percentage changes, efficiency, a
reliability gate that rejects a faster candidate) on clearly labeled
**synthetic** data: `python3 bench/harness/fixture_runner.py report`. It is
new repository functionality and **does not reproduce the historical GPU
experiments**, which required the reference-era stack
([reproduction boundary](docs/reproducing.md)).

## Documentation and operational examples

The repository combines four facets: the reference architecture,
operational examples and runbooks, the empirical research track, and
evidence-based engineering decision records:

| You want to… | Go to |
|---|---|
| Read the whole research track | [`docs/performance/`](docs/performance/README.md) — findings F1–F13, methodology, limitations, corrections, charts |
| Inspect the raw dataset | [`measurements.csv`](docs/performance/data/measurements.csv) · [`evidence-index.csv`](docs/performance/data/evidence-index.csv) · [`schema.md`](docs/performance/data/schema.md) |
| See what failed / cannot be claimed | [`negative-results.md`](docs/performance/negative-results.md) · [`limitations.md`](docs/performance/limitations.md) |
| Run the operations runbooks | [`docs/operations/`](docs/operations/service-management.md) — service management, GPU allocation, backup & power, troubleshooting, worked example, monitoring |
| Install the hardened systemd serving lane | [`examples/systemd/`](examples/systemd/README.md) |
| Install the version-pinned compose example | [`examples/docker/`](examples/docker/README.md) |
| Use the conservative operations scripts | [`examples/scripts/`](examples/scripts/README.md) — dry-run by default, never actuates |

## Attribution

- The inference engine (basalt) is third-party software:
  [jesdga95/basalt](https://github.com/jesdga95/basalt), a fork of
  [Strata](https://github.com/Niko1221/Strata). This repository covers
  deployment, configuration, measurement, and operations; it does not
  redistribute engine source code or model files.
- The non-stock PCIe peer-to-peer support uses upstream third-party work:
  the campaign-era NVIDIA open kernel module (620.70.06) is
  [QuixiAI/open-gpu-kernel-modules](https://github.com/QuixiAI/open-gpu-kernel-modules),
  Eric Hartford's fork derived from the tinygrad P2P work; the historical
  615.71.09 driver used an
  [EKI-INDRADI/open-gpu-kernel-module-ai-patch](https://github.com/EKI-INDRADI/open-gpu-kernel-module-ai-patch)
  checkout. No stock-versus-patched comparison is claimed, and upstream
  benchmark results are not incorporated into this repository's dataset.
- Upstream model checkpoints and drafter artifacts are referenced by public
  identifier with attribution. Third-party project names and trademarks
  belong to their respective owners.

## License

MIT. Copyright (c) 2026 Austin Thorne. See [LICENSE](LICENSE).

## Authorship and AI assistance

Documentation and code in this repository were developed with AI assistance;
the repository owner directs the work and owns all engineering decisions,
acceptance gates, rejections, and priorities. Every published number traces
to a cited artifact, and negative results, corrections, and unresolved
faults are included as recorded.
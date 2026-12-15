# 14. P2P and PCIe experiments

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

What does this platform's **non-stock PCIe peer-to-peer** support actually
buy — at the connectivity layer, the microbenchmark layer, and the
application layer? This category keeps the three layers strictly distinct:
it is the cleanest micro-vs-application story in the evidence base.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (32,607 MiB recorded capacity each;
  GPU0 MSI board, VBIOS 98.02.2E.40.A0; GPU1 PNY board, VBIOS
  98.02.2E.40.0D); **PCIe Gen4 x16 negotiated per GPU; no NVLink**;
  GPU0↔GPU1 on the same NUMA node via PCIe host bridges. This is a Gen4
  x16 platform: **no PCIe Gen5 measurement exists here** (platform
  ceiling). Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Non-stock P2P support — documented prominently.** The platform runs
  patched/enabled PCIe P2P between the two cards; results may differ on
  an unmodified installation. **Provenance (credited to upstream):** the
  campaign-era driver (620.70.06; DEC4/DEC5/DEC7/DEC8 all post-date the
  2026-12-04 migration) is the upstream **QuixiAI/open-gpu-kernel-
  modules** fork — Eric Hartford's fork of the NVIDIA open GPU kernel
  modules, derived from the tinygrad P2P work — source commit
  `40b9ec2a177433fa9c22c9c96295ef177661caed` (2026-11-28, branch main,
  clean tree). The retained compiled `nvidia.ko` and the installed
  `nvidia.ko` are SHA-256-identical, so **installed-module provenance is
  strongly established** (the full module hash is retained in the private
  provenance record and is not published here). The **historical**
  615.71.09 driver (DEC1/Nov-30 era) originated from a separate
  `EKI-INDRADI/open-gpu-kernel-module-ai-patch` checkout with local CXL
  compatibility changes — do **not** attribute the QuixiAI 620.70.06
  driver to campaigns that predate its installation. This is third-party
  work: the owner's contribution is deployment, configuration,
  measurement, integration, administration, and operations — not
  authoring the kernel module.
- **Platform-level vs engine-level (the load-bearing distinction):**
  platform-level GPU P2P was enabled **consistently throughout
  benchmarking** (owner-confirmed) and is independently confirmed present
  now by system inspection (`nvidia-smi topo -p2p r`/`w`: GPU0→GPU1 OK,
  GPU1→GPU0 OK); per-campaign driver-level enablement was not separately
  recorded in artifacts. Engine-level transport experiments enabled/
  disabled particular data paths per arm (the DEC4 A/B's host-staged /
  mapped-host arms explicitly did **not** use P2P) — an engine-
  configuration choice, not a change in platform P2P availability.
- **Platform disclosure (three provenance classes, not collapsed):**
  (1) current system inspection (2026-12-15); (2) owner-confirmed
  historical configuration; (3) campaign-retained configuration. Memory:
  all four DIMMs configured at **3200 MT/s** per current inspection
  (Kingston KSM32RD8/32MFR, 4 × 32 GB, quad-channel ECC RDIMM); campaign
  artifacts do not log memory operating speed. GPU tuning: GPU0 MSI /
  GPU1 PNY boards both run non-stock owner-configured LACT VRAM
  overclocking + custom fan curves (current memory-clock readings are
  inspection spot readings, NOT sustained benchmark clocks; exact offsets
  and historical per-campaign applicability under separate investigation —
  no stock-performance claim). No physical hardware changes occurred
  between benchmark configurations (owner-confirmed). All Qwen4/
  FlashNext campaigns used basalt (owner-confirmed; build stamps
  retained); the December 1 historical record attribution remains
  UNRESOLVED (C34).

## Methodology

Three layers are kept distinct and never collapsed: (1) **platform
connectivity** — PCIe Gen4 x16 per GPU, no NVLink, same NUMA via host
bridges; (2) **enabled P2P** — direct GPU-to-GPU PCIe transfers,
verified at microbenchmark level; (3) **engine-level utilization** — what
the engine actually did with peer paths in a real decode. Transport mode
was asserted per run from engine logs (`host-staged` vs `direct-pitched`);
greedy identity was checked by SHA256 of 400-token outputs across arms;
peer-transport stress ran up to 5000 windows with bitwise parity checks
and per-window cudaEvent timing. The DEC4 A/B used an env-gated
**experimental build with no build stamp** (`de2c27d1`) — identical-
checkout attribution is inference, and the A/B is not a stock-vs-patched
comparison: it toggled engine-level P2P data paths **on a patched
platform**. **No stock-versus-patched comparison is claimed** (no
retained local stock-vs-patched measurement exists), and **upstream
benchmark results are not incorporated** into the empirical dataset.

## Results

### Three-layer verdict card

**Three-layer P2P verdict card (connectivity / enabled / engine)**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 |  | expert_reads_over_pcie_pct |  | % |
| DEC4-FLASHNEXT |  | decode_delta_p2p_ab | 1 | % |
| DEC4-FLASHNEXT |  | pcie_h2d_bandwidth |  | GB/s |
| DEC4-FLASHNEXT |  | peer_copy_bandwidth |  | GB/s |

The cleanest micro-vs-application story: peer staged-copy 24.8–25.1 GB/s (microbenchmark); head-transport ~2× faster peer copy (T=1 23.969 vs 51.381 µs; T=8 134.414 vs 265.140; parity PASS; greedy identity SHA256-identical); engine-level ZERO end-to-end gain (~1% noise). NO P2P inference-speedup claim exists. Non-stock: upstream third-party patch (credited); installed-build provenance under verification.

The verdict reads down the layers: connectivity present (Gen4 x16, no
NVLink); P2P enabled and microbenchmark-verified; engine utilization
showed **zero end-to-end decode gain** — so no deployment claim depends
on P2P and **no P2P inference-speedup claim exists**.

### Head-transport A/B and timing distributions

**Head-transport A/B and timing distributions**
| experiment | metric | value | unit | workload |
|---|---:|---:|---:|---:|
|  | mxfp8_energy_per_useful_task_wh | 0.1576 | Wh | MXFP8 arm net Wh per useful task (its only measured win: -10.4% vs NVFP4 arm 0.1759) |
|  | flashnext_dual_useful_per_hour | 1707.7 | useful/h | FC2 FlashNext dual useful tasks/hour |
|  | useful_tasks_per_hour_stream | 3089.2 | useful/h | q4opt W2 900 s stream, candidate C (v0.7.3 + official NVFP4) |
|  | flashnext_dual_latency_p50_s | 465.5 | s | FC2 FlashNext dual latency p50 |
|  | w1_energy_per_useful_task_delta_pct | -29.2 | % | q4opt W1 (v0.7.1 window) energy per useful task, B vs A |
|  | q4opt_c_busy_power_w | 554.2 | W | q4opt config C GPU1 busy power (Wh/task input) |
|  | q4opt_a_busy_power_w | 529.4 | W | q4opt config A GPU1 busy power (Wh/task input) |
| DEC7-CACHE | warm_reuse_pct | 99.9 | % | session |
| DEC7-CACHE | warm_reuse_pct | 0.0 | % | crosschat |
| DEC7-CACHE | reuse_pct | 0.0 | % | concurrent_cached |
| DEC7-CACHE | warm_reuse_pct | 99.9 | % | session |
| DEC7-CACHE | warm_reuse_pct | 0.0 | % | crosschat |
| DEC7-CACHE | reuse_pct | 0.0 | % | concurrent_cached |
| DEC7-CACHE | warm_reuse_pct | 99.9 | % | session |
| DEC7-CACHE | warm_reuse_pct | 0.0 | % | crosschat |
| DEC7-CACHE | reuse_pct | 0.0 | % | concurrent_cached |
| DEC7-CACHE | warm_reuse_pct | 99.9 | % | session |
| DEC7-CACHE | warm_reuse_pct | 0.0 | % | crosschat |
| DEC7-CACHE | reuse_pct | 49.955 | % | concurrent_cached |
| DEC8-CACHE | cold_reuse_pct | 0.0 | % | cache cold q4opt-q1/a |
| DEC8-CACHE | warm_reuse_pct | 0.0 | % | cache warm q4opt-q1/a |
| DEC8-CACHE | cold_reuse_pct | 0.0 | % | cache cold q4opt-q1/b |
| DEC8-CACHE | warm_reuse_pct | 99.92 | % | cache warm q4opt-q1/b |
| DEC8-CACHE | cold_reuse_pct | 0.0 | % | cache cold q4opt-q2/c |
| DEC8-CACHE | warm_reuse_pct | 99.92 | % | cache warm q4opt-q2/c |
| DEC8-CACHE | cold_reuse_pct | 0.0 | % | cache cold w1/a |
| DEC8-CACHE | warm_reuse_pct | 0.0 | % | cache warm w1/a |
| DEC8-CACHE | cold_reuse_pct | 0.0 | % | cache cold w1/b |
| DEC8-CACHE | warm_reuse_pct | 99.92 | % | cache warm w1/b |
| DEC8-STREAMS | useful_tasks_per_hour | 3111.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 1444.24 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 2617.79 | s | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | 2865.3 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 472.38 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 885.59 | s | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | 938.9 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 470.66 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 997.27 | s | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | 1707.7 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 465.5 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 869.76 | s | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | 2810.0 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 493.18 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 900.03 | s | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | 2363.0 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 482.08 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 914.41 | s | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | 3089.2 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 458.02 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 867.93 | s | mixed-tool stream |
| DEC8-STREAMS | useful_tasks_per_hour | 1983.4 | useful/h | mixed-tool stream |
| DEC8-STREAMS | latency_p50_s | 479.02 | s | mixed-tool stream |
| DEC8-STREAMS | latency_p95_s | 932.44 | s | mixed-tool stream |
| DEC8-W1-STREAM | useful_tasks_per_hour | 2889.1 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | latency_p50_s | 1263.36 | s | mixed-tool stream |
| DEC8-W1-STREAM | latency_p95_s | 2528.33 | s | mixed-tool stream |
| DEC8-W1-STREAM | useful_tasks_per_hour | 4272.1 | useful/h | mixed-tool stream |
| DEC8-W1-STREAM | latency_p50_s | 1333.58 | s | mixed-tool stream |
| DEC8-W1-STREAM | latency_p95_s | 2585.87 | s | mixed-tool stream |

µs distributions (mean/median/p90) per T=0..8 × early/late × 2 transports × 2 reps are retained detail (e.g. host early T=0 mean 3476.989 µs, p90 5361.824). The experimental engine had no build stamp (de2c27d1 unstamped).

The A/B microbenchmark showed ~2× at every T (T=1: 23.969 vs 51.381 µs;
T=8: 134.414 vs 265.140 µs; parity PASS) and greedy identity PASS
(SHA256-identical 400-token outputs) — but end-to-end decode delta was
~1% = **NULL**: the head hand-off is off the 400-token cold-decode
critical path. The retained µs timing distributions (mean/median/p90 per
T×phase×transport×rep, 5000-window runs) complete the picture: e.g. host
early T=0 n=2839, mean 3476.989 µs, median 3447.264, p90 5361.824.

### Peer stress results

**Peer-transport stress (bitwise parity, no-hang)**
_No rows matched._

500/2000-window stress runs: no hang, 0 aborted, bitwise equal (mapped-host vs direct-vram). Duplicate-dir fact published (negative-results item 11). Correctness evidence beyond the published summary.

Retained stress detail beyond the published summary: 500/2000-window
runs, 0 aborted, bitwise-equal results on both transports (mapped-host
vs direct-vram); kernel-level combine/route µs detail (combine T=1
14.50 µs/launch; route+grouped T=1 14.02 µs) is retained. The
transport verdict is T-dependent with **no winner**: direct-vram wins
only T=1–2; mapped-host wins T≥5 and aggregate wall.

### PCIe probes and expert reads over PCIe

**PCIe probes and expert-reads-over-PCIe**
| metric | value | unit | campaign | workload |
|---|---:|---:|---:|---:|
| expert_reads_over_pcie_pct |  | % | DEC5-QWEN4 | decode expert-read placement across dual/peer runs |
| pcie_h2d_bandwidth |  | GB/s | DEC4-FLASHNEXT | PCIe host-to-device (engine probe, pcie_frac 0.55) |

PCIe probe 27.3–28.4 GB/s; Gen4 x16 negotiated; no NVLink; no Gen5 data (platform ceiling Gen4 x16). Expert-reads-over-PCIe 12.6–74.7% overall (C7 corrected). H100 APM logs excluded (wrong host).

Chart: [pcie-expert-reads.svg](../charts/pcie-expert-reads.svg)
(share of decode-time expert reads crossing PCIe, by run family). In
dual/peer decode, **12.6–74.7% of expert reads cross PCIe/other-GPU**
overall (C7-corrected range; plotted final-scaling dual runs 22.8–37.5%;
cache-experiment dual runs 65.7–74.7%) — the measured mechanism behind
the dual-GPU decode cost in
[category 04](04-single-vs-dual-gpu.md). PCIe probe 27.3–28.4 GB/s;
peer staged-copy 24.8–25.1 GB/s (M098).

## Interpretation

- The three-layer record is the repository's cleanest micro-vs-
  application lesson: a ~2× faster peer copy at the microbenchmark
  produced **zero** end-to-end gain because the path it accelerated is
  not on the critical path of the measured workload. Capability ≠
  utilization ≠ application performance.
- Expert reads over PCIe are the real measured cost of expert placement
  on this Gen4 x16, no-NVLink platform — and they are a placement-policy
  consequence, not a P2P dependency: later campaigns' dual-GPU work used
  engine-side expert placement over PCIe and is not P2P-dependent.
- The P2P experiments ran on a patched, non-stock platform with an
  unstamped experimental build; the results constrain what *this*
  platform's P2P support buys, and nothing more. No claim transfers to
  stock installations, and no upstream project's benchmark results are
  mixed in.
- The zero-end-to-end-gain result is itself a preserved negative result
  ([category 15](15-negative-inconclusive.md)): microbenchmark wins do
  not automatically become end-to-end wins.

## Limitations

- The DEC4 A/B experimental engine had **no build stamp** (`de2c27d1`);
  identical-checkout attribution is inference.
- No stock-versus-patched comparison exists; the A/B toggled engine-level
  paths on a patched platform. Upstream benchmark results are not
  incorporated.
- Per-campaign driver-level P2P enablement was not separately recorded in
  artifacts; platform-level enablement throughout benchmarking is
  owner-confirmed and currently system-verified — the three provenance
  classes (current inspection / owner-confirmed history / campaign-retained
  configuration) are not collapsed.
- **H100 APM logs are EXCLUDED** from this evidence base (wrong host —
  a different machine's cuda-samples output, provenance unknown).
- No PCIe Gen5 data exists (platform ceiling Gen4 x16); a Gen5 comparison
  would require different hardware.
- GPU1 VRAM bandwidth was never measured (documented gap).
- The expert-read range spans recorded dual/peer configurations with
  different expert-cache layouts; the 1M peer prompt-split win exists in
  exactly one recorded layout (int8 expert-cache 2048+8192).
- The head-transport identity/stress results are single-campaign (DEC4)
  measurements on an engine era that did not carry forward.

## Evidence

- Evidence records: RC1-S05 (peer staged-copy bandwidth), RC1-R36 (P2P
  head-transport A/B), RC1-R10 (expert reads, C7-corrected range), plus
  Phase 6J recovery records (peer stress, timing distributions,
  kernel-level detail) in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/chart-data/`](../data/chart-data/) (pcie-expert-reads
  series).
- Provenance and credit: [hardware-and-software.md](../hardware-and-software.md)
  (patched/enabled P2P section); methodology:
  [methodology.md](../methodology.md) §5; the zero-gain null:
  [negative-results.md](../negative-results.md) §2; C7:
  [corrections.md](../corrections.md).
- Interactive view: [benchmark explorer](../explorer/index.html).
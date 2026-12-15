# Case study 1 — Dual-GPU PCIe performance tradeoffs

## Executive summary

Splitting one ~35B-class MoE model across two RTX 5090s over PCIe Gen4
x16 (no NVLink) buys **prefill throughput and costs decode throughput**.
Measured on the reference platform (2026-12-05 campaign era): dual-peer
cold prefill runs **1.5–1.8× single-GPU at ≥250K context** (1M: 48.327 s
vs 87.744 s = 1.82×; serve-line rates 20,860–20,938 vs 11,536–11,556
tok/s = 1.81×), while decode is **2.4–32.8% slower at 32K–500K** depending
on configuration, reaching near parity only at 1M. The mechanism is
recorded, not guessed: **12.6–74.7% of decode expert reads cross
PCIe/other-GPU** in the recorded dual/peer configurations (plotted
final-scaling dual runs: 22.8–37.5%; cache-experiment dual runs:
65.7–74.7%), versus every expert resident on single-GPU runs.

Two honest boundaries travel with every number here: the compared arms
differ in **expert-placement policy as well as GPU count** (the engine
warned "device-planned MoE tail is off" on dual runs), and all Qwen4
dual evidence is **0.6.2-era** — a 0.7.x-era Qwen4 dual retest was
skipped. Expert splitting is NOT tensor parallelism (no TP measurements
exist on this platform), and the two 32 GiB cards are NOT a unified 64 GiB
pool.

## Engineering question

When does putting more GPUs behind one model help on a Gen4-x16, no-NVLink
workstation, and when does it hurt? Sub-questions: context-length
sensitivity of prefill vs decode; the PCIe cost of remote expert reads;
layer-split vs peer placement; independent serving instances as the
alternative capacity strategy; what the later engine era changed (and for
which model family). Decision criteria: prefill wall-time and throughput
at 32K–1M; decode tok/s at matched depths; expert-read PCIe share;
aggregate throughput of two independent instances.

## Motivation

The reference platform has two 32 GiB consumer GPUs on a workstation
board whose ceiling is PCIe Gen4 x16 per card, same NUMA node, no NVLink
(platform facts; measured H2D 27.3–28.4 GB/s, peer staged copy
24.8–25.1 GB/s). MoE expert weights can be placed across devices, but
every remote expert read becomes a PCIe transaction during decode. Before
committing the platform's second GPU to model splitting, the tradeoff had
to be measured — especially the interaction with context length, where
prefill dominates wall time and expert-cache residency shifts.

## Hardware and software environment

- Reference workstation: Threadripper PRO 5955WX; 128 GiB DDR4; 2× RTX
  5090 (32,607 MiB each); PCIe Gen4 x16 negotiated per GPU; no NVLink;
  dedicated NVMe storage; driver 620.70.06; CUDA runtime 13.4.
- Engine: basalt 0.6.2 @ `0b31983148` (DEC5 era).
- Model: Qwen4-35B-A3B RadixArk NVFP4 pack (sha256 `d8766aa8…`), KV int8,
  DFlash2 spec-8 drafter (control arms: built-in MTP).
- Topologies exercised: single GPU 0; dual peer (gpu-share 1;1 and
  0.60/0.40 variants); dual layer-split (K=19: CUDA0 layers 0–18 / CUDA1
  19–39; and layers 20–39 on GPU1); two independent instances (one per
  GPU, `--max-running 1` each).
- Recorded launch args exist for the cache experiment (command.json) and
  the final-validation runs; other dual runs are reconstructable from
  engine-log lines only. Full provenance:
  [`../hardware-and-software.md`](../hardware-and-software.md).

## Hypothesis / decision criteria

Hypothesis: expert splitting helps prefill (both GPUs' HBM aggregate
bandwidth and the peer link feed a compute-bound prefill) and hurts decode
(memory-bound expert reads that cross PCIe at ~25 GB/s instead of ~1.5
TB/s-class VRAM bandwidth). The effect should grow with context length
(larger expert caches, more remote reads) until cache residency effects
dominate. Decision criteria: prefill wall-time ratio and decode deficit at
each matched depth (32K/250K/500K/1M × conv/struct/prose); expert-read
PCIe share; layer-split comparison; independent-instance aggregate as the
competing strategy.

## Experimental design

1. **Matched-depth ladder**: single vs dual-peer vs dual-fp16 cold prefill
   and decode at 32K/250K/500K/1M (cache experiment with recorded args;
   final-scaling summary).
2. **Layer-split arm**: K=19 split with MTP at 262,144 context (2-pass
   means ±sd) vs single-MTP control; plus 1M layer-split MTP vs single-MTP
   control.
3. **Expert-read instrumentation**: engine-recorded expert-read placement
   shares in dual/peer runs (percent of decode expert reads served over
   PCIe/other GPU).
4. **Worker-sweep prefill variance**: dual prefill at 1M across expert-
   cache/peer-share layouts (0.60/0.40 worker-sweep config vs 1;1
   cache/final-scaling config).
5. **Independent instances**: two full-model servers, one per GPU,
   simultaneous 128K retrieval vs isolated per-instance runs.
6. **Reproduction**: 1M struct decode in two independent directories
   (0.4% spread); dual-fp16 1M decode outlier vs re-run with mechanism.

## Baselines

Single-GPU int8 at matched depth is the baseline for every delta (same
pack, engine, drafter, fixtures). The 1.93× aggregate figure's baseline is
the isolated single instance at the same 128K depth on the same retrieval
task (878.0 tok/s).

## Results

### Prefill (cold, recorded args)

| Context | Single int8 | Dual int8 | Ratio | Dual fp16 |
|---|---|---|---|---|
| 32K | 1.783 s | 1.612 s | 1.11× (parity; first-request artifact on dual) | 1.799 s |
| 250K | 14.664 s | 8.660 s | 1.69× | 10.518 s |
| 500K | 33.519 s | 19.218 s | 1.74× | 23.447 s |
| 1M | 87.744 s | 48.327 s | 1.82× | 59.184 s |

Evidence: RC1-R17/R18/R19 (direct-open). Serve-line rates at 1M:
20,860.3–20,937.8 (dual) vs 11,535.6–11,556.6 (single) = 1.81×
(RC1-R10, RC1-R05). **The 1.5–1.8× range spans recorded dual layouts** —
dual prefill throughput itself varies by expert-cache layout (17.1k tok/s
worker-sweep config to 20.9k tok/s 1;1 config at 1M); it is not one dual
layout (C9 disclosure).

### Decode (deficits; positive = dual slower)

Single-GPU ≥ dual at every matched depth except 1M — where the arms are
near-parity (struct favors dual; conv within noise). On the shipped peer
ladder, dual loses up to **32.8%** at 32K–500K (chart01: **10.8–32.8%**
across the plotted configs); the study-recorded corrected range is
**2.4–32.8%** config-dependent (C4/C7), and the 2.4% floor's underlying
configuration is not itemized in the shipped dataset (see findings.md
F3). At 1M: near parity (−10.7%…+1.4%: 242/601/212 dual vs
241/543/215 single — struct favors dual; conv within noise). Short-
context dual-int8 is notably worse (464/1,001/389 vs 606/1,174/499 tok/s
conv/struct/prose). Evidence: chart01 series; RC1-R01..R12.

### Layer-split

131K prefill 27,437 ±72 tok/s = 1.53× single (17,964), but decode worse
than single-MTP on all three workloads (468/632/428 vs 508/684/477);
loaded 27.6 GiB vs single 19.4; at 1M, dual layer-split MTP decode
(207/309/195) slightly worse than single MTP (214/315/190). Evidence:
RC1-R16, RC1-R11, RC1-R12.

### Mechanism: expert reads over PCIe

12.6–74.7% of decode expert reads cross PCIe/other-GPU across recorded
dual/peer configurations (final-scaling dual runs 22.8–37.5%;
cache-experiment dual runs 65.7–74.7%). Single-GPU runs keep every expert
resident. Evidence: RC1-R10 (corrected range per C7; the study's root
audit row V29 carries the pre-correction 12.6–62.6% — see
[`../corrections.md`](../corrections.md)).

### Independent instances (the competing strategy)

Simultaneous 128K retrieval, one request per server: 899.7 + 791.6 =
**1,691.3 tok/s aggregate = 1.93×** the 878.0 tok/s isolated single-
instance rate; per-instance asymmetry +2.5% (GPU0) / −9.8% (GPU1); wall
7.415/7.365 s vs 7.232 s isolated. **Scope: short-output retrieval
(118–125 completion tokens); NOT continuous batching; NOT sustained
long-form generation; capacity beyond two instances never exercised.**
The aggregate is a DERIVED sum and a decode-phase rate, not a wall-time
ratio (wall is prefill-dominated; decode phases ~0.14 s). Evidence:
RC1-R20.

### Later era (DEC8, 2026-12-08→13) — FlashNext model family only

The 0.7.x-era Qwen4 dual retest was **skipped**; newer-era dual figures
exist only for the FlashNext model family on basalt 0.7.3 (FC2 window,
2026-12-11/12, same-window [M]), reported separately and never spliced
with the 0.6.2-era Qwen4 numbers above. Single-GPU arm C vs dual-GPU
peer arm D (replication on, peer-exclusive off, peer-reserve 1536):

| Dimension | C single | D dual | Scaling |
|---|---|---|---|
| decode short/conv | 186.65 tok/s | 354.7 tok/s | **+90.0%** |
| decode 250k/conv | 215.15 tok/s | 366.1 tok/s | **+70.2%** |
| prefill (short..250k) | 1,740…10,179 tok/s | 2,646…14,912 tok/s | **+10…+52%** |
| TTFT 250k/conv | 24.95 s | 16.77 s | **−33%** |
| concurrency short n1/n4 | 101.2 / 215.6 agg tok/s | 231.5 / 328.6 | +129% / +52% |
| useful tasks/hour | 938.9 | 1,707.7 | **+81.9%** |
| net Wh/task | 0.370 | 0.359 | −3% (≈energy-neutral) |
| latency p50 / p95 | 470.7 / 997.3 s | 465.5 / 869.8 s | p95 −13% |

The prefill +10% floor is a per-depth campaign-record pairing, not
recomputable from the shipped range endpoints — the endpoints
(1,740…10,179 vs 2,646…14,912 tok/s) pair at ≈+52% (low-vs-low) and
≈+46% (high-vs-high), and range-vs-range has no single ratio (the same
caveat case study 2 carries for the q4opt prefill figure; M128).

Mechanism (recorded): replication + device-planned peer windows +
peer-reserve 1536 → near-doubling at ≈energy-neutral (≈1.78× power for
≈1.82× throughput; the campaign record quotes "1.77× power for 1.82×
throughput" — truncation of 647.0/364.0 = 1.7775; dual draws 473.7 +
173.3 W across GPU0+1).

**Verdict and caveats (travel with these numbers).** The campaign's own
conclusion was that **FlashNext does NOT justify dedicating either
GPU**: FlashNext single yields 938.9 useful/h vs the FC1 NVFP4-arm rate
of 3,111.9 (v0.7.2 era; the production config measured 2,810.0 in q4opt
W2 — ≈3.3× task throughput against the FC1 arm), and the dual arm's
cost is both 5090s — zero Qwen4 capacity. Caveats: FN native context is
262,144 (no 1M cells); **strict batch-identity FAILED on both arms**
(preserved; owner-approved exploratory amendment — explicitly NOT a
correctness pass, NOT production approval); streams were ~923–1005 s
wall (owner shortened sustained workloads to 15 min); 32k/n8 showed
queue-collapse (KV pressure). These figures differ in model, engine
era, and configuration from the DEC5 arms — era-to-era context, not a
matched experiment. Evidence: NGC-007, NGC-015, NGC-016.

Charts: [`../charts/decode-context.svg`](../charts/decode-context.svg),
[`../charts/cold-prefill.svg`](../charts/cold-prefill.svg),
[`../charts/pcie-expert-reads.svg`](../charts/pcie-expert-reads.svg),
[`../charts/instance-scaling.svg`](../charts/instance-scaling.svg).

## Interpretation

- **Prefill is compute/bandwidth-bound enough that two GPUs' aggregate
  resources win; decode is expert-read-bound enough that PCIe placement
  loses.** The crossover is workload-stage, not context length alone —
  context length shifts which stage dominates wall time.
- **The PCIe share range is wide because placement policy is wide.** The
  22.8–37.5% (1;1 peer layouts) vs 65.7–74.7% (expert-cache-2048 peer
  layouts) split shows the engine's expert-placement policy moving tens of
  percentage points of decode traffic across the link. This is why the
  confound below matters: GPU count and placement policy moved together.
- **Layer-split is the worst of both**: activation traffic crosses PCIe at
  every layer boundary, and decode still loses to single-GPU MTP.
- **Independent instances win the measured workload by a wider margin
  (1.93×) than model splitting wins prefill (1.82×)** — for short-output
  retrieval, at the cost of two model copies resident (one per GPU) and
  no shared context. The two strategies answer different questions; the
  platform chose independent lanes (decision record 001).

## Competing explanations

- *"More GPUs = more speed."* Refuted by the decode data at every matched
  depth except 1M-struct — under this platform's placement policies.
- *"The dual deficit is purely GPU count."* Not supportable: the arms
  conflate GPU count with expert-placement policy ("device-planned MoE
  tail is off" warning on dual runs; placement-policy confound, LIMITATIONS
  §2.12/§3.6). A controlled GPU-count-only experiment was never run.
- *"Dual prefill is one number."* No — dual prefill throughput varies by
  expert-cache layout (17.1k vs 20.9k tok/s at 1M, C9).
- *"The 1.93× validates dual-GPU serving generally."* No — short-output
  retrieval scope, one simultaneous pair, no sustained long-output
  concurrency, capacity beyond two instances never exercised.
- *"Peer-prefill works at 1M in general."* No — the 1M peer prompt-split
  succeeded in exactly one recorded layout (int8 expert-cache 2048+8192:
  20,843.3–20,923.6 tok/s); 5120+5120 (int8) and 2048+8192 (fp16) fell
  back to single-card reads ("999993 tokens do not fit CUDA1's slots",
  RC1-R30). The win is layout-specific.

## Limitations

- **Placement-policy confound** (the big one): topology AND expert
  placement differ between arms; this is not a clean GPU-count experiment.
- All Qwen4 dual evidence is 0.6.2-era; the 0.7.x dual retest was skipped;
  DEC8 dual figures are a different model family.
- Dual 32K-cold lacked the harness calibration warm-up (first-request
  effects contaminate dual-int8 32K numbers; visible decode inversion
  32K→250K).
- Most dual runs lack recorded launch args (cache experiment excepted);
  fp16-share sweep configs were inferred from engine logs (no command.json).
- The dual-fp16 1M decode outlier (152/188/158 tok/s, expert-cache hit
  collapse 47.7–68.5%) is preserved; the published values are the re-run
  (224/578/203) with the mechanism.
- Single-night, single-boot evidence; no multi-day replication.
- Expert-read shares are engine-recorded instrumentation, not externally
  validated.

## Operational consequences

- On Gen4-x16/no-NVLink hardware, treat multi-GPU **model placement** as
  a prefill-oriented option with measured decode costs — and treat
  **independent lanes** as the capacity-through-isolation option
  (`hardware-reference.md` §7; decision record 002).
- If splitting is chosen anyway: pick the layout by measured expert-cache
  behavior (the 1M split win exists in one recorded layout), budget for
  the placement-policy confound when predicting decode, and never assume
  a unified 64 GiB pool.
- Prefill-heavy workloads at long context are where dual-GPU splitting
  pays; decode-heavy or short-context workloads should stay single-GPU or
  use independent instances.
- No measured PCIe Gen5 improvement exists on this platform — the cards
  are Gen5-capable but the workstation board ceiling was Gen4; any Gen5
  claim would need matching measurements (none exist here).

## Decision

The platform runs **independent serving lanes** (one full-model server per
GPU) as its production architecture; expert-split dual-GPU serving is
documented as a measured tradeoff, not adopted as a recipe. Decision
records: [001 independent GPU lanes](../../decision-records/001-two-lanes-one-gpu-each.md),
[002 expert placement vs tensor parallelism](../../decision-records/002-expert-split-not-tensor-parallel.md).

## Conditions that would justify retesting

- A 0.7.x-era (or newer) Qwen4 dual retest on the same workloads (the
  skipped experiment).
- A controlled GPU-count-only experiment isolating placement policy
  (would resolve the confound).
- A platform with NVLink-class interconnect or true Gen5 lanes on both
  card and board (changes the expert-read cost model entirely).
- Tensor-parallel measurements — none exist here; TP would need its own
  campaign with all-reduce overhead quantified.
- Sustained long-output concurrency data (the 1.93× figure is short-output
  scoped).

## Direct evidence references

- [`../data/evidence-index.csv`](../data/evidence-index.csv):
  RC1-R01..R06, RC1-R10..R12, RC1-R16..R20, RC1-R28, RC1-R30, RC1-R31,
  NGC campaign rows (DEC8 dual figures).
- [`../data/measurements.csv`](../data/measurements.csv): metric-level
  rows for the figures above (values, baselines, derivations, verification
  levels).
- Charts: decode-context, cold-prefill, pcie-expert-reads,
  instance-scaling (data in `../data/chart-data/`).
# 15. Negative and inconclusive results

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

What failed, what was inconclusive, and what remains open — and what must
never be claimed from this research? The published narrative is
[negative-results.md](../negative-results.md); this category adds the
retained detail tables and the open-items status register on top of it.
Negative results are measurements, not cleanup items.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (two independent 32 GiB budgets);
  AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel; patched/
  enabled PCIe P2P (non-stock — see
  [category 14](14-p2p-and-pcie.md)). Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Scope of this category:** negative, null, failed, aborted, superseded,
  and unresolved results across all campaign generations (DEC1, DEC4,
  DEC5, DEC7, DEC8) plus the pre-basalt historical era. Per-entry
  structure discipline is preserved everywhere: expectation → method →
  observed → impact → reproduction → concluded → unknown → production
  influence.
- **Platform disclosure (three provenance classes, not collapsed):**
  (1) current system inspection (2026-12-15); (2) owner-confirmed
  historical configuration; (3) campaign-retained configuration. Memory:
  all four DIMMs configured at **3200 MT/s** per current inspection
  (Kingston KSM32RD8/32MFR, 4 × 32 GB, quad-channel ECC RDIMM); campaign
  artifacts do not log memory operating speed. GPU tuning: GPU0 MSI /
  GPU1 PNY boards both run non-stock owner-configured LACT VRAM
  overclocking + custom fan curves (current memory-clock readings are
  inspection spot readings, NOT sustained benchmark clocks; exact offsets
  and historical per-campaign applicability under separate
  investigation — no stock-performance claim). No physical hardware
  changes occurred between benchmark configurations (owner-confirmed).
  Platform-level PCIe P2P was enabled consistently throughout
  benchmarking (owner-confirmed). P2P support is non-stock: the
  campaign-era 620.70.06 module derives from the upstream
  QuixiAI/open-gpu-kernel-modules fork (Eric Hartford's fork of the
  NVIDIA open GPU kernel modules, derived from the tinygrad P2P work);
  the earlier 615.71.09 driver used a separate EKI-INDRADI patch
  checkout. Third-party work is credited upstream; no stock-versus-
  patched comparison is claimed and upstream benchmark results are not
  incorporated. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
  All Qwen4/FlashNext campaigns used
  basalt (owner-confirmed; build stamps retained); the December 1
  historical record attribution remains UNRESOLVED (C34 — engine and
  model identity both unresolved; the measured values stand regardless).

## Methodology

Preservation rules enforced on every entry below: never attribute the
7× platform fault (the diagnostics contain no fault evidence; no causal
claim is permitted); never present mock or dry-run data as results (they
are excluded by path at parse time); never merge duplicate directories
into totals (the duplicate DEC4 worker dirs count as ONE experiment,
D-6I-4; the content-identical peer-tags stress dirs are recorded as a
duplicate fact); keep single-rep variance caveats attached (e.g. the
KV-nvfp4 subtest); keep measurement scopes attached (n=1 ladder probes
vs n=3 production confirmations, D-6I-3); open items stay labeled open —
an item is never upgraded to resolved without new evidence. Historical
and pre-basalt rows are attributed references, not controlled comparisons.

## Results

### Retained negative detail

**Retained negative-result detail**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC4-FLASHNEXT |  | prefill_tps_collapse | 811.6 | tok/s |
| DEC8-NEXTGEN |  | mxfp8_identity_sizes_failed | 3 | sizes |

Cache-thrash matrix (A concurrent-session 21.4 t/s 0% reuse vs D 61.1 t/s 49.955%); width-2 collapse; MXFP8 bundle; 1M-struct collapse; ple-io-ram swap storm; FC2 batch-identity FAILED; E-phase deferred; DMTP unsupported; KV-nvfp4 single-rep. Negatives are first-class evidence, preserved not polished away.

Beyond the published catalog, the retained record carries: the DEC7
cache-contention matrix (concurrent-session THRASH: A 21.4 tok/s at 0%
reuse vs D 61.1 tok/s at 49.955%; session cold 2.5037 s → warm 0.1229 s
at 99.9% reuse — cache contention under concurrency, unrepresented in
the public record); the width-2 collapse detail (245.7/235.9/225.9 tok/s
vs ~398/507/329 at width 8; study headline −40%; per-workload deficits
conv −38% / struct −53% / prose −31%, mean ≈ −41% — C32 exactings); the
MXFP8 rejection bundle (−24.1% mean-decode and −71.6% RAM-expert collapse
from DIFFERENT comparison contexts — never combined); the v0.7.3 1M-struct
collapse (24.1 vs 137.6 tok/s; ladder probes n=1 variance-flagged,
production confirmation 24.1 median n=3); the ple-io-ram swap storm at
128 GiB (si/so 1.6 GB/s, MemAvailable 8.0 GiB — NOT viable; ple-io direct
viable); FC2 strict batch-identity FAILED on both arms (never a pass);
the E-phase deferral at a guard WARN (defer-not-abandon — the 128 GiB
insufficiency verdict rests on partial-load measurement); DMTP
structurally unsupported; KV-nvfp4 subtest regressions (single-rep
caveat attached); the DEC8 abort record (W2 GPU-placement bug; FC1
sha-wiring — "the gate worked as designed"; FC2 window-3 VRAM-floor fix);
the DEC7 host OOM incident (engine killed by design `oom_score_adj=1000`;
systemd recovered); the DEC1 prefill drift (8143→7389, unexplained); and
the 13 failed/invalid/aborted DEC5 experiments with their preserved
artifacts.

### Open and unresolved items (status register)

**Open / unresolved items (status labeled, not force-reconciled)**
| campaign | metric | value | unit | limitations |
|---|---:|---:|---:|---:|
| DEC4-FLASHNEXT | prefill_tps_collapse | 811.6 | tok/s | UNRESOLVED: vs ~10,400 tok/s in runs 1-5; decode 49.4 ms/window vs ~7; weights load 74 s vs 33 s; acceptance identical to run-1; no engine error; 451 KB post-reboot diagnostics contain no fault evidence; NO causal claim exists |

The 7× platform fault is UNDIAGNOSED (no causal claim); the v0.7.1 post-1M TTFT tail is OPEN; C31 net-energy residuals UNRESOLVED; cross-ladder divergence cause not recorded; DEC1 attribution UNRESOLVED (C34); wall-power telemetry (whole-system AC-input scope, distinct from GPU telemetry) was recorded continuously 2026-10-27 -> 2026-12-17; wall correlation is retrospective and published findings live in the Whole-system AC wall-power category; GPU tuning applicability under separate investigation.

The open register, each item labeled with its status: (1) the DEC4 7×
platform fault — cause UNDIAGNOSED, never reproduced, no causal claim;
(2) the v0.7.1 post-1M TTFT tail (+5.5 s) — reproducible, mechanism
probed, no fix claim, OPEN; (3) the DEC8 net-energy residuals —
labelled UNRESOLVED (C31), integration script lost; (4) recorded
above-cap samples — the FC1 maxima (603.9/605.6 W) and six DEC7
telemetry-window maxima (602.68–609.3 W) — flagged, not reconciled;
(5) the DEC7
sampling-label discrepancy — resolved as correction C33 (configured
1.0 s; observed median 1.825 s; the J/token formula used measured wall
times so the label never entered the arithmetic; recorded chain
corroborated within ±6%, not exactly reproducible); (6) the cross-ladder
divergence (10–23% at 250K/500K) — cause not recorded, candidate
mechanisms documented but unconfirmed; (7) the standard-pack provenance
gap — hash pins identity, not route; (8) the DEC1 attribution —
UNRESOLVED (C34: engine basalt-or-vLLM era; model identity also
unresolved); (9) GPU1 VRAM bandwidth — never measured; (10) warm-path
accounting definition-dependence — cite with the recorded definition
only; (11) **wall-power — recorded continuously 2026-10-27 → 2026-12-17;
correlation retrospective** (whole-system AC wall telemetry recorded
continuously; benchmark harnesses did not natively log it; published
findings live in [category 16](16-whole-system-ac-wall-power.md); see also
[category 09](09-gpu-power-consumption.md)); (12) **exact
GPU tuning settings and historical per-campaign applicability — under
separate investigation** (see the Configuration disclosure).

### Historical negatives (attributed references)

**Historical-era reference values (DEC1 + NInfer; attributed, separate table)**
| era | model | metric | value | unit | re-verifiable |
|---|---:|---:|---:|---:|---:|
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_avg_tps | 313.9 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_avg_tps | 317.3 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_avg_tps | 309.9 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_avg_tps | 325.5 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_avg_tps | 317.2 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_avg_tps | 295.4 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 304.6 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 310.6 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 326.5 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 305.1 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 321.9 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 324.9 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 309.5 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 309.7 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 310.3 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 319.3 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 334.4 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 322.9 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 304.6 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 329.6 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 317.4 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 283.4 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 298.3 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | decode_tps | 304.4 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | prefill_tps |  | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | prefill_tps |  | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | prefill_tps |  | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | prefill_tps |  | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | prefill_tps |  | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | prefill_tps |  | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | warm_cache_reference_tps | 0.03 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | warm_cache_reference_tps | 0.08 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | warm_cache_reference_tps | 0.08 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | warm_cache_reference_tps | 0.19 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | warm_cache_reference_tps | 0.19 | tok/s | no |
| DEC1 (2026-12-01) | UNRESOLVED (C34) | warm_cache_reference_tps | 0.08 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 77.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 73.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 78.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 72.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 37.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 68.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 88.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 80.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 76.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 81.1 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 74.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 39.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 70.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 89.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 68.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 69.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 68.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 68.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 69.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 71.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 69.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | acceptance_pct | 68.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 83.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 72.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 79.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 70.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 37.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 67.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 87.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 66.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 49.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 58.1 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 42.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 12.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 35.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 69.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 69.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 48.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 58.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 43.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 12.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 38.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 72.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 72.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 73.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 71.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 73.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 46.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 46.1 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 68.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 66.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 69.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | acceptance_pct | 68.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 77.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 54.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 57.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 76.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 36.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 74.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 88.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 65.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 33.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 36.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 53.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 15.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 49.1 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 77.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 77.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 57.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 59.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 76.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 37.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 75.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 90.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 62.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 35.3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 38.1 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 53.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 16.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 48.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 75.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 58.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 58.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 59.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 60.0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 59.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 58.9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 58.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 59.5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 35.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 36.6 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 44.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 45.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 46.1 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 46.4 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 46.2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 48.7 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 45.8 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 46.1 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 2 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 5 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 0 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 9 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 15 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 3 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | acceptance_pct | 37 | % | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | completion_tokens | 10686.2 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | completion_tokens | 61604.2 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | completion_tokens | 47339.8 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | completion_tokens | 12053.4 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | completion_tokens | 63109.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | completion_tokens | 57166.4 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 8407.2 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 64860.2 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 55354.6 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 8536.2 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 65325.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 53756.4 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 5292.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 65536.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 50629.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 828778 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | completion_tokens | 797210 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 1440.8 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 65536.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 49543.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 1572.2 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 65536.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 41378.4 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 1559.4 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 65536.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 37978.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 1921.6 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 65536.0 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 38535.8 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 725080 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | completion_tokens | 697637 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 77.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 70.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 64.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 54.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 86.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 78.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 71.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 59.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 175.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 161.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 172.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 167.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 112.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 161.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 193.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 231.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 213.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 223.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 220.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 148.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 213.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 252.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 185.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 247.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 309.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 535.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 202.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 399.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 699.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | decode_tps | 1146.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 338.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 298.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 260.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 213.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 750.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 636.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 683.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 677.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 465.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 659.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 779.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 866.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 641.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 732.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 620.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 291.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 547.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 906.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 903.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 626.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 738.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 627.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 290.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 587.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 936.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 831378 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 649.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 827334 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 921.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 807280 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 1094.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 861416 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 1267.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 828703 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 628.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 797135 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 624.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 642.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 907.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 1213.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | decode_tps | 1380.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 84.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 76.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 69.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 59.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 74.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 68.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 62.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 53.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 196.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 149.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 155.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 193.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 123.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 190.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 214.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 305.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 177.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 189.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 258.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 115.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 241.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 348.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 207.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 161.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 170.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 205.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 132.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 202.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 231.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 323.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 200.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 214.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 285.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 129.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 264.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 377.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 768038 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 156.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 728617 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 272.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 779134 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 385.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 755705 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 439.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 693701 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 168.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 709989 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 296.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 722202 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 440.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 708589 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 490.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 725005 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 186.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 697562 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 207.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 136.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 253.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 398.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 582.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 147.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 291.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 522.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 922.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 10 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 15 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | decode_tps | 40 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.34 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.20 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.36 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.17 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 2.13 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.05 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.66 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.41 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.29 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.43 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.23 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 2.18 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.12 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | draft_accept_len | 3.69 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.50 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.16 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.38 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.12 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 2.14 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.03 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.63 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 5.65 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 4.48 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 5.07 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.98 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 1.85 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.47 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 5.88 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 5.88 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 4.36 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 5.09 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 4.01 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 1.84 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 3.72 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | draft_accept_len | 6.07 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.34 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.65 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.72 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.29 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.10 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.24 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.65 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 5.61 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.37 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.55 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 4.75 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.11 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 4.44 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 6.41 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.32 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.72 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.80 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.30 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.13 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.26 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.72 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 5.40 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.47 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 3.66 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 4.77 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 2.15 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 4.40 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | draft_accept_len | 6.30 | tokens | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 3218.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 2655.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 2185.3 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 1614.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 11191.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 6298.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 4204.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | prefill_tps | 2510.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 17705.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 11758.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 8317.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 5247.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 14830 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 14830 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 14830 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | prefill_tps | 14830 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 3331.9 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 2964.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 2623.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 2139.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 12819.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 8658.2 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 6198.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 4016.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 3.1 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 5.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 7.6 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 9.0 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 3.8 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 6.5 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 9.4 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 15460 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | prefill_tps | 10.7 | tok/s | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 2392.4 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 24335.7 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 59590.3 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 161221.8 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 692.5 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 10288.6 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 31012.5 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-27B | ttft_ms | 103761.1 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | ttft_ms | 437.7 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | ttft_ms | 5510.0 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | ttft_ms | 15685.1 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.6-35B-A3B | ttft_ms | 49657.3 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 2308.5 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 21798.1 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 49643.7 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 121723.1 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 602.7 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 7487.4 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 21055.7 | ms | no |
| NINFER (2026-07→2026-09) | Qwen3.8-27B | ttft_ms | 64910.0 | ms | no |

NInfer-era and DEC1 historical values are kept in historical-references.csv with attribution + re-verifiability caveats — NOT controlled comparisons against the campaigns. DEC1 engine/model attribution is UNRESOLVED (C34). Empty value cells are DEC1 multi-rate configuration rows (e.g. the prefill rows: 3× fresh ~19.1k-token prefills at 8143/8294/8300 tok/s recorded in the dataset's config text) — rates are preserved verbatim, not re-aggregated.

Pre-basalt and early-era rows live in a separate table with attribution
and re-verifiability caveats: the NInfer-era document tables (raw report
directories absent; not independently re-verifiable — upstream attribution
required before reuse, D-6I-6), the DEC1 historical record (attribution
UNRESOLVED, C34 — its measured values are client-side and stand
regardless), the unattributed `qwen-timing.jsonl` (verify before use),
and the 4090-crash Xid 79 log (Sep 13, pre-campaign era — platform
reliability history, sanitized). The Strata upstream community corpus
(99 community dirs, other machines) and the H100 APM sample logs (wrong
host) are EXCLUDED entirely — never mixed with study measurements.

### Published-negatives pointer table

**Published negative-results pointers**
_See [negative-results.md](../negative-results.md) for the canonical narrative; the tables above add the retained per-cell detail and open-items status._

The canonical narrative is negative-results.md (per-entry structure: expectation → observed → concluded → unknown). This category adds the retained detail tables + open-items status; it does not replace the published narrative.

The canonical narrative remains [negative-results.md](../negative-results.md):
the width-2 collapse, the null-optimization table, the quantization/
capacity rejections, the production-gate rejection, the undiagnosed 7×
fault, the cache artifacts, the 13 preserved failed experiments, the
grader failures, the missing-evidence nulls, and the DEC7/DEC8 campaign
negatives (§10). This category does not replace any of it — it adds the
retained detail and the open-items status.

## Interpretation

- The negative record is load-bearing for the positive results: the
  width-2 collapse informed the production width choices; the null
  optimizations sized worker counts without scaling expectations; the
  7× fault is preserved as an open problem rather than explained away;
  the cache-artifact rule removed an entire class of misleading numbers
  from the public record.
- Several negatives are as decision-relevant as the wins: the fastest
  candidate was rejected (gate result —
  [category 11](11-quality-and-reliability.md)); MXFP8 was rejected on
  performance + capacity; FlashNext ple-io-ram is not viable at 128 GiB;
  the P2P head transport bought nothing end-to-end (
  [category 14](14-p2p-and-pcie.md)).
- The undiagnosed fault is the record's honest boundary: one sustained
  7× throughput collapse occurred once, reproduced by no other run, and
  the post-reboot diagnostics (451 KB) contain no fault evidence. This
  repository does not attribute it to power, thermal, MCE, GPU, or
  anything else — and no future entry may either.
- Inconclusive is a status, not a failure: the open register above is
  part of the published record, and closing any item requires new
  evidence, not reinterpretation.

## Limitations

- Never attribute the 7× platform fault; never claim a P2P speedup;
  never combine MXFP8 figures across contexts; never present
  batch-identity FAILED as a pass; never present mock/dry-run data;
  never merge duplicate dirs into totals; keep single-rep caveats
  attached.
- Open items stay labeled open: the TTFT tail, the net-energy residuals
  (C31), the cross-ladder divergence, the DEC1 attribution (C34), and
  the wall-power correlation (recorded continuously 2026-10-27 → 2026-12-17;
  harnesses did not natively log wall telemetry) / GPU-tuning investigations
  are unresolved or pending — none may be
  presented as resolved.
- Historical rows (NInfer era, DEC1) are attributed references with
  re-verifiability caveats (D-6I-6), not controlled comparisons; the
  unattributed `qwen-timing.jsonl` requires verification before use.
- Excluded data is excluded for cause: the H100 APM logs (wrong host),
  the Strata upstream corpus (other machines), mock/dry-run trees (never
  results), superseded p2p-head v1/v1.5 runs, and the stale V29 audit row
  (superseded by corrections C4/C7).
- Single-rep and small-sample figures carry their variance flags; n=1
  probes are never quoted without them (D-6I-3).
- The platform runs non-stock GPU tuning and non-stock P2P (see
  Configuration and [category 14](14-p2p-and-pcie.md)); negatives
  measured on this platform describe this platform as configured.

## Evidence

- Evidence records: RC1-R32 (width-2), RC1-R36…R38 (nulls), RC1-R40 (7×
  fault), RC1-R41 (failed experiments), CMP7-004…006 (DEC7 defects),
  NGC-001…006 / NGC-016…021 (DEC8 rejections and negatives), plus Phase
  6J recovery records in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/historical-references.csv`](../data/historical-references.csv)
  (historical-era rows — attributed references, NOT controlled
  comparisons).
- Canonical narrative: [negative-results.md](../negative-results.md);
  correction history: [corrections.md](../corrections.md) (C4/C7/C31…C34);
  scope limits: [limitations.md](../limitations.md); wall-power findings:
  [category 09](09-gpu-power-consumption.md) and
  [category 16](16-whole-system-ac-wall-power.md).
- Interactive view: [benchmark explorer](../explorer/index.html).
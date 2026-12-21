# 09. GPU power consumption

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

How much power do these inference workloads draw, per configuration,
per card, and per measurement scope? Watts are the primary metric;
energy figures (Wh/task, J/token) are secondary and always carry their
metric definition. The Limitations section records which power
measurements were never made.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (32,607 MiB recorded capacity each;
  GPU0 MSI board / GPU1 PNY board), PCIe Gen4 x16 per GPU, no NVLink;
  AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Power-relevant configuration:** the 600 W per-card figure is a
  configured power **limit** printed in every bench footer: a limit is
  never consumption. Telemetry by era: DEC5 `gpu-monitor.csv` (54 files,
  14,878 rows; ~1 s sampling verified true ~1.0010 s per-GPU median gap;
  no clock/voltage fields) plus per-run `peak-gpu.txt` (44 files, 95
  lines); DEC7 telemetry JSONL (7 files, 3,304 rows; configured 1.0 s
  interval, observed median gap **1.825 s** ≈0.548 Hz, correction C33;
  clock fields present); DEC8 metrics JSONL (11 files, ~26,278 rows; true
  1.000 s verified; clock fields present).
- **Platform disclosures (relevant to power/temperature figures):** both
  cards run non-stock owner-configured GPU tuning (LACT VRAM overclock +
  custom fan curves); current memory-clock readings are inspection spot
  readings, not sustained benchmark clocks, and historical per-campaign
  tuning applicability is under separate investigation. No
  stock-performance claim: every temperature/power/VRAM figure in this
  repository reflects the platform as configured at measurement time.
  Platform-level PCIe P2P is non-stock (patched campaign-era driver,
  credited upstream) and was enabled throughout benchmarking
  (owner-confirmed; currently system-verified). Full detail, including
  the three provenance classes and the December 1 historical record
  (attribution unresolved, C34):
  [hardware-and-software.md](../hardware-and-software.md).
- **Wall power: recorded continuously 2026-10-27 → 2026-12-17; correlation
  retrospective:** historical whole-system electrical telemetry was recorded
  continuously through the campaign era. Its measurement boundary is AC
  input at the wall outlet (inclusive of both GPUs, CPU, motherboard,
  system RAM, storage, cooling, and PSU conversion losses), categorically
  distinct from the GPU-only telemetry (NVIDIA monitoring tools, per card)
  every figure in this category uses. Benchmark harnesses did not natively
  log wall telemetry, so wall correlation is retrospective; published
  whole-system findings live in [category 16](16-whole-system-ac-wall-power.md)
  and distinguish gross system consumption from incremental consumption
  above idle. Every power figure in this category remains **GPU-telemetry
  scope**, and no electricity-cost figure is published anywhere.

## Methodology

Sampled peaks, window averages, and configured limits are three distinct
things and are never interchanged. The DEC8 stream records carry an
explicit metric definition (GPU 1-Hz power integration over the recorded
stream wall window; q4opt rows use GPU1 busy power × wall), which makes
them the best-defined campaign-era watt records. The DEC7 J/token chain uses
the recovered definition: **window-average GPU0 power × client-measured
wall ÷ `completion_tokens`**, over the full (prefill-dominated) 1M request
window: GPU-level scope, generated tokens only. Net energy subtracts a
labeled **20 W idle floor** (an estimate from W1-observed idle
17.1–25.3 W on the same GPU; no in-window bare-idle reference exists).
DEC5 window averages recovered from retained telemetry are labeled
**DERIVED**: they
span the full retained sampling window (including load ramp and idle
tail) and must not be quoted as the published heavy-decode band.
Sampling intervals were re-verified from raw retained timestamps, not
taken from campaign labels (C33; methodology §12.3).

## Results

### Published watt records (all campaigns, GPU-telemetry scope)

**Published GPU-power records (all campaigns, watts)**
| campaign | experiment | metric | value | gpu_scope | gpu_scope_note | window |
|---|---:|---:|---:|---:|---:|---:|
| DEC5-QWEN4 |  | gpu_power_w | 535–572 |  | GPU-TELEMETRY SCOPE ONLY - not whole-system wall power; power limit 600 W is a CONFIGURED cap, not measured consumption; peak temp 62 C (dual 1M); no clock/voltage fields exist | GPU telemetry sampled during single-GPU 1M decode |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 470.2 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 20.2 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 396.5 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 115.7 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 377.9 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 113.1 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 567.0 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 21.2 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 458.4 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 254.4 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 457.2 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 226.9 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 568.0 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 23.1 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 526.6 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 432.7 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 526.6 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 352.9 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 569.2 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 25.1 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 532.1 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 468.4 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 530.6 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 374.6 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 572.2 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 25.9 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); GPU1 idle in single-GPU topology. non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 535.1 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 480.2 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 547.9 | gpu0 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-FINAL-SCALING | power_peak_w | 397.4 | gpu1 | per-cell peak GPU sample (summary.txt); GPU telemetry scope (not wall power); non-stock LACT tuning applicability unverified. | peak (summary.txt) |
| DEC5-QWEN4 | DEC5-PEAKS | power_peak_w | 570.8 | gpu0 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. | peak-gpu.txt |
| DEC5-QWEN4 | DEC5-PEAKS | power_peak_w | 563.2 | gpu0 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. | peak-gpu.txt |
| DEC5-QWEN4 | DEC5-PEAKS | power_peak_w | 564.8 | gpu0 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. | peak-gpu.txt |
| DEC5-QWEN4 | DEC5-PEAKS | power_peak_w | 570.5 | gpu0 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. | peak-gpu.txt |
| DEC5-QWEN4 | DEC5-PEAKS | power_peak_w | 560.1 | gpu0 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. | peak-gpu.txt |
| DEC5-QWEN4 | DEC5-PEAKS | power_peak_w | 553.2 | gpu0 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. | peak-gpu.txt |
| DEC5-QWEN4 | DEC5-PEAKS | power_peak_w | 558.8 | gpu0 | retained per-run peak (peak-gpu.txt); GPU telemetry scope (not wall power); non-stock tuning applicability unverified. | peak-gpu.txt |
| DEC7-ENGINE-PACK | DEC7-ACCEPTANCE | acceptance_gpu1_power_peak_w | 553 | gpu1 | production research service basalt-qwen4-research.service (owner-managed research lane, GPU 1, port 8083, 4 slots), Basalt v0.7.1 + RadixArk pack (config C), post-upgrade acceptance; GPU1 power peak during acceptance concurrency (600 W cap; temps <=35 C idle-class; no throttling); raw 1 Hz sampler retained (metrics-sweep.jsonl), window not re-integrated here | acceptance-phase-C-resources |
| DEC7-ENGINE-PACK | DEC7-UPGRADE | upgrade_gpu1_power_w | 340 | gpu1 | production service basalt-qwen4-personal.service (owner, GPU 0, port 8082, 2 slots), Basalt v0.7.1 + official pack 82d6bdee, post-upgrade live probe; GPU1 (research service) ~340 W during an active session (29.1 GiB, 41.8 C) — controller session active at recording time | upgrade-phase-B-resources |
| DEC8-NEXTGEN |  | fc1_avg_gpu_power_w | 567.6 | gpu1 | GPU1 telemetry scope; GPU0 production power excluded (shared load); nominal 45/15-min labels are rounded; actual integration windows 45.7/15.6 min (18 §7 caveat) | FC1 A-stream (NVFP4, 45.7-min integration window) GPU1 average power (max 603.9 W) |
| DEC8-NEXTGEN |  | fc2_single_avg_gpu_power_w | 364.0 | gpu1 | GPU telemetry scope; single-arm (C) 1-Hz telemetry lost when the resumed FC2 session overwrote the sampler file (first chain aborted before preservation) - 364 W is campaign-record-quoted; dual averages re-run: 473.70 + 173.26 = 646.96 W matches published 647.0; net 96.8 Wh single vs 157.2 Wh dual; 0.370 vs 0.359 Wh/task; recorded net energies do not reconcile with 20 W idle-floor models (dual: 157.2 vs 155.6 two-card / 160.7 single-floor) - labelled unresolved; see power-and-efficiency.md §2 | FC2 FlashNext single (C) GPU1 average power |
| DEC8-NEXTGEN |  | q4opt_c_busy_power_w | 554.2 | gpu1 | GPU1 telemetry scope; busy power x wall | q4opt config C GPU1 busy power (Wh/task input) |
| DEC8-NEXTGEN |  | q4opt_a_busy_power_w | 529.4 | gpu1 | GPU1 telemetry scope; busy power x wall | q4opt config A GPU1 busy power (Wh/task input) |
| DEC8-NEXTGEN |  | fc2_dual_avg_gpu_power_w | 647.0 | gpu0+1 | GPU-telemetry scope (GPU0+1 combined = 473.7 + 173.3); dual averages re-verified from shipped 1-Hz telemetry (473.70+173.26=646.96≈647.0); single-arm 364 W is campaign-record-quoted (its 1-Hz telemetry lost to a resumed-session overwrite); campaign record quotes 1.77×/1.82× (truncation); never whole-system wall power | FC2 FlashNext dual (D) combined average GPU power (GPU0+1) |
| DEC8-NEXTGEN |  | fc1_mxfp8_avg_gpu_power_w | 471.4 | gpu1 | GPU1 telemetry scope; owner-shortened 15.6-min window; arms differ in slot count (4 vs 2) and expert placement (limitations §2.22); max 605.6 W; never whole-system wall power | FC1 B-stream (MXFP8) average GPU power (GPU1) |
| DEC8-NEXTGEN | DEC8-ENERGY | q4opt_b_busy_power_w | 514.7 | gpu1 | GPU1 telemetry scope; busy power x wall; residue (A 529.4 W / C 554.2 W published via NGC-026; this config not) | q4opt config B GPU1 busy power (Wh/task input) |
| DEC8-NEXTGEN | DEC8-ENERGY | q4opt_d_busy_power_w | 465.9 | gpu1 | GPU1 telemetry scope; busy power x wall; residue (A 529.4 W / C 554.2 W published via NGC-026; this config not) | q4opt config D GPU1 busy power (Wh/task input) |
| DEC8-NEXTGEN | DEC8-ENERGY | q4opt_ecand_busy_power_w | 508.9 | gpu1 | GPU1 telemetry scope; busy power x wall; residue (A 529.4 W / C 554.2 W published via NGC-026; this config not) | q4opt config CAND GPU1 busy power (Wh/task input) |

GPU telemetry scope, not wall power. The 600 W per-card figure is a configured limit, not consumption. Sampled peaks, window averages, and configured limits are distinct. GPU scope is as recorded per row (derived from the recorded scope statements where baseline rows predate the gpu_scope column); the 535–572 W band row is single-GPU scope for 1M decode runs; per-card attribution is not finer than recorded (power-and-efficiency.md).

Charts: [gpu-power.svg](../charts/gpu-power.svg) (sampled-band range
plot, scope-labeled) ·
[power-comparisons.svg](../charts/power-comparisons.svg) (DEC8
campaign-average watts as grouped bars by measurement family: families
differ in model, engine, window, and method; grouped for comparison,
never ranked against one another).

### Recovered per-window / per-card telemetry summaries

**Recovered telemetry windows (per-card power / temp / VRAM / clocks)**
| campaign | window | gpu | samples | interval s | avg W | max W | temp max C | VRAM max MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC7-ENGINE-PACK | config A GPU1 (controller-idle) | 1 | 1144 | 1.825 | 31.8 |  |  |  |
| DEC7-ENGINE-PACK | config A telemetry window | 0 | 1144 | 1.825 | 519.3 | 592.03 | 56.09 | 31394.0 |
| DEC7-ENGINE-PACK | config A8 GPU1 (controller-idle) | 1 | 330 | 1.825 | 61.1 |  |  |  |
| DEC7-ENGINE-PACK | config A8 telemetry window | 0 | 330 | 1.825 | 456.2 | 608.83 | 55.91 | 28894.0 |
| DEC7-ENGINE-PACK | config B GPU1 (controller-idle) | 1 | 282 | 1.825 | 21.8 |  |  |  |
| DEC7-ENGINE-PACK | config B telemetry window | 0 | 282 | 1.825 | 532.9 | 602.99 | 56.64 | 28228.0 |
| DEC7-ENGINE-PACK | config C GPU1 (controller-idle) | 1 | 676 | 1.825 | 35.4 |  |  |  |
| DEC7-ENGINE-PACK | config C telemetry window | 0 | 676 | 1.825 | 527.2 | 603.04 | 56.09 | 31366.0 |
| DEC7-ENGINE-PACK | config C8 GPU1 (controller-idle) | 1 | 133 | 1.825 | 21.4 |  |  |  |
| DEC7-ENGINE-PACK | config C8 telemetry window | 0 | 133 | 1.825 | 528.5 | 602.68 | 55.56 | 30554.0 |
| DEC7-ENGINE-PACK | config D GPU1 (controller-idle) | 1 | 647 | 1.825 | 26.8 |  |  |  |
| DEC7-ENGINE-PACK | config D telemetry window | 0 | 647 | 1.825 | 507.8 | 609.3 | 56.03 | 31704.0 |
| DEC7-ENGINE-PACK | config D8 GPU1 (controller-idle) | 1 | 92 | 1.825 | 21.0 |  |  |  |
| DEC7-ENGINE-PACK | config D8 telemetry window | 0 | 92 | 1.825 | 500.3 | 605.54 | 54.04 | 30432.0 |

Re-derived from retained sampler files; GPU scope on every row. Era-verified sampling intervals: DEC5 ~1.001 s/GPU, DEC7 1.825 s observed (the campaign's "1 Hz" was the configured interval; C33), DEC8 1.000 s. DEC5 telemetry has no clock fields. The min-W column is omitted from the render: no retained window populated `min_w`.

Per-card dual-run splits are recoverable from the retained DEC5 telemetry
(GPU0 bench vs GPU1 idle roles); the derived window averages above are
labeled DERIVED and answer a different question than the sampled band
(full-window mean vs heavy-window samples).

### Idle references and floor treatments

**Idle references and floor treatments**
| campaign | window | gpu | avg W | interval s |
|---|---:|---:|---:|---:|
| DEC7-ENGINE-PACK | config A GPU1 (controller-idle) | 1 | 31.8 | 1.825 |
| DEC7-ENGINE-PACK | config A8 GPU1 (controller-idle) | 1 | 61.1 | 1.825 |
| DEC7-ENGINE-PACK | config B GPU1 (controller-idle) | 1 | 21.8 | 1.825 |
| DEC7-ENGINE-PACK | config C GPU1 (controller-idle) | 1 | 35.4 | 1.825 |
| DEC7-ENGINE-PACK | config C8 GPU1 (controller-idle) | 1 | 21.4 | 1.825 |
| DEC7-ENGINE-PACK | config D GPU1 (controller-idle) | 1 | 26.8 | 1.825 |
| DEC7-ENGINE-PACK | config D8 GPU1 (controller-idle) | 1 | 21.0 | 1.825 |

DEC5 derived idle windows (GPU1 ~16–27 W) are a historically grounded idle reference for the same cards; the DEC8 net-energy 20 W floor is a labeled estimate from W1 observations (17.1–25.3 W), not an in-window bare-idle protocol.

### Secondary energy: J/token and Wh/task (with C33 note)

**Secondary energy metrics (J/token, Wh/task): with corrections**
| metric | value | unit | campaign | limitations |
|---|---:|---:|---:|---:|
| energy_chain_delta_pct | -37.1 | % | DEC7-ENGINE-PACK | prefill-dominated; not a decode-efficiency claim; GPU-scope |
| energy_j_per_completion_token | 126.58 | J/token | DEC7-ENGINE-PACK | metric verbatim: 'window-avg GPU0 power x wall / completion_tokens, 1M-context cells, 1 Hz telemetry'; GPU-level only; PREFILL-DOMINATED window; generation-length dependent (per-cell 62-360 J/tok); NOT decode energy efficiency |
| energy_j_per_completion_token | 79.59 | J/token | DEC7-ENGINE-PACK | GPU-scope (GPU0 telemetry); the -37.1% A->D delta primarily reflects D's faster 1M prefill and MUST NOT be read as decode energy efficiency; same metric/caveats as config A row |
| energy_j_per_completion_token | 102.36 | J/token | DEC7-ENGINE-PACK | RECORDED J/token chain; computation script not retained; 2026-12-15 reconstruction (config-avg GPU0 power x per-cell wall / completion, median of 9 cells) corroborates within +/-6%; '1 Hz' in the source method is the CONFIGURED interval — observed median 1.825 s (C33); the formula uses measured wall time so the label never entered the arithmetic; prefill-dominated 1M cells — NOT decode efficiency; GPU telemetry scope (not wall power). |
| energy_wh_per_successful_task | 0.179 | Wh | DEC8-NEXTGEN | metric: GPU1 busy power x wall, corrected 2026-12-12 to Wh per successful task; GPU-telemetry scope |
| energy_wh_per_successful_task | 0.188 | Wh | DEC8-NEXTGEN | GPU1 busy power x wall, corrected 2026-12-12 to Wh per successful task (actual successful counts, not hourly rate) |
| energy_wh_per_successful_task | 0.218 | Wh | DEC8-NEXTGEN | GPU1 busy power x wall, corrected 2026-12-12 to Wh per successful task (actual successful counts, not hourly rate) |
| energy_wh_per_successful_task | 0.233 | Wh | DEC8-NEXTGEN | GPU1 busy power x wall, corrected 2026-12-12 to Wh per successful task (actual successful counts, not hourly rate) |
| energy_wh_per_successful_task | 0.235 | Wh | DEC8-NEXTGEN | GPU1 busy power x wall, corrected 2026-12-12 to Wh per successful task (actual successful counts, not hourly rate) |
| fc1_mxfp8_vs_nvfp4_energy_per_useful_task_delta_pct | -10.4 | % | DEC8-NEXTGEN | MXFP8's only measured win; cited in NGC-006 workload text but not published as a row (residue) |
| fc1_net_energy_wh | 417.0 | Wh | DEC8-NEXTGEN | GPU1 telemetry scope; idle floor is a labeled estimate (W1-observed 17.1-25.3 W); net = gross minus a 20 W idle floor; actual window 45.7 min (nominal 45-min label rounded); independent re-run reproduces avg 567.55 W / max 603.9 W / gross 432.43 Wh within rounding; ~0.3 Wh net residual exceeds rounding (±0.1 Wh) and is UNRESOLVED - original integration script/window bounds not preserved; per-sample clamped-floor hypothesis excluded (bounded by the flat 20 W model, opposite direction) |
| fc1_nvfp4_net_wh_per_useful_task | 0.1759 | Wh | DEC8-NEXTGEN | GPU1 telemetry scope; GPU0 production power excluded (shared load); 20 W idle floor subtracted (labeled estimate); 19 section 7 renders the same value as 0.176; NOT in the published measurement rows (residue) |
| flashnext_dual_net_wh_per_task | 0.359 | Wh | DEC8-NEXTGEN | GPU telemetry scope: dual 473.7+173.3 W (GPU0+1) re-verified from 1-Hz telemetry (473.70+173.26 = 646.96 W matches published 647.0); campaign record quotes '1.77x power for 1.82x throughput' - ratio of published averages 647.0/364.0 = 1.7775 rounds to 1.78x (record figure consistent with truncation); single-arm telemetry lost to resumed-session overwrite (364 W record-quoted); 20 W idle floor; recorded net energies do not reconcile with the floor models - labelled unresolved (power-and-efficiency.md §2) |
| flashnext_single_net_wh_per_task | 0.370 | Wh | DEC8-NEXTGEN | GPU1 telemetry scope (single-arm 1-Hz telemetry partially lost on resume — doc records the value); NOT in the published measurement rows (residue) |
| mxfp8_energy_per_useful_task_wh | 0.1576 | Wh | DEC8-NEXTGEN | GPU1 telemetry scope; 20 W idle floor subtracted (labeled estimate) |
| w1_energy_per_1m_req_delta_pct | -21.0 | % | DEC8-NEXTGEN | GPU telemetry scope |
| w1_energy_per_useful_task_delta_pct | -29.2 | % | DEC8-NEXTGEN | GPU telemetry scope |

Energy is secondary to watts. The DEC7 J/token chain (126.58→102.36→79.59) uses measured wall time, so the C33 sampling-label error never entered its arithmetic; the recorded chain is not exactly reproducible (computation script not retained) but is corroborated within ±6%. C31 net-energy residuals are labelled UNRESOLVED. Every energy figure is GPU-scoped (GPU telemetry × client wall time); wall power is a separate boundary; see power-and-efficiency.md and the Whole-system AC wall-power category.

**Sampling-label correction (C33), stated explicitly:** the DEC7 campaign
record labels its telemetry "1 Hz": that is the sampler's *configured*
1.0 s interval. Re-parsing all 7 retained DEC7 telemetry files measures
an observed median sampling gap of **1.825 s** (≈0.548 Hz): the sampler
sleeps its 1.0 s interval and then pays ≈0.82 s of per-iteration
subprocess overhead. This does not change the J/token arithmetic: the
numerator multiplies window-average power by client-measured wall time,
so the sampling label never entered the formula, but anyone recomputing
window energy from sample counts must use 1.825 s, not 1 s/sample
(assuming 1 s/sample understates window energy by ≈1.825×). Window-average
power itself is unbiased (sampling near-uniform; time-weighted means differ
from sample means by +0.08–0.38%). The recorded J/token chain is
corroborated by an independent from-scratch reconstruction within ±6% but
is **not exactly reproducible**: its computation script was not retained
and per-cell telemetry sub-windows were not timestamped.

## Interpretation

- The DEC8 records are the only campaign-era watt figures with a defined,
  recorded metric, so they anchor any cross-configuration watt comparison
  at equal scope (GPU1, or GPU0+1 for the FlashNext dual arm).
- The FlashNext dual-vs-single relationship is the one within-family
  comparison carried as a ratio: ≈1.78× the single-arm power
  (647.0 / 364.0 = 1.7775) for ≈1.82× the throughput
  (1707.7 / 938.9 = 1.8188), ≈energy-neutral per task. The campaign
  record quotes "1.77× power for 1.82× throughput"; 1.77× is consistent
  with truncation of 1.7775 (C30: the correctly rounded ratio is 1.78×;
  the repository leads with the rounded derived ratio and keeps the quote
  attributed). The dual-arm averages were independently re-verified from
  the shipped telemetry (473.70 + 173.26 = 646.96 W); the single-arm
  364 W average is a campaign-record figure (its telemetry was lost when
  the resumed FC2 monitoring session overwrote the sampler file).
- The DEC7 A→C→D chain (126.58 → 102.36 → 79.59 J/token, −37.1%) is
  GPU-scope and **prefill-dominated** at 1M: it must not be read as
  "decode energy efficiency −37%" (the campaign's own verification says
  so). At 1M the request window is ~88 s prefill vs 0.4–2.5 s decode
  (config A), so a ~48 kJ window divided by a ~200-token completion
  yields hundreds of J/tok (per-cell range 62–360), not the ~1 J/tok a
  decode-rate reading would suggest.
- The sampled 535–572 W band (single-GPU 1M decode) sits well below the
  configured 600 W cap; sustained power throttling is not evidenced.
  Clock drops can be neither confirmed nor refuted for DEC5 (no clock
  fields, documented gap). DEC7/DEC8 retained clock series make a
  historical throttle analysis possible but it has never been performed;
  no throttle conclusion is claimed.
- No performance-per-watt chart exists. This is a deliberate documented
  absence: the data does not support the precision a chart would imply (no
  per-configuration power attribution, no idle denominator, no
  whole-system numerator). The two derived tok/s-per-watt values in
  [power-and-efficiency.md](../power-and-efficiency.md) §3 carry their
  approximate-attribution labels.

## Limitations

- **GPU telemetry is never wall power.** Campaign instrumentation did not
  measure whole-system draw; continuous whole-system AC wall telemetry
  (2026-10-27 → 2026-12-17) is published in the Whole-system AC wall-power
  category. Never use these figures for PSU sizing, circuit loading, or
  UPS capacity.
- The 600 W figure is a configured limit, never measured consumption;
  combined GPU limits are never presented as measured system draw.
- Recorded above-cap samples are flagged, not reconciled: the FC1 sampled
  maxima (603.9 / 605.6 W) and six DEC7 telemetry-window maxima
  (602.68–609.3 W, t09_windows) sit a few watts above the nominal 600 W
  limit (instantaneous sampling against a configured limit is a plausible
  reading, but that is inference, not a recorded explanation).
- FC2 single-arm 364 W: campaign-record figure; telemetry lost (never
  presented as re-verified like the dual arm).
- C31: DEC8 net-energy residuals are labelled **UNRESOLVED**, not
  attributed to a mechanism (A-arm 15.5 vs 15.2 Wh flat-model; FC2 dual
  157.2 Wh matches neither floor model; the original integration script
  and exact window bounds were not preserved).
- C29: DEC7 narrative/telemetry-CSV discrepancies (D-row 527.2 W vs
  507.8 W; "468–533 W" and "GPU1 avg 20–32 W" not reproducible) are
  flagged rather than reconciled; this repository cites the CSV values.
- No idle protocol existed in the campaign era; idle figures are derived
  references or labeled estimates only.
- No electricity-cost estimates are made here: no owner utility rate
  exists anywhere in this repository; the illustrative rates in
  power-and-efficiency.md §5 are not the owner's rates.
- FC1 A-vs-B windows are unequal (45.7 vs 15.6 min, owner-shortened) and
  the arms differ in slot count and expert placement; no average is
  manufactured from incompatible windows without that qualification.
- A defensible campaign-total energy figure does not exist (DEC8 1-Hz
  integrations cover stream windows only); GPU-hours cannot be stated as
  a single defensible total from retained artifacts.
- All figures reflect the non-stock tuned platform (see Configuration);
  tuning applicability per campaign is unverified.

## Evidence

- Evidence records: RC1-S07 (DEC5 GPU telemetry), RC1-S08 (driver/
  telemetry boundary), CMP7-003 (DEC7 energy chain), NGC-013/014/015/025/
  026 (DEC8 energy records), plus recovery records in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/telemetry-summaries.csv`](../data/telemetry-summaries.csv)
  (per-window GPU telemetry aggregates; GPU scope only) ·
  [`../data/chart-data/`](../data/chart-data/) (gpu-power,
  power-comparisons series).
- Full treatment, metric definitions, identities, and illustrative
  (non-owner-rate) operating costs:
  [power-and-efficiency.md](../power-and-efficiency.md); sampling-interval
  verification: [methodology.md](../methodology.md) §12.3; corrections
  C29–C33: [corrections.md](../corrections.md).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, configuration, scope).
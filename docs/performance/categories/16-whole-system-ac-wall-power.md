# 16. Whole-system AC wall power

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md) · [Power & efficiency](../power-and-efficiency.md)

Every number in this category is generated from the curated whole-system
datasets ([`../data/whole-system-*.csv`](../data/schema.md)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the datasets keep recorded literals).

## Question

What does the whole workstation actually draw from the AC wall — idle,
under campaign-matched workloads, at sustained load and at peaks — and how
do those AC figures relate to per-card GPU board telemetry and to the
published GPU-scoped energy records? Watts are the primary metric; Wh,
Wh/task and completion tokens/kWh are secondary and always carry their
measurement scope.

## Measurement boundary (owner-confirmed)

AC wall outlet → Shelly Plug US Gen 4 meter → UPS surge-only pass-through
(no battery/inverter path) → workstation PSU (the sole connected load on
that plug; passive surge-strip circuitry is unmeasured and not assumed
strictly zero). PSU: Super Flower Leadex Titanium 1700 W (Cybenetics
Titanium) — documented for hardware transparency only; no PSU efficiency
curve is assumed and no DC power is back-calculated from residual watts.
Units published here: watts (W), watt-hours (Wh), Wh/task and completion
tokens/kWh only — no electricity-cost figures.

AC wall power and GPU board telemetry are categorically distinct
measurement scopes and are never merged into one interchangeable metric.
Every figure below carries its scope label.

## Configuration

Platform: reference workstation (see
[hardware-and-software.md](../hardware-and-software.md)): 2× NVIDIA RTX
5090 (32,607 MiB recorded capacity each), PCIe Gen4 x16, AMD Threadripper
PRO 5955WX, 128 GB DDR4 ECC quad-channel. Metering: Shelly Plug US Gen 4 at
the AC wall outlet, upstream of the UPS surge-only pass-through; the
workstation is the sole connected load on that plug. The PSU nameplate
(Super Flower Leadex Titanium 1700 W, Cybenetics Titanium) is documented
for hardware transparency only; no efficiency curve is assumed and no DC
power is back-calculated from residual watts.

## Methodology

- Stored telemetry: 15 s scrape cadence (99.99% of inter-sample intervals
  ≤16 s); the meter updates its active-power value on a 30 s cadence, so
  two equal consecutive samples represent one source update scraped twice.
- Integration: boundary-clamped half-open `[t0, t1)` step (forward-hold)
  integration over stored samples; inter-sample intervals >45 s are
  unsupported and integrate zero; no integration across gaps.
- Sustained load: unbroken qualifying runs (inter-sample gap ≤45 s, reset
  on any below-threshold sample) are reported separately from 300 s merged
  clusters; a merged cluster span is never described as uninterrupted
  operation.
- Idle qualification: 2-hour windows with ≥7,080 s supported time, max
  <250 W, GPU utilization <10% and ≥50% VRAM coverage on both GPUs;
  sliding and non-overlapping bases reported separately.
- Matched GPU-vs-wall comparison: common-support spans (campaign activity
  ∩ wall ∩ GPU0 ∩ GPU1 supported spans); derived columns are blank on
  windows classified unavailable; negative residuals are retained and
  labeled, never removed.
- Energy reconciliation: integrated stored active power vs the cumulative
  meter counter over gap-free segments, with counter edges matched to the
  nearest stored sample (|offset| ≤30 s).

## Results

### Idle power (qualified windows)

**Whole-system idle power (qualified idle windows)**
| population | basis | windows | median W | q1 W | q3 W | quietest W | quietest window (UTC) |
|---|---:|---:|---:|---:|---:|---:|---:|
| bare | non-overlapping-7200s | 1 | 133.26 | 133.26 | 133.26 | 133.26 | 2026-12-05T06:52:02Z |
| bare | sliding-600s | 3 | 133.42 | 133.26 | 133.53 | 133.26 | 2026-12-05T06:52:02Z |
| model-resident | non-overlapping-7200s | 353 | 136.87 | 135.74 | 148.59 | 132.45 | 2026-11-30T22:52:02Z |
| model-resident | sliding-600s | 4209 | 136.87 | 135.73 | 148.45 | 132.21 | 2026-11-30T23:22:02Z |

Qualified idle 2-hour windows: >=7,080 s supported, max <250 W, GPU utilization <10%, VRAM coverage >=50%. Sliding and non-overlapping bases are reported separately. Scope: whole-system AC power at the metered wall outlet. Bare-VRAM evidence is a single non-overlapping window - indicative only, never an equivalence claim.

Bare-VRAM evidence is a single non-overlapping window (133.26 W); it is
indicative only and is not compared for equivalence with the
model-resident distribution.

### Sustained load vs peaks (five thresholds)

**Sustained-load thresholds: unbroken runs vs merged clusters**
| threshold W | clusters | runs | longest run s | run samples | supported s | tw in runs W |
|---|---:|---:|---:|---:|---:|---:|
| 500 | 411 | 1510 | 21900.0 | 1461 | 529590.0 | 841.39 |
| 800 | 360 | 2099 | 11025.0 | 736 | 388995.0 | 893.35 |
| 1000 | 308 | 557 | 1080.0 | 73 | 20235.0 | 1115.71 |
| 1200 | 39 | 104 | 165.0 | 12 | 3705.0 | 1274.05 |
| 1400 | 13 | 21 | 15.0 | 2 | 315.0 | 1433.31 |

Runs are unbroken qualifying samples (inter-sample gap <=45 s, reset on any below-threshold sample); clusters are 300 s merged spans and are NOT uninterrupted operation. Scope: whole-system AC power at the metered wall outlet; sampled maxima are not instantaneous sub-second electrical transients.

**November high-load cluster: runs and interruptions**
| cluster start (UTC) | cluster end (UTC) | span s | runs | interruptions s | supported run s |
|---|---:|---:|---:|---:|---:|
| 2026-11-12T03:49:47Z | 2026-11-12T13:41:02Z | 35475.0 | 6 | 45.0;225.0;45.0;195.0;60.0 | 34905.0 |

The 35,475 s merged cluster decomposes into 6 unbroken runs with 5 interruptions (45, 225, 45, 195, 60 s); the cluster span is never described as uninterrupted operation.

The ≥1400 W observations are isolated two-sample runs (one 30 s meter
update scraped twice): peaks, never sustained operation. The highest
sampled observation (1452.8 W, 2026-12-14 09:07:32 UTC) is owner-confirmed
concurrent dual serving-lane inference; the highest campaign-associated
observation (1434.0 W, 2026-12-12 03:50:47 UTC) is verified inside the
DEC8 FC2 dual-arm execution interval. Sampled maxima are not instantaneous
sub-second electrical transients.

**Highest sampled wall-power observations**
| rank | peak (UTC) | W | cluster s | runs | longest run s | attribution |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 2026-12-14T09:07:32Z | 1452.8 | 2250.0 | 11 | 210.0 | serving-lane inference (concurrent dual lanes) |
| 2 | 2026-12-15T00:56:47Z | 1450.3 | 2460.0 | 8 | 1080.0 | serving-lane inference (concurrent dual lanes) |
| 3 | 2026-12-15T07:31:02Z | 1447.2 | 2895.0 | 9 | 1875.0 | serving-lane inference (concurrent dual lanes) |
| 4 | 2026-12-14T11:50:02Z | 1444.1 | 1845.0 | 10 | 330.0 | serving-lane inference (concurrent dual lanes) |
| 5 | 2026-12-15T08:25:32Z | 1440.5 | 3795.0 | 13 | 570.0 | serving-lane inference (concurrent dual lanes) |
| 6 | 2026-12-12T03:50:47Z | 1434.0 | 825.0 | 8 | 105.0 | DEC8 FC2 dual-arm window |
| 7 | 2026-12-14T19:16:17Z | 1432.8 | 3495.0 | 28 | 405.0 | serving-lane inference (concurrent dual lanes) |
| 8 | 2026-12-14T20:40:47Z | 1429.0 | 1590.0 | 11 | 150.0 | serving-lane inference (concurrent dual lanes) |
| 9 | 2026-12-06T01:09:32Z | 1427.5 | 2040.0 | 6 | 1290.0 | serving-lane inference (concurrent dual lanes) |
| 10 | 2026-12-14T10:45:32Z | 1411.0 | 3600.0 | 20 | 480.0 | serving-lane inference (concurrent dual lanes) |

Top retained observations with attribution basis. Sampled maxima (30 s source / 15 s scrape cadence) are NOT instantaneous sub-second electrical transients; FC2 single-arm AC reconstruction is unavailable (short intervals dominated by system idle).

### Matched campaign windows: AC wall vs GPU board

**Matched campaign windows: AC wall vs combined GPU board (highlights)**
| campaign | window (UTC) | matched s | wall tw W | GPU0 tw W | GPU1 tw W | combined W | residual W | GPU share % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC7-ENGINE-PACK | 2026-12-07T06:06:31Z | 2070.0 | 756.77 | 519.61 | 31.04 | 550.65 | 206.13 | 72.8 |
| DEC7-ENGINE-PACK | 2026-12-07T07:24:57Z | 1215.0 | 774.44 | 541.05 | 36.14 | 577.18 | 197.25 | 74.5 |

Common-support matched windows (highlights: DEC7 long windows). The curated 72-window dataset is [whole-system-matched-gpu-wall.csv](../data/whole-system-matched-gpu-wall.csv): 62 matched, 10 unavailable (<60 s, blank derived columns), 2 short dual-int8 windows retain negative residuals (30 s wall-source vs 15 s GPU cadence aliasing). Residual watts are the unattributed whole-platform remainder - never CPU power.

Residual watts are the unattributed whole-platform remainder (CPU, RAM,
motherboard, storage, cooling, PSU conversion losses, passive surge strip,
sampling asynchrony) — never CPU power, and never a measured PSU
efficiency figure. Short windows under five minutes are indicative only.

### Workload efficiency (dual scope)

**DEC8 q4opt gross-AC efficiency vs published GPU-scope net**
| stream | span s | attempted | successful | tokens attempted | tokens successful | tw mean W | gross AC Wh | Wh/attempted | Wh/successful | tok/kWh (attempted) | published GPU net Wh/successful |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| q4opt-q1-a | 957.0 | 765 | 748 | 38556 | 37791 | 721.01 | 191.67 | 0.2505 | 0.2562 | 201158.5 | 0.188 |
| q4opt-q1-b | 937.0 | 630 | 616 | 31752 | 31122 | 690.51 | 179.72 | 0.2853 | 0.2918 | 176670.6 | 0.218 |

Gross whole-system AC per task (metered outlet; clamped step integration over [first_completion, last_completion)) with attempted and successful denominators, beside the published GPU-board net figure. The scopes are separate and never compared across scopes; no estimated AC idle floor is subtracted.

### Energy reconciliation and record support

**Energy-counter reconciliation segments**
| segment start (UTC) | nominal s | supported s | integrated Wh | counter Wh | diff % | flag |
|---|---:|---:|---:|---:|---:|---:|
| 2026-10-27T10:52:02Z | 72900.0 | 72900.0 | 3132.1 | 3132.4 | -0.011 | none |
| 2026-10-28T07:10:02Z | 510.0 | 510.0 | 19.6 | 18.9 | 3.518 | short-segment-cadence-quantization |
| 2026-10-28T07:21:32Z | 105.0 | 105.0 | 4.3 | 3.5 | 23.649 | short-segment-cadence-quantization |
| 2026-10-28T07:35:17Z | 285.0 | 285.0 | 11.0 | 11.9 | -7.538 | short-segment-cadence-quantization |
| 2026-10-28T07:42:47Z | 540.0 | 540.0 | 22.3 | 21.4 | 4.175 | short-segment-cadence-quantization |
| 2026-10-28T07:54:47Z | 150.0 | 150.0 | 6.1 | 5.8 | 4.752 | short-segment-cadence-quantization |
| 2026-10-28T08:02:02Z | 1277265.0 | 1277265.0 | 83618.6 | 83386.2 | 0.279 | none |
| 2026-11-12T02:50:47Z | 144045.0 | 144045.0 | 15037.3 | 14934.7 | 0.687 | none |
| 2026-11-13T18:57:02Z | 486195.0 | 486195.0 | 44545.5 | 44386.9 | 0.357 | none |
| 2026-11-19T10:03:32Z | 949920.0 | 949920.0 | 52835.1 | 52788.7 | 0.088 | none |
| 2026-11-30T09:58:47Z | 329160.0 | 329160.0 | 15306.4 | 15348.5 | -0.274 | none |
| 2026-12-04T05:33:02Z | 5430.0 | 5430.0 | 284.8 | 295.9 | -3.775 | transitional-load-sampling-error |
| 2026-12-04T07:06:32Z | 150.0 | 150.0 | 6.2 | 5.7 | 7.972 | short-segment-cadence-quantization |
| 2026-12-04T07:12:02Z | 60675.0 | 60675.0 | 2833.4 | 2836.6 | -0.114 | none |
| 2026-12-05T00:08:47Z | 1035.0 | 1035.0 | 42.2 | 41.0 | 3.007 | short-segment-cadence-quantization |
| 2026-12-05T00:45:47Z | 292500.0 | 292500.0 | 17313.9 | 17233.8 | 0.464 | none |
| 2026-12-08T10:02:32Z | 259365.0 | 259365.0 | 13212.9 | 13216.9 | -0.03 | none |
| 2026-12-11T10:11:25Z | 489397.3 | 489397.3 | 34805.5 | 34687.6 | 0.34 | none |
| AGGREGATE |  |  | 283037.1 | 282356.4 | 0.241 | none |

Internal consistency between two signals from the same meter (integrated stored active power vs cumulative counter), not external lab calibration. Segments are gap-free (>45 s split); counter edges matched to the nearest stored sample (|offset| <=30 s). Segments with >=2% differences are flagged (short-segment cadence quantization / transitional-load sampling error).

**Gap ledger (>45 s) and record support**
| kind | start (UTC) | end (UTC) | gap s | classification | supported s | coverage % |
|---|---:|---:|---:|---:|---:|---:|
| gap | 2026-10-28T07:07:02Z | 2026-10-28T07:10:02Z | 180.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-10-28T07:18:32Z | 2026-10-28T07:21:32Z | 180.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-10-28T07:23:17Z | 2026-10-28T07:35:17Z | 720.0 | exporter-or-device-outage-unknown-cause |  |  |
| gap | 2026-10-28T07:40:02Z | 2026-10-28T07:42:47Z | 165.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-10-28T07:51:47Z | 2026-10-28T07:54:47Z | 180.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-10-28T07:57:17Z | 2026-10-28T08:02:02Z | 285.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-11-12T02:49:47Z | 2026-11-12T02:50:47Z | 60.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-11-13T18:51:32Z | 2026-11-13T18:57:02Z | 330.0 | exporter-or-device-outage-unknown-cause |  |  |
| gap | 2026-11-19T10:00:17Z | 2026-11-19T10:03:32Z | 195.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-11-30T09:55:32Z | 2026-11-30T09:58:47Z | 195.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-12-04T05:24:47Z | 2026-12-04T05:33:02Z | 495.0 | exporter-or-device-outage-unknown-cause |  |  |
| gap | 2026-12-04T07:03:32Z | 2026-12-04T07:06:32Z | 180.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-12-04T07:09:02Z | 2026-12-04T07:12:02Z | 180.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-12-05T00:03:17Z | 2026-12-05T00:08:47Z | 330.0 | exporter-or-device-outage-unknown-cause |  |  |
| gap | 2026-12-05T00:26:02Z | 2026-12-05T00:45:47Z | 1185.0 | prometheus-container-restart |  |  |
| gap | 2026-12-08T10:00:47Z | 2026-12-08T10:02:32Z | 105.0 | scrape-hiccup-unknown-cause |  |  |
| gap | 2026-12-11T10:05:17Z | 2026-12-11T10:11:25Z | 367.7 | exporter-or-device-outage-unknown-cause |  |  |
| record_summary | 2026-10-27T10:52:02Z | 2026-12-17T02:08:02Z |  |  | 4369627.3 | 99.878 |

Every stored gap >45 s with classification, plus the record summary: supported share of nominal span and the ledger identity (sum of gaps == nominal - supported). Counter resets: 0.

The reconciliation is internal consistency between two signals from the
same meter — not external lab calibration. Eight segments with ≥2%
differences are flagged: seven short (<1 h) cadence-quantization segments
(up to 23.6%) and one 5,430 s transitional-load segment (−3.775%).

## Interpretation

Idle power is flat with respect to VRAM residency at this resolution; the
qualified model-resident distribution is the defensible idle baseline and
the single bare-VRAM window is indicative only. Sustained load separates
cleanly from peaks: merged-cluster spans overstate uninterrupted operation,
and the ≥1400 W observations are single meter updates scraped twice.
Matched campaign windows show GPU board power dominating wall power
(≈71–79% share on matched busy windows), with the residual carried as an
unattributed platform remainder — never CPU power. Gross-AC workload
efficiency and the published GPU-scope net figures answer different
questions and are reported in separate scopes.

## Evidence

- Curated datasets: [whole-system-idle.csv](../data/whole-system-idle.csv),
  [whole-system-matched-gpu-wall.csv](../data/whole-system-matched-gpu-wall.csv),
  [whole-system-sustained.csv](../data/whole-system-sustained.csv),
  [whole-system-peaks.csv](../data/whole-system-peaks.csv),
  [whole-system-q4opt-efficiency.csv](../data/whole-system-q4opt-efficiency.csv),
  [whole-system-energy-reconciliation.csv](../data/whole-system-energy-reconciliation.csv),
  [whole-system-gap-ledger.csv](../data/whole-system-gap-ledger.csv).
- Canonical measurement dataset:
  [measurements.csv](../data/measurements.csv) ·
  [evidence-index.csv](../data/evidence-index.csv).
- Campaign evidence references: DEC7 telemetry windows (configurations A
  and C), DEC8 FC1/FC2/q4opt stream records, and the historical AC wall
  telemetry record (2026-10-27 → 2026-12-17) behind every figure above.

## Limitations

- The UPS surge-path contribution is unmeasured (not assumed zero); PSU
  efficiency is not measured; no vendor meter accuracy specification is
  independently verified.
- Sampled maxima (30 s source / 15 s scrape cadence) are not instantaneous
  electrical peaks; sub-second transients are unobservable.
- FC2 single-arm AC wall reconstruction is unavailable: signature
  intervals ≤30 s are dominated by system/idle load.
- Pre-campaign sustained blocks and several high-load events remain
  unattributed; they are retained as unattributed, not force-assigned.
- Bare-VRAM idle evidence is n=1 (non-overlapping): indicative only.
- Short (<5 min) matched windows are indicative; two retain negative
  residuals from 30 s wall-source vs 15 s GPU cadence aliasing.
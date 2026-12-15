# 12. Engine upgrade regressions

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

What did each engine upgrade change on this platform — which regressions
and defects were caught, which were fixed, and which anomalies remain
open? Every item below carries its status: FIXED, OPEN, or
SCOPE-FLAGGED.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (two independent 32 GiB budgets);
  AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Engine chain under test (basalt family, third-party; one build per
  campaign):** 0.6.2-dev (DEC7-A baseline) → v0.7.0 (DEC7-B) → v0.7.1
  (DEC7-C/D, DEC8 production pin) → v0.7.2 (DEC8 FC1) → v0.7.3 (DEC8
  FC2/q4opt candidate era). Basalt is used as a fixed tool: engine-version
  comparisons measure *this workload on these builds*, not engine quality
  in general (limitations §1.3).
- **Letter-scheme discipline (C26):** DEC7 and DEC8 use A/B/C/D labels
  with DIFFERENT meanings (DEC7 C = v0.7.1 + RadixArk; DEC8 C = v0.7.3 +
  official NVFP4; DEC7 D = v0.7.1 + official pack; DEC8 D = v0.7.3 +
  MXFP8, rejected). Letters are campaign-local and the two schemes are
  never spliced. Related trap: both campaigns use the engine-author's
  public Qwen4 pack at different upstream revisions (sha256 `82d6bdee`
  vs `09bc931b`; same byte size) — hashes are never merged.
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
  between benchmark configurations (owner-confirmed). Platform-level PCIe
  P2P was enabled consistently throughout benchmarking (owner-confirmed).
  P2P support is non-stock: the campaign-era 620.70.06 module derives from
  the upstream QuixiAI/open-gpu-kernel-modules fork (Eric Hartford's fork
  of the NVIDIA open GPU kernel modules, derived from the tinygrad P2P
  work); the earlier 615.71.09 driver used a separate EKI-INDRADI patch
  checkout. Third-party work is credited upstream; no stock-versus-patched
  comparison is claimed and upstream benchmark results are not incorporated.
  Full detail: [hardware-and-software.md](../hardware-and-software.md).
  All Qwen4/FlashNext campaigns used basalt (owner-confirmed; build
  stamps retained); the December 1 historical record attribution remains
  UNRESOLVED (C34).

## Methodology

Comparisons are within-era and workload-scoped: the DEC7 grid is 3 reps/cell
with median + recorded sd; DEC8 ladders are 2 reps/cell medians with n=1
probes variance-flagged. **Scopes stay attached to small-sample figures**
(D-6I-3): the DEC8 1M ladder probes are n=1 in-campaign (variance
flagged), while the production 1M-struct confirmation used 3 reps — both
are correct in their scopes and neither is quotable without its scope.
Range figures follow the correction history: where C28 tightened a
documented range, the repository cites the exact CSV-derived values and
keeps the historical phrasing attributed.

## Results

### v0.7.0 decode regressions (DEC7, caught pre-adoption)

**v0.7.0 decode regressions by context/workload**
| metric | value | unit | context | workload |
|---|---:|---:|---:|---:|
| decode_delta_v070_conv_32k_pct | -29.6 | % | 32768 | v0.7.0 (B) conv/32K decode vs A baseline |

conv/short −10.1%, conv/32K −29.6%, conv/250K −17.3%; prose FASTER +24.7%/+33.0% at 32K/250K (conv-specific — C28). One build per campaign; baseline-conditional A. The recorded row carries the per-context deltas in its limitations; the prose-faster result is the C28 correction narrative.

The regression is **conv-specific** (C28): conv/short −10.1%, conv/32K
−29.6%, conv/250K −17.3% vs the 0.6.2-dev baseline, while B's prose was
FASTER at 32K (+24.7%) and 250K (+33.0%) and B prefill 32K was +33%
faster. The study's "conversation/prose −10%…−30%" supplement overstates
for prose; this repository cites the conv-specific regression. v0.7.1
recovers it (±5%).

### Tail-loss defect record (v0.7.0, FIXED)

**v0.7.0 tail-loss defect record**
_The tail-loss defect record is published narrative: the v0.7.0 B tail-loss FAIL (2048–32768) in the correctness batteries (CMP7-005), fixed by intro 8d0062afc / fix 97c10413. It is a closed defect, distinct from the OPEN post-1M TTFT tail (t12_ttft_tail). No separate measurement rows: the defect is a correctness-battery outcome, not a benchmark metric._

The tail-loss DEFECT was FIXED (intro 8d0062afc / fix 97c10413); B >2K results are unsuitable for useful-work comparisons. This is a closed defect, distinct from the OPEN post-1M TTFT tail.

The v0.7.0 long-prompt tail-loss defect FAILED at 2K–32K prompts
(PASS at 512/1024); forensics are preserved: bug-intro commit
`8d0062afc`, fix commit `97c10413`. B results above 2K are marked
unsuitable for useful-work comparisons (CMP7-005) — the defect was
caught before production adoption.

### Post-1M TTFT tail probes (v0.7.1, OPEN)

**v0.7.1 post-1M TTFT tail probe rounds**
| experiment | metric | value | unit | limitations |
|---|---:|---:|---:|---:|
|  | ttft_tail_after_1m_s | 5.55 | s | 1M-context-specific post-request admission/cleanup latency; throughput unaffected (latency tail, not rate regression); accepted, monitored cost; NO fix claim exists |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | -0.01 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | -0.05 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | 5.5 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | 5.6 | s | v0.7.1 post-1M TTFT tail is OPEN/reproducible (no fix claim, CMP7-006); 250K triggers nothing; replicate-level values recovered here. |

OPEN and reproducible: +5.5 s on the NEXT short request after a 1M context; −0.01/−0.05 s at 250K; baseline 0.2598 s median. No fix claim. Probe rounds are replicate-level detail (CMP7-006).

A 1M-context request leaves a **+5.5 s TTFT tail on the NEXT short
request** — reproducible; 250K triggers nothing; it is a latency tail,
not a rate regression; **no fix claim exists** (CMP7-006, status OPEN).
Recovered probe rounds: +5.5/+5.6 s at 1M; −0.01/−0.05 s at 250K;
baseline 0.2598 s median. DEC8 mechanism probing (e-mix ladders) is
retained unpublished; the anomaly stays labeled open.

### 1M-struct collapse and acceptance ranges (v0.7.3 era)

**1M-struct collapse and acceptance ranges**
| experiment | metric | quant | value | unit | limitations |
|---|---:|---:|---:|---:|---:|
|  | struct_1m_decode_tps | NVFP4 experts | 24.1 | tok/s | second Phase-1 disqualifier alongside the tool gate |
| DEC8-1M-PROBES | decode_tps | NVFP4 experts + Q6_K dense | 144.6 | tok/s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-1M-PROBES | decode_tps | as recorded | 146.6 | tok/s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC1-LADDER | decode_tps | NVFP4 experts + Q6_K dense | 191.7 | tok/s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-FC1-LADDER | decode_tps | MXFP8 experts | 151.9 | tok/s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | decode_tps | NVFP4 experts + Q6_K dense | 137.6 | tok/s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | decode_tps | NVFP4 | 21.7 | tok/s | n=1 VARIANCE-FLAGGED probe; |
| DEC8-Q4OPT-LADDERS | decode_tps | MXFP8 experts | 21.7 | tok/s | n=1 VARIANCE-FLAGGED probe; |

1M-struct decode records (v0.7.3 era): production confirmation 24.1 tok/s median (n=3) — the collapse value; the n=1 variance-flagged probes recorded at 1M-struct span 21.7–191.7 tok/s across arms and builds (quant column: FC1 NVFP4 191.7 / MXFP8 151.9; 1M-PROBES 144.6 and 146.6 as-recorded; Q4OPT a-arm 137.6; c-arm 21.7 NVFP4 / d-arm 21.7 MXFP8). Probe values are arm- and build-conditional — keep scopes attached, D-6I-3. The acceptance ranges (B 61–72% vs A 68–82%) are the DEC7 v0.7.0 A/B correction record (C28 exact); DEC7 acceptance rows render in t07_accept.

1M-context structured decode collapsed on every v0.7.3 config in the
q4opt ladder (B 23.2 / C 21.7 / D 21.7 tok/s vs A 137.6 — ladder probes
n=1, variance-flagged; C/D/A render from the table above — B's 1M figure
is a retained campaign-record citation (q4opt-q1 b-ladder-1m, n=1), not
a published measurement row); the production confirmation recorded a
24.1 tok/s median over 3 reps. This was the second Phase-1 disqualifier
for candidate
C (after the tool-reliability gate — see
[category 11](11-quality-and-reliability.md)). Documented acceptance
ranges: B 61–68% vs A 69–82% as recorded; C28-tightened CSV medians span
B 61–72% and A 68–82% — both are cited with their provenance, never
merged.

Chart: [engine-version.svg](../charts/engine-version.svg) (the published
baseline chain the regressions attach to).

## Interpretation

- Engine-version behavior on this platform is measurable and
  version-bounded: a confirmed v0.7.0 decode regression (conv-specific),
  a preserved v0.7.0 long-prompt tail-loss defect with forensics (fixed),
  a v0.7.1 post-1M TTFT tail (accepted and monitored, no fix claim), and
  a v0.7.3-era 1M-struct collapse that helped disqualify the fastest
  candidate at the production gate.
- The regression record is a detection story, not an engine-quality
  story: basalt is used as a fixed tool (one build per campaign), the
  comparisons measure this workload on these builds, and every figure is
  conditional on the recorded baseline. DEC7-A is a 0.6.2-DEV build
  (+618 commits over tagged v0.6.2 — CMP7-013), so its "baseline" status
  is era-internal and all DEC7 deltas are baseline-conditional.
- The tail-loss and TTFT-tail items are distinct and must not be
  conflated: one is a fixed generation-truncation defect; the other is an
  open, reproducible latency anomaly with a probed mechanism and no fix.
- Raw throughput did not decide the production choice — the gate result
  in [category 11](11-quality-and-reliability.md) is where the 1M-struct
  collapse carries production weight.

## Limitations

- One build per campaign; no multi-build engine study exists.
- Baseline-conditional: DEC7-A ran a 0.6.2-DEV build; deltas are
  conditional on that baseline (CMP7-013).
- DEC7-B omitted 500K/1M cells by design; B >2K results carried the
  tail-loss defect and are unsuitable for useful-work comparisons.
- Workload-scoped: fixture workloads are synthetic and opaque; per-test
  comparisons are per-token-rate comparisons over different output sets.
- Letters are campaign-local (C26); DEC7/DEC8 chains are never spliced,
  and the two "official pack" revisions are never merged.
- DEC8 1M ladder probes are n=1 (variance-flagged); the production
  confirmation is n=3 — keep the scopes attached when either is quoted
  (D-6I-3).
- The post-1M TTFT tail remains OPEN: reproducible, mechanism probed,
  no fix claim; it must not be presented as resolved or as affecting
  throughput.

## Evidence

- Evidence records: CMP7-004 (decode regression), CMP7-005 (tail-loss),
  CMP7-006 (TTFT tail), CMP7-013 (baseline-conditional), NGC-010 (1M-
  struct collapse), plus Phase 6J recovery records (recovered probe
  rounds and per-config probe detail) in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv).
- Correction history (C26/C28): [corrections.md](../corrections.md);
  defect catalog: [negative-results.md](../negative-results.md) §10;
  gate context: [findings.md](../findings.md) (later-campaign findings);
  comparability limits: [limitations.md](../limitations.md) §3.
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, context, workload).
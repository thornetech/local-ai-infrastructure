# Corrections history

The source study recorded its own corrections during audit (C1–C21). They
ship here because an audit trail that survives corrections is a credibility
asset, not an embarrassment. Reviewer correspondence and reviewer
identities are not reproduced; this is the corrected technical record.

## Study-era corrections (C1–C21, 2026-12-06 audit)

| # | Correction |
|---|---|
| C1 | Peak-VRAM unit error ("31.4/32.6 GiB") → MiB-accurate form (31,358–31,418 MiB of 32,607 MiB). |
| C2 | Pack-size units (43.0/43.3 "GB" → GiB with decimal equivalents). |
| C3 | KV totals units (12.2 GB → 12.78 GB / 11.90 GiB) + backed-KV residual (~1.1%) disclosed, not explained. |
| C4 | Decode-deficit range 15–45% → 2–33% config-dependent; −2.4% floor labeled conv-only. Note: the public pages state the range as 2.4–32.8% (rounding of the same recorded figures), and the floor's underlying configuration is not itemized in the shipped dataset (findings.md F3). |
| C5 | Completion-token range 118–122 → 118–125 (pair 122/125). |
| C6 | "≈400× TTFT" → ≈390× (87.744/0.226 = 388). |
| C7 | PCIe expert-read range 12.6–62.6% → 12.6–74.7% overall, plotted runs 22.8–37.5%. |
| C8 | 1M prefill phrasing split by harness (engine 86.53–86.69 s; client wall 87.32 s incl. decode; third harness 88.62 s) + synthetic-inputs disclosure. |
| C9 | Dual prefill config-variance disclosure (17.1k vs 20.9k tok/s at 1M across recorded dual layouts). |
| C10 | 1.93× wall-composition note (prefill-dominated; decode phases ~0.14 s). |
| C11 | Warm-0.22 s composition note (~813 fresh tokens; not a 1M prefill). |
| C12 | Cache launch command transcribed verbatim from command.json (earlier shorthand omitted 5 flags). |
| C13 | Accuracy-extraction third argument + suite rename step documented. |
| C14 | "Private audit tree" mislocations corrected (raw artifact tree). |
| C15 | Calibration/quant-delta chart bars labeled representative-run (ABBA repeats ±1–2 tok/s). |
| C16 | Derived-value tags added to ratio claims (3.4×, 3.42×, +73%, 1.5–1.8×). |
| C17 | VRAM chart x-labels tag pp-only points; capacity read from chart data (single source of truth); 31,418 row added. |
| C18 | Footer wrapping (no more edge clipping); instance-scaling subtitle/SCOPE shortened. |
| C19 | "beat/beats" → "outperformed/ahead of" per tone guardrail. |
| C20 | Historical "27B-class" clarified (Flash Next pack ≠ November vLLM 27B). |
| C21 | Dangling internal reference internalized in the study README. |

Note: C19's "beat/beats" → "outperformed/ahead of" tone guardrail was
study-scoped; the public landing pages deliberately use plain
decision-headline wording.

## Stale-row disclosure (this integration)

The study's **root** audit table (`VERIFIED_RESULTS.csv`, row V29) still
carries the PRE-correction decode-deficit and PCIe ranges (15–45% /
12.6–62.6%). The corrected ranges (−2.4…−32.8% / 12.6–74.7%, per C4/C7)
are what the study's public findings document and every chart carry.
This integration uses the **corrected** values throughout and records the
stale row here rather than editing the historical record (the original
evidence tree is read-only). Readers comparing against the root audit
table should treat V29 as superseded.

## Notation reconciliation (this integration, C22)

**"+128.9% KV bytes/slot" is percent-of-baseline phrasing.** The recorded
engine lines (262,144 context) are int8 138,014,208 B/slot vs fp16
177,860,096 B/slot: fp16 = **128.9% of** int8 = a **+28.9% per-slot
increase**. Read as an increase, "+128.9%" would imply a 2.289× ratio,
which the recorded bytes do not support. The per-token total ratio is
separately exact: 22,109/12,189 = **1.814** = (2×9,920 + 2,269)/(9,920 +
2,269) — quantized K/V portion doubles, invariant state constant. The
per-slot ratio (1.289) differs from the per-token ratio (1.814) because
per-slot allocation carries fixed overhead; the engine's allocation policy
is not documented in the artifacts, and the ~1.1% elastic-backing residual
(LIMITATIONS §2.16) is disclosed, not explained. This repository states
the figures precisely and does not invent a reconciling mechanism.

## Grader corrections (accuracy track)

Three grader versions with a documented mid-study correction; the v3
phrase heuristic fired once, post-hoc, in the improving direction. Both
pre- and post-correction numbers are published in the study's grader
reconciliation; the corrected cell is excluded from headline conclusions.
See [negative-results.md](negative-results.md) §8.

## Energy-figure investigation (this integration — RESOLVED)

The DEC7 campaign-era energy chain (126.58 → 102.36 → 79.59 J/token,
−37.1%) initially looked inconsistent with naive power÷rate readings
(~0.9–2.7 J/tok decode-scope; ~0.05 J/tok prefill-scope at the sampled
GPU powers). The metric definition was recovered verbatim from the
campaign's energy record and its independent verification:
**"window-avg GPU0 power x wall / completion_tokens, 1M-context cells,
1 Hz telemetry"** — GPU-level only; denominator = generated (completion)
tokens only; window = the full prefill-dominated 1M request. At 1M the
window is ~88 s prefill vs 0.4–2.5 s decode, so a ~48 kJ window divided
by a ~200-token completion yields hundreds of J/tok (per-cell range
62–360). The order-of-magnitude flag is therefore explained by the
definition, not a measurement error. The campaign's own verification
states the −37.1% delta "primarily reflects D's faster 1M prefill …
must not be read as 'decode energy efficiency −37%'". Full treatment:
[power-and-efficiency.md](power-and-efficiency.md) §4. No force
reconciliation was needed once the recorded definition was read.

## Campaign-era corrections (C23–C29, this integration)

Corrections surfaced while verifying the DEC7/DEC8 campaign records
against their underlying artifacts. The campaign files are read-only
historical evidence; these are recorded here, not edited at source.

- **C23 — A8 966-vs-933 provenance.** The "A8 showed 966 t/s" figure
  traces to an INTERRUPTED A8 attempt (short/n8 = 966.5; overlap_pairs 14
  = partial coverage; 64k/n8 = null; short/n1 = 209.8 vs valid 331). The
  valid A8 re-run recorded 922.3 / 943.5 t/s → 933. The stale 966
  survives only in one narrative section; the data table and disposition
  use the valid 933 / 21-of-24. This repository uses 933.
- **C24 — CAND spec-acceptance superseded.** 69.5% was a subset-traffic
  artifact (13 lines); the stream-phase 75.0% (858 lines) is the
  acceptance-comparable number. The correction is recorded, not silently
  applied.
- **C25 — W1 a-ladder decode excluded.** The W1 a-ladder decode used a
  pre-patch schema (all-window median) and was excluded from the v0.7.2
  comparison — documented, not silently dropped.
- **C26 — cross-campaign letter-scheme collision.** The DEC7
  (v0.7.1-comparison) and DEC8 (q4opt) campaigns both use A/B/C/D labels
  with DIFFERENT meanings (DEC7 C = v0.7.1 + RadixArk ≈ DEC8 A; DEC7 D
  = v0.7.1 + official pack has no DEC8 counterpart; DEC8 C = v0.7.3 +
  official NVFP4; DEC8 D = v0.7.3 + MXFP8, rejected). A prior assessment
  summary spliced the two campaigns' chains; this integration keeps them
  strictly separate (case study 2 reports each campaign's own letters).
  Related trap: both campaigns use the engine-author's public Qwen4 pack
  at DIFFERENT upstream revisions (DEC7 D = rev 8d5b2768, sha256
  82d6bdee; DEC8 C = rev 4fb875b2, sha256 09bc931b; same byte size) —
  hashes are never merged.
- **C27 — VRAM unit looseness (DEC7 8-slot).** The documented "28.5–
  30.6 GiB" 8-slot peak carries MiB-value decimal looseness; the
  telemetry CSV exact peaks are 28,894 / 30,554 / 30,432 MiB = 28.2–
  29.8 GiB. The documented claim is kept as recorded; the CSV is cited
  for exact values.
- **C28 — acceptance-range and prose-regression understatement (DEC7).**
  The documented acceptance ranges (B 61–68% vs A 69–82%) understate the
  CSV medians (B conv+prose span 61–72%; A spans 68–82%). A supplement's
  "conversation/prose −10%…−30%" overstates for prose: the CSV shows B
  prose FASTER at 32K (+24.7%) and 250K (+33.0%) vs A — the v0.7.0
  regression is conv-specific (conv/short −10.1%, conv/32K −29.6%,
  conv/250K −17.3%). This repository cites the conv-specific regression.
- **C29 — DEC7 telemetry discrepancies (flagged, not reconciled).** The
  narrative's D-row average power (527.2 W) differs from the telemetry
  CSV (507.8 W); a "468–533 W average" is not reproducible from the CSV
  (2-slot averages 507.8–532.9 W); "GPU1 avg 20–32 W" differs from the
  CSV (C 35.4 / A8 61.1). These open discrepancies between the campaign
  narrative and its own telemetry CSV are flagged, not force-reconciled.

## Independent re-verification corrections (2026-12)

Independent re-verification checked the integrated figures against the shipped
evidence dataset and, where the original campaign telemetry survives, the
1-Hz records themselves (read-only). Three corrections follow the same
convention as above: the historical record is preserved and quoted, the
repository's own derived text is corrected, and open residuals are
labelled rather than force-reconciled.

- **C30 — FlashNext power-ratio quote (1.77× vs 1.78×).** The campaign
  record's "1.77× power for 1.82× throughput" (19 §7) is quoted verbatim
  in this repository. The ratio of the published averages is
  647.0/364.0 = 1.7775, which rounds to **1.78×** at two decimals; the
  record's 1.77× figure is consistent with truncation. Repository text
  now leads with the rounded derived ratio and keeps the quote
  attributed. Re-verification scope: the dual-arm averages reproduce from
  the shipped 1-Hz telemetry (473.70 + 173.26 = 646.96 W); the single-arm
  (C) telemetry was lost when the resumed FC2 monitoring session
  overwrote the sampler file (the first chain aborted before its
  telemetry was preserved), so 364 W is carried as a campaign-record
  figure. Throughput ratio verified: 1707.7/938.9 = 1.8188 → 1.82×.
- **C31 — DEC8 net-energy residuals (flagged, unresolved).** An
  independent re-run of the 1-Hz integration reproduces the FC1
  averages, maxima and gross energies within rounding (A 567.55 → 567.6
  W, max 603.9 W exact, gross 432.43 → 432.5 Wh; B 471.45 → 471.4 W,
  max 605.6 W exact, gross 122.75 → 122.7 Wh). The recorded NET figures
  do not reconcile: A-arm idle subtraction 432.5 − 417.0 = 15.5 ± 0.1 Wh
  vs the flat 20 W × window model 15.2 Wh; FC2 dual net 157.2 Wh matches
  neither a two-card 20 W floor (155.6 Wh) nor a single 20 W floor
  (160.7 Wh). A per-sample clamped-floor reading is EXCLUDED as an
  explanation (each sample subtracts min(P, 20 W) ≤ 20 W, so it can only
  move net energy above the flat-model value — the recorded A net sits
  below every recomputable bound). The original integration script and
  exact window bounds were not preserved in the shipped evidence; the
  residuals are labelled unresolved, not attributed to a mechanism.
- **C32 — spec-width headline precision.** The study's "−40%" headline
  (width 2 vs width 8) is a rounded characterization. Exact 2-run-mean
  deficits vs width 8: conv −38.1%, struct −53.4%, prose −31.4% (mean
  −41.0%). negative-results.md §1 already carried the per-workload
  deficits as integer roundings (conv −38%, struct −53%, prose −31%,
  mean ≈ −41%); the repository's other shorthand mentions now cite the
  same integers with the study headline attributed.
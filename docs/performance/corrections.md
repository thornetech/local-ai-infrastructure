# Corrections history

The source study recorded its own corrections during audit (C1–C21). They
ship here as part of the corrected technical record. Reviewer correspondence
and reviewer identities are not reproduced.

## Study-era corrections (C1–C21, 2026-12-06 audit)

| # | Correction |
|---|---|
| C1 | Peak-VRAM unit error ("31.4/32.6 GiB") → MiB-accurate form (31,358–31,418 MiB of 32,607 MiB). |
| C2 | Pack-size units (43.0/43.3 "GB" → GiB with decimal equivalents). |
| C3 | KV totals units (12.2 GB → 12.78 GB / 11.90 GiB) + backed-KV residual (~1.1%) disclosed; no explanation recorded. |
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
2,269): quantized K/V portion doubles, invariant state constant. The
per-slot ratio (1.289) differs from the per-token ratio (1.814) because
per-slot allocation carries fixed overhead; the engine's allocation policy
is not documented in the artifacts, and the ~1.1% elastic-backing residual
(LIMITATIONS §2.16) is disclosed; no reconciling mechanism is recorded.

## Grader corrections (accuracy track)

Three grader versions with a documented mid-study correction; the v3
phrase heuristic fired once, post-hoc, in the improving direction. Both
pre- and post-correction numbers are published in the study's grader
reconciliation; the corrected cell is excluded from headline conclusions.
See [negative-results.md](negative-results.md) §8.

## Energy-figure investigation (resolved)

The DEC7 campaign-era energy chain (126.58 → 102.36 → 79.59 J/token,
−37.1%) initially looked inconsistent with naive power÷rate readings
(~0.9–2.7 J/tok decode-scope; ~0.05 J/tok prefill-scope at the sampled
GPU powers). The metric definition was recovered verbatim from the
campaign's energy record and its independent verification:
**"window-avg GPU0 power x wall / completion_tokens, 1M-context cells,
1 Hz telemetry"**: GPU-level only; denominator = generated (completion)
tokens only; window = the full prefill-dominated 1M request. At 1M the
window is ~88 s prefill vs 0.4–2.5 s decode, so a ~48 kJ window divided
by a ~200-token completion yields hundreds of J/tok (per-cell range
62–360). The order-of-magnitude flag is therefore explained by the
definition, not a measurement error. The campaign's own verification
states the −37.1% delta "primarily reflects D's faster 1M prefill …
must not be read as 'decode energy efficiency −37%'". Full treatment:
[power-and-efficiency.md](power-and-efficiency.md) §4. The recorded definition explains the flag; no figure changes were needed.

## Campaign-era corrections (C23–C29, this integration)

Corrections surfaced while verifying the DEC7/DEC8 campaign records
against their underlying artifacts. The campaign files are read-only
historical evidence; these are recorded here, not edited at source.

- **C23: A8 966-vs-933 provenance.** The "A8 showed 966 t/s" figure
  traces to an interrupted A8 attempt (short/n8 = 966.5; overlap_pairs 14
  = partial coverage; 64k/n8 = null; short/n1 = 209.8 vs valid 331). The
  valid A8 re-run recorded 922.3 / 943.5 t/s → 933. The stale 966
  survives only in one narrative section; the data table and disposition
  use the valid 933 / 21-of-24. This repository uses 933.
- **C24: CAND spec-acceptance superseded.** 69.5% was a subset-traffic
  artifact (13 lines); the stream-phase 75.0% (858 lines) is the
  acceptance-comparable number.
- **C25: W1 a-ladder decode excluded.** The W1 a-ladder decode used a
  pre-patch schema (all-window median) and was excluded from the v0.7.2
  comparison; the exclusion is documented here.
- **C26: cross-campaign letter-scheme collision.** The DEC7
  (v0.7.1-comparison) and DEC8 (q4opt) campaigns both use A/B/C/D labels
  with different meanings (DEC7 C = v0.7.1 + RadixArk ≈ DEC8 A; DEC7 D
  = v0.7.1 + official pack has no DEC8 counterpart; DEC8 C = v0.7.3 +
  official NVFP4; DEC8 D = v0.7.3 + MXFP8, rejected). A prior assessment
  summary spliced the two campaigns' chains; this integration keeps them
  strictly separate (case study 2 reports each campaign's own letters).
  Related trap: both campaigns use the engine-author's public Qwen4 pack
  at different upstream revisions (DEC7 D = rev 8d5b2768, sha256
  82d6bdee; DEC8 C = rev 4fb875b2, sha256 09bc931b; same byte size);
  hashes are never merged.
- **C27: VRAM unit looseness (DEC7 8-slot).** The documented "28.5–
  30.6 GiB" 8-slot peak carries MiB-value decimal looseness; the
  telemetry CSV exact peaks are 28,894 / 30,554 / 30,432 MiB = 28.2–
  29.8 GiB. The documented claim is kept as recorded; the CSV is cited
  for exact values.
- **C28: acceptance-range and prose-regression understatement (DEC7).**
  The documented acceptance ranges (B 61–68% vs A 69–82%) understate the
  CSV medians (B conv+prose span 61–72%; A spans 68–82%). A supplement's
  "conversation/prose −10%…−30%" overstates for prose: the CSV shows B
  prose faster at 32K (+24.7%) and 250K (+33.0%) vs A; the v0.7.0
  regression is conv-specific (conv/short −10.1%, conv/32K −29.6%,
  conv/250K −17.3%). This repository cites the conv-specific regression.
- **C29: DEC7 telemetry discrepancies (flagged; unreconciled).** The
  narrative's D-row average power (527.2 W) differs from the telemetry
  CSV (507.8 W); a "468–533 W average" is not reproducible from the CSV
  (2-slot averages 507.8–532.9 W); "GPU1 avg 20–32 W" differs from the
  CSV (C 35.4 / A8 61.1). These open discrepancies between the campaign
  narrative and its own telemetry CSV are flagged and remain unreconciled.

## Independent re-verification corrections (2026-12)

Independent re-verification checked the integrated figures against the shipped
evidence dataset and, where the original campaign telemetry survives, the
1-Hz records themselves (read-only). Three corrections follow the same
convention as above: the historical record is preserved and quoted, the
repository's own derived text is corrected, and open residuals are
labelled as open.

- **C30: FlashNext power-ratio quote (1.77× vs 1.78×).** The campaign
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
- **C31: DEC8 net-energy residuals (flagged, unresolved).** An
  independent re-run of the 1-Hz integration reproduces the FC1
  averages, maxima and gross energies within rounding (A 567.55 → 567.6
  W, max 603.9 W exact, gross 432.43 → 432.5 Wh; B 471.45 → 471.4 W,
  max 605.6 W exact, gross 122.75 → 122.7 Wh). The recorded net figures
  do not reconcile: A-arm idle subtraction 432.5 − 417.0 = 15.5 ± 0.1 Wh
  vs the flat 20 W × window model 15.2 Wh; FC2 dual net 157.2 Wh matches
  neither a two-card 20 W floor (155.6 Wh) nor a single 20 W floor
  (160.7 Wh). A per-sample clamped-floor reading is excluded as an
  explanation (each sample subtracts min(P, 20 W) ≤ 20 W, so it can only
  move net energy above the flat-model value; the recorded A net sits
  below every recomputable bound). The original integration script and
  exact window bounds were not preserved in the shipped evidence; the
  residuals are labelled unresolved, not attributed to a mechanism.
- **C32: spec-width headline precision.** The study's "−40%" headline
  (width 2 vs width 8) is a rounded characterization. Exact 2-run-mean
  deficits vs width 8: conv −38.1%, struct −53.4%, prose −31.4% (mean
  −41.0%). negative-results.md §1 already carried the per-workload
  deficits as integer roundings (conv −38%, struct −53%, prose −31%,
  mean ≈ −41%); the repository's other shorthand mentions now cite the
  same integers with the study headline attributed.

## Recovery-pass corrections (C33–C34, 2026-12-15)

The 2026-12-15 research-recovery pass re-verified the retained telemetry from the
raw timestamps and re-examined the DEC1 attribution evidence before any
recovered measurement was ingested. Both corrections follow the same
convention: historical values are preserved and quoted, the mislabel is
corrected, and anything not conclusively established stays
labelled open.

- **C33: DEC7 telemetry sampling label: configured 1 Hz vs observed
  1.825 s.** The DEC7 campaign report and the energy-per-token table label
  the telemetry "1 Hz". Re-parsing all 7 retained telemetry files (3,304
  rows; 3,297 consecutive gaps) measures a median gap of **1.8250 s**
  (per-file medians 1.8220–1.8390 s; effective rate ≈0.548 Hz). Mechanism,
  from the retained sampler source: the sampler sleeps its configured 1.0 s
  interval and then pays ≈0.82 s of per-iteration subprocess overhead
  (driver query + two memory queries + a two-sample CPU query) before the
  next sample. Impact, re-checked independently: (1) window-average power is
  unbiased: sampling was near-uniform, and time-weighted means differ from
  sample means by +0.08–0.38% (A 519.31→519.72 W, C 527.23→527.96 W,
  D 507.76→509.68 W); (2) the J/token chain arithmetic does not use the
  sample count: it multiplies window-average power by client-measured wall
  times, so the label never entered the formula; (3) a from-scratch
  reconstruction (config-average power × per-cell wall ÷ completion tokens,
  median of the 9 cells) gives A 128.94 vs recorded 126.58 (+1.9%),
  C 102.68 vs 102.36 (+0.3%), D 74.92 vs 79.59 (−5.9%): the recorded chain
  is corroborated within ±6% but is **not exactly reproducible**: its
  computation script was not retained and per-cell telemetry sub-windows
  were not timestamped. Readers recomputing window energy from sample
  counts must use the observed 1.825 s interval; assuming 1 s/sample
  understates window energy by ≈1.825×. Scope: DEC7-only; DEC5 telemetry
  verified true ~1 Hz per GPU (median gap 1.0010 s) and DEC8 verified true
  1.000 s (all 11 files). All recovered DEC7 telemetry rows in this
  repository carry the observed interval; the recorded J/token values stand
  as the historical record with the reproduction caveat above.
- **C34: DEC1 engine attribution: UNRESOLVED.** The DEC1 historical
  record (2026-12-01 serving runs) previously carried "basalt (service
  era); attribution inferred". Re-examination of the retained evidence:
  the run logs contain no headers, endpoints, or engine identifiers; their
  output format matches the canonical bench-script family exactly, and BOTH
  family variants (the loopback-targeting 27B script and the
  docker-bridge-targeting flash-next script, modified 53 minutes before the
  first run) print identical formats. The most recent retained service-state
  capture (2026-11-30) shows the previous engine (vLLM 0.32.0, Qwen3.8-27B)
  on the loopback port; the basalt service unit matching the flash-next
  script's target (FN pack, dual-GPU peer) was captured 2026-12-04, three
  days after the runs; the basalt binary/pack existed from 2026-11-30,
  so a basalt-served Dec-1 scenario is plausible but not established. No
  Dec-1 service capture exists. Per the recovery discipline and the owner's
  2026-12-15 clarification, attribution is restated as **UNRESOLVED**
  wherever DEC1 identity appears: the engine is unresolved
  (basalt-or-vLLM era), and the **model identity is also unresolved**: the
  study's HISTORICAL.md inferred Qwen3.8 Flash Next from directory naming +
  script mtimes, while the owner's clarification refers to the December 1
  record as Qwen3.8-27B and states its attribution "remains unresolved
  pending additional evidence." Both candidate identities are documented;
  neither is conclusively established by the retained artifacts (header-free
  logs; a bench family containing both a 27B and a flash-next variant).
  All DEC1 measured values are unchanged (they are client-side measurements
  that stand regardless of engine or model identity), and the prior
  "attribution inferred" state is preserved in this correction history.
  The owner separately confirmed that all Qwen4 and FlashNext campaigns
  (DEC4/DEC5/DEC7/DEC8) used basalt with retained build stamps; that
  confirmation does not extend to the December 1 record.
- **C29 corroboration (no change).** The 2026-12-15 raw-timestamp re-verification
  independently confirms C29's disposition: the DEC7 telemetry-summary CSV
  values reproduce from the raw samples (GPU0 averages A 519.31 / C 527.23 /
  D 507.76 W; GPU1 averages A 31.83 / C 35.38 / D 26.75 W), the campaign
  report's D-row 527.2 W is a repetition of the C-row value (typo), and the
  narrative ranges ("468–533 W", "GPU1 avg 20–32 W") match no CSV row set
  (456.2–532.9 W and 21.0–61.1 W respectively). This repository already
  cites the CSV values; that choice is hereby corroborated.

## Research-integrity corrections (C35–C38, 2026-12-20 integration)

Independent review of the three 2026-12-18→20 campaign integrations (V080,
DF2, MGG) surfaced four presentation/provenance issues. The same convention
as above applies: recorded values are quoted and preserved, the
repository's own derived text is corrected, and open residuals are labelled
as open.

- **C35: the Muse verdict's "+17% above upstream's 400 W reference of
  1,545 tok/s" is an uncontrolled external-reference comparison.** The Muse
  case-study verdict quoted `1,545 tok/s` as an upstream 400 W reference.
  Provenance established 2026-12-20 (fetched and verified; evidence
  MGG-009): 1,545 tok/s is the upstream jesdga95/basalt
  `docs/models/museglimmer.md` 64-request aggregate table — the "drafter on
  (`--spec 16`)" row, `tools/batch_identity.py` harness, 256 tokens per
  slot, RTX 5090 at a 400 W CONFIGURED limit, seed 1, cold engine, mean of
  two runs. The campaign JSON's upstream block retains only the single-user
  decode fixtures (292/999/199 tok/s; they sum to 1,490, not 1,545) and the
  prefill figures. The verdict claim compares across differing configured
  power limits (600 W here vs 400 W upstream — neither is measured
  consumption), per-request output length (192 vs 256 tokens), harness
  (deep-eval concurrency sweep vs `batch_identity.py`), seed (42 vs 1), run
  count (single run vs mean of two), and engine-build state (the upstream
  engine build is not stated; this platform runs non-stock LACT tuning).
  The case-study verdict now discloses all of this and makes no efficiency
  claim; no efficiency inference is drawn from throughput alone. The
  historical verdict wording is quoted here, not silently edited away.
- **C36: the v0.8.0 stock control values differ from the 2026-12-18 matrix
  row (flagged; not reconciled).** The v0.10.0 verification table in
  case-studies/dflash2-domain-adaptation.md records v0.8.0 stock control
  values 655.6 / 1,353.7 / 498.0 tok/s (conv/struct/prose). The
  2026-12-18 Basalt v0.8.0 matrix JSON row for the same pack/drafter
  (`official-nvfp4` × `dflash2`) records 656 / 1,354 / 498. The control
  re-run raw artifacts are not retained in the shipped campaign JSON. Both
  value sets are recorded in the canonical dataset with explicit provenance
  notes (the control rows carry verification_level=direct-open; the matrix
  row is the JSON-traceable variant); the delta is single-run spread. The
  discrepancy is flagged here, NOT reconciled.
- **C37: the DFlash2 campaign JSON's target-checkpoint field names the
  RadixArk family while the report values identify the official pack as the
  splice base (flagged; not reconciled).**
  `data/dflash2-domain-adaptation.json` records
  `upstream.target_checkpoint = RadixArk/Qwen4-35B-A3B-NVFP4`, while the
  campaign report's stock-control values and the v0.10.0 verification text
  identify the official-NVFP4-09bc931b pack as the splice base: the
  report's stock numbers match the official matrix row (39,517 / 656 / 1,354
  / 498 class), not the RadixArk pack row (23,323 / 597 / 1,145 / 468), and
  the smoke splice pack size 34,396,849,425 B matches the official pack
  size class (~34.38 GB), not the 46 GB RadixArk pack. Both statements are
  recorded; the discrepancy is flagged, NOT reconciled (the raw capture
  artifacts live outside the shipped set). Canonical dataset rows use the
  report-identified base pack.
- **C38: the Muse verdict's "cleaner post-error tool-call handling" claim
  is removed (no Qwen4 tool-probe result exists).** The Muse case-study
  verdict claimed Qwen4-35B-A3B has "cleaner post-error tool-call
  handling". No Qwen4 tool-probe result exists for that campaign: the
  probe suite ran Muse-only (tag `v0.10.0-muse-glimmer`). The claim is
  removed/scoped in the derived text; the supported statement is that the
  Muse P3/P4 strict-suite issues are documented with the harness-vs-model
  distinction (P3 case-sensitive harness lookup; P4 keyword-list miss, plus
  a raw `<atem:function_calls>` markup leak on the post-error retry turn as
  a model-artifact concern), and no Qwen4 tool-probe result exists. The
  historical verdict wording is quoted here, not silently edited away.

## Evidence-integration corrections (C39–C41, 2026-12-21 integration phase 1)

Independent investigation of the nine handoff integrity flags against the
private recovery package confirmed three published-repo errors. The
convention above applies: recorded values are quoted and preserved, the
repository's own derived text is corrected, and open residuals are
labelled as open.

- **C39: the six DEC1 warm-cache historical rows recorded elapsed seconds
  under a tok/s unit and a `_tps` metric name.** `historical-references.csv`
  keys `DEC1-run1..6-warmcache` (evidence RECH-001) carry the cache-hit
  elapsed seconds (0.03–0.19 s) in `value` with unit `tok/s` and metric
  `warm_cache_reference_tps`; the recorded quantity is elapsed seconds on
  the 19,302-token repeated prompt. The rows are corrected to unit `s` and
  metric `warm_cache_elapsed_s`, with the corresponding true cache-hit
  rates (99,914–559,550 tok/s) named in `limitations`; recorded values are
  preserved and the derived category tables are regenerated. Published
  prose already quoted the true rates; no prose change was needed.
- **C40: M099's "GPU1 VRAM bandwidth NEVER measured" limitation is
  falsified by retained artifacts.** spec-comparison run-4/run-5
  results.txt record working GPU1 VRAM-copy reads of 1590/1592 GB/s from
  the same probe; the 0 GB/s reads in the other 10 probe runs are read
  failures (GPU1 was serving 11,727 experts during them), not physical
  zeros. The wording in `measurements.csv` (M099), `evidence-index.csv`
  (RC1-R36, RC1-S06), `limitations.md`, `methodology.md`,
  `hardware-reference.md`, decision record 001, and the generated category
  text (table specs and templates, regenerated) is corrected to state the
  failed-read/working-read split. M099's band remains GPU0-only; no
  systematic GPU1 characterization is claimed. Original wording is quoted
  here, not silently edited away.
- **C41: the 287 published DEC7_CONC repetition rows labelled `rep2` hold
  per-cell medians, not raw rep-2 values.** Each row's value is the per-cell
  median from `concurrency-runs.csv` (median arithmetic verified against
  `A-concurrency.jsonl` rep1/rep2 on a sampled cell; the measurement rows
  M1069+ already carry `median-of-2 reps`). The rows are relabelled
  `rep_label` `rep2` → `median` with matching key suffixes and a
  limitations disclosure; recorded values are unchanged. True raw per-rep
  values enter only via the separate repetition-layer integration.

## Evidence-integration phase-2 corrections (C42–C44, 2026-12-21)

- **C42: M089's "KV int8" attribution is removed as unsupported.** No
  retained artifact records the KV dtype for the DEC5 cpu-workers family
  (a grep of the campaign tree finds no `--kv`/`int8`/`fp16` line; the
  study row is the only source of the claim). The row's quantization
  field now reads "KV precision unrecorded"; the slot-byte signature
  (185,724,416 B at 1,048,576 tokens, an exact match to the fp16 elastic
  line) is retained as inferred supporting evidence only — it is not a
  confirmed dtype. The conflict is disclosed per row on the integrated
  cpu-workers rows: 8 published rows carry the disclosure; 12 further
  candidate rows were suppressed by the dataset duplicate-key contract
  (zero-scaling recorded identical values across worker configs, and the
  duplicate key carries no worker-count dimension); their per-run values
  remain in the private candidates and repetition layers.
- **C43: the A8 incomplete stage is documented cell-exactly and excluded
  from unsupported aggregate comparisons.** CMP7-015 now enumerates the
  three missing cells (64k-n2-rep2, 64k-n4-rep2, 64k-n8-rep2; 21/24
  retained; interrupted attempt, not rerun) per the verified
  A8-concurrency.jsonl cell enumeration; A8 aggregates remain narrative
  only and are not re-published as value rows.
- **C44: M099's failure-mode interpretation is labelled as inference.**
  The falsified part of the original claim ("GPU1 VRAM bandwidth NEVER
  measured") is directly evidenced by the spec-comparison run-4/run-5
  working reads (1590/1592 GB/s). Whether the 0 GB/s reads are read
  failures (versus physical zeros) is inference — GPU1 was serving 11,727
  experts during those runs, but no probe-failure log line exists. The
  C40 wording carries that label in M099's limitations.
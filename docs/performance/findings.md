# Findings

Headline results of the benchmark research track, with verification levels
and evidence IDs. Every figure keeps its qualification intact; the
limitations are listed inline and in
[`limitations.md`](limitations.md).

Units and conventions (from [`data/schema.md`](data/schema.md)): "1M" =
~1,000,000-token prompts (decimal 10⁶); KV/VRAM byte totals are
engine-recorded at the configured 1,048,576 (2²⁰) context where stated;
VRAM in MiB (binary); decode deficits stated as % slower (positive =
slower). Campaigns **DEC4** (Flash Next engine campaign, 2026-12-04) and
**DEC5** (Qwen4 study, 2026-12-05) differ in model, engine build, drafter,
and topology; no cross-campaign throughput comparison is meaningful.
DEC7/DEC8 are later engine/pack-comparison campaigns (2026-12-07 and
2026-12-08→13) on the current model family; they are reported separately
and never spliced with DEC5 dual-GPU numbers.

## F1. One million tokens of context, end-to-end, on a single RTX 5090 (DEC5)

- Prefill: cold 1M-class prompt at **11.4–11.6k tok/s** across the two
  reproduction directories (RC1-R21's run used a 996,223-token prompt,
  recorded in that measurement row's limitations; RC1-R05's serve lines
  used the exact 10⁶-token prompt and its two directories recorded
  engine-reported 86.53–86.69 s; client wall-to-completion 87.324 s
  including ~0.6 s of decode; a third harness recorded 88.62 s). Serve
  lines record `0 reused` (cold proven). Inputs are synthetic fixtures
  (opaque token-ID fixtures / generated filler records), not natural
  text. RC1-R21 (11,483.7 tok/s; wall 87.324 s; `cached_tokens: 0`),
  RC1-R05 (11,556.6 tok/s serve lines; 11,555.5 independent
  reproduction, ~0.01% spread; the 0.4% reproduction spread is the
  struct decode, stated below).
- Decode at 1M with DFlash2 spec-8: **241 / 543–545 / 215 tok/s**
  (conv / struct / prose); struct draft acceptance 94.5–94.6%. Two-directory
  reproduction within 0.4% on struct. RC1-R05, RC1-R06.
- Peak VRAM **31,358–31,418 MiB of 32,607 MiB** recorded capacity. The
  decomposition is structured by the model's hybrid architecture (10
  full-attention layers of 40, 2 KV heads × 256 head_dim, plus 30 GDN
  linear-attention layers), but the constants do not close it exactly:
  naive arithmetic gives 10 × 2 × 2 × 256 × 1 B = 10,240 B/token for the
  quantized K/V portion against the measured 9,920 (−3.1%); the engine's
  KV layout/packing detail is not recorded in the artifacts, so the
  recorded byte totals are authoritative and the constants explain the
  decomposition's structure, not its exact magnitude. The 2,269 B/token
  "invariant state" is the engine-recorded per-token invariant; the GDN
  layers' constant per-sequence state is a separate fixed allocation
  outside the B/token figure. Measured int8 KV **12,189 B/token
  (12.19 KB)**: 12.19 GB (11.35 GiB) for
  a 10⁶-token prompt; engine allocation at configured 1,048,576 context =
  12,781,219,328 B (11.90 GiB). **Headroom caveat: 1,189–1,249 MiB
  (3.6–3.8%): any additional resident allocation could overflow; "fits"
  is measured, not guaranteed.** RC1-R23, RC1-R24.
- Quality at 1M: **retrieval only**: 3 embedded codes (early/mid/late
  depths) recovered correctly at 128K/500K/1M, temperature 0,
  `cached_tokens: 0`, n=9 deterministic samples. **No million-token
  reasoning evaluation exists.** Do not read F1 as a reasoning claim.
  RC1-R21.
- Charts: cold-prefill, decode-by-context; KV-accounting data is
  chart08_kv_accounting.csv (table in case study 3; not charted). Limitations:
  single night, single boot window, synthetic inputs; allocation vs
  resident vs peak are distinct numbers (LIMITATIONS §2.16 residual).

## F2. Speculative decoding: DFlash2 > MTP > plain, workload-conditionally (DEC5)

- Short context, single GPU (2-pass means ± recorded sd): plain
  337/338/336 tok/s; MTP 508/684/477; DFlash2 spec-8 524/**1155**/474.
  Struct = **3.42× plain** (acceptance 95.4%, draft length 6.44).
  RC1-R13, RC1-R14, RC1-R15.
- At depth, DFlash2 ≥ MTP on conv and struct at every depth and on prose
  at 500K/1M (MTP prose is equal-to-slightly-better at 32K/250K: 432 vs
  437; 376 vs 392); the struct gap
  widens overall but non-monotonically: +62% at 32K, +67% at 250K, +65%
  at 500K, **+73% at 1M** (545 vs 315; derived from the plotted series).
  Struct acceptance 94.0–95.2% for DFlash2 vs 70.9–78.1% for MTP.
  RC1-R05..R09, RC1-R12.
- Scope of the depth-resolved drafter comparison: the plotted DFlash2
  series comes from the long-decode campaign directories and the MTP
  series from the dual-long single directories;
  chart04_workload_context.csv is the source of record (directory-level
  provenance in its source column), and the cited evidence rows carry
  the campaign records. The repository separately ships the
  final-scaling single-int8 context ladder (chart01; RC1-R03/R04;
  M019–M030) whose drafter launch args are not recorded; its 250K/500K
  single-GPU (int8) decode values sit 10–23% below the long-decode
  DFlash2 series (dual configurations diverge further where recorded;
  agreement ≤1.7% at 32K, ≤0.4% at 1M, recomputed from the shipped
  chart01/chart04 rows). The spread's cause is
  not recorded in the artifacts; candidate mechanisms documented
  elsewhere in this repository (draft-sampling temperature alternation,
  generated-token-count variance) are not confirmed for this
  divergence. Depth-resolved decode figures are directory-specific:
  do not splice ladders.
- Qualification: these are opaque fixture workloads; "struct" is highly
  draftable. 3.4× is a **workload-conditional ceiling**, not a general
  decode rate. Conv/prose gains are 1.4–1.6×; workload-conditional range
  across pairings: 1.41× (prose/plain) to 3.42× (struct/plain).
  Acceptance instrumentation is engine-reported, not externally validated.
- Charts: spec-decode comparison, acceptance-by-depth.

## F3. Dual GPU: prefill wins, decode usually doesn't (DEC5)

- Cold prefill (recorded args): dual-peer prefill runs **1.5–1.82× single at
  ≥250K** (250K: 8.660 vs 14.664 s; 500K: 19.218 vs 33.519 s; 1M: 48.327
  vs 87.744 s = 1.82×; serve-line rates 20,860–20,938 vs 11,536–11,556
  tok/s = 1.81×). At 32K parity; dual 32K carries a first-request
  warm-up artifact (no calibration request for the dual arm). RC1-R17,
  RC1-R18, RC1-R10.
- Decode: single-GPU ≥ dual at every matched depth except 1M (at 1M dual
  edges single on struct materially and conv trivially; prose 1.4%
  slower); dual loses up to **32.8%** at 32K–500K on the shipped peer
  ladder (chart01: 10.8–32.8% across the plotted configs). The study's
  recorded corrected range is 2.4–32.8% config-dependent (C4/C7); the
  2.4% floor's underlying configuration is not itemized in the shipped
  dataset. At 1M near parity under the positive=slower convention
  (−10.7%…+1.4%: struct favors dual by up to 10.7%, 601 vs 543; prose
  1.4% slower, 212 vs 215; conv parity within noise, 242 vs 241).
  chart01 series; RC1-R01..R12.
- Dual prefill throughput itself varies by expert-cache layout: 17.1k tok/s
  (peer share 0.60/0.40 worker-sweep config) to 20.9k (peer share 1;1
  cache/final-scaling config) at 1M: the 1.5–1.82× range spans these
  recorded dual configurations; it is not one dual layout. RC1-R10,
  RC1-R28.
- Mechanism recorded: **12.6–74.7% of decode expert reads cross
  PCIe/other-GPU** across recorded dual/peer configurations (plotted
  final-scaling dual runs: 22.8–37.5%; cache-experiment dual runs:
  65.7–74.7%); single-GPU runs keep every expert resident. RC1-R10
  (corrected range per C7; the root audit row V29 carries the pre-correction
  range; see [`corrections.md`](corrections.md)).
- Layer-split mode: 131K prefill 27.4k tok/s (1.53× single) but decode
  worse than single-MTP everywhere. RC1-R16.
- Qualification: topology and expert-placement policy differ between arms
  ("device-planned MoE tail is off" warning on dual runs), a
  placement-policy confound: GPU count and expert placement moved
  together. **This is not a clean GPU-count experiment.** All Qwen4 dual
  evidence is 0.6.2-era; the
  0.7.x-era dual retest was skipped (see case study 1 for the later-era
  FlashNext dual figures, reported separately).
- Charts: decode-by-context, cold-prefill.

## F4. Two independent instances, one per GPU: 1.93× aggregate decode (DEC5)

- Simultaneous 128K retrieval, one request per server (each
  `--max-running 1`): 899.7 + 791.6 = **1,691.3 tok/s aggregate = 1.93×**
  the 878.0 tok/s single-instance rate; wall 7.415/7.365 s vs 7.232 s
  isolated (near-zero cross-instance penalty). RC1-R20 (aggregate is a
  DERIVED sum).
- Wall time is dominated by the ~7.0–7.3 s of 128K prefill; each decode
  phase is ~0.14 s (118–125 tokens at 791–900 tok/s). The 1.93× figure is
  a **decode-phase rate, not a wall-time ratio**; the baseline is the single
  instance at the same 128K depth on the same retrieval task.
- Per-instance contention vs the isolated baseline: GPU0 **+2.5%**
  (899.7 vs 878.0), GPU1 **−9.8%** (791.6 vs 878.0), asymmetric; the
  aggregate is the flattering framing. Topology: one instance per GPU (two
  GPUs), not one shared device.
- **Scope: short-output retrieval workload** (completion tokens 118–125;
  the simultaneous pair generated 122 and 125). This is NOT continuous
  batching (one request per server) and not sustained long-form generation.
  Capacity beyond two instances was never exercised.
- Chart: instance-scaling. Decision record 001.

## F5. Quantization: three ABBA-designed comparisons (DEC5)

1. **Calibrated vs standard NVFP4 packs**: decode conv 542→608 tok/s
   (**+12.2%**), struct +0.9%, prose +2.5%; prefill unchanged. Mechanism:
   draft acceptance conv 69.9→75.6%, draft length 1.96→2.28; expected
   accepted tokens/step = 1 + draft_len × accept → 2.37→2.72 = +14.8%
   predicted vs +12.2% measured (**post-hoc consistency check, derived;
   not pre-registered**). **Caveat: the "standard" pack's conversion
   provenance is unrecorded** (hash pinned by audit recomputation only).
   RC1-R25.
2. **DQ6 vs DQ8** (dense Q6_K → Q8_0; experts NVFP4 in both): DQ8 decode
   −15.8% conv / −3.7% struct / −15.2% prose; **prefill unchanged**; load
   19.4→19.7 GiB (+324 MiB). Acceptance drops (conv 75.6→68.8),
   distribution-change signal, not a quality score. DQ8 generated-length
   instability between passes (1084/1005) disclosed. RC1-R26.
3. **KV int8 vs fp16**: fp16 costs 5.4–5.9% prefill, 8–10% decode; KV
   bytes/slot = 128.9% of the int8 per-slot figure at 262,144 context
   (a +28.9% per-slot increase; the historical "+128.9%" notation is
   percent-of-baseline; see [`corrections.md`](corrections.md) C22);
   measured total per-token ratio fp16:int8 = **1.814** (exact
   decomposition: 2×9,920 B/token quantized + 2,269 B/token invariant
   state). Acceptance drops under fp16 (75.6→72.7). Confound disclosed:
   fp16 runs' engine auto-sizing also shifted RAM complement/lending
   policy. RC1-R27, RC1-R24.
- Charts: calibration, quant-deltas. Limitations: accuracy separation
  between quantization variants not established at n=1/cell (F7); the
  flash-next accuracy column is triple-confounded and invalid for
  quantization claims.

## F6. Cold vs cached prompt processing (DEC5): measurement discipline

- 1M: cold 87.744 s (0.000% reuse) vs warm 0.226 s (99.919% reuse):
  ≈388× TTFT reduction (87.744/0.226 = 388.2; the study rounded to ≈390×
  in early drafts, corrected per C6). The warm 0.22 s is engine processing
  of the ~813 fresh tokens after the prefix hit (raw prefill of 813 tokens
  ≈ 0.07 s at 11.4k tok/s; the remainder is cache-lookup/scheduling
  overhead); it is not a prefill of 1M tokens. RC1-R17.
- Ladder 32K→1M fully logged with per-request reuse %.
- **Rule (shipped as methodology): warm-path "t/s over total prompt" is a
  cache artifact (4.9k–5.5k tok/s on the DEC5 ladder; the DEC1 historical
  warm-cache references of 100k–560k tok/s are a different campaign and
  metric family), never throughput.** Publish TTFT +
  reuse % only. The 4.9k–5.5k bounds are the campaign record's recorded
  warm-path accounting; a fresh-tokens/warm-time recomputation from the
  shipped chart07 series (fresh tokens = depth × (1 − reuse), over warm
  prefill seconds) spans ≈3.6k–5.4k across depths, so the bounds are
  definition-dependent and must be cited with their recorded definition,
  not recomputed from chart geometry. RC1-R17; METHODOLOGY §1.
- Chart: cold-vs-warm TTFT.

## F7. Accuracy (supplemental, exploratory; not a ranking) (DEC5)

- Reasoning effort off→high lifts exact-match scores on both suites for
  every variant (intelligence: 5→16, 4→15, 5→15, 7→18 of 18; advanced:
  1→7, 1→7, 0→5, 1→10 of 12).
- Within the qwen4 family the three quantization/KV variants are **not
  separated** at n=1 per cell (16 vs 15 vs 15; 7 vs 7 vs 5), consistent
  with F5: these packs differ in speed/acceptance, not short-context task
  accuracy.
- The flash-next column (18/18, 10/12 at high) is **uncontrolled** (engine
  build + topology + drafter all differ): exploratory context only.
- Coding: dq8-int8 high 18/18, 3/3 is the best uncontested cell; the
  disputed corrected dq6-int8 cell (10/18 → 16/18 via the grader v3
  phrase heuristic, which fired once, post-hoc, in the improving
  direction) is **excluded from headline conclusions**; both score states
  are published in the study's grader reconciliation. RC1-R42,
  RC1-R43.
- Limitations: n=1 per cell; 1 task = 5.6/8.3 pp; 1–3 task gaps within
  noise; off-condition = floor effect; strict-shape scoring converts
  format deviations into failures.

## F8. Historical reference (DEC1: engine and model attribution UNRESOLVED)

- decode_avg 295.4–325.5 tok/s across six runs; cold prefill 7.4–8.3k
  tok/s at ~19.1k tokens; warm-cache references 100k–560k tok/s (cache-hit
  latency, not throughput).
- All disclosures in the study's historical note, plus correction C34: no
  headers in logs; **engine attribution UNRESOLVED (basalt-or-vLLM era)**
  and **model identity UNRESOLVED** (the study inferred Qwen3.8 Flash Next;
  the owner's 2026-12-15 clarification refers to the record as
  Qwen3.8-27B and leaves it unresolved pending additional evidence;
  neither candidate is conclusively established by the retained artifacts).
  These are client-side measurements that stand regardless of identity.
  **Not a controlled comparison.** RC1-R39 / C34.

## F9. Negative and null results

See [`negative-results.md`](negative-results.md) for the full treatment.
Headlines: spec width 2 collapses −31…−53% per workload vs width 8
(study headline: −40%; engine auto-tuner GDN-split trap; width is not
monotonic); CCD pinning/grouping verified active with zero
effect; P2P head transport ~2× at the microbenchmark but **zero end-to-end
gain** (no P2P speedup claim exists); CPU expert-pool workers 8→31: zero
scaling; CPU-governor change: null; one 7× throughput collapse with cause
**undiagnosed** (diagnostics contain no fault evidence); 13
failed/invalid/aborted experiments preserved and catalogued. RC1-R28,
RC1-R30, RC1-R31, RC1-R32, RC1-R36, RC1-R37, RC1-R38, RC1-R40, RC1-R41.

## F10. Supplemental concurrency case study (journal-verified)

- Two independent instances (one per GPU, two request slots each) served a
  technical research workload: a 94.0 s journal window produced **54
  completions, 58,487 generated tokens, aggregate 615.7 tok/s** (owner-
  reported 95 s denominator; 622.2 over the journal span), **88.51%
  weighted prompt-cache reuse**, **median TTFT 0.20 s**, and **83
  overlapping request pairs**; a synthetic four-request burst generated
  **exactly 6,969 tokens** with overlapping intervals on all four slots.
  Journal-measured (chart12/chart13_realworld_*.csv; DEC5-era window
  2026-12-05 12:20:08–12:21:42 UTC); study case-study document.
- Qualifications: observed concurrency ≠ configured capacity (4 requests =
  the ceiling; no scaling curve); completion-token aggregates ≠ sustained
  decode throughput; per-request role attribution is not recorded; **no
  advisor accuracy claim exists**.
- Provenance labels: journal-verified (counts, tokens, reuse, TTFT, slot
  usage), derived (aggregates, overlap counts), owner-reported (client-side
  denominators 95 s / 6.37 s).

## Later-campaign findings (DEC7 / DEC8)

The engine/pack comparison (DEC7, 2026-12-07) and next-generation
comparison (DEC8, 2026-12-08→13) campaigns produced the production-gate
decision, the MXFP8 rejection, engine-version regression figures, and
the FlashNext dual-GPU era data. Verified headlines (scopes intact):

- **Production gate rejected the fastest candidate (DEC8 q4opt).**
  Candidate C (v0.7.3 + official NVFP4) measured 3,089.2 useful
  tasks/hour (+10% vs production A 2,810.0), 128K conv decode +45.3%,
  prefill +55–60% (campaign record), 1M TTFT 70.2 → 42.6 s, and the best energy per
  successful task (0.179 Wh), and failed the tool-reliability gate at
  **0.833 (190/228) vs ≥0.95** (overall 0.9333, 798/855), with
  deterministic "no tools available" refusals; the v0.7.3-era 1M-struct
  collapse (24.1 vs 137.6 tok/s) was a second disqualifier. Production
  kept v0.7.1; acceptance re-verified 14/14 twice. (NGC-008…NGC-011;
  case study 2.)
- **v0.7.0 decode regression caught pre-adoption (DEC7).** conv/32K
  −29.6% vs A (conv/short −10.1%, conv/250K −17.3%); decode-only (B
  prefill 32K was +33% faster); acceptance 61–68% vs 69–82%. v0.7.1
  recovers it (±5%). (CMP7-004; case study 2.)
- **v0.7.0 long-prompt tail-loss defect (DEC7).** Failed at 2K–32K
  prompts; forensics preserved (bug intro / fix commits); B long-context
  outputs marked unsuitable for useful-work comparisons. (CMP7-005.)
- **v0.7.1 post-1M TTFT-tail anomaly (open, mechanism probed).** A
  1M-context request leaves a +5.5 s TTFT tail on the next short request
  (reproducible; 250K triggers nothing); latency tail, not a rate
  regression; no fix claim. (CMP7-006.)
- **MXFP8 rejected (DEC8).** Mean-decode −24.1% vs NVFP4 (FC1 context)
  and 250K-conv −71.6% RAM-expert collapse (q4opt context); distinct
  comparison contexts, never combined; identity fails at all sizes;
  VRAM 98.1%; coexistence-infeasible at 128 GiB. (NGC-001…NGC-006;
  case study 4.)
- **FlashNext dual-GPU era data (DEC8 FC2, v0.7.3).** Decode +70…+90%,
  prefill +10…+52%, 250K TTFT −33%, useful/h +81.9% at ≈energy-neutral
  (0.359 vs 0.370 Wh/task), but the campaign verdict was that
  FlashNext does not justify dedicating either GPU, and strict
  batch-identity failed on both arms (exploratory scope). (NGC-007,
  NGC-015, NGC-016; case study 1.)
- **8-slot active concurrency (DEC7 D8).** Short-prompt aggregate 383.0
  → 1,305.75 tok/s (3.4×), TTFT 0.404 → 0.842 s; 32K/64K flat across
  slots; active-slot semantics distinct from offered concurrency.
  (CMP7-008.)

All figures carry comparison-context labels and era boundaries; the
DEC7 and DEC8 letter schemes are campaign-local and never spliced
([`corrections.md`](corrections.md) C26). Evidence rows: CMP7-nnn and
NGC-nnn in [`data/evidence-index.csv`](data/evidence-index.csv).

## Later-campaign findings (v0.8.0 era: V080 / DF2 / MGG)

The 2026-12-18→20 integration-era campaigns — the Basalt `v0.8.0`
single-GPU evaluation (V080), the DFlash2 domain-adaptation + model-soup
campaign (DF2), and the Muse Glimmer vs Qwen4 head-to-head (MGG) — ran on
the reference platform, single-GPU per campaign. Scopes intact; every
figure is single-repetition unless stated.

### F11. Basalt v0.8.0 single-GPU era (V080)

- **Engine-only delta vs the v0.7.1 controls: +5.2–+8.8% decode at fixed
  pack/drafter** (RadixArk NVFP4): DFlash2 conv 597 vs 557 tok/s (+7.2%),
  struct 1,145 vs 1,088 (+5.2%), prose 468 vs 441 (+6.1%); MTP conv 582 vs
  535 (+8.8%), struct 708 vs 664 (+6.6%), prose 497 vs 461 (+7.8%). Peak
  VRAM −2,788 MiB on the DFlash2 row. V80-001.
- **4-pack × 2-drafter matrix on v0.8.0:** `official-nvfp4` is the
  fastest prefill (39,517 tok/s pp16K) with struct decode 1,354 tok/s —
  the pack-layout question the re-conversion test addresses. V80-001.
- **Lossless tuning nulls:** the v0.8.0 default single-GPU configuration
  is the lossless ceiling — `--max-context 786432` yields no throughput
  gain vs 1,048,576; `--kv-pool full` pre-allocates +4.97 GiB VRAM and
  slightly lowers prefill (−1.0…−2.8%); the drafter's fixed
  `block_size=8` makes `--spec 12` and `--spec 16` identical. V80-002.
- **Production gates on v0.8.0:** `radixark-nvfp4` 7/7 tool probe + 14/14
  functional acceptance; `official-nvfp4` 6/7 — **P3 fail** (parallel tool
  calls). Per decision record 005, throughput alone does not promote a
  pack. V80-003.
- **Re-conversion hypothesis:** RadixArk weights re-converted into the
  published pack's fast layout — speed **CONFIRMED layout-driven**
  (prefill within ±0.5% of the official pack with byte-identical expert
  codes), reliability **REFUTED under the gate protocol** (6/7 probe — P2
  refusal — + 13/14 functional). V80-004.
- **7-of-7 section-transplant isolation: NO-WINNER negative.** No variant
  reaches 7/7 + 14/14; the pack-side lever space within the campaign
  constraints is exhausted. Measured attribution: `plus_city`/`7_tools` ←
  table roundings × expert codes; P2 verbatim ← expert codes × the int8-row
  dense form; `hc_fp8` neutral; the official dense source is
  source-incompatible (fine-tune lineage; the broad-failure readings rest
  on source-lineage inference); fp16 dense scales destabilize; the
  refusal is robust across RadixArk revisions. The token-level mechanism
  remains OPEN. V80-005, V80-006.
- Scope: single host, single repetition (−r 1) on every figure; the
  tool-probe suite is seven fixed prompts, not a statistical sample;
  power figures are GPU telemetry, and the 600 W figure is a configured
  limit, not consumption. V80-001…V80-007.

### F12. DFlash2 domain adaptation, model soup, and v0.10.0 verification (DF2)

- **Phase-2 full training: NEGATIVE (warm-start forgetting).** lr 6e-4,
  4,000 steps: held-out eval loss minimized at step 1,000 then climbed;
  throughput regressed across every benchmark (tg conv −16.7%, tg prose
  −14.5%, tg struct −37.4%; held-out end_of_user T=0 −15.8%). **Not
  promoted.** DF2-002.
- **Low-LR sweep:** 5e-5 best (eval loss 5.5262, best step 700); dropping
  LR 12× reduced held-out eval loss by −1.30 nats vs the full-LR arm.
  DF2-003.
- **Soup Pareto (stock + p25_lr5e5 drafter checkpoints, 81/81 tensors):**
  `soup_a025` beats stock on all 4 unseen held-out splits; `soup_a050`
  hits peak `end_of_user` T=0.6 (1,187.1 tok/s) and `tg prose` (502.8
  tok/s, +1.0%) with `tg struct` within −3.4%. Every spliced checkpoint
  passed the 5/5 byte-identical identity gate. DF2-004.
- **v0.10.0 verification:** engine speedup **+6.3–+8.2% decode** at
  unchanged acceptance (stock 699.4 / 1,465.2 / 529.3 tok/s; `soup_a050`
  695.7 / 1,432.7 / 539.0). `soup_a050` promoted (sha256 `7efa6ff0…`,
  34,266,827,343 B); stacks cleanly on v0.10.0; 5/5 byte-identical
  lossless. DF2-005.
- **End-to-end gains are STACKED, not controlled:** +71.3% prefill
  (22,907 → 39,238 tok/s) and +31.7% / +25.0% / +22.2% decode (struct /
  conv / prose) span v0.7.1 RadixArk → v0.10.0 `soup_a050` across engine,
  pack-layout, and drafter changes simultaneously — not a controlled
  comparison. DF2-005.
- Scope: small held-out samples (mid_loop n=12; end_of_user n=28/68),
  single-repetition fixtures, 1,434 training rows; the v0.8.0 control-row
  provenance discrepancy is flagged in [`corrections.md`](corrections.md)
  C36 (not reconciled); the campaign JSON's target-checkpoint field vs the
  report-identified splice base is flagged in C37.

### F13. Muse Glimmer 1.5 30B vs Qwen4-35B-A3B on v0.10.0 (MGG)

- **Matched concurrency exists ONLY at c=1 and c=4, with Qwen4 ahead at
  both:** 674.0 vs 284.7 agg tok/s (c=1) and 1,476.4 vs 559.1 (c=4). Muse
  demonstrated **1,810.9 agg tok/s at c=64** (zero errors; Muse server
  configured `--max-running 64`) with Qwen4 untested above its configured
  `--max-running 4` — levels 8/16/32/64 are a testing gap, not a measured
  result. **No comparative high-concurrency winner is declared**:
  demonstrated capability is not comparative superiority; a configured
  server limit is not an architectural ceiling. MGG-006.
- **Deterministic evaluation: 16/16 both models** (T=0, Python-graded; a
  small suite, not a statistical reliability gate; 16/16 does not separate
  the models on accuracy). MGG-005.
- **NIAH retrieval:** Muse 4/4 HIT up to the 512K target (420,762 actual
  prompt tokens; `--kv nvfp4`); Qwen4 3/3 HIT at 32K–256K (512K not run;
  `--kv int8`). Nominal target depth is not the actual tokenized prompt
  length (recorded per row, never merged). **Retrieval only** — no
  long-context reasoning evaluation exists for either model in this
  campaign. MGG-007.
- **Muse tool suite strict 5/7 with the harness-vs-model distinction:**
  P3 is harness-related (case-sensitive probe lookup); P4's strict miss is
  harness-related (keyword list misses "timed out") with a model-artifact
  concern alongside (raw `<atem:function_calls>` markup leaked on the
  post-error retry turn). The suite is seven fixed prompts, not a
  statistical sample. **No Qwen4 tool-probe result exists** for this
  campaign (the probe suite ran Muse-only, tag `v0.10.0-muse-glimmer`); no
  cross-model tool-call claim is supported
  ([`corrections.md`](corrections.md) C38). MGG-008.
- **Upstream 400 W reference comparison is uncontrolled (C35):** the
  upstream `1,545 tok/s` figure is the jesdga95/basalt
  `docs/models/museglimmer.md` 64-request aggregate table (drafter-on row,
  `batch_identity.py` harness, 256 tokens per slot, RTX 5090 at a 400 W
  CONFIGURED limit, seed 1, cold engine, mean of two runs). Differing
  configured power limits (600 W vs 400 W — neither measured consumption),
  output length (192 vs 256 tokens), harness, seed (42 vs 1), run count
  (single vs mean of two), and engine-build state make any efficiency
  inference from throughput alone invalid. MGG-009.
- Scope: single run per cell; the deep-eval session ran both servers
  simultaneously (one dedicated card each); power figures are GPU
  telemetry, and the 600 W figure is a configured limit, not consumption.
# Case study 3 — One million tokens on a single 32 GiB GPU

## Executive summary

A ~1,000,000-token prompt was served cold, end-to-end, on ONE RTX 5090
(32,607 MiB recorded capacity) with a ~35B-class MoE model (Qwen4-35B-A3B,
NVFP4 experts) on the reference platform. Cold prefill ran at
**11,483.7 tok/s** (client wall 87.324 s for a 996,223-token prompt;
`cached_tokens: 0` verified in the source record); peak VRAM stayed at
**31,358–31,418 MiB**, leaving 3.6–3.8% headroom. The fit is explained by
measured memory accounting, not luck: the model's hybrid attention
(10 full-attention layers of 40) yields **12,189 B/token of int8 KV** —
12.19 GB for a 10⁶-token prompt. Decode at 1M ran 241/543–545/215 tok/s
(conv/struct/prose, DFlash2 spec-8), with two-directory reproduction
within 0.4% on struct.

**The quality boundary is absolute: the 1M-context quality evidence is
needle retrieval only (3 codes × 3 depths, n=9, temperature 0). No
million-token reasoning evaluation exists.** The engineering claim is
capacity + throughput + memory accounting, not deep-context comprehension.

## Engineering question

Can a million-token context window be served — prefill, decode, and
retrieval — on a single 32 GiB consumer GPU, and what memory accounting
explains the fit? Decision criteria: cold-prompt wall time and prefill
throughput at 10⁶ tokens; peak resident VRAM with headroom; per-token KV
cost; retrieval correctness at depth; honest statement of what quality
was NOT measured.

## Motivation

The platform's production lanes were configured with `--max-context
1048576` (2²⁰). A configured limit is not a verified capability: the
questions were whether the engine's allocation actually fits in 32 GiB
after weights, expert cache, and runtime overhead; how long a cold million-
token prompt takes; how decode behaves at depth; and whether the model
retrieves information embedded at 128K/500K/1M depths. The answer
determines whether long-context serving is a capacity-planning reality or
a command-line aspiration on this hardware.

## Hardware and software environment

- Reference workstation (2026-12-05 campaign era): Threadripper PRO
  5955WX; 128 GiB DDR4; one RTX 5090 (32,607 MiB) exercised for the single-
  GPU arms; driver 620.70.06 (all recorded runs post-date the
  2026-12-04 migration); CUDA runtime 13.4; kernel 7.0.0-44.
- Engine: basalt 0.6.2 @ `0b31983148` (build stamp in every bench footer);
  server-mode validation runs record no build stamp (attribution by
  identical checkout — inference, disclosed).
- Model: Qwen4-35B-A3B RadixArk NVFP4 pack (sha256 `d8766aa8…`, recomputed
  by audit: MATCH); hybrid architecture — 40 layers, 10 full-attention
  (2 KV heads × 256 head_dim) + 30 GDN linear-attention; 256 experts,
  top-8; `context_length` 1,048,576.
- Configuration (recorded, command.json): `--kv int8 --max-context 1048576
  --max-running 1 --pool-workers 15 --ple-io ram --ram-reserve-mib 4096
  --spec 8 --drafter dflash2 --prompt-cache 6 --prompt-cache-every 16384`.
- Inputs: synthetic fixtures (opaque token-ID fixtures; generated filler
  records), NOT natural text.
- Full provenance: [`../hardware-and-software.md`](../hardware-and-software.md).

## Hypothesis / decision criteria

Hypothesis: int8 KV on a hybrid-attention model keeps 1M-token KV within
the ~11–12 GB range, so weights (~19.4 GiB runtime load) + KV + caches fit
under 32 GiB with measurable headroom; cold prefill lands in the
10k–12k tok/s class seen in earlier DEC4 sweeps; retrieval at depth
succeeds at temperature 0. Acceptance: cold 1M prompt completes with
`cached_tokens: 0`; peak VRAM ≤ ~31.5 GiB (≥1 GiB headroom); all three
embedded codes recovered at 128K/500K/1M.

## Experimental design

1. **Memory ladder**: peak VRAM recorded (peak-gpu.txt, ~1 s sampling) at
   262,144 / 524,288 / 1,048,576 configured context (prompt-only runs) and
   at decode runs (32K–1M).
2. **KV accounting**: engine-recorded kv-slot totals at full context for
   int8 and fp16; per-token decomposition; elastic resident-backing lines
   from 1M serve runs.
3. **Cold prefill + wall time**: independent validation run
   (`qwen4-final-validation-20261205-104811`): 996,223-token prompt,
   temperature 0, seed 20261205, `cached_tokens` logged; engine serve lines
   record tokens-read and ms in two reproduction directories.
4. **Decode at depth**: DFlash2 spec-8 decode at 32K/250K/500K/1M in two
   independent directories (final-scaling; long-decode) for reproduction
   spread.
5. **Retrieval validation**: 3 random 16-hex-digit codes embedded at
   record positions n//20, n//2, 19n//20 among ~36-token filler records;
   depth calibrated first (36.14 tokens/record over 1024 records);
   `correct` = all three codes present in order AND `finish_reason == stop`.
6. **Cache contrast**: cold vs warm ladder (32K→1M) with per-request reuse
   % — the warm arm demonstrates the cache-artifact rule, not a second
   prefill measurement.

## Baselines

- Short-context single-GPU decode (same pack/engine): 606/1,174/499 tok/s
  (conv/struct/prose) — the depth-sensitivity reference (RC1-R01).
- Engine-reported prefill rates at 32K–500K: full recorded range
  15,065.7–17,905.3 tok/s (16,761.6 = min of the RC1-R07 32K triple;
  17,280.6 = max of the RC1-R08 250K triple; 15,103.9 = median of the
  RC1-R04 500K triple) — the context-scaling reference.
- No external baseline: this is a capability measurement, not a
  comparison.

## Results

| Measure | Value | Evidence |
|---|---|---|
| Cold prefill, 10⁶-class (996,223-token) prompt | 11,483.7 tok/s; wall 87.324 s; `cached_tokens: 0` | RC1-R21 (direct-open) |
| Engine-reported 1M prefill | 11,535.6–11,556.6 tok/s (86.53–86.69 s for 1,000,000 tokens, `0 reused`) | RC1-R05, RC1-R06 |
| Third-harness wall record | 88.62 s (harness difference disclosed per C8) | study findings F1 |
| Decode at 1M (DFlash2 spec-8) | 241 / 543–545 / 215 tok/s (conv/struct/prose); struct acceptance 94.5–94.6% | RC1-R05, RC1-R06 |
| Peak VRAM at 1M | 31,358–31,418 MiB of 32,607 MiB (headroom 1,189–1,249 MiB) | RC1-R23 |
| int8 KV per token | 12,189 B (12.19 KB); allocation at 2²⁰ context 12,781,219,328 B | RC1-R24 (derived arithmetic over engine lines) |
| fp16 KV per token | 22,109 B; ratio 1.814 = (2×9,920 + 2,269)/(9,920 + 2,269) | RC1-R24 |
| Retrieval at depth | 3/3 codes correct at 128K/500K/1M (temp 0, n=9) | RC1-R21 |
| Cold vs warm (1M) | 87.744 s (0.000% reuse) vs 0.226 s (99.919% reuse) = 388× TTFT | RC1-R17 |

Charts: [`../charts/cold-prefill.svg`](../charts/cold-prefill.svg),
[`../charts/vram-peak.svg`](../charts/vram-peak.svg),
[`../charts/cold-warm-ttft.svg`](../charts/cold-warm-ttft.svg),
[`../charts/decode-context.svg`](../charts/decode-context.svg).

## Interpretation

- **The fit is architectural, not marginal luck.** 10 of 40 layers carry
  full attention; the other 30 are GDN linear-attention with constant
  per-sequence state. That is why int8 KV lands at 12.19 KB/token instead
  of the several-hundred-KB/token a dense 40-layer full-attention model at
  this head configuration would suggest. The per-token decomposition is
  exact arithmetic over engine-recorded bytes: quantized K/V portion
  9,920 B/token (doubles under fp16) + invariant state 2,269 B/token
  (constant) → ratio 1.814, not 2.0.
- **Headroom is thin and honest.** 3.6–3.8% of capacity at peak. The
  resident-backing evidence is elastic: the 1M serve line recorded
  "1000240 cells backed (+11496 MiB)" with the expert cache shrinking
  10240→9189 slots — the engine traded expert-cache slots for KV backing.
  Allocated (12.78 GB at 2²⁰), resident (11,496 MiB elastic), and peak
  (31,358–31,418 MiB) are three different numbers; the study distinguishes
  them and discloses where its own accounting did not close exactly
  (~1.1% residual between backed cells and allocated×tokens — LIMITATIONS
  §2.16, "disclosed, not explained").
- **The +128.9% per-slot figure, reconciled.** Historical notes recorded
  "KV slot bytes +128.9%/slot" for fp16 vs int8 at 262,144 context
  (138,014,208 → 177,860,096 B). That is percent-of-baseline phrasing:
  fp16 per-slot = 128.9% of int8 per-slot = a **+28.9% per-slot increase**.
  It is NOT a 2.289× ratio, and it differs from the per-token total ratio
  (1.814) because per-slot allocation carries fixed overhead. The engine's
  allocation policy is undocumented in the artifacts; this case study
  reports the recorded lines and the exact per-token decomposition and
  does not invent a reconciling mechanism. See
  [`../corrections.md`](../corrections.md) C22.
- **Decode at depth degrades gracefully for struct-heavy workloads.**
  Struct decode holds 543–545 tok/s at 1M (acceptance stays ~94.6%) while
  conv drops to 241 and prose to 215 — draftability, not attention depth,
  drives the spread.
- **The warm path is a latency result, not a throughput result.** The
  0.226 s warm "prefill" at 1M is engine processing of ~813 fresh tokens
  after a 99.919%-reuse prefix hit (raw prefill of 813 tokens ≈ 0.07 s at
  11.4k tok/s; the remainder is cache-lookup/scheduling overhead). Warm
  "t/s over total prompt" (4.9k–5.5k on the DEC5 ladder) is a cache
  artifact — the study's
  methodology rule ships with this case study.

## Competing explanations

- *"The VRAM number proves comfortable fit."* No — 1.2 GiB headroom with
  elastic expert-cache shrinkage means the fit is measured under the
  recorded configuration, not guaranteed under any additional resident
  allocation. The study says exactly this ("fits" is measured, not
  guaranteed).
- *"87.3 s wall proves prefill speed."* Partially — wall includes ~0.6 s
  of decode and API overhead; the engine-reported prefill window is
  86.53–86.69 s, and a third harness recorded 88.62 s (harness differences
  disclosed per C8). Quote the scope, not just the number.
- *"Retrieval success validates long-context quality."* No — 3 codes at 3
  depths, n=9, temperature 0, no absent-needle controls, no variance.
  Retrieval at depth does not establish reasoning at depth; no such
  evaluation exists.
- *"int8 KV is free accuracy-wise."* Untested here. The DEC5 KV study
  measured throughput/acceptance only; acceptance drops under fp16
  (distribution-change signal). Quality separation between KV precisions
  was not established at n=1 cells.

## Limitations

- Single night, single boot window, one driver, one engine build —
  internally consistent, externally unreplicated (LIMITATIONS §5.2).
- Synthetic fixture inputs; natural-text 1M behavior (KV locality,
  attention sparsity on real corpora) untested (LIMITATIONS §2.15).
- Retrieval-only quality evidence; no 1M reasoning evaluation (the
  biggest credibility gap, stated up front in the study's publication
  plan).
- Allocation/resident/peak accounting does not close exactly (~1.1%
  residual, disclosed not explained).
- Server-mode runs record no engine build stamp.
- Most 1M-adjacent DEC5 directories lack launch args; the cache and
  final-validation experiments record exact args (command.json /
  published driver).

## Operational consequences

- Long-context serving on this platform is a **capacity-planned feature,
  not a default**: budget context first, precision second (int8 KV keeps
  1M feasible; fp16 KV adds ~9.9 GB at 1M and costs 5.4–5.9% prefill /
  8–10% decode — decision record 003).
- Headroom rules apply: a plan budgeting to 100% of VRAM is a plan to OOM
  under load; the historical peak left ~1.2 GiB and the engine still
  traded expert-cache slots for KV backing at 1M.
- Prefix caching changes the latency profile dramatically (388× TTFT at
  1M with 99.9% reuse) but must be reported as TTFT + reuse %, never as
  throughput.
- Concurrency at 1M was verified at ONE instance only; capacity claims
  beyond that are unsupported.

## Decision

Ship int8 KV as the production long-context configuration; treat 1M
context as a measured-but-thin-headroom capability with retrieval-grade
quality evidence; refuse to publish any million-token reasoning or
quality claim. The decision record is
[003-kv-int8-for-1m-context](../../decision-records/003-kv-int8-for-1m-context.md).

## Conditions that would justify retesting

- A new engine era (the evidence is 0.6.2-era) or a different model
  family/architecture (non-hybrid attention changes the KV math entirely).
- Multi-day replication of the DEC5 headlines (currently absent).
- A natural-text 1M corpus evaluation (fixes the synthetic-fixture gap).
- A 1M-context reasoning/QA evaluation (the named evidence gap).
- Hardware change: different VRAM capacity, NVLink-class interconnect, or
  a platform whose PCIe ceiling changes the co-location math.
- Any configuration that adds resident allocations alongside 1M serving
  (the headroom is 3.6–3.8%).

## Direct evidence references

- [`../data/evidence-index.csv`](../data/evidence-index.csv):
  RC1-R05, RC1-R06, RC1-R17, RC1-R18, RC1-R21, RC1-R22, RC1-R23,
  RC1-R24, RC1-S02, RC1-S07.
- [`../data/measurements.csv`](../data/measurements.csv): all rows
  citing those evidence IDs (metric-level values, units, derivations,
  verification levels).
- Study-level source references are sanitized (campaign directory/file);
  the private audit record holds full paths.
# 11. Quality and reliability

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

Do these configurations produce **correct, useful work** — not just fast
tokens? Speed and useful-work results are kept distinct throughout: raw
token throughput is not a quality score, and a suite score is not a
production gate.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (two independent 32 GiB budgets);
  AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Quality tracks:** DEC5 accuracy suites (intelligence 21 tasks;
  advanced 15 tasks = 12 objective + 3 coding; reasoning-effort off/high;
  harness `run_eval.py` / `eval_precision.py` / `eval_flash_next.py`,
  temp 0, seed 20261205, max_tokens 4096, non-stream; coding graded in a
  Docker sandbox — network none, read-only, cap-drop ALL, 128 MiB, 30 s
  timeout; three grader versions with a documented mid-study
  reconciliation). DEC5 retrieval-at-depth (3 embedded codes at
  128K/500K/1M). DEC7 correctness/suite/identity batteries. DEC8 gates
  batteries, tools probes P1–P7, deploy toolcheck, and the production
  gate (tool-class threshold 0.95; hold-band floor 0.926 is a TOOL-CLASS
  criterion only; the overall task-accuracy score is compared solely
  against the 0.95 gate).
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
  All Qwen4/FlashNext campaigns used basalt (owner-confirmed; build
  stamps retained); the December 1 historical record attribution remains
  UNRESOLVED (C34).

## Methodology

Every accuracy cell is **n=1 per cell** — exploratory by construction:
1 task = 5.6/8.3 percentage points, 1–3 task gaps are within noise, no
multiplicity correction is applied or claimed, and any variant claim
would require a paired test (McNemar) on per-task data, not aggregates.
Strict-shape scoring converts format deviations into failures; the
off-condition is a floor effect. Retrieval at depth is n=9 deterministic
samples, temperature 0, `cached_tokens: 0` — **RETRIEVAL ONLY**; no
million-token reasoning evaluation of any kind exists (the repository's
own named biggest credibility gap). Acceptance figures are
engine-reported, not externally validated (standing caveat). The
production gate is a production gate, not proof of general reliability.
Deterministic replay seeds: 20261205 (DEC5 evals), 20261208 (DEC8
streams); greedy identity checked by SHA256 of 400-token outputs.

## Results

### DEC5 accuracy suites (SUPPLEMENTAL EXPLORATORY — not a ranking)

**Accuracy suites (DEC5 exploratory; DEC7 suite scores)**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 |  | intelligence_exact_high | 16 | tasks (of 18) |
| DEC5-QWEN4 |  | advanced_coding_dq8_int8_high | 18/18, 3/3 | unit tests / solved |
| DEC8-NEXTGEN |  | tool_reliability_score | 0.833 | score |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 27.8 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 5/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 88.9 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 16/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | coding_score | 30/30 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 27.8 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 5/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 88.9 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 16/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | coding_score | 29/30 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 33.3 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 6/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 83.3 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 15/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | coding_score | 30/30 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 44.4 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 8/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_pct | 94.4 | % |
| DEC7-ENGINE-PACK | DEC7-SUITE | objective_score | 17/18 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-SUITE | coding_score | 30/30 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |

SUPPLEMENTAL EXPLORATORY, not a ranking: n=1/cell, 1 task = 5.6/8.3 pp, off-condition floor effect, strict-shape scoring. The disputed dq6-int8 grader-v3 cell is excluded from headlines (both states published).

Reasoning effort off→high lifts exact-match scores on both suites for
every variant. Within the qwen4 family the three quantization/KV variants
are not separated at n=1/cell. The flash-next column is triple-confounded
(engine build + topology + drafter all differ) and invalid for
quantization claims. The disputed dq6-int8 coding cell (10/18 → 16/18 via
the grader-v3 phrase heuristic, which fired once, post-hoc, in the
improving direction) is **excluded from headline conclusions**; both score
states are published in the grader reconciliation. The best uncontested
coding cell is dq8-int8 high 18/18 + 3/3.

### Correctness batteries (DEC7 / DEC8 gates)

**Correctness batteries (tail/burst/cancel/image/tools/followup/reasoning/retrieval)**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 |  | retrieval_codes_correct | 3 | codes (of 3) |
| DEC8-NEXTGEN |  | tool_reliability_score | 0.833 | score |
| DEC7-ENGINE-PACK |  | ttft_tail_after_1m_s | 5.55 | s |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
| DEC7-ENGINE-PACK | DEC7-CORRECT | burst_ok | 16/16 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | tools_call_ok | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | burst_ok | 16/16 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
| DEC7-ENGINE-PACK | DEC7-CORRECT | burst_ok | 16/16 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | tools_call_ok | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
| DEC7-ENGINE-PACK | DEC7-CORRECT | burst_ok | 16/16 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | tools_call_ok | True | unit tests / solved |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 92.6 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 660 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 99.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 204 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 97.2 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 72 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 98.3 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 120 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 204 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 168 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 92.6 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 216 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 97.9 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 144 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_tool | 100.0 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | class_tool_tasks | 588 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_tool | 91.7 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | class_tool_tasks | 900 | tasks |

Per-config correctness batteries; the v0.7.0 B tail-loss FAIL (2048–32768) is published (CMP7-005). Exploratory caveats apply.

The DEC7 correctness battery (tail/burst/cancel/image/tools/followup/
reasoning/retrieval × configs) is retained in full; the published
highlights are the B tail-loss FAIL at 2048–32768 prompts (PASS at
512/1024 — CMP7-005) and the DEC8 gates batteries per cell. The DEC8
tools probes P1–P7 and the deploy toolcheck per-class breakdown complete
the tool-calling record (228 tasks at the gate).

### Identity batteries and slot aggregates

**Identity batteries and slot aggregates**
| campaign | experiment | metric | value | unit | limitations |
|---|---:|---:|---:|---:|---:|
| DEC5-QWEN4 |  | kv_slot_bytes_per_slot | 138014208 | B | KV precision never explicitly logged - byte-signature identified |
| DEC5-QWEN4 |  | kv_slot_bytes_per_slot | 177860096 | B | fp16 per-slot = 128.9% of int8 per-slot (+28.9% increase); historical '+128.9%' notation is percent-of-baseline; per-slot ratio differs from per-token ratio (1.814) - engine allocation policy undocumented; accounting does not close exactly (LIMITATIONS: ~1.1% elastic-backing residual, disclosed) |
| DEC8-NEXTGEN |  | mxfp8_identity_sizes_failed | 3 | sizes | output non-reproducibility recorded alongside the long-context decode collapse; the v0.7.1+RadixArk production config separately failed identity size-8 (unused in production; fixed on v0.7.3) |

BATCH IDENTICAL A/B/C/D at slots 2/4/8 (DEC7); DEC8 MXFP8 FAILED identity at sizes 2/4/8; FC2 strict batch-identity FAILED both arms (never a pass — NGC-016). 8-slot together-runs aggregates are correctness-at-scale evidence.

DEC7: BATCH IDENTICAL for A/B/C/D at slots 2/4/8; 8-slot aggregate
together-runs A 921.9 / B 945.4 / C 934.4 / D 1468.3 tok/s (retained).
DEC8: MXFP8 FAILED identity at sizes 2/4/8 (the NVFP4 arms passed;
v0.7.1 + RadixArk separately failed identity size-8 but was unused at
that slot count and was fixed on v0.7.3). FC2 strict batch-identity
FAILED both FlashNext arms — an owner-approved exploratory amendment,
explicitly **NOT a correctness pass** and NOT production approval
(NGC-016).

### DEC8 gates and production acceptance

**Production gates, tool-check, and retrieval-at-depth**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 |  | retrieval_codes_correct | 3 | codes (of 3) |
| DEC5-QWEN4 |  | aggregate_decode_tps | 1691.3 | tok/s |
| DEC8-NEXTGEN |  | tool_reliability_score | 0.833 | score |
| DEC7-ENGINE-PACK |  | concurrent_decode_aggregate_tps | 1305.75 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 116.25 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 117.7 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 63.35 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 63.25 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 65.7 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 65.85 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 34.45 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 34.5 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 382.2 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 475.7 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 426.55 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 416.7 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 130.45 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 140.05 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 74.5 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 76.35 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 73.65 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 75.9 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 40.8 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 40.65 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 409.65 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 582.55 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 458.5 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 442.65 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 148.9 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 153.55 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 83.3 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 82.45 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 80.5 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 81.55 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 42.95 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 42.7 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 359.35 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 555.1 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 475.7 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 467.9 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 146.75 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 152.8 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 156.15 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 154.1 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 80.35 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 80.65 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 78.2 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 76.65 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 343.2 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 519.4 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 699.5 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 848.95 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 215.25 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 233.7 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 126.3 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 125.9 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 116.4 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 121.05 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 65.15 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 64.8 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 380.25 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 668.45 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 533.9 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 558.2 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 214.95 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 235.5 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 243.2 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 235.15 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 118.95 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 121.55 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 113.55 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 110.05 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 383.0 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 634.65 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CONC | aggregate_tps | 938.2 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CACHE | aggregate_tps | 21.4 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CACHE | aggregate_tps | 31.3 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CACHE | aggregate_tps | 26.1 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CACHE | aggregate_tps | 61.1 | tok/s |
| DEC7-ENGINE-PACK | DEC7-CORRECT | tools_call_ok | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | tools_call_ok | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | tools_call_ok | True | unit tests / solved |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 95.8 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 2371 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 92.6 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 660 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 97.52 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 746 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 99.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 204 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 97.04 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 262 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 97.2 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 72 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 97.33 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 438 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 98.3 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 120 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 97.78 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 748 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 204 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 97.78 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 616 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 168 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 95.8 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 776 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 92.6 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 216 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate | 97.22 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | passes | 525 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | 97.9 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | 144 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate | 97.78 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | passes | 2157 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_tool | 100.0 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | class_tool_tasks | 588 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate | 95.56 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | passes | 3225 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_obj | 100.0 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_code | 91.7 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_tool | 91.7 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | class_tool_tasks | 900 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_long | 100.0 | % |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 535.4 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 693.25 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 863.45 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 985.3 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 749.95 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 225.95 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 230.5 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 235.5 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 234.65 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 236.05 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 303.3 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 439.25 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 420.2 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 131.75 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 131.25 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 70.3 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 101.2 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 154.85 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 215.55 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 144.65 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 60.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 57.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 51.75 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 36.45 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 231.45 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 304.25 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 328.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 231.55 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 74.75 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 78.05 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 79.7 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 42.2 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 459.75 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 550.05 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 716.05 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 144.2 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 150.1 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 154.75 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 326.4 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 567.45 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 772.9 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 150.25 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 152.3 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 151.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 326.55 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 682.0 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 1032.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 221.8 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 231.75 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 236.7 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 348.15 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 446.8 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 654.45 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 136.25 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 132.5 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 130.55 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 341.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 531.9 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 633.4 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 720.65 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 563.0 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 143.65 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 148.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 151.95 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 154.1 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 82.65 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 382.6 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 665.0 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 577.1 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 523.45 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 559.25 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 204.9 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 226.4 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 137.5 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 126.05 | tok/s |
| DEC8-NEXTGEN | DEC8-CONC-GRIDS | aggregate_tps | 125.15 | tok/s |

The production gate: candidate C +10% useful/h REJECTED (tool-class 0.833 < 0.95; hold-band floor 0.926 is a TOOL-CLASS criterion → decisive FAIL, not HOLD; overall 0.9333 < 0.95 separately). Retrieval at depth is the ONLY 1M quality evidence (retrieval-only).

Chart: [production-gate.svg](../charts/production-gate.svg) (gate
outcome visual; the defining reliability decision of the track).

## Interpretation

- **The fastest candidate was rejected — useful work, not raw tokens,
  decided.** Candidate C (v0.7.3 + official NVFP4) measured +10% useful
  tasks/hour (3,089.2 vs 2,810.0 production A) and the best energy per
  successful task (0.179 Wh), yet failed the tool-reliability gate at
  **0.833 (190/228) against ≥0.95**. Because 0.833 sits below the 0.926
  hold-band floor, the disposition is a **decisive FAIL, not a HOLD**;
  the overall score 0.9333 (798/855) is compared solely against the 0.95
  gate and must never be described as below the floor. The failures were
  deterministic "no tools available" refusals (tool01 + tool12) — **not
  latency** (failure median 473.3 s vs pass median 477.2 s). The second
  disqualifier was the v0.7.3-era 1M-struct collapse (24.1 vs 137.6
  tok/s). Production kept v0.7.1; the campaign closed.
- Production acceptance ran **14/14 PASS twice** (r2 after an
  acceptance-tooling fix). The phase-1 13/14 FAIL_ROLLBACK included a
  stale-constant identity-tool bug — a documented exception, not a
  reliability signal.
- The speed-vs-useful-work distinction is the campaign's central lesson
  (the useful/h metric is defined in the campaign's useful-tasks
  definition record): a configuration can be faster on every throughput
  axis and still be unusable for a tool-using workload if it refuses
  tools.
- Retrieval at depth is the **only** 1M quality evidence: 3 codes
  recovered at 128K/500K/1M (n=9, temp 0, cached 0), with no absent-needle
  controls and no variance. Do not read any finding here as a
  long-context reasoning claim.
- DEC5 suite results are supplemental-exploratory context, never a
  ranking: the quantization variants are not separated at n=1/cell, and
  acceptance shifts elsewhere in the track are distribution-change
  signals, not quality scores.

## Limitations

- n=1 per cell; 1 task = 5.6/8.3 pp; 1–3 task gaps within noise; no
  multiplicity correction; off-condition floor effect; strict-shape
  scoring converts format deviations into failures; truncation at
  max_tokens under high effort is a harness artifact; single-task
  categories are not reportable.
- Retrieval-only at depth: no QA-at-depth, no needle suite at 1M, no
  reasoning eval beyond ~32K (limitations §1.1).
- Acceptance instrumentation is engine-reported, not externally
  validated.
- The flash-next accuracy column is triple-confounded (engine build +
  topology + drafter).
- FC2 arms are exploratory scope: strict batch-identity FAILED (never a
  pass); sustained workloads were owner-shortened.
- Grammar enforcement was configured (`--grammar on`, DEC4) but
  enforcement quality was never separately measured — a gap.
- The advanced-suite hash was verified by recomputation (suite.json
  sha256 `1da19583…94cc`, RC1-S09 audit MATCH); the intelligence suite
  hash was never recorded — a provenance gap.
- The production gate is a production gate, not proof of general
  reliability; a small acceptance suite cannot substitute for sustained
  reliability evidence.

## Evidence

- Evidence records: RC1-R42/RC1-R43 (DEC5 suites, grader reconciliation),
  RC1-R21 (retrieval at depth), CMP7-005 (tail-loss), NGC-001…006 (MXFP8
  rejection bundle), NGC-008…011 (production gate), NGC-003 (identity
  failures), NGC-016 (batch-identity FAILED), plus Phase 6J recovery
  records in [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/chart-data/`](../data/chart-data/) (production-gate series).
- Full gate treatment and the rejection record:
  [negative-results.md](../negative-results.md) §4; suite findings:
  [findings.md](../findings.md) F7; grader corrections:
  [corrections.md](../corrections.md); accuracy limitations:
  [limitations.md](../limitations.md) §2.8/§3.8/§3.9.
- Interactive view: [benchmark explorer](../explorer/index.html).
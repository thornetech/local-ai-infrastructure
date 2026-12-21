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

Do these configurations produce correct, useful work? Speed and
useful-work results are kept distinct throughout: raw token throughput
is not a quality score, and a suite score is not a production gate.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (two independent 32 GiB budgets);
  AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Quality tracks:** DEC5 accuracy suites (intelligence 21 tasks;
  advanced 15 tasks = 12 objective + 3 coding; reasoning-effort off/high;
  harness `run_eval.py` / `eval_precision.py` / `eval_flash_next.py`,
  temp 0, seed 20261205, max_tokens 4096, non-stream; coding graded in a
  Docker sandbox: network none, read-only, cap-drop ALL, 128 MiB, 30 s
  timeout; three grader versions with a documented mid-study
  reconciliation). DEC5 retrieval-at-depth (3 embedded codes at
  128K/500K/1M). DEC7 correctness/suite/identity batteries. DEC8 gates
  batteries, tools probes P1–P7, deploy toolcheck, and the production
  gate (tool-class threshold 0.95; hold-band floor 0.926 is a tool-class
  criterion only; the overall task-accuracy score is compared solely
  against the 0.95 gate).
- **Platform disclosures:** GPU0 MSI / GPU1 PNY boards both run
  non-stock owner-configured GPU tuning (LACT VRAM overclock + custom
  fan curves; current memory-clock readings are inspection spot
  readings, not sustained benchmark clocks; exact offsets and historical
  per-campaign applicability under separate investigation; no
  stock-performance claim). Platform-level PCIe P2P is non-stock
  (patched campaign-era driver, credited upstream) and was enabled
  throughout benchmarking (owner-confirmed). Full detail, including the
  three provenance classes and the December 1 historical record
  (attribution unresolved, C34):
  [hardware-and-software.md](../hardware-and-software.md).

## Methodology

Every accuracy cell is **n=1 per cell** (exploratory by construction):
1 task = 5.6/8.3 percentage points, 1–3 task gaps are within noise, no
multiplicity correction is applied or claimed, and any variant claim
would require a paired test (McNemar) on per-task data, not aggregates.
Strict-shape scoring converts format deviations into failures; the
off-condition is a floor effect. Retrieval at depth is n=9 deterministic
samples, temperature 0, `cached_tokens: 0`: **retrieval only**; no
million-token reasoning evaluation of any kind exists (limitations
§1.1). Acceptance figures are
engine-reported, not externally validated (standing caveat). The
production gate is a production gate, not proof of general reliability.
Deterministic replay seeds: 20261205 (DEC5 evals), 20261208 (DEC8
streams); greedy identity checked by SHA256 of 400-token outputs.

## Results

### DEC5 accuracy suites (supplemental-exploratory context, not a ranking)

**Accuracy suites (DEC5 exploratory; DEC7 suite scores)**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 |  | intelligence_exact_high | 16 | tasks (of 18) |
| DEC5-QWEN4 |  | advanced_coding_dq8_int8_high | 18/18, 3/3 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-ACCEPTANCE | acceptance_vision_score | 6/6 | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
| DEC7-ENGINE-PACK | DEC7-CORRECT | image_score | 6 | score |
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
| DEC7-ENGINE-PACK | DEC7-UPGRADE | upgrade_vision_score | 6/6 | unit tests / solved |
| DEC8-NEXTGEN |  | tool_reliability_score | 0.833 | score |

Supplemental-exploratory context, not a ranking: n=1/cell, 1 task = 5.6/8.3 pp, off-condition floor effect, strict-shape scoring. The disputed dq6-int8 grader-v3 cell is excluded from headlines (both states published).

Reasoning effort off→high lifts exact-match scores on both suites for
every variant. The disputed dq6-int8 coding cell (10/18 → 16/18 via the
grader-v3 phrase heuristic, which fired once, post-hoc, in the improving
direction) is excluded from headline conclusions; both score states are
published in the grader reconciliation. The best uncontested coding cell
is dq8-int8 high 18/18 + 3/3.

### Correctness batteries (DEC7 / DEC8 gates)

**Correctness batteries (image / tools-call / burst / retrieval scores)**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC5-QWEN4 |  | retrieval_codes_correct | 3 | codes (of 3) |
| DEC7-ENGINE-PACK | DEC7-ACCEPTANCE | acceptance_reasoning_content_chars | 237 | count |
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
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_burst | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_cancel | False | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_identity | False | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_image | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_reasoning | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_retrieval | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tail | False | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tools | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_cancel | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tail | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_burst | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_cancel | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_reasoning | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tail | False | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_burst | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_cancel | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_identity | False | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_image | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_reasoning | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_retrieval | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tail | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tools | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_burst | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_cancel | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_identity | False | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_image | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_reasoning | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_retrieval | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tail | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_tools | True | unit tests / solved |
| DEC7-ENGINE-PACK | DEC7-UPGRADE | upgrade_reasoning_content_chars | 377 | count |
| DEC7-ENGINE-PACK | DEC7-UPGRADE | upgrade_reasoning_content_chars_low | 167 | count |
| DEC8-NEXTGEN | DEC8-F2-VERDICT | e_mix_correctness_gates_passed | 4 | gates passed (of 4) |
| DEC8-NEXTGEN | DEC8-F2-VERDICT | e_mix_correctness_gates_passed | 4 | gates passed (of 4) |

Per-config correctness batteries; the v0.7.0 B tail-loss failure (2048–32768) is published (CMP7-005). Exploratory caveats apply. The tail-loss failure and the cancel/followup/reasoning battery outcomes are published narrative; no separate rows are retained for every subtest.

### Identity batteries and slot aggregates

**Identity failure records**
| campaign | experiment | metric | value | unit | limitations |
|---|---:|---:|---:|---:|---:|
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_identity | False | unit tests / solved | correctness battery residue (published REC7-003 rows cover image_score/tools_call_ok/burst_ok only); verdict cells recorded as rows per the existing DEC7-CORRECT convention; prompt/response content (fixture text, model answers, identity question strings) NOT extracted |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_identity | False | unit tests / solved | correctness battery residue (published REC7-003 rows cover image_score/tools_call_ok/burst_ok only); verdict cells recorded as rows per the existing DEC7-CORRECT convention; prompt/response content (fixture text, model answers, identity question strings) NOT extracted |
| DEC7-ENGINE-PACK | DEC7-CORRECT | correctness_identity | False | unit tests / solved | correctness battery residue (published REC7-003 rows cover image_score/tools_call_ok/burst_ok only); verdict cells recorded as rows per the existing DEC7-CORRECT convention; prompt/response content (fixture text, model answers, identity question strings) NOT extracted |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 597.0739 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 2 slots IDENTICAL (alone-run vs together-run token identity) per A-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 637.2398 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 4 slots IDENTICAL (alone-run vs together-run token identity) per A-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 921.8938 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 8 slots IDENTICAL (alone-run vs together-run token identity) per A-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_batch_identical | True | unit tests / solved | BATCH IDENTICAL across slots 2/4/8 (A-engine-level.log); resolves the server-level solo-vs-batch divergence (correctness JSON identity all_same=False for A/C/D) as a harness artifact per FINAL_REPORT section 7; engine-level battery authoritative; C-id/D-id server-level localization failed/skipped (checkpoints/progress.json; 03-logs/C-id.server.log empty, D-id.server.log start failure) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 676.4243 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 2 slots IDENTICAL (alone-run vs together-run token identity) per B-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 743.8761 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 4 slots IDENTICAL (alone-run vs together-run token identity) per B-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 945.4262 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 8 slots IDENTICAL (alone-run vs together-run token identity) per B-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_batch_identical | True | unit tests / solved | BATCH IDENTICAL across slots 2/4/8 (B-engine-level.log); resolves the server-level solo-vs-batch divergence (correctness JSON identity all_same=False for A/C/D) as a harness artifact per FINAL_REPORT section 7; engine-level battery authoritative; C-id/D-id server-level localization failed/skipped (checkpoints/progress.json; 03-logs/C-id.server.log empty, D-id.server.log start failure) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 634.6923 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 2 slots IDENTICAL (alone-run vs together-run token identity) per C-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 725.7235 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 4 slots IDENTICAL (alone-run vs together-run token identity) per C-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 934.3558 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 8 slots IDENTICAL (alone-run vs together-run token identity) per C-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_batch_identical | True | unit tests / solved | BATCH IDENTICAL across slots 2/4/8 (C-engine-level.log); resolves the server-level solo-vs-batch divergence (correctness JSON identity all_same=False for A/C/D) as a harness artifact per FINAL_REPORT section 7; engine-level battery authoritative; C-id/D-id server-level localization failed/skipped (checkpoints/progress.json; 03-logs/C-id.server.log empty, D-id.server.log start failure) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 839.6401 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 2 slots IDENTICAL (alone-run vs together-run token identity) per D-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 1025.8908 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 4 slots IDENTICAL (alone-run vs together-run token identity) per D-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_together_tps | 1468.3268 | tok/s | engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_all_slots_identical | True | unit tests / solved | all 8 slots IDENTICAL (alone-run vs together-run token identity) per D-engine-level.log; engine-level batch-identity battery: upstream tools/batch_identity.py (v0.7.1 tree), bench fixtures, temp 0, --prompt-cache 0 (FINAL_REPORT section 7); slots cycle conv/struct/prose fixtures (per engine-level log); prompts 19-98 tokens per batch run log; 0 experts in RAM; token-id outputs are model content — not extracted (aggregate + verdict only); raw batch run logs retained only for the new-pack (D) configuration (06-correctness/identity/batch_identity.{2,4,8,ref}.log) |
| DEC7-ENGINE-PACK | DEC7-IDENTITY | identity_batch_identical | True | unit tests / solved | BATCH IDENTICAL across slots 2/4/8 (D-engine-level.log); resolves the server-level solo-vs-batch divergence (correctness JSON identity all_same=False for A/C/D) as a harness artifact per FINAL_REPORT section 7; engine-level battery authoritative; C-id/D-id server-level localization failed/skipped (checkpoints/progress.json; 03-logs/C-id.server.log empty, D-id.server.log start failure) |
| DEC8-NEXTGEN |  | mxfp8_identity_sizes_failed | 3 | sizes | output non-reproducibility recorded alongside the long-context decode collapse; the v0.7.1+RadixArk production config separately failed identity size-8 (unused in production; fixed on v0.7.3) |

DEC8 MXFP8 identity failed at sizes 2/4/8 (row above). The DEC7 batch-identical A/B/C/D results at slots 2/4/8, the FC2 strict batch-identity failures (never a pass; NGC-016), and the v0.7.1+RadixArk production size-8 identity failure are published correctness-battery narrative (negative-results.md; CMP7). Per-slot KV byte accounting is in t05_kv.

The DEC7 8-slot aggregate together-runs (A 921.9 / B 945.4 / C 934.4 /
D 1468.3 tok/s, batch-identical at slots 2/4/8) are retained. The v0.7.1
+ RadixArk size-8 identity failure occurred at a slot count the
production configuration did not use, and was fixed on v0.7.3. The FC2
strict batch-identity failures were an owner-approved exploratory
amendment, not a correctness pass and not production approval (NGC-016).

### DEC8 gates and production acceptance

**Production gates, tool-check, and retrieval-at-depth**
| campaign | experiment | metric | model | value | unit |
|---|---:|---:|---:|---:|---:|
| DEC5-QWEN4 |  | retrieval_codes_correct | Qwen4-35B-A3B-RadixArk-NVFP4 | 3 | codes (of 3) |
| DEC8-NEXTGEN |  | tool_reliability_score | official NVFP4 pack | 0.833 | score |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 92.6 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 660 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | official MXFP8 (70435cde) | 99.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | official MXFP8 (70435cde) | 204 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | Qwen3.8 Flash Next (177f9b70) | 97.2 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | Qwen3.8 Flash Next (177f9b70) | 72 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | Qwen3.8 Flash Next (177f9b70) | 98.3 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | Qwen3.8 Flash Next (177f9b70) | 120 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 204 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 100.0 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 168 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | official NVFP4 (09bc931b) | 92.6 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | official NVFP4 (09bc931b) | 216 | tasks |
| DEC8-NEXTGEN | DEC8-STREAMS | pass_rate_tool | official MXFP8 (70435cde) | 97.9 | % |
| DEC8-NEXTGEN | DEC8-STREAMS | class_tool_tasks | official MXFP8 (70435cde) | 144 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_tool | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 100.0 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | class_tool_tasks | Qwen4-35B-A3B RadixArk NVFP4 (d8766aa8) | 588 | tasks |
| DEC8-NEXTGEN | DEC8-W1-STREAM | pass_rate_tool | official pack (2-slot) | 91.7 | % |
| DEC8-NEXTGEN | DEC8-W1-STREAM | class_tool_tasks | official pack (2-slot) | 900 | tasks |

The production gate: candidate C +10% useful/h rejected (tool-class 0.833 < 0.95; the 0.926 hold-band floor is a tool-class criterion → decisive fail, not hold; overall 0.9333 < 0.95 separately); the 190/228 and window-level figures are campaign-record narrative (case study 2; NGC-008/009). Retrieval at depth is the only 1M quality evidence (retrieval-only). The model column labels each stream-window row's pack.

Chart: [production-gate.svg](../charts/production-gate.svg) (gate
outcome visual; the defining reliability decision of the track).

## Interpretation

- **The fastest candidate was rejected: useful work, not raw tokens,
  decided.** Candidate C (v0.7.3 + official NVFP4) measured +10% useful
  tasks/hour (3,089.2 vs 2,810.0 production A) and the best energy per
  successful task (0.179 Wh), yet failed the tool-reliability gate at
  **0.833 (190/228) against ≥0.95**. Because 0.833 sits below the 0.926
  hold-band floor, the disposition is a **decisive FAIL, not a HOLD**;
  the overall score 0.9333 (798/855) is compared solely against the 0.95
  gate and must never be described as below the floor. The failures were
  deterministic "no tools available" refusals (tool01 + tool12), **not
  latency** (failure median 473.3 s vs pass median 477.2 s). The second
  disqualifier was the v0.7.3-era 1M-struct collapse (24.1 vs 137.6
  tok/s). Production kept v0.7.1; the campaign closed.
- Production acceptance ran **14/14 PASS twice** (r2 after an
  acceptance-tooling fix). The phase-1 13/14 FAIL_ROLLBACK included a
  stale-constant identity-tool bug: a documented exception, not a
  reliability signal.
- Speed and useful work are distinct quantities: a configuration can be
  faster on every throughput axis and still be unusable for a
  tool-using workload if it refuses tools (the useful/h metric is defined
  in the campaign's useful-tasks definition record).
- Retrieval at depth is the only 1M quality evidence: 3 codes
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
- FC2 arms are exploratory scope: strict batch-identity failed (never a
  pass); sustained workloads were owner-shortened.
- Grammar enforcement was configured (`--grammar on`, DEC4) but
  enforcement quality was never separately measured: a gap.
- The advanced-suite hash was verified by recomputation (suite.json
  sha256 `1da19583…94cc`, RC1-S09 audit MATCH); the intelligence suite
  hash was never recorded: a provenance gap.
- The production gate is a production gate, not proof of general
  reliability; a small acceptance suite cannot substitute for sustained
  reliability evidence.

## Evidence

- Evidence records: RC1-R42/RC1-R43 (DEC5 suites, grader reconciliation),
  RC1-R21 (retrieval at depth), CMP7-005 (tail-loss), NGC-001…006 (MXFP8
  rejection bundle), NGC-008…011 (production gate), NGC-003 (identity
  failures), NGC-016 (batch-identity failures), plus recovery records
  in [`../data/evidence-index.csv`](../data/evidence-index.csv).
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
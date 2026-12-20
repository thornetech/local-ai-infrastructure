# Domain-Adapted Speculative Decoding: DFlash2 Fine-Tuning & Model Soup (Single-GPU Blackwell)

**Campaign dates:** 2026-12-18 to 2026-12-19 (UTC)
**Hardware scope:** Single RTX 5090 (32 GiB VRAM, `sm_120`, CUDA 13.4) on the reference workstation; production lane remained isolated throughout.
**Upstream attribution:** `jesdga95/basalt` (`v0.8.0`, commit `bb70ebecd4`), `RadixArk/Qwen4-35B-A3B-NVFP4`, `RadixArk/Qwen4-35B-A3B-Dflash2` (`DFlash2DraftModel`, 395M params, `block_size=8`, target layers `[19, 23, 27, 31, 35]`), and `SpecForge` (offline capture + training framework).
**Privacy note:** Training used sanitized local coding/agent conversations combined with public data; **zero transcript content** is included in this repository — only methodology, hyperparameters, and aggregate metrics.
**Machine-readable dataset:** [`../data/dflash2-domain-adaptation.json`](../data/dflash2-domain-adaptation.json)
**Explorer records:** [DFlash2 fine-tuning & model soup path](https://thornetech.github.io/local-ai-infrastructure/explorer/#s=%7B%22preset%22%3A%22dflash2-soup%22%7D) — the canonical dataset rows behind this report (filter/compare/download).

## Goal

Improve **lossless** decode throughput on agentic/conversational workloads by warm-start fine-tuning the 395M **DFlash2** speculative drafter on a domain-matched coding/agent/tool-call corpus, splicing the weights back into the Qwen4-35B-A3B NVFP4 `.basalt` pack, and measuring held-out speedup with a strict **token-for-token identity gate**.

## Phase 1: Pipeline Bring-Up & Representation Proof (Smoke Test)

Before any full training run, bringing up offline teacher hidden-state capture on `sm_120` with pinned `sglang` (`c19e9c7`) surfaced five distinct root-cause issues — each resolved minimally and verified:

1. **Architecture rename (`qwen4_moe` → `qwen4_exp`):** Resolved via a symlinked checkpoint view with naming-only `config.json` patch (weights byte-identical; training configs kept on the original directory).
2. **Dead TRTLLM MoE branch (`g1_scale_c`):** `auto` selected `flashinfer_trtllm` on `sm_120`; explicit `--moe-runner-backend flashinfer_cutlass` resolved it cleanly (68/68 `sm_120` grouped-GEMM kernels compiled and cached; capped at `MAX_JOBS=2` to prevent parallel `cicc` host-RAM OOM).
3. **VLM double-unpack & aux-delivery ordering:** Minimal paired guard in `qwen3_vl.py` + `qwen4_exp.py` (`--disable-decode-cuda-graph --disable-prefill-cuda-graph` for SGLang 1.0 prefill-only capture).
4. **Hyper-connection vs tapped-layer mismatch:** `last_hc_hidden_states` carries the 4-stream HC residual (`hc_count=4`, width `8,192`), not the 5 tapped layers (`width=10,240`). Backported separate `last_aux_hidden_states` capture from layer forwards.
5. **Trained representation (`post_next_hc_mix`):** Concatenating raw 4-stream layer outputs yielded width `40,960` (`5 × 8,192`). Verified against SpecForge's feature contract and Basalt's production verifier that DFlash2 expects the **learned HC-mix single stream at layer `k+1`'s block input** (`mix(raw, None)[0]`, width `2,048` per layer → `10,240` total).

**Smoke result (94 samples, 100 steps, `0.39 s/step`, `15.6 / 19.4 GiB` VRAM):**
- Capture completed in **58 s** (`1.8 GiB` cache); loss dropped `8.569 → 5.658 → 2.629` (token acc `44.6% → 62.1% → 81.1%`).
- Exported (`754 MB`) and spliced into a `34,396,849,425 B` (`20`-section) `.basalt` pack.
- **Lossless identity gate (`seeded_identity.py`):** **5/5 prompts byte-identical** (`conv`, `struct`, `prose`, `tool_json`, `code`).

## Phase 2: Full Training (`lr = 6e-4`, 4,000 Steps) — Negative Result (Warm-Start Forgetting)

Full offline hidden-state capture completed in **16m29s** (`1,434` train rows = `18 GiB`, `367` held-out rows = `5.0 GiB`, `--context-length 8256` to accept exact `8,192`-token inputs). Training 4,000 steps (~11 epochs) ran in **30m13s** (`0.44 s/step`, peak VRAM `15.83 / 22.70 GiB`, zero NaN/OOM).

- **Held-out eval curve:** `eval/avg_loss` minimized at step 1,000 (`6.096`), then climbed to `6.830` at step 2,500 (peak `eval/simulated_acc_len = 2.874`, selected) and `7.419` at step 4,000 — classic warm-start forgetting.
- **Lossless gates:** Identity **5/5 byte-identical PASS**; tool-call probes **8/10 vs 8/10 (0 regressions) PASS**.
- **Throughput (`step 2500` vs stock):** Regressed across every benchmark (`tg conv −16.7%`, `tg prose −14.5%`, `tg struct −37.4%`, held-out `end_of_user T=0 −15.8%`). **Not promoted.**

## Phase 2.5: Lower-LR Sweep (`1e-5`, `3e-5`, `5e-5`, 800 Steps)

Reusing the already-captured `23 GiB` hidden-state cache (zero re-capture; **25m48s** total across 3 arms):

| Run | Learning rate | Best step | `eval/avg_loss` | `eval/avg_acc` | `eval/simulated_acc_len` |
|---|---:|---:|---:|---:|---:|
| Phase 2 (`full`) | `6e-4` | 2,500 | 6.8298 | 0.4939 | 2.8739 |
| `p25_lr1e5` | `1e-5` | 800 | 6.5745 | 0.4546 | 2.6250 |
| `p25_lr3e5` | `3e-5` | 800 | 5.7736 | 0.4775 | 2.7894 |
| **`p25_lr5e5`** | **`5e-5`** | **700** | **`5.5262`** | **`0.4862`** | **`2.8543`** |

Dropping LR **12×** (`6e-4 → 5e-5`) reduced held-out eval loss by **−1.30 nats**, beat stock on **unseen agent `mid_loop`** (`+5.7%` T=0.6, `+2.3%` T=0) and **`tg prose` acceptance** (`+1.7 pts`), and passed **5/5 exact identity**, leaving only a **`−8.5%` deficit on `tg struct`** (`1,238.6` vs `1,353.1 tok/s`).

## Phase 2.6: Weight-Space Model Soup Pareto Frontier (`stock` + `p25_lr5e5`)

Because `p25_lr5e5` was warm-started from stock at low LR, both checkpoints lie in the same loss basin. The interpolation is of the stock and fine-tuned DFlash2 **drafter** checkpoints — linear across all **81/81** tensors (`w(α) = (1 − α) · w_stock + α · w_ft`, `bf16` output with `float32` accumulation, **18m12s**, zero extra training); the target pack weights are unchanged, and target-pack losslessness is verified by the 5/5 byte-identical identity gate. The sweep covers the exact Pareto frontier:

| Model (`α`) | `mid_loop` T=0.6 (`n=12`) | `mid_loop` T=0 (`n=12`) | `end_of_user` T=0.6 (`n=28`) | `end_of_user` T=0 (`n=68`) | `tg prose` (acc%) | `tg conv` (acc%) | `tg struct` (acc%) | Identity |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Stock (`0.00`) | 306.0 | 371.0 | 1,174.2 | 1,153.9 | 498.0 (49.0%) | **655.2** (60.2%) | **1,353.1** (93.3%) | baseline |
| **`soup_a025` (`0.25`)** | 309.5 (+1.1%) | 372.1 (+0.3%) | 1,184.4 (+0.9%) | **1,154.9 (+0.1%)** | 499.5 (49.8%) | 654.9 (**60.3%**) | 1,331.5 (91.7%, −1.6%) | **5/5 exact** |
| **`soup_a050` (`0.50`)** | 314.9 (+2.9%) | 375.5 (+1.2%) | **1,187.1 (+1.1%)** | 1,153.1 (−0.1%) | **502.8 (+1.0%, 50.6%)** | 649.6 (59.7%) | 1,307.6 (90.2%, −3.4%) | **5/5 exact** |
| `soup_a075` (`0.75`) | 315.6 (+3.1%) | 378.1 (+1.9%) | 1,181.1 (+0.6%) | 1,150.2 (−0.3%) | 501.7 (+0.7%, **51.3%**) | 651.2 (59.3%) | 1,282.3 (88.4%, −5.2%) | **5/5 exact** |
| `p25_lr5e5` (`1.00`) | **323.4 (+5.7%)** | **379.7 (+2.3%)** | 1,177.1 (+0.2%) | 1,144.5 (−0.8%) | 497.9 (50.7%) | 648.5 (59.6%) | 1,238.6 (86.4%, −8.5%) | **5/5 exact** |

## Takeaways & Limitations

- **Losslessness verified end-to-end:** Every spliced checkpoint across Phases 1, 2, 2.5, and 2.6 passed **5/5 byte-identical** `seeded_identity.py` checks.
- **Model souping beats pure fine-tuning on the balance:** `soup_a025` beats stock on **all 4 unseen held-out splits**, `tg prose`, and `tg conv` acceptance while keeping `tg struct` within −1.6%. `soup_a050` hits peak `end_of_user` T=0.6 (`1,187.1`) and `tg prose` (`502.8`) with +2.9% `mid_loop` T=0.6.
- **Limitations:** Single-host, single-repetition (`-r 1`) measurements on `1,434` training rows; held-out `mid_loop` sample size is small (`n=12`); modest gains reflect the small training corpus rather than a fundamental DFlash2 ceiling. Larger structured-JSON/code replay corpora remain the next lever for pushing `mid_loop` and `tg struct` simultaneously.

## Basalt `v0.10.0` Verification & Promotion (`a4cfc94`, 2026-12-19)

Before promoting `soup_a050`, upstream released **Basalt `v0.10.0`**. Both the stock `official-nvfp4` pack and `soup_a050` were benchmarked on `v0.10.0` (single RTX 5090, GPU 1, `-p 16384 -t conv,struct,prose --seed 42`):

| Config (Single RTX 5090) | `pp16K` | `tg conv` (acc%) | `tg struct` (acc%) | `tg prose` (acc%) | Identity |
|---|---:|---:|---:|---:|---|
| `v0.8.0` stock | 39,517 | 655.6 (60.2%) | 1,353.7 (93.3%) | 498.0 (49.0%) | baseline |
| `v0.8.0` `soup_a050` | 39,423 | 649.6 (59.7%) | 1,307.6 (90.2%) | 502.8 (50.6%) | **5/5 exact** |
| **`v0.10.0` stock** | **39,517** | **699.4 (+6.7%, 60.2%)** | **1,465.2 (+8.2%, 93.3%)** | **529.3 (+6.3%, 49.0%)** | — |
| **`v0.10.0` `soup_a050`** | 39,238 | **695.7 (+6.1%, 59.5%)** | **1,432.7 (+5.8%, 90.3%)** | **539.0 (+8.2%, 50.7%)** | **5/5 exact** |

- **`v0.10.0` engine speedup:** `+6.3%` to `+8.2%` decode across every fixture at unchanged acceptance rates.
- **Stacking verified:** `soup_a050` (sha256 `7efa6ff0…`, `34,266,827,343 B`, `20` sections) stacks cleanly on `v0.10.0`, reaching **539.0 tok/s prose** (`+8.2%` vs `v0.8.0` stock, `+1.8%` vs `v0.10.0` stock) and **5/5 byte-identical** lossless output vs `v0.8.0` stock.
- **End-to-end campaign gain (`v0.7.1 RadixArk` → `v0.10.0 soup_a050`):** prefill `+71.3%` (`22,907 → 39,238`), structured decode `+31.7%` (`1,088 → 1,433`), conversational decode `+25.0%` (`557 → 696`), prose decode `+22.2%` (`441 → 539`).
- **Control-row provenance (corrections.md C36):** the `v0.8.0` stock control row (39,517 / 655.6 / 1,353.7 / 498.0) is recorded in this report's table; the control re-run raw artifacts are not retained in the shipped campaign JSON. The 2026-12-18 Basalt v0.8.0 matrix stock row (`official-nvfp4` × `dflash2`: 39,517 / 656 / 1,354 / 498) is the JSON-traceable variant; the delta is single-run spread. Flagged, not reconciled.
- **Splice-base identity (corrections.md C37):** the campaign JSON's `upstream.target_checkpoint` field names the RadixArk checkpoint family, while this report's stock-control values and the verification text identify the official-NVFP4-09bc931b pack as the splice base; canonical dataset rows use the report-identified base pack.

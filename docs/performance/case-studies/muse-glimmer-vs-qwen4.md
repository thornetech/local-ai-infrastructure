# Muse Glimmer 1.5 30B (Dense NVFP4) vs Qwen4-35B-A3B (MoE NVFP4) on Basalt `v0.10.0`

**Campaign date:** 2026-12-20 (UTC)
**Hardware scope:** Single-GPU per model (RTX 5090 32 GiB, `sm_120`, CUDA 13.4, 600 W configured limit) on the reference workstation. Arms A/B/C ran on GPU 0 (`--gpu 0`); the deep evaluation ran both models simultaneously, each pinned to its own dedicated card.
**Upstream attribution:** `jesdga95/basalt` (`v0.10.0`, commit `a4cfc94`), `meta-models/Muse-Glimmer-1.5-30B-NVFP4` (Apache-2.0), `meta-models/Muse-Glimmer-1.5-30B-NVFP4-assistant` (DFlash 2 drafter, Apache-2.0), and Qwen4-35B-A3B NVFP4 (`official-NVFP4-09bc931b` / `soup_a050`).
**Machine-readable datasets:** [`../data/muse-glimmer-vs-qwen4.json`](../data/muse-glimmer-vs-qwen4.json)

## 1. Conversion & Provenance

- **Pack:** `Muse-Glimmer-1.5-30B-NVFP4.basalt` (`19,307,681,456 B`, sha256 `653c7117…`)
- **Verification:** `convert.py --verify` **PASS** (exit 0, 88 s; 2,931 release tensors byte-identical to Meta's NVFP4 + DFlash 2 release).

## 2. Single-User Speed & VRAM (`basalt-bench v0.10.0`, seed 42, 600 W limit)

| Model / Arm | KV / Spec | `pp16K` | `pp128K` | `tg conv` (acc%) | `tg struct` (acc%) | `tg prose` (acc%) | Peak VRAM (MiB) |
|---|---|---:|---:|---:|---:|---:|---:|
| Muse Arm C (no draft) | `int8` / `0` | 14,630 | 7,383 | 104.7 (—) | 102.3 (—) | 105.0 (—) | 17,392 |
| Muse Arm A (default) | `int8` / `16` | 14,190 | 7,296 | 309.9 (20.3%) | 1,157.7 (97.1%) | 234.5 (13.5%) | 19,272 |
| Muse Arm B (1M ctx) | `nvfp4` / `16` | 13,963 | 6,467 | 362.8 (25.4%) | 1,173.9 (98.0%) | 218.2 (12.3%) | 20,372 *(524K)* |
| Qwen4 `soup_a050` | `int8` / `8` | 39,238 | — | 695.7 (59.5%) | 1,432.7 (90.3%) | **539.0** (50.7%) | ~21,400–25,400 |
| Qwen4 stock | `int8` / `8` | **39,517** | — | **699.4** (60.2%) | **1,465.2** (93.3%) | 529.3 (49.0%) | ~21,400–25,400 |

- **DFlash 2 speedup on Muse:** **11.3×** structured (`102 → 1,158 tok/s`), **3.0×** conv, **2.2×** prose.
- **Note vs upstream reference:** Upstream `docs/models/museglimmer.md` measured at 400 W (`292 / 999 / 199 tok/s`, `pp16K 10,268`); this campaign measured at the 600 W card limit.
- **Muse Arm B long-context prefill (`--kv nvfp4`):** `pp256K 3,996 tok/s`, `pp524K 2,261 tok/s` (peak `20,372 MiB` VRAM).

## 3. Deep Evaluation (Dual-GPU Parallel Head-to-Head)

### A. Deterministic Coding / Math / Logic / JSON Suite (16 tasks, `T=0`, Python-graded)
- **Muse Glimmer 1.5 30B (`--kv nvfp4`):** **16/16 PASS** (avg `1.04 s/task`)
- **Qwen4-35B-A3B `soup_a050` (`--kv int8`):** **16/16 PASS** (avg `0.35 s/task`, **3.0× faster**)

### B. Concurrency / Aggregate Throughput (`max_tokens=192`, `0` errors)

| Concurrency `c` | Muse Glimmer (`--kv nvfp4`, `--max-running 64`) | Qwen4 `soup_a050` (`--kv int8`, `--max-running 4`) |
|---:|---:|---:|
| 1 | 284.7 agg tok/s (0.67 s) | **674.0 agg tok/s** (0.28 s) |
| 4 | 559.1 agg tok/s (1.37 s) | **1,476.4 agg tok/s** (0.52 s) |
| 8 | 661.5 agg tok/s (2.32 s) | — |
| 16 | 1,011.8 agg tok/s (3.04 s) | — |
| 32 | 1,480.2 agg tok/s (4.15 s) | — |
| 64 | **1,810.9 agg tok/s** (6.79 s, 12,288 tok) | — |

### C. Long-Context Needle-in-a-Haystack Retrieval (50% depth, exact passcode)

| Target Depth | Muse Glimmer (`--kv nvfp4`) | Qwen4 `soup_a050` (`--kv int8`) |
|---:|---:|---:|
| 32K | **HIT** (`26,473 tok`, `2.48 s`) | **HIT** (`27,489 tok`, `0.73 s`) |
| 128K | **HIT** (`105,340 tok`, `14.85 s`) | **HIT** (`109,786 tok`, `3.02 s`) |
| 256K | **HIT** (`210,473 tok`, `45.28 s`) | **HIT** (`219,490 tok`, `6.35 s`) |
| 512K | **HIT** (`420,762 tok`, `155.30 s`) | *(not run)* |

### D. Smoke & Tool Probes (Muse Glimmer, `--kv int8 --spec 16 --vision dynamic`)
- **Text:** PASS (`PONG`, requires `max_tokens > 16` because reasoning consumes initial tokens).
- **Vision:** **2/2 PASS** (exact text and figure extraction from a local infographic).
- **Tool probe (`--suite full`):** **5/7 strict** — `P1/P2/P5/P6/P7` PASS; `P3` hit a case-sensitive harness lookup; `P4` recognized the timeout in prose but leaked raw `<atem:function_calls>` markup on the post-error retry turn.

## Verdict & Tradeoffs

- **Pick Qwen4-35B-A3B (`v0.10.0` + `soup_a050`)** for interactive single-user / small-team speed: **2.8× faster prefill**, **3× faster task latency**, **4.9–7.1× faster long-context retrieval** (`128K–256K`), and cleaner post-error tool-call handling.
- **Pick Muse Glimmer 1.5 30B (`--kv nvfp4`)** for **high-concurrency dense serving on one 32 GiB card**: **19–20 GiB VRAM**, **16/16 eval accuracy**, **4/4 needle retrieval up to 512K**, and **`1,810.9 agg tok/s` at 64 concurrent requests** (with zero errors; +17% above upstream's 400 W reference of `1,545 tok/s`).

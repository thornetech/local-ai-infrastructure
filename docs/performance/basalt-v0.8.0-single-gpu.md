# Basalt v0.8.0 Single-GPU Evaluation (Qwen4-35B-A3B)

**Campaign date:** 2026-12-18 (UTC)  
**Scope:** Single-GPU (`--gpu 1`, RTX 5090 32 GiB) on the reference workstation; GPU 0 remained isolated on production serving (`v0.7.1`) throughout all runs. No multi-GPU testing was performed.

## Purpose

Measure the engine-only delta from **Basalt `v0.7.1`** (`7f065b409ba3`) to **Basalt `v0.8.0`** (`bb70ebecd4`) on identical hardware and flags, compare four Qwen4-35B-A3B `.basalt` packs across both **DFlash2** and **MTP** speculative drafters, and evaluate strictly lossless (`0%` accuracy loss) runtime tuning knobs.

## Provenance & Configuration

- **Hardware:** Single NVIDIA GeForce RTX 5090 (32,607 MiB VRAM, GPU 1, PNY VBIOS `98.02.2E.40.0D`, 600 W configured power limit, non-stock LACT tuning as documented in [`hardware-and-software.md`](hardware-and-software.md)).
- **Driver / CUDA:** NVIDIA open kernel module `620.70.06`, CUDA `13.4` (`sm_120`, Release build).
- **Engine flags (main 10-run matrix):**
  `basalt-bench --model <pack> -p 16384,32768,65536,131072 -t conv,struct,prose --seed 42 -- --gpu 1 --kv int8 --max-context 1048576 --pool-workers 15 --ple-io ram --ram-reserve-mib 4096 --spec 8 --drafter <dflash2|mtp>`
- **Telemetry:** 1-second `nvidia-smi` sampling on GPU 1 for power draw (W), VRAM used (MiB), and temperature (°C).
- **Machine-readable datasets:**
  - Main matrix: [`data/basalt-v0.8.0-single-gpu.json`](data/basalt-v0.8.0-single-gpu.json)
  - Lossless tuning sweep: [`data/basalt-v0.8.0-lossless-tuning.json`](data/basalt-v0.8.0-lossless-tuning.json)

## 1. Engine-Only Delta: `v0.7.1` vs `v0.8.0` (`RadixArk NVFP4`)

| Metric | `v0.7.1` DFlash2 | `v0.8.0` DFlash2 | Delta | `v0.7.1` MTP | `v0.8.0` MTP | Delta |
|---|---:|---:|---:|---:|---:|---:|
| `tg conv` (tok/s) | 557 | **597** | **+7.2%** | 535 | **582** | **+8.8%** |
| `tg struct` (tok/s) | 1,088 | **1,145** | **+5.2%** | 664 | **708** | **+6.6%** |
| `tg prose` (tok/s) | 441 | **468** | **+6.1%** | 461 | **497** | **+7.8%** |
| `pp16384` (tok/s) | 22,907 | **23,323** | +1.8% | 22,688 | **23,001** | +1.4% |
| `pp32768` (tok/s) | 23,287 | 22,379 | −3.9% | 23,109 | 21,981 | −4.9% |
| `pp65536` (tok/s) | 22,924 | 22,176 | −3.3% | 22,838 | 21,921 | −4.0% |
| `pp131072` (tok/s) | 22,592 | 22,512 | −0.4% | 22,520 | 22,467 | −0.2% |
| Peak VRAM (MiB) | 28,238 | **25,450** | **−2,788 MiB** | 28,482 | **26,418** | **−2,064 MiB** |
| Peak GPU Power (W) | 545.7 | 554.2 | +8.5 W | 547.6 | 555.5 | +7.9 W |

## 2. Four-Pack × Two-Drafter Matrix on Basalt `v0.8.0`

| Pack | Drafter | pp16K | pp32K | pp64K | pp128K | tg conv (acc%) | tg struct (acc%) | tg prose (acc%) | Peak VRAM (MiB) | Peak Power (W) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `official-nvfp4` (`09bc931b`) | `dflash2` | **39,517** | **35,640** | **34,787** | **35,370** | **656** (60.2%) | **1,354** (93.3%) | 498 (49.0%) | **25,408** | 601.1 |
| `official-nvfp4` (`09bc931b`) | `mtp` | 38,160 | 34,532 | 33,988 | 34,989 | 616 (62.5%) | 1,215 (95.3%) | **504** (56.1%) | 26,388 | 601.4 |
| `radixark-nvfp4` | `dflash2` | 23,323 | 22,379 | 22,176 | 22,512 | 597 (61.0%) | 1,145 (93.5%) | 468 (54.0%) | 25,450 | 554.2 |
| `radixark-nvfp4` | `mtp` | 23,001 | 21,981 | 21,921 | 22,467 | 582 (70.9%) | 708 (84.9%) | 497 (62.4%) | 26,418 | 555.5 |
| `radixark-dq8` | `dflash2` | 31,054 | 28,360 | 28,275 | 28,530 | 519 (56.0%) | 1,109 (92.8%) | 440 (50.7%) | 25,774 | 600.7 |
| `radixark-dq8` | `mtp` | 29,885 | 28,003 | 27,908 | 28,317 | 530 (68.0%) | 679 (83.5%) | 501 (65.3%) | 26,742 | 600.9 |
| `official-mxfp8` (`70435cde`) | `dflash2` | 26,724 | 25,892 | 24,848 | 24,263 | 518 (62.1%) | 941 (91.6%) | 401 (51.4%) | 31,516 | 600.2 |
| `official-mxfp8` (`70435cde`) | `mtp` | 25,190 | 24,868 | 23,035 | 23,804 | 527 (71.7%) | 893 (95.6%) | 434 (61.8%) | 31,516 | 602.3 |

## 3. Lossless Runtime Tuning Sweep (768K Context Floor, `dflash2`)

Tested `--max-context 786432` (768K), `--spec 12` / `16`, `--kv-pool full`, and `--ram-reserve-mib 2048` on GPU 1:

| Run | pp16K | pp128K | tg conv | tg struct | tg prose | Peak VRAM (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| `official-nvfp4` (`ctx768k`, `spec8`) | 39,610 | 35,380 | 654 | 1,356 | 497 | 25,340 |
| `official-nvfp4` (`ctx768k`, `spec12`) | 39,517 | 35,333 | 653 | 1,356 | 497 | 25,340 |
| `official-nvfp4` (`ctx768k`, `spec16`) | 39,517 | 35,380 | 654 | 1,356 | 498 | 25,340 |
| `official-nvfp4` (`ctx768k`, `spec12`, `kv-pool full`, `ram 2G`) | 38,424 | 35,036 | 655 | 1,354 | 497 | 30,308 |
| `radixark-nvfp4` (`ctx768k`, `spec12`, `kv-pool full`, `ram 2G`) | 23,129 | 22,436 | 596 | 1,149 | 467 | 30,302 |
| `radixark-nvfp4` (`ctx768k`, `spec16`, `kv-pool full`, `ram 2G`) | 23,161 | 22,467 | 596 | 1,149 | 467 | 30,302 |

**Findings (negative/confirmation result):**
- **Keep `--max-context 1048576` (1M) and `--kv-pool on`:** Because `v0.8.0`'s dynamic KV pool only allocates VRAM as context grows, dropping max context to 768K yields no throughput gain, while `--kv-pool full` pre-allocates +4.97 GiB VRAM and slightly lowers prefill (−1.0% to −2.8%).
- **Keep `--spec 8` for DFlash2:** `DFlash2DraftModel` has a fixed `block_size=8`, so `--spec 12` and `--spec 16` produce identical draft lengths and throughput.
- **Conclusion:** Basalt `v0.8.0`'s default single-GPU configuration (`--max-context 1048576 --kv int8 --kv-pool on --spec 8 --drafter dflash2`) is already at the lossless performance ceiling on a single RTX 5090.

## Limitations & Caveats

- **Single-host, single-repetition (`-r 1`)**: Measured in one continuous session on GPU 1; no multi-day replication.
- **Throughput only**: These runs measure prefill/decode throughput, acceptance rate, VRAM, and GPU power. Production tool-calling reliability and KLD quality gates were not re-run in this pass; per [decision record 005](../decision-records/005-production-gate-beats-peak-throughput.md), throughput alone does not promote a pack to production.
- **Power scope**: Power values are GPU-only telemetry (`nvidia-smi`, 1 s sampling), not whole-system AC wall power.

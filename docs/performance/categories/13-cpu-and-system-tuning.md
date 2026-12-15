# 13. CPU and system tuning

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

Do CPU-side knobs — CCD pinning, CPU governors, expert-pool worker
counts, affinity masks — move inference throughput on this platform, and
what do the null results establish about where the bottleneck actually
is? Null results are first-class evidence here, not cleanup items.

## Configuration

- **Platform:** AMD Threadripper PRO 5955WX (16 cores / 32 threads, Zen
  3, single NUMA node, logical CPUs 0–31, **no AVX-512** — the engine
  warned "expert kernels run on AVX-2" in every run); Supermicro
  M12SWA-TF; American Megatrends Inc. BIOS 2.4a (2025-07-17); 128 GB
  DDR4 ECC RDIMM quad-channel. Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Tuning artifacts:** an env-gated CCD scheduler patch (pinning +
  grouped scheduling — **never merged upstream**; activation verified
  from engine-log lines); CPU masks A=0-31 (full), B=0-7,16-23,
  C=8-15,24-31 (single-CCD), D=interleaved 16; governor files recorded
  both ways ("32 performance" / "32 powersave"); expert-pool worker
  counts 8→15→23→31; the affinity-advanced 8-arm repeat (E-01) and the
  experimental-engine 4-arm probe (E-02, build `de2c27d1`, **no build
  stamp**); per-core FMA benchmark (48 retained rows); RAM/VRAM/PCIe
  bandwidth probes.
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

Every null result here carries **activation evidence**: the CCD patch was
verified ACTIVE from engine logs ("CCD_PIN: verified 12 workers";
"CCD_GROUPS: enabled 2 L3 groups"; "synchronous grouped path reached")
before its ~0% effect was recorded — a null without activation evidence
would be meaningless. Results are scoped to the **workload class**: these
are GPU/prefill-bound inference workloads, and the nulls establish that
CPU-side heroics do not move throughput *on this class* — whether any of
these matter on CPU-bound stages or other model classes is untested. The
three coexisting RAM-bandwidth methodologies are never compared across
methodologies. Two DEC4 sweeps (suffix, mtp-window) recorded per-run
flags only as directory names — exact flag values are inference from
naming and are labeled as such. The duplicate DEC4 worker-comparison
directories (7 minutes apart, no difference between themselves) are
counted as **ONE experiment** (D-6I-4 — do not double-count arms); the
cause of the repeat is unexplained.

## Results

### Null results (verified active, zero measurable effect)

**Null-optimization results (CCD / governor / workers)**
_No rows matched._

Null results are first-class evidence: CCD pinning/grouping verified ACTIVE (~0%, ±1%); governor null; CPU expert-pool workers 8→31 zero scaling (GPU/prefill-bound). The DEC4 worker duplicate dirs are ONE experiment (D-6I-4).

The worker-count sweep is the cleanest scaling null: 8→15→23→31 workers
at 1M dual produced zero scaling (prefill spread 17,127.1–17,154.0 tok/s
= 0.16%; decode 224.3–224.4 tok/s; identical acceptance/draft-length
everywhere) — the pipeline is GPU/prefill-bound and CPU workers are not
the bottleneck (the "Threads: 4" lines in those dirs are the RAM-probe
harness, not engine workers). The 15-vs-8 pool-worker comparison is a
second null (two dirs 7 min apart, no difference between themselves —
the unexplained repeat, D-6I-4).

### Affinity masks and the advanced 8-arm sweep

**CPU affinity masks and the advanced 8-arm sweep**
| experiment | workload | metric | value | unit |
|---|---:|---:|---:|---:|
|  | conv fixture decode (single-int8) | decode_tps_conv | 606 | tok/s |
|  | struct fixture decode (single-int8) | decode_tps_struct | 1174 | tok/s |
|  | prose fixture decode (single-int8) | decode_tps_prose | 499 | tok/s |
|  | conv fixture decode (dual-int8) | decode_tps_conv | 464 | tok/s |
|  | struct fixture decode (dual-int8) | decode_tps_struct | 1001 | tok/s |
|  | prose fixture decode (dual-int8) | decode_tps_prose | 389 | tok/s |
|  | conv fixture decode (dual-fp16) | decode_tps_conv | 425 | tok/s |
|  | struct fixture decode (dual-fp16) | decode_tps_struct | 941 | tok/s |
|  | prose fixture decode (dual-fp16) | decode_tps_prose | 357 | tok/s |
|  | conv fixture decode (single-int8) | decode_tps_conv | 522 | tok/s |
|  | struct fixture decode (single-int8) | decode_tps_struct | 1111 | tok/s |
|  | prose fixture decode (single-int8) | decode_tps_prose | 426 | tok/s |
|  | conv fixture decode (dual-int8) | decode_tps_conv | 351 | tok/s |
|  | struct fixture decode (dual-int8) | decode_tps_struct | 943 | tok/s |
|  | prose fixture decode (dual-int8) | decode_tps_prose | 334 | tok/s |
|  | conv fixture decode (dual-fp16) | decode_tps_conv | 367 | tok/s |
|  | struct fixture decode (dual-fp16) | decode_tps_struct | 898 | tok/s |
|  | prose fixture decode (dual-fp16) | decode_tps_prose | 337 | tok/s |
|  | conv fixture decode (single-int8) | decode_tps_conv | 420 | tok/s |
|  | struct fixture decode (single-int8) | decode_tps_struct | 970 | tok/s |
|  | prose fixture decode (single-int8) | decode_tps_prose | 323 | tok/s |
|  | conv fixture decode (dual-int8) | decode_tps_conv | 362 | tok/s |
|  | struct fixture decode (dual-int8) | decode_tps_struct | 846 | tok/s |
|  | prose fixture decode (dual-int8) | decode_tps_prose | 288 | tok/s |
|  | conv fixture decode (dual-fp16) | decode_tps_conv | 347 | tok/s |
|  | struct fixture decode (dual-fp16) | decode_tps_struct | 791 | tok/s |
|  | prose fixture decode (dual-fp16) | decode_tps_prose | 271 | tok/s |
|  | conv fixture decode (single-int8) | decode_tps_conv | 372 | tok/s |
|  | struct fixture decode (single-int8) | decode_tps_struct | 841 | tok/s |
|  | prose fixture decode (single-int8) | decode_tps_prose | 295 | tok/s |
|  | conv fixture decode (dual-int8) | decode_tps_conv | 299 | tok/s |
|  | struct fixture decode (dual-int8) | decode_tps_struct | 735 | tok/s |
|  | prose fixture decode (dual-int8) | decode_tps_prose | 257 | tok/s |
|  | conv fixture decode (dual-fp16) | decode_tps_conv | 297 | tok/s |
|  | struct fixture decode (dual-fp16) | decode_tps_struct | 707 | tok/s |
|  | prose fixture decode (dual-fp16) | decode_tps_prose | 232 | tok/s |
|  | conv fixture decode (single-int8) | decode_tps_conv | 241 | tok/s |
|  | struct fixture decode (single-int8) | decode_tps_struct | 543 | tok/s |
|  | prose fixture decode (single-int8) | decode_tps_prose | 215 | tok/s |
|  | conv fixture decode (dual-int8) | decode_tps_conv | 242 | tok/s |
|  | struct fixture decode (dual-int8) | decode_tps_struct | 601 | tok/s |
|  | prose fixture decode (dual-int8) | decode_tps_prose | 212 | tok/s |
|  | conv fixture decode (dual-fp16) | decode_tps_conv | 224 | tok/s |
|  | struct fixture decode (dual-fp16) | decode_tps_struct | 578 | tok/s |
|  | prose fixture decode (dual-fp16) | decode_tps_prose | 203 | tok/s |
|  | conv fixture decode at 1M | decode_tps_conv | 241 | tok/s |
|  | struct fixture decode at 1M | decode_tps_struct | 543 | tok/s |
|  | prose fixture decode at 1M | decode_tps_prose | 215 | tok/s |
|  | simultaneous 128K retrieval, 2 independent instances | aggregate_decode_tps | 1691.3 | tok/s |
|  | struct fixture short-context decode, DFlash2 spec-8 | decode_tps_struct | 1155 | tok/s |
|  | struct fixture short-context decode, plain (no spec) | decode_tps_struct | 338 | tok/s |
|  | struct decode at 1M, single MTP | decode_tps_struct | 315 | tok/s |
|  | cold 400-token probe decode, spec width 2 | decode_tps_conv | 245.7 | tok/s |
|  | cold probe decode, spec width 8 (comparison anchor) | decode_tps_conv | 398 | tok/s |
|  | conv decode, calibrated NVFP4 pack | decode_tps_conv | 608 | tok/s |
|  | conv decode, DQ8 (Q8_0 dense) | decode_tps_conv | 512.5 | tok/s |
|  | conv decode, KV fp16 | decode_tps_conv | 551 | tok/s |
|  | simultaneous 128K retrieval instance GPU0 | instance0_decode_tps | 899.7 | tok/s |
|  | simultaneous 128K retrieval instance GPU1 | instance1_decode_tps | 791.6 | tok/s |
|  | server-level decode (3x900 tokens per run) | decode_avg_tps |  | tok/s |
|  | P2P head transport engine A/B | decode_delta_p2p_ab | 1 | % |
|  | dual fp16 1M decode OUTLIER run | decode_tps_conv | 152 | tok/s |
|  | FC1 ladder means (18 cells): NVFP4 arm 632.7 vs MXFP8 arm 480.0 tok/s | mxfp8_decode_delta_vs_nvfp4_pct | -24.1 | % |
|  | FC2 FlashNext dual-GPU peer (D) short/conv decode | flashnext_dual_decode_short_conv_tps | 354.7 | tok/s |
|  | FC2 FlashNext dual 250k/conv decode | flashnext_dual_decode_250k_conv_tps | 366.1 | tok/s |
|  | 1M-struct decode on v0.7.3, production confirmation median (3 reps) | struct_1m_decode_tps | 24.1 | tok/s |
|  | q4opt W2 conv decode, short, config C | q4opt_conv_decode_short_tps | 713.7 | tok/s |
|  | q4opt W2 conv decode, 32k, config C | q4opt_conv_decode_32k_tps | 677.9 | tok/s |
|  | q4opt W2 conv decode, 128k, config C | q4opt_conv_decode_128k_tps | 656.2 | tok/s |
|  | q4opt W2 conv decode, 250k, config C | q4opt_conv_decode_250k_tps | 578.0 | tok/s |
|  | q4opt 1M conv decode, config C (n=1) | q4opt_1m_conv_decode_c_tps | 511.5 | tok/s |
|  | v0.7.0 (B) conv/32K decode vs A baseline | decode_delta_v070_conv_32k_pct | -29.6 | % |
|  | D8 8-slot active concurrency, short prompts, n=8 | concurrent_decode_aggregate_tps | 1305.75 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 397.3 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 507.2 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 327.5 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 392.2 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 507.7 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 326.6 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 385.4 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 492.2 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 325.7 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 383.4 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 495.2 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 315.3 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 395.3 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 509.4 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 328.8 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 394.3 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 512.9 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 332.8 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 391.2 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 505.9 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 326.5 | tok/s |
| DEC4-AFFINITY-ADV | conv | decode_tps_conv | 394.2 | tok/s |
| DEC4-AFFINITY-ADV | struct | decode_tps_struct | 511.3 | tok/s |
| DEC4-AFFINITY-ADV | prose | decode_tps_prose | 327.0 | tok/s |
| DEC4-SPEC-SWEEPS | conv | decode_tps_conv | 393.5 | tok/s |
| DEC4-SPEC-SWEEPS | struct | decode_tps_struct | 509.6 | tok/s |
| DEC4-SPEC-SWEEPS | prose | decode_tps_prose | 328.0 | tok/s |
| DEC4-SPEC-SWEEPS | conv | decode_tps_conv | 406.8 | tok/s |
| DEC4-SPEC-SWEEPS | struct | decode_tps_struct | 462.0 | tok/s |
| DEC4-SPEC-SWEEPS | prose | decode_tps_prose | 328.0 | tok/s |
| DEC4-SPEC-SWEEPS | conv | decode_tps_conv | 388.4 | tok/s |
| DEC4-SPEC-SWEEPS | struct | decode_tps_struct | 479.7 | tok/s |
| DEC4-SPEC-SWEEPS | prose | decode_tps_prose | 336.6 | tok/s |
| DEC4-SPEC-SWEEPS | conv | decode_tps_conv | 392.7 | tok/s |
| DEC4-SPEC-SWEEPS | struct | decode_tps_struct | 479.9 | tok/s |
| DEC4-SPEC-SWEEPS | prose | decode_tps_prose | 336.6 | tok/s |
| DEC4-SPEC-SWEEPS | conv | decode_tps_conv | 407.5 | tok/s |
| DEC4-SPEC-SWEEPS | struct | decode_tps_struct | 459.6 | tok/s |
| DEC4-SPEC-SWEEPS | prose | decode_tps_prose | 329.2 | tok/s |
| DEC4-SPEC-SWEEPS | conv | decode_tps_conv | 393.3 | tok/s |
| DEC4-SPEC-SWEEPS | struct | decode_tps_struct | 509.9 | tok/s |
| DEC4-SPEC-SWEEPS | prose | decode_tps_prose | 326.8 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 397.3 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 508.8 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 328.7 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 393.6 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 509.8 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 330.3 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 395.5 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 490.9 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 324.0 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 386.5 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 503.0 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 326.1 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 392.5 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 495.8 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 318.7 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 388.2 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 495.7 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 319.1 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 383.5 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 472.7 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 307.2 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 385.4 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 473.0 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 306.9 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 382.7 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 471.7 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 306.9 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 382.0 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 468.4 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 306.8 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 391.7 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 507.7 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 324.7 | tok/s |
| DEC4-WORKER-GOV | conv | decode_tps_conv | 391.7 | tok/s |
| DEC4-WORKER-GOV | struct | decode_tps_struct | 506.3 | tok/s |
| DEC4-WORKER-GOV | prose | decode_tps_prose | 323.8 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 606 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 1174 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 499 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 464 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 1001 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 389 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 425 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 941 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 357 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 522 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 1111 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 426 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 351 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 943 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 334 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 367 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 898 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 337 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 420 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 970 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 323 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 362 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 846 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 288 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 347 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 791 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 271 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 372 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 841 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 295 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 299 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 735 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 257 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 297 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 707 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 232 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 241 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 543 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 215 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 242 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 601 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 212 | tok/s |
| DEC5-FINAL-SCALING | conv | decode_tps_conv | 224 | tok/s |
| DEC5-FINAL-SCALING | struct | decode_tps_struct | 578 | tok/s |
| DEC5-FINAL-SCALING | prose | decode_tps_prose | 203 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 284.6 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 538.8 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 723.5 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 447.4 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 608.0 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 222.4 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 399.0 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 480.9 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 334.1 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 449.1 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 263.8 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 648.0 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 767.8 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 527.4 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 570.1 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 445.4 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 509.6 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 546.9 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 530.8 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 599.8 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 388.1 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 405.4 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 541.4 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 509.1 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 271.0 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 574.8 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 712.8 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 439.2 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 588.9 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 214.3 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 402.3 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 474.4 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 342.5 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 423.5 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 247.9 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 655.4 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 779.4 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 545.1 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 581.9 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 309.5 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 591.5 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 747.5 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 495.1 | tok/s |
| DEC7-TPM-GRID | conv | decode_tps | 689.5 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 231.1 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 444.6 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 504.2 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 368.4 | tok/s |
| DEC7-TPM-GRID | prose | decode_tps | 472.8 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 261.3 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 685.8 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 1085.4 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 555.1 | tok/s |
| DEC7-TPM-GRID | struct | decode_tps | 608.1 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 535.4 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 688.9 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 606.9 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 399.2 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 486.9 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 450.7 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 597.4 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 927.3 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 571.1 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 436.2 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 628.9 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 546.9 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 581.4 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 541.3 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 389.2 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 433.7 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 510.6 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 510.2 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 501.8 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 765.3 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 591.6 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 395.9 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 473.6 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 424.1 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 616.8 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 774.6 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 582.5 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 582.8 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 749.3 | tok/s |
| DEC7-TPM-P2 | conv | decode_tps | 685.2 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 437.1 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 537.2 | tok/s |
| DEC7-TPM-P2 | prose | decode_tps | 473.9 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 690.0 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 1218.3 | tok/s |
| DEC7-TPM-P2 | struct | decode_tps | 596.4 | tok/s |
| DEC8-1M-PROBES | conv | decode_tps | 134.0 | tok/s |
| DEC8-1M-PROBES | struct | decode_tps | 144.6 | tok/s |
| DEC8-1M-PROBES | prose | decode_tps | 223.5 | tok/s |
| DEC8-1M-PROBES | conv | decode_tps | 277.3 | tok/s |
| DEC8-1M-PROBES | struct | decode_tps | 146.6 | tok/s |
| DEC8-1M-PROBES | prose | decode_tps | 230.3 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 692.35 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 748.8 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 623.0 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 692.2 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 714.7 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 611.15 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 690.9 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 606.5 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 559.45 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 641.35 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 641.85 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 615.2 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 637.6 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 591.15 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 517.05 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 646.35 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 584.15 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 575.6 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 565.9 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 517.7 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 483.6 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 522.75 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 529.3 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 462.35 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 540.25 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 503.2 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 511.4 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 449.75 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 485.55 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 441.5 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 464.4 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 519.35 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 463.35 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 322.2 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 429.1 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 428.6 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 429.9 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 191.7 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 477.7 | tok/s |
| DEC8-FC1-LADDER | conv | decode_tps | 275.0 | tok/s |
| DEC8-FC1-LADDER | struct | decode_tps | 151.9 | tok/s |
| DEC8-FC1-LADDER | prose | decode_tps | 323.0 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 186.65 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 135.7 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 196.2 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 226.3 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 192.9 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 203.2 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 232.0 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 157.6 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 211.0 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 217.25 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 175.95 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 212.6 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 206.05 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 151.7 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 185.6 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 215.15 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 172.6 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 187.0 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 354.7 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 384.7 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 314.85 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 415.3 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 441.75 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 312.4 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 383.25 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 431.9 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 284.2 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 376.85 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 373.3 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 357.95 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 426.15 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 454.9 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 320.8 | tok/s |
| DEC8-FC2-LADDER | conv | decode_tps | 366.1 | tok/s |
| DEC8-FC2-LADDER | struct | decode_tps | 434.2 | tok/s |
| DEC8-FC2-LADDER | prose | decode_tps | 300.35 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 622.6 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 661.8 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 529.1 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 561.5 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 613.2 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 501.65 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 549.15 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 522.45 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 525.55 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 587.1 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 513.85 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 443.5 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 451.5 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 559.4 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 386.2 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 463.5 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 426.2 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 387.65 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 632.5 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 635.85 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 546.35 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 601.65 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 618.55 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 521.6 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 541.25 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 597.8 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 524.5 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 660.5 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 496.1 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 486.0 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 579.55 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 519.65 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 493.7 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 473.05 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 599.4 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 417.95 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 713.7 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 671.35 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 582.95 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 714.15 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 709.15 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 590.9 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 677.9 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 553.6 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 540.6 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 662.8 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 608.2 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 555.35 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 656.2 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 591.2 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 548.35 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 578.0 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 715.65 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 486.5 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 529.95 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 310.1 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 470.55 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 559.6 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 527.45 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 490.8 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 540.85 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 457.5 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 472.7 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 515.85 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 489.05 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 450.5 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 445.05 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 491.85 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 410.25 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 164.3 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 473.1 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 116.05 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 250.0 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 137.6 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 212.0 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 511.5 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 21.7 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 379.7 | tok/s |
| DEC8-Q4OPT-LADDERS | conv | decode_tps | 291.8 | tok/s |
| DEC8-Q4OPT-LADDERS | struct | decode_tps | 21.7 | tok/s |
| DEC8-Q4OPT-LADDERS | prose | decode_tps | 311.2 | tok/s |

Masks A=0-31 / B=0-7,16-23 / C=8-15,24-31 / D=interleaved-16; single-CCD −2…−5% struct, interleaved ≈ full machine. The affinity-advanced 8-arm repeat is retained-unpublished detail (per-arm RAM bandwidth 67–74 GB/s).

Published conclusion: single-CCD masks cost −2…−5% on struct; the
interleaved 16-CPU mask ≈ the full machine. The affinity-advanced 8-arm
repeat (E-01) is retained-unpublished in the source record: A1
397.3/507.2/327.5, B1 385.4/492.2/325.7, C1 395.3/509.4/328.8, D1
391.2/505.9/326.5 tok/s (conv/struct/prose), completing the
CPU-tuning record beyond the published aggregate. The experimental-
engine 4-arm probe (E-02, unstamped build `de2c27d1`) is retained
alongside it (A1 395.5/510.3/331.0 …).

### RAM bandwidth per arm and probes

**Per-arm RAM bandwidth and host memory probes**
| experiment | metric | value | unit | workload |
|---|---:|---:|---:|---:|
|  | ram_bandwidth_read_probe |  | GB/s | engine all-core read probe (best-of-8) |
|  | ram_bandwidth_nt_triad |  | GB/s | membench-nt 4-thread non-temporal triad |
|  | ram_bandwidth_under_load |  | GB/s | engine probe under load |
|  | pcie_h2d_bandwidth |  | GB/s | PCIe host-to-device (engine probe, pcie_frac 0.55) |
|  | peer_copy_bandwidth |  | GB/s | GPU-to-GPU staged copy (2.76 MB blobs) |
|  | vram_bandwidth_gpu0 |  | GB/s | GPU0 VRAM bandwidth probe |

Host non-temporal bandwidth 81.91–83.13 GB/s (checksum 11.00); under-load 66–70 GB/s. Three RAM methodologies coexist — never compare across them. GPU1 VRAM bandwidth never measured.

Per-arm RAM bandwidth lines from the advanced sweep (C1 67 GB/s, D1
74 GB/s; band 67–74 GB/s) sit alongside the platform probes: non-
temporal 81.91–83.13 GB/s (checksum 11.00), under-load 66–70 GB/s
(M096), GPU VRAM 1,579–1,585 GB/s (M099), peer staged-copy 24.8–25.1
GB/s (M098). See
[category 10](10-vram-and-system-memory.md) for the full bandwidth
inventory.

### Per-core FMA detail

**Per-core FMA sanity (500M-iteration AVX2 loop)**
| experiment | metric | value | unit | sample_count |
|---|---:|---:|---:|---:|
|  | fma_500m_ms |  | ms | cores 0-15 uniform |
|  | tool_reliability_score | 0.833 | score | 228 tool tasks |
| DEC7-CORRECT | image_score | 6 | score |  |
| DEC7-CORRECT | image_score | 6 | score |  |
| DEC7-CORRECT | image_score | 6 | score |  |
| DEC7-SUITE | objective_score | 5/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | objective_score | 16/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | coding_score | 30/30 | unit tests / solved | 1/cell |
| DEC7-SUITE | objective_score | 5/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | objective_score | 16/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | coding_score | 29/30 | unit tests / solved | 1/cell |
| DEC7-SUITE | objective_score | 6/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | objective_score | 15/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | coding_score | 30/30 | unit tests / solved | 1/cell |
| DEC7-SUITE | objective_score | 8/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | objective_score | 17/18 | unit tests / solved | 1/cell |
| DEC7-SUITE | coding_score | 30/30 | unit tests / solved | 1/cell |

Summary published (M101/RC1-S10 fma_500m_ms=442.0); 48 per-core rows (3 rounds × cores 0–15, 442.0–443.1 ms) are retained detail. No AVX-512 (the engine warned AVX-2 every run).

The published summary is M101/RC1-S10 (fma_500m_ms = 442.0); the 48
per-core rows (3 rounds × cores 0–15, ~442.0–443.1 ms per 500M-iteration
AVX2 FMA loop) are recovered here — the full per-core detail behind
the published summary.

## Interpretation

- On this workload class, **GPU/prefill bounds dominate**: CPU-side
  heroics (workers, pinning, governors) do not move throughput. This is
  a scoped conclusion about this platform's inference pipeline, not a
  universal claim about CPU tuning.
- The P2P head-transport result (see
  [category 14](14-p2p-and-pcie.md)) is the track's cleanest statement
  of the same principle at the interconnect layer: microbenchmark wins
  do not automatically become end-to-end wins.
- The affinity record is complete but narrow: single-CCD masks cost a
  measurable few percent on struct; interleaved ≈ full; the advanced
  8-arm and E-02 sweeps add per-arm detail without changing the
  conclusion.
- Storage I/O was **not benchmarked as a performance dimension** — only
  incidental weight-load times were recorded (19.4 GiB loads; 33 s vs
  74 s in the fault run). No storage-throughput claim exists.
- NUMA policy: same-node topology recorded; no NUMA-interleaving
  experiments exist.

## Limitations

- Workload-class scoped ("GPU/prefill-bound"); untested on CPU-bound
  stages or other model classes.
- The CCD scheduler patch is an env-gated local patch, never merged
  upstream; results describe that build only.
- Two DEC4 sweeps recorded flags only as directory names (suffix,
  mtp-window) — flag values are inference from naming.
- The duplicate worker-comparison dirs are one experiment (D-6I-4); the
  cause of the repeat is unexplained.
- The E-02 experimental-engine build (`de2c27d1`) has no build stamp —
  identical-checkout attribution is inference.
- Three RAM-bandwidth methodologies are not interchangeable; the
  hardware baseline was recorded in only 2 of ~28 DEC5 dirs; the
  membench-nt guard harness script was not found on disk.
- No governor/thread-pin record exists for any DEC5 run (DEC4 recorded
  powersave+EPP-performance; one governor comparison — null).
- The platform runs non-stock GPU tuning (see Configuration); CPU-side
  conclusions are unaffected by that disclosure, but the platform is not
  stock.

## Evidence

- Evidence records: RC1-R37 (CCD pinning/grouping), RC1-R38 (governor,
  affinity masks), RC1-R28 (worker scaling), M101/RC1-S10 (core FMA
  summary), M096/M098/M099 (bandwidth probes), plus Phase 6J recovery
  records (E-01/E-02 sweeps, per-core FMA rows, per-arm bandwidth) in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/chart-data/`](../data/chart-data/) (chart10b_null_results
  series).
- Null-result catalog: [negative-results.md](../negative-results.md) §2;
  measurement-class definitions: [methodology.md](../methodology.md);
  provenance gaps: [limitations.md](../limitations.md) §2.5/§4.8.
- Interactive view: [benchmark explorer](../explorer/index.html).
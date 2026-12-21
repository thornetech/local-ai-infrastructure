# 03. Prefill throughput

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

How does cold prompt processing (prefill) scale with prompt length, GPU
topology, and engine/pack era? The tables keep genuine prefill
throughput separate from cache-hit artifacts (see the cache-artifact
rule in Methodology).

## Configuration

Platform: reference workstation: 2× NVIDIA RTX 5090 (two independent
32 GiB budgets, GPU0 MSI / GPU1 PNY), PCIe Gen4 x16 per GPU, no NVLink;
AMD Threadripper PRO 5955WX; 128 GB DDR4 ECC quad-channel. The platform
runs non-stock GPU tuning (owner-configured LACT VRAM overclock + custom
fan curves) and non-stock PCIe P2P (patched campaign-era driver,
credited upstream, enabled throughout benchmarking); figures reflect the
platform as configured at measurement time, not stock. Full platform
detail, the tuning/P2P disclosures, and the three provenance classes
(current inspection / owner-confirmed history / campaign-retained):
[hardware-and-software.md](../hardware-and-software.md).
- **Campaigns in this category:** DEC5 (Qwen4-35B-A3B, basalt 0.6.2:
  prefill ladder with best-of-3 serve lines per cell), DEC7 (engine×pack
  grid prefill medians + the 1M TTFT chain), DEC8 (ladders short..250K; 1M
  TTFT campaign record).
- **Prompt-depth vocabulary:** exact token counts are preserved per row and
  approximately equivalent labels are never merged. DEC5 tested 32,768 /
  250,000 / 500,000 / 1,000,000 (exact 10⁶-token fixtures) plus a
  996,223-token reproduction prompt, distinct from the exact 10⁶ prompt.
  DEC7 cells record actual prompt tokens per cell (e.g. 249,839 @250K,
  999,862 @1M); DEC7-B omitted 500K/1M by design. DEC8 ladders run
  short..250K with n=1 1M probes (variance-flagged); FlashNext native
  context is 262,144: no 1M cells for that family by design.
- **Inputs:** synthetic fixtures (opaque token-ID fixtures / generated
  filler records), not natural text.

## Methodology

Two published measurement classes apply ([methodology.md](../methodology.md)
§1): **peak throughput** (highest instantaneous rate recorded in a run:
the DEC5 prefill convention is best-of-3, with per-pass values retained)
and **sustained throughput** (engine-reported rate over a full request:
serve lines). Cold status is proven per row (serve lines log `0 reused`;
validation logs `cached_tokens: 0`). TTFT is time-to-first-token; DEC7
chain values are CSV medians of 3-rep cells.

**The cache-artifact rule:** warm-path "t/s over total prompt" is not
published as throughput. Warm rows computed over total prompt length
including reused tokens yield 4.9k–5.5k "tok/s" on the DEC5 ladder:
cache-hit artifacts; the recorded bounds are definition-dependent and
must be cited with their recorded definition, not recomputed from chart
geometry. Publish TTFT reduction + reuse ratio instead (methodology §1;
[negative-results.md](../negative-results.md) §6).

## Results

### DEC5 prefill ladder: best-of-3 serve lines per cell

**DEC5 prefill ladder (best-of-3, per cell)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17999 | 19 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17986 | 7 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17980 | 12 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17978 | 2 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17712 | 13 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17693 | 13 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17863 | 7 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17916 | 54 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17901 | 48 | tok/s |
| DEC5-ABBA-CALIB | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17858 | 68 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 18001 | 17 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17991 | 14 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17990 | 5 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17981 | 3 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17712 | 13 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17703 | 0 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17712 | 13 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17839 | 27 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17849 | 81 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17796 | 20 | tok/s |
| DEC5-ABBA-DQ8 | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17935 | 14 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17998 | 21 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16932 | 15 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16930 | 6 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp131072 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17975 | 5 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17703 | 0 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16751 | 12 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16718 | 12 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp16384 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17675 | 13 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17949 | 34 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16834 | 6 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16830 | 12 | tok/s |
| DEC5-ABBA-KV | prefill_tps | pp32768 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17873 | 75 | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17127.1 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17132.5 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17134.2 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17135.8 |  | tok/s |
| DEC5-CPU-WORKERS | prefill_tps | prefill | 1000000 | dual-peer | kv precision unrecorded | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17154.0 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | short | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 700.7 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | short | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 761.9 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | short | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 650.5 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 32768 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17949.1 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 32768 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 21805.3 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 32768 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 19379.8 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 250000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17238.7 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 250000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 29208.6 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 250000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 24077.0 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 500000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 15112.1 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 500000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 26351.9 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 500000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 21670.5 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 1000000 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11556.6 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 1000000 | dual-peer | kv int8 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20937.8 |  | tok/s |
| DEC5-FINAL-SCALING | prefill_tps | prefill (best-of-3 serve lines) | 1000000 | dual-peer | kv fp16 (peer 3,2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17171.1 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 11;9) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10871.8 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 13971.5 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17138.0 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 4;3) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10861.2 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 5;3) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16855.7 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 6909.3 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 1;1) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 8814.4 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 13989.6 |  | tok/s |
| DEC5-FP16-TUNING | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 (peer 3;2) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17121.0 |  | tok/s |
| DEC5-MILLION-CONTEXT | prefill_tps | pp1000000 | 1048576 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | — | 11466 |  | tok/s |
| DEC5-MILLION-CONTEXT | prefill_tps | pp250000 | 262144 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | — | 17075 |  | tok/s |
| DEC5-MILLION-CONTEXT | prefill_tps | pp500000 | 524288 | single | kv int8 | basalt 0.6.2 @ 0b31983148 | — | 15033 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10862.4 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10876.5 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv fp16 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 10884.4 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20843.3 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20900.4 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 20923.6 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11625.6 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11629.0 |  | tok/s |
| DEC5-PEER-MILLION | prefill_tps | prefill | 1000000 | dual-peer | kv int8 | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 11629.3 |  | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17997 | 12 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17980 | 9 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17981 | 7 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17975 | 2 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16309 | 1971 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17693 | 13 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17684 | 0 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16313 | 1938 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17940 | 61 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17911 | 34 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17858 | 54 | tok/s |
| DEC5-PLE-IO | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17911 | 61 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17987 | 5 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 17959 | 7 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp131072 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 17964 | 0 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 16363 | 1895 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 16237 | 1888 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp16384 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 16110 | 1912 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=dflash2;spec=8 | 17925 | 55 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 17763 | 0 | tok/s |
| DEC5-SINGLE-SPEC | prefill_tps | pp32768 | 262144 | single | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=plain | 17806 | 34 | tok/s |
| DEC5-SPLIT | prefill_tps | pp16384 | 262144 | dual-layer-split | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 16872 | 278 | tok/s |
| DEC5-SPLIT | prefill_tps | pp32768 | 262144 | dual-layer-split | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | drafter=mtp | 17037 | 99 | tok/s |
| — | prefill_tps | 1M peer prompt-split int8 expert-cache 5120+5120 (FAILED split) | 1000000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt 0.6.2 @ 0b31983148 | — | 11625.6–11629.3 |  | tok/s |
| — | prefill_tps | 1M-token retrieval prefill (cold) | 1000000 | — | NVFP4 experts + Q6_K dense; KV int8 | basalt (server-mode) | — | 11483.7 |  | tok/s |
| — | prefill_tps | CPU expert-pool workers 8/15/23/31 (1M prompt, dual) | 1000000 | — | NVFP4 experts + Q6_K dense; KV precision unrecorded | basalt 0.6.2 @ 0b31983148 | — | 17127.1–17154.0 |  | tok/s |
| — | prefill_tps | 131K prefill layer-split dual + MTP | 262144 | — | NVFP4 experts + Q6_K dense (provenance unrecorded) | basalt 0.6.2 @ 0b31983148 | — | 27437 |  | tok/s |

Best-of-3 convention; warm-path t/s-over-total-prompt is a cache artifact and is not published as throughput. The 996,223-vs-10⁶ prompt distinction is preserved where relevant.

Chart: [cold-prefill.svg](../charts/cold-prefill.svg) (cold-prefill seconds
by context depth × config, bars from zero; annotates 32K dual
first-request effects).

### DEC7 grid prefill medians

**DEC7 grid prefill medians**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17860.0 | 7.572 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23710.0 | 128.877 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24259.0 | 64.081 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38114.0 | 90.666 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17854.0 | 11.24 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23638.0 | 65.256 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24179.0 | 79.008 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38306.0 | 133.095 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17858.0 | 8.718 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23754.0 | 72.597 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24196.0 | 51.176 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38248.0 | 77.022 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17247.0 | 5.859 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 21509.0 | 72.597 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 22078.0 | 57.274 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 33335.0 | 98.504 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17240.0 | 5.508 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 20983.0 | 1039.585 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 18651.0 | 685.551 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27117.0 | 732.373 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17239.0 | 8.083 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 19260.0 | 1060.729 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19723.0 | 48.336 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 32545.0 | 2399.224 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15066.0 | 13.892 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 18310.0 | 560.171 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 26813.0 | 947.26 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15066.0 | 13.229 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19217.0 | 33.975 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27157.0 | 125.742 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15071.0 | 13.229 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19228.0 | 37.041 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27186.0 | 138.699 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 11469.0 | 50.846 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 14923.0 | 22.279 | tok/s |
| DEC7-TPM-GRID | prefill_tps | conv | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19412.0 | 23.516 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 11485.0 | 77.371 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 14945.0 | 19.604 | tok/s |
| DEC7-TPM-GRID | prefill_tps | prose | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19439.0 | 27.062 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 11444.0 | 58.412 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 14929.0 | 32.254 | tok/s |
| DEC7-TPM-GRID | prefill_tps | struct | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19449.0 | 21.008 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17168.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23764.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24326.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38234.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17884.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23730.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24228.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38419.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17900.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 23761.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 24236.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 38333.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17290.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 21541.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 22155.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 33525.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17256.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 19276.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19790.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28298.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 17261.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 19254.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 19813.0 | 0.0 | tok/s |
| DEC7-TPM-P2 | prefill_tps | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28364.0 | 0.0 | tok/s |

3 reps/cell median; prefill-dominated at 1M (the J/token chain is prefill-dominated, not decode efficiency; C33/power §4).

### TTFT chains and recovered probe rounds

**TTFT chains and post-1M tail probe rounds**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC7-CACHE | ttft_s | concurrent_cached |  | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 13.4753 |  | s |
| DEC7-CACHE | ttft_s | concurrent_cached |  | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 9.795 |  | s |
| DEC7-CACHE | ttft_s | concurrent_cached |  | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 8.0031 |  | s |
| DEC7-CACHE | ttft_s | concurrent_cached |  | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 4.406 |  | s |
| DEC7-CACHE | ttft_reduction_pct | session |  | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 95.1 |  | % |
| DEC7-CACHE | ttft_reduction_pct | session |  | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 89.4 |  | % |
| DEC7-CACHE | ttft_reduction_pct | session |  | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 98.5 |  | % |
| DEC7-CACHE | ttft_reduction_pct | session |  | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 98.2 |  | % |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 0.3 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 0.5 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 1.3 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 2.81 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 0.3 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 0.38 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 1.32 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 2.77 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 0.49 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 0.43 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 1.09 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 2.62 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 0.51 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 0.46 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 0.7 |  | s |
| DEC7-CONC | ttft_s | short | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 1.3 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 0.42 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 0.28 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 0.92 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 2.16 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 0.4 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 0.28 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 0.54 |  | s |
| DEC7-CONC | ttft_s | short | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 0.84 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 2.05 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 4.07 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 13.39 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 25.51 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 1.71 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 3.32 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 10.38 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 20.47 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 1.55 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 3.11 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 9.83 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 19.19 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 1.62 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 3.12 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 6.15 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 12.77 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 1.07 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 2.03 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 6.41 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 12.79 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 1.08 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 2.02 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 3.92 |  | s |
| DEC7-CONC | ttft_s | 32k | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 8.28 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 3.76 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 7.43 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 23.83 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 46.92 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 3.21 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 6.28 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 20.73 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | — | 38.91 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 3.04 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 6.03 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 19.13 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 37.96 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 3.05 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 6.03 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 12.64 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 25.93 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 2.04 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 3.95 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 12.53 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 24.4 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 2.03 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 3.96 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 8.64 |  | s |
| DEC7-CONC | ttft_s | 64k | 64k | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 18.11 |  | s |
| DEC7-TPM-GRID | ttft_s | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 0.91 | 0.197 | s |
| DEC7-TPM-GRID | ttft_s | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 0.709 | 0.34 | s |
| DEC7-TPM-GRID | ttft_s | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 6.991 | 3.38 | s |
| DEC7-TPM-GRID | ttft_s | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 6.623 | 3.206 | s |
| DEC7-TPM-GRID | ttft_s | prose | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 2.384 | 0.005 | s |
| DEC7-TPM-GRID | ttft_s | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 2.701 | 0.003 | s |
| DEC7-TPM-GRID | ttft_s | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 2.503 | 0.003 | s |
| DEC7-TPM-GRID | ttft_s | prose | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.213 | 0.005 | s |
| DEC7-TPM-GRID | ttft_s | struct | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 0.373 | 0.134 | s |
| DEC7-TPM-GRID | ttft_s | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 0.413 | 0.01 | s |
| DEC7-TPM-GRID | ttft_s | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.373 | 0.018 | s |
| DEC7-TPM-GRID | ttft_s | struct | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.329 | 0.023 | s |
| DEC7-TPM-GRID | ttft_s | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 1.923 | 0.019 | s |
| DEC7-TPM-GRID | ttft_s | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 2.107 | 0.094 | s |
| DEC7-TPM-GRID | ttft_s | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.44 | 0.006 | s |
| DEC7-TPM-GRID | ttft_s | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.961 | 0.02 | s |
| DEC7-TPM-GRID | ttft_s | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 2.183 | 0.089 | s |
| DEC7-TPM-GRID | ttft_s | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 2.932 | 0.167 | s |
| DEC7-TPM-GRID | ttft_s | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.702 | 0.072 | s |
| DEC7-TPM-GRID | ttft_s | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.138 | 0.055 | s |
| DEC7-TPM-GRID | ttft_s | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 2.191 | 0.127 | s |
| DEC7-TPM-GRID | ttft_s | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 1.74 | 0.012 | s |
| DEC7-TPM-GRID | ttft_s | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.686 | 0.049 | s |
| DEC7-TPM-GRID | ttft_s | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.999 | 0.062 | s |
| DEC7-TPM-GRID | ttft_s | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 14.698 | 0.017 | s |
| DEC7-TPM-GRID | ttft_s | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 12.568 | 0.066 | s |
| DEC7-TPM-GRID | ttft_s | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 11.531 | 0.019 | s |
| DEC7-TPM-GRID | ttft_s | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 7.663 | 0.016 | s |
| DEC7-TPM-GRID | ttft_s | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 14.837 | 0.029 | s |
| DEC7-TPM-GRID | ttft_s | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 13.859 | 0.654 | s |
| DEC7-TPM-GRID | ttft_s | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 13.832 | 0.497 | s |
| DEC7-TPM-GRID | ttft_s | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 9.589 | 0.345 | s |
| DEC7-TPM-GRID | ttft_s | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15.072 | 0.105 | s |
| DEC7-TPM-GRID | ttft_s | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 13.611 | 0.687 | s |
| DEC7-TPM-GRID | ttft_s | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 13.227 | 0.045 | s |
| DEC7-TPM-GRID | ttft_s | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 8.239 | 0.639 | s |
| DEC7-TPM-GRID | ttft_s | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 33.419 | 0.017 | s |
| DEC7-TPM-GRID | ttft_s | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 27.557 | 0.816 | s |
| DEC7-TPM-GRID | ttft_s | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 18.863 | 0.708 | s |
| DEC7-TPM-GRID | ttft_s | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 36.987 | 0.375 | s |
| DEC7-TPM-GRID | ttft_s | prose | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28.039 | 0.324 | s |
| DEC7-TPM-GRID | ttft_s | prose | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 20.335 | 0.054 | s |
| DEC7-TPM-GRID | ttft_s | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 36.812 | 0.267 | s |
| DEC7-TPM-GRID | ttft_s | struct | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 28.38 | 0.66 | s |
| DEC7-TPM-GRID | ttft_s | struct | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 20.725 | 0.09 | s |
| DEC7-TPM-GRID | ttft_s | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 88.347 | 0.664 | s |
| DEC7-TPM-GRID | ttft_s | prose | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 73.754 | 0.155 | s |
| DEC7-TPM-GRID | ttft_s | prose | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 55.448 | 0.271 | s |
| DEC7-TPM-GRID | ttft_s | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 94.697 | 0.557 | s |
| DEC7-TPM-GRID | ttft_s | struct | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 74.269 | 0.144 | s |
| DEC7-TPM-GRID | ttft_s | struct | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 55.969 | 0.022 | s |
| DEC7-TPM-P2 | ttft_s | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 1.16 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 1.179 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.138 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.077 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 2.377 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 2.697 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 2.505 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.21 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 0.368 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 0.41 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.42 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.374 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 2.019 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 1.711 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.425 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.939 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 2.199 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 2.88 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.634 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.036 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 2.02 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 1.778 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 1.708 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 0.944 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 14.669 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 12.69 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 11.517 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 7.641 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 14.853 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 14.899 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 12.976 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | prose | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 9.437 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 15.08 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 13.546 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 13.188 | 0.0 | s |
| DEC7-TPM-P2 | ttft_s | struct | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 9.223 | 0.0 | s |
| DEC7-TTFT-PROBE | ttft_probe_baseline_median_s | ttft-probe | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 0.2598 |  | s |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | post-1M TTFT tail probe | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | -0.01 |  | s |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | post-1M TTFT tail probe | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | -0.05 |  | s |
| DEC7-TTFT-PROBE | ttft_probe_delay_median_s | ttft-probe | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | -0.03 |  | s |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | post-1M TTFT tail probe | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 5.5 |  | s |
| DEC7-TTFT-PROBE | ttft_probe_delay_s | post-1M TTFT tail probe | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 5.6 |  | s |
| — | ttft_1m_a_s | 1M TTFT, config A (0.6.2-dev + RadixArk NVFP4) | 1000000 | — | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | — | 88.237 |  | s |
| — | ttft_1m_c_s | 1M TTFT, config C (v0.7.1 + RadixArk NVFP4) | 1000000 | — | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | — | 69.22 |  | s |
| — | ttft_1m_d_s | 1M TTFT, config D (v0.7.1 + official pack) | 1000000 | — | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | — | 53.468 |  | s |
| — | ttft_tail_after_1m_s | post-1M-context TTFT tail on the NEXT request (v0.7.1, C/D) | 1000000 | — | per-config | basalt v0.7.1 @ 7f065b409ba3 | — | 5.55 |  | s |

The v0.7.1 post-1M TTFT tail (+5.5 s on the next short request) is OPEN and reproducible; 250K triggers nothing; no fix claim (CMP7-006). Probe rounds are replicate-level detail behind the published mechanism. Scope: every DEC7 TTFT-scope row renders here: grid/concurrency TTFT (build/pack provenance via the engine/quant columns), cache-contention TTFT, the A/C/D 1M chains, and the tail probes.

## Interpretation

- Cold prefill rate decays with depth (DEC5 single-int8 serve lines):
  ≈16.8–17.9k tok/s at 32,768 down to ≈11.54–11.56k at 1,000,000 (per-depth
  ranges in the ladder table above). The published 1M figures: 11.4–11.6k
  tok/s across the two reproduction directories: RC1-R05 serve lines
  11,556.6 tok/s on the exact 10⁶-token prompt; RC1-R21 11,483.7 tok/s on a
  996,223-token prompt (the distinction is recorded in that measurement
  row's limitations). Engine-reported 1M prefill ran 86.53–86.69 s; client
  wall-to-completion 87.324 s including ~0.6 s of decode; a third harness
  recorded 88.62 s (C8 splits the phrasing by harness).
- Dual prefill wins at depth: dual-peer runs **1.5–1.82× single at ≥250K**
  (250K: 8.660 vs 14.664 s; 500K: 19.218 vs 33.519 s; 1M: 48.327 vs
  87.744 s; serve-line rates 20,860–20,938 vs 11,536–11,556 tok/s = 1.81×).
  The range spans recorded dual layouts (17.1k tok/s for the 0.60/0.40
  worker-sweep config to 20.9k for the 1;1 cache/final-scaling config at 1M
  ; C9); it is not one dual layout. At 32K parity; dual 32K carries a
  first-request warm-up artifact. Full treatment:
  [category 04](04-single-vs-dual-gpu.md).
- The DEC7 1M TTFT chain: **A 88.237 s → C 69.22 s → D 53.468 s** (−39%
  combined, CMP7-002): engine-era gain (A→C) plus pack gain (C→D). The
  chain is baseline-conditional: A is 0.6.2-DEV (+618 commits over tagged
  v0.6.2; CMP7-013). DEC8 q4opt recorded 1M TTFT 70.2 → 42.6 s for
  candidate C (campaign-record scope).
- Cache discipline at 1M (DEC5): cold 87.744 s (0.000% reuse) vs warm
  0.226 s (99.919% reuse) = ≈388× TTFT reduction (C6 corrected the study's
  early ≈390×); the warm 0.226 s is engine processing of the ~813 fresh
  tokens after the prefix hit, not a prefill of 1M tokens (C11). The
  cache-ladder table is in
  [category 05](05-context-length-scaling.md).
- Recovered probe rounds complete the v0.7.1 post-1M TTFT-tail record: a
  1M-context request leaves a +5.5 s TTFT tail on the *next* short request
  (recorded probe median +5.55 s; per-round values +5.5/+5.6 s; 250K
  triggers nothing: −0.01/−0.05 s; baseline 0.2598 s median). The anomaly
  is open and reproducible; no fix claim exists (CMP7-006;
  [findings.md](../findings.md)).

## Limitations

- 1M-context inputs are synthetic fixtures (opaque token-ID fixtures;
  generated filler records). Natural-text prefill behavior (KV locality,
  attention-sparsity effects on real corpora) is untested (limitations
  §2.15).
- The 996,223-vs-exact-10⁶ prompt distinction must accompany any 1M
  prefill figure: RC1-R21's reproduction used a 996,223-token prompt;
  RC1-R05 used the exact 10⁶ fixture. Do not merge the two prompt
  identities.
- Warm-path "t/s over total prompt" is a cache artifact, never throughput
  (methodology §1); the 4.9k–5.5k recorded bounds are definition-dependent.
- Dual 32K-cold lacked the harness calibration warm-up: first-request
  effects contaminate dual-int8 32K numbers (limitations §2.10).
- DEC7-B omitted 500K/1M cells by design and carried the v0.7.0 tail-loss
  defect; B results above 2K prompts are unsuitable for useful-work
  comparisons (CMP7-005).
- The TTFT chain is baseline-conditional (CMP7-013); DEC7/DEC8 letters are
  campaign-local and never spliced (C26).
- The post-1M TTFT tail is an open anomaly with no fix claim (CMP7-006);
  DEC8 mechanism probing (e-mix ladders) is retained, not published.
- DEC8 1M TTFT figures are campaign-record scope (candidate C), not 3-rep
  grid cells; DEC8 1M probes are n=1 (variance-flagged).
- pp16384 first-run warm-up penalty inflates variance in early tables
  (±1900 sd per methodology §2; ±1912 per limitations §2.8); mean±sd there
  covers only 2 passes.

## Evidence

- Evidence records: RC1-R05/R17/R18/R21 (DEC5 prefill + cache),
  CMP7-001…016 (DEC7: TTFT chain CMP7-002; tail CMP7-006), NGC-001…026
  (DEC8), plus recovery records (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).
- Historical references (pre-basalt eras, separate table):
  [`../data/historical-references.csv`](../data/historical-references.csv)
  The DEC1 warm-cache references (100k–560k tok/s) are a different
  campaign and metric family (cache-hit latency, not throughput); NInfer-
  era rows are attributed references, not controlled comparisons; the
  December 1 record's engine/model attribution is unresolved (C34).

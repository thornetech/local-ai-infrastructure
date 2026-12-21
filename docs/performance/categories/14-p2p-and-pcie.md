# 14. P2P and PCIe experiments

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

What does this platform's non-stock PCIe peer-to-peer support buy at
the connectivity layer, the microbenchmark layer, and the application
layer? The three layers are reported separately, because a
microbenchmark win does not automatically become an end-to-end win.

## Configuration

- **Platform:** 2× NVIDIA RTX 5090 (32,607 MiB recorded capacity each;
  GPU0 MSI board, VBIOS 98.02.2E.40.A0; GPU1 PNY board, VBIOS
  98.02.2E.40.0D); **PCIe Gen4 x16 negotiated per GPU; no NVLink**;
  GPU0↔GPU1 on the same NUMA node via PCIe host bridges. This is a Gen4
  x16 platform: **no PCIe Gen5 measurement exists here** (platform
  ceiling). Full detail:
  [hardware-and-software.md](../hardware-and-software.md).
- **Non-stock P2P support.** The platform runs patched/enabled PCIe P2P
  between the two cards; results may differ on an unmodified
  installation. Provenance (credited to upstream): the campaign-era
  driver (620.70.06; DEC4/DEC5/DEC7/DEC8 all post-date the 2026-12-04
  migration) is the upstream QuixiAI/open-gpu-kernel-modules fork: Eric
  Hartford's fork of the NVIDIA open GPU kernel modules, derived from
  the tinygrad P2P work, source commit
  `40b9ec2a177433fa9c22c9c96295ef177661caed`. The retained compiled
  `nvidia.ko` and the installed `nvidia.ko` are SHA-256-identical, so
  installed-module provenance is strongly established (the full module
  hash is retained in the private provenance record, not published
  here). The historical 615.71.09 driver (DEC1/Nov-30 era) came from a
  separate `EKI-INDRADI/open-gpu-kernel-module-ai-patch` checkout with
  local CXL compatibility changes; do not attribute the QuixiAI
  620.70.06 driver to campaigns that predate its installation. The
  kernel module is third-party work credited to upstream; this
  repository covers deployment, configuration, benchmarking, and
  operations.
- **Platform-level vs engine-level:** platform-level GPU P2P was enabled
  consistently throughout benchmarking (owner-confirmed) and is
  independently confirmed present now by system inspection
  (`nvidia-smi topo -p2p r`/`w`: GPU0→GPU1 OK, GPU1→GPU0 OK);
  per-campaign driver-level enablement was not separately recorded in
  artifacts. Engine-level transport experiments enabled/disabled
  particular data paths per arm (the DEC4 A/B's host-staged / mapped-host
  arms explicitly did not use P2P): an engine-configuration choice, not
  a change in platform P2P availability.
- **Platform disclosures:** GPU0 MSI / GPU1 PNY boards both run
  non-stock owner-configured GPU tuning (LACT VRAM overclock + custom
  fan curves; current memory-clock readings are inspection spot
  readings, not sustained benchmark clocks; exact offsets and historical
  per-campaign applicability under separate investigation; no
  stock-performance claim). All Qwen4/FlashNext campaigns used basalt
  (owner-confirmed; build stamps retained); the December 1 historical
  record attribution remains unresolved (C34). Full detail, including
  the three provenance classes:
  [hardware-and-software.md](../hardware-and-software.md).

## Methodology

Three layers are kept distinct and never collapsed: (1) **platform
connectivity**: PCIe Gen4 x16 per GPU, no NVLink, same NUMA via host
bridges; (2) **enabled P2P**: direct GPU-to-GPU PCIe transfers,
verified at microbenchmark level; (3) **engine-level utilization**: what
the engine actually did with peer paths in a real decode. Transport mode
was asserted per run from engine logs (`host-staged` vs `direct-pitched`);
greedy identity was checked by SHA256 of 400-token outputs across arms;
peer-transport stress ran up to 5000 windows with bitwise parity checks
and per-window cudaEvent timing. The DEC4 A/B used an env-gated
**experimental build with no build stamp** (`de2c27d1`): identical-
checkout attribution is inference, and the A/B is not a stock-vs-patched
comparison: it toggled engine-level P2P data paths **on a patched
platform**. **No stock-versus-patched comparison is claimed** (no
retained local stock-vs-patched measurement exists), and **upstream
benchmark results are not incorporated** into the empirical dataset.

## Results

### Three-layer verdict card

**Three-layer P2P verdict card (connectivity / enabled / engine)**
| campaign | experiment | metric | value | unit |
|---|---:|---:|---:|---:|
| DEC4-FLASHNEXT |  | decode_delta_p2p_ab | 1 | % |
| DEC4-FLASHNEXT |  | pcie_h2d_bandwidth | 27.3–28.4 | GB/s |
| DEC4-FLASHNEXT |  | peer_copy_bandwidth | 24.8–25.1 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_copy_gbps | 27.6 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_copy_gbps | 20.5 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_copy_gbps | 5.5 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_copy_gbps | 14.5 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_copy_gbps | 9.5 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_copy_gbps | 25.7 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_copy_gbps | 0.0 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_median_us | 34.1 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_median_us | 48.9 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_median_us | 28.3 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_median_us | 37.0 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_median_us | 31.3 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_median_us | 69.7 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_median_us | 0.0 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_p90_us | 93.8 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_p90_us | 52.1 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_p90_us | 30.4 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_p90_us | 41.6 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_p90_us | 35.7 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_p90_us | 86.5 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_during_copy_p90_us | 0.0 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_peer_rung_roundtrip_median_us | 22.9 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_peer_rung_roundtrip_min_us | 20.9 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_rings_during_copy | 560 | count |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_rings_during_copy | 719 | count |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_rings_during_copy | 1327 | count |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_rings_during_copy | 972 | count |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_rings_during_copy | 1080 | count |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_rings_during_copy | 1212 | count |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_rings_during_copy | 0 | count |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_compute_us | 6.0 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_compute_us | 6.0 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_compute_us | 6.6 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_compute_us | 6.5 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_compute_us | 9.1 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_compute_us | 9.1 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 24.8 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 24.8 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 24.8 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 24.8 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 24.9 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 25.0 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 25.0 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 24.9 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 25.0 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 25.0 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 25.1 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_gbps | 25.1 | GB/s |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 111.4 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 111.4 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 111.4 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 111.4 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 221.8 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 221.6 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 221.3 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 221.6 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 442.2 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 441.6 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 441.1 | us |
| DEC4-FLASHNEXT | DEC4-KERNEL-PARITY | kernel_staged_copy_us | 441.4 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 51.381 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 24.282 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 23.969 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 77.896 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 38.893 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 40.081 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 112.266 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 60.153 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 60.543 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 140.738 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 74.019 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 73.796 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 166.842 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 87.200 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 87.299 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 194.364 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 100.235 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 100.646 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 230.228 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 114.901 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 120.932 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 265.140 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 128.636 | us |
| DEC4-FLASHNEXT | DEC4-P2P-HEAD-MICRO | head_transport_graph_us | 134.414 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3476.989–3483.908 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3493.566–3500.748 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 1417.507–1418.150 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 1406.611–1407.484 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 1981.882–1986.406 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 2004.160–2011.475 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 2555.308–2561.953 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 2554.676–2561.480 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3128.422–3139.586 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3147.633–3158.890 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3707.173–3723.419 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3737.041–3753.332 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 4328.093–4339.493 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 4254.626–4267.184 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 4930.970–4932.355 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 4980.834–4983.963 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 5523.597–5526.673 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 5896.911–5900.081 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3447.264–3454.624 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3416.832–3438.432 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1415.680–1416.608 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1411.936–1414.080 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1990.624–1997.920 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1989.408–1994.464 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 2547.648–2557.792 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 2567.040–2576.128 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3120.704–3124.352 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3128.992–3137.344 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3681.312–3696.384 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3767.008–3773.120 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 4332.064–4345.952 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 4243.264–4252.448 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 4925.248–4927.104 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 4892.480–4910.880 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 5469.184–5493.824 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 5507.808–5511.904 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5361.824–5364.608 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5310.208–5313.344 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 1532.512–1533.440 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 1540.832–1543.040 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2140.736–2147.840 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2178.816–2184.096 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2780.896–2789.280 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2745.856–2755.328 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 3445.056–3446.752 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 3451.424–3452.640 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 4105.824–4119.552 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 4065.088–4071.200 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 4737.792–4748.992 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 4651.968–4681.568 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5478.432–5497.824 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5489.376–5507.936 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 6160.064–6165.632 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 6081.120–6092.320 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 2839 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 919 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 342 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 98 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 341 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 133 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 355 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 112 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 351 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 115 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 372 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 124 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 344 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 117 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 366 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 110 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 368 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_windows_n | 110 | count |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3501.012–3606.018 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3514.759–3617.123 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 1319.198–1333.410 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 1312.056–1325.234 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 1893.151–1931.444 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 1903.293–1942.308 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 2498.181–2557.078 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 2496.248–2554.452 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3109.522–3195.307 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3108.069–3192.709 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3727.764–3842.350 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 3749.914–3862.695 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 4411.399–4557.562 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 4360.203–4503.445 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 5081.341–5255.691 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 5109.737–5284.230 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 5707.405–5904.301 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_mean_us | 6128.474–6323.034 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3469.792–3566.176 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3377.920–3471.232 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1318.240–1330.784 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1311.488–1323.808 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1894.080–1935.360 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 1900.352–1939.072 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 2503.936–2562.784 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 2509.536–2568.896 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3103.232–3193.600 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3106.400–3192.608 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3718.528–3837.280 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 3779.136–3897.888 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 4410.912–4556.448 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 4351.840–4500.352 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 5086.720–5257.888 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 5105.312–5283.744 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 5698.688–5897.504 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_median_us | 5707.392–5887.776 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5519.136–5713.088 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5482.016–5680.704 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 1397.344–1414.912 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 1403.520–1419.040 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2007.392–2045.248 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2022.112–2069.248 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2663.072–2723.392 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 2648.736–2707.168 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 3322.208–3414.784 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 3313.152–3406.688 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 3992.448–4117.376 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 3955.424–4079.360 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 4716.032–4875.008 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 4614.880–4772.704 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5436.832–5623.744 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 5447.328–5665.664 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 6129.472–6344.192 | us |
| DEC4-FLASHNEXT | DEC4-PEER-TIMING | peer_timing_p90_us | 6166.304–6362.752 | us |
| DEC5-QWEN4 |  | expert_reads_over_pcie_pct | 12.6–74.7 | % |

Peer staged-copy 24.8–25.1 GB/s (microbenchmark); head-transport ~2× faster peer copy (T=1 23.969 vs 51.381 µs; T=8 134.414 vs 265.140; parity PASS; greedy identity SHA256-identical); engine-level zero end-to-end gain (~1% noise). No P2P inference-speedup claim exists. Non-stock: upstream third-party patch (credited); installed-module provenance SHA-256-verified against the retained compiled module (documented in hardware-and-software.md).

The verdict reads down the layers: connectivity present (Gen4 x16, no
NVLink); P2P enabled and microbenchmark-verified; engine utilization
showed zero end-to-end decode gain, so no deployment claim depends on
P2P and no P2P inference-speedup claim exists.

### Head-transport A/B and timing distributions

**Head-transport A/B and timing distributions**
_The published transport verdict (direct-vram wins only T=1–2; mapped-host wins T≥5 and aggregate wall) is in negative-results.md §2; the timing tables add retained per-cell context, not new claims._

µs distributions (mean/median/p90) per T=0..8 × early/late × 2 transports × 2 reps are retained campaign detail (not part of the published measurement set; e.g. host early T=0 mean 3476.989 µs, p90 5361.824). The experimental engine had no build stamp (de2c27d1 unstamped).

The A/B microbenchmark showed ~2× at every T with parity and greedy-
identity PASS, but the end-to-end decode delta was ~1%: the head
hand-off is off the 400-token cold-decode critical path.

### Peer stress results

**Peer-transport stress (bitwise parity, no-hang)**
_The raw per-window µs rows are not part of the published measurement set (a documented recovery-scope boundary, not a data gap): the published stress summary (no hang, 0 aborted, bitwise parity held on both transports) is negative-results.md §2; the duplicate-directory fact is §7 item 11. This table carries no rows by design._

Peer-transport stress evidence: no hang, 0 aborted, bitwise equal (mapped-host vs direct-vram) across the recorded window modes; the duplicate-dir fact is published (negative-results.md §7 item 11). Correctness evidence beyond the published summary.

Retained stress detail beyond the published summary: 500/2000-window
runs and kernel-level combine/route µs detail (combine T=1 14.50 µs/
launch; route+grouped T=1 14.02 µs).

### PCIe probes and expert reads over PCIe

**PCIe probes and expert-reads-over-PCIe**
| metric | value | unit | campaign | workload |
|---|---:|---:|---:|---:|
| expert_reads_over_pcie_pct | 12.6–74.7 | % | DEC5-QWEN4 | decode expert-read placement across dual/peer runs |
| pcie_h2d_bandwidth | 27.3–28.4 | GB/s | DEC4-FLASHNEXT | PCIe host-to-device (engine probe, pcie_frac 0.55) |

PCIe probe 27.3–28.4 GB/s; Gen4 x16 negotiated; no NVLink; no Gen5 data (platform ceiling Gen4 x16). Expert-reads-over-PCIe 12.6–74.7% overall (C7 corrected). H100 APM logs excluded (wrong host).

Chart: [pcie-expert-reads.svg](../charts/pcie-expert-reads.svg)
(share of decode-time expert reads crossing PCIe, by run family). The
expert-read range is the measured mechanism behind the dual-GPU decode
cost in [category 04](04-single-vs-dual-gpu.md).

## Interpretation

- The three-layer record shows a ~2× faster peer copy at the
  microbenchmark producing zero end-to-end gain: the path it
  accelerated is not on the critical path of the measured workload.
  Microbenchmark capability, engine utilization, and application
  performance are three distinct measurements.
- Expert reads over PCIe are the real measured cost of expert placement
  on this Gen4 x16, no-NVLink platform, and they are a placement-policy
  consequence, not a P2P dependency: later campaigns' dual-GPU work used
  engine-side expert placement over PCIe and is not P2P-dependent.
- The P2P experiments ran on a patched, non-stock platform with an
  unstamped experimental build; the results constrain what *this*
  platform's P2P support buys, and nothing more. No claim transfers to
  stock installations, and no upstream project's benchmark results are
  mixed in.
- The zero-end-to-end-gain result is itself a preserved negative result
  ([category 15](15-negative-inconclusive.md)): microbenchmark wins do
  not automatically become end-to-end wins.

## Limitations

- The DEC4 A/B experimental engine had **no build stamp** (`de2c27d1`);
  identical-checkout attribution is inference.
- No stock-versus-patched comparison exists; the A/B toggled engine-level
  paths on a patched platform. Upstream benchmark results are not
  incorporated.
- Per-campaign driver-level P2P enablement was not separately recorded in
  artifacts; platform-level enablement throughout benchmarking is
  owner-confirmed and currently system-verified: the three provenance
  classes (current inspection / owner-confirmed history / campaign-retained
  configuration) are not collapsed.
- H100 APM logs are excluded from this evidence base (wrong host: a
  different machine's cuda-samples output, provenance unknown).
- No PCIe Gen5 data exists (platform ceiling Gen4 x16); a Gen5 comparison
  would require different hardware.
- GPU1 VRAM bandwidth has no systematic characterization (failed probe
  read in 10 of 12 runs; working reads 1590/1592 GB/s in spec run-4/5 —
  C40; documented gap).
- The expert-read range spans recorded dual/peer configurations with
  different expert-cache layouts; the 1M peer prompt-split win exists in
  exactly one recorded layout (int8 expert-cache 2048+8192).
- The head-transport identity/stress results are single-campaign (DEC4)
  measurements on an engine era that did not carry forward.

## Evidence

- Evidence records: RC1-S05 (peer staged-copy bandwidth), RC1-R36 (P2P
  head-transport A/B), RC1-R10 (expert reads, C7-corrected range), plus
  recovery records (peer stress, timing distributions, kernel-level
  detail) in
  [`../data/evidence-index.csv`](../data/evidence-index.csv).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/chart-data/`](../data/chart-data/) (pcie-expert-reads
  series).
- Provenance and credit: [hardware-and-software.md](../hardware-and-software.md)
  (patched/enabled P2P section); methodology:
  [methodology.md](../methodology.md) §5; the zero-gain null:
  [negative-results.md](../negative-results.md) §2; C7:
  [corrections.md](../corrections.md).
- Interactive view: [benchmark explorer](../explorer/index.html).
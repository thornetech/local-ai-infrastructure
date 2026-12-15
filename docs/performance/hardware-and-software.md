# Hardware and software provenance

Campaign-era provenance for the benchmark research track: which engine,
model, pack, driver, and launch configuration produced which numbers, and
where the era boundaries fall. The platform itself (worked example,
capacity-planning math, measured bandwidths) is documented in
[`../hardware-reference.md`](../hardware-reference.md); this document does
not repeat it — it binds each campaign to its software environment.

## Reference platform summary

AMD Threadripper PRO 5955WX (16 cores / 32 threads, Zen 3, no AVX-512 —
the engine warned "expert kernels run on AVX-2" in every run); Supermicro
M12SWA-TF; 128 GB DDR4 ECC, quad-channel (4 × 32 GB DIMMs — owner-confirmed);
2× NVIDIA RTX 5090 (32,607 MiB recorded capacity each); PCIe Gen4 x16
negotiated per GPU; **no NVLink** (GPU0↔GPU1 = same NUMA node via PCIe host
bridges); **patched/enabled PCIe peer-to-peer between the two cards
(owner-confirmed; non-stock)**; dedicated NVMe model storage; 600 W
per-card power cap (configured limit, not measured consumption).

Two cards at 32 GiB are **two independent 32 GiB budgets**. They are not a
unified 64 GiB pool; using both for one model requires explicit engine-side
splitting with the measured PCIe costs in case study 1.

### Patched / enabled PCIe peer-to-peer (owner-confirmed; non-stock)

The platform runs patched/enabled PCIe P2P support between the two RTX 5090
cards; results may differ on an unmodified installation. Keep three layers
distinct: (1) platform connectivity — PCIe Gen4 x16 per GPU, no NVLink, both
cards on the same NUMA node via PCIe host bridges; (2) enabled P2P — direct
GPU-to-GPU PCIe transfers, verified at microbenchmark level (peer staged-copy
bandwidth RC1-S05; pitched P2P head-transport A/B RC1-R36: ~2× faster peer
copy, T=1 23.969 vs 51.381 µs and T=8 134.414 vs 265.140 µs, parity PASS,
greedy identity SHA256-identical); (3) engine-level utilization — the DEC4 A/B
showed **zero end-to-end decode gain** (~1% noise), so **no P2P inference
speedup claim exists** and no deployment claim depends on P2P. P2P was
exercised in DEC4 micro-measurements via an env-gated experimental build
(host-staged vs direct-pitched arms; controlled mapped-host vs direct-vram
peer-transport stress with bitwise parity); the host-staged / mapped-host arms
explicitly did not use P2P. Later campaigns' dual-GPU work used engine-side
expert placement over PCIe and is not P2P-dependent; per-campaign driver-P2P
enablement beyond DEC4 is not documented in the retained artifacts (recorded
driver 620.70.06; the patch provenance is owner-reported and is not
independently documented in the retained artifacts).

## Campaign-to-environment map

| Campaign | Dates | Engine | Model / pack | Drafter | Topologies exercised |
|---|---|---|---|---|---|
| DEC1-HISTORICAL | 2026-12-01 | basalt (service era; **attribution inferred** — logs have no headers) | Qwen3.8 Flash Next (attribution inferred; ~68.4 GiB-class pack, no sha256 recorded) | n/a (serving logs) | dual peer (per service snapshot) |
| DEC4-FLASHNEXT | 2026-12-04 | basalt 0.6.0, stamp `dc1b6cf34d` (binary sha `e1abbb58…`); experimental build `de2c27d1…` (NO stamp) | `Qwen3.8-FN-NVFP4-DQ6_K.basalt` (arch `qwen4exp`, 48 layers, 24,576 experts, 68.4 GiB load; no sha256 recorded) | internal MTP; suffix drafts in sweeps | dual peer (`--peer-exclusive`); expert split GPU0 9512 + GPU1 11727 + RAM |
| DEC5-QWEN4 | 2026-12-05 | basalt 0.6.2, HEAD `0b31983148e9fa6ace6f8c057ea33d54fa1a871b` (build stamp in every bench footer; binaries built 2026-12-05, Release, CUDA arch sm_120, GCC 15.2.0, CUDA 13.4) | Qwen4-35B-A3B packs (below) | DFlash2 (external 395M draft); built-in MTP for control arms | single GPU 0; dual peer (gpu-share 1;1 and 0.60/0.40 variants); dual layer-split (K=19 and layers 20–39); two independent instances (one per GPU) |
| DEC7-ENGINE-PACK | 2026-12-07 | basalt 0.6.2-dev @ `0b31983148e9` (config A), v0.7.0 @ `bf55f01d0fca` (B), v0.7.1 @ `7f065b409ba3` (C, D; production engine) | A/B/C: RadixArk NVFP4 (`d8766aa8`); D: official engine-author pack (`82d6bdee`, rev `8d5b2768`, FP8 HC / int8 dense / IQ4_NL n-gram, 34.38 GB) | DFlash2 spec-8 | single-GPU lanes (2 slots; A8/C8/D8 at 8 slots); dual retest **skipped** |
| DEC8-NEXTGEN | 2026-12-08→13 | basalt v0.7.1 @ `7f065b409ba3` (exe `c593da0b`, production pin), v0.7.2 (tag `a8e988c6` → commit `c696074a`, exe `5b377d79`; FC1), v0.7.3 (commit `fc721dec`, exe `99518569`; FC2/q4opt) | RadixArk NVFP4 (`d8766aa8`); official NVFP4 (`09bc931b`, rev `4fb875b2`); official MXFP8 (`70435cde`, rev `57f0a3b6`, single-GPU-only by design); FlashNext `Qwen3.8-FN-NVFP4-DQ6_K` (`177f9b70`); updated RadixArk conversion (`f4730222`) | DFlash2 spec-8 / MTP; speculative width sweeps | single + FlashNext dual (0.7.3 era) |

DEC7/DEC8 rows are integrated from the campaign reports; their per-figure
comparison contexts are labeled in the case studies and in
[`data/evidence-index.csv`](data/evidence-index.csv) (CMP7-nnn / NGC-nnn).

### Campaign-record vocabulary

- **DEC labels** (DEC1, DEC4, DEC5, DEC7, DEC8): December-date campaign
  identifiers. The numbering is not contiguous — days without a preserved
  campaign simply have no row.
- **RC1**: the study's release-candidate-1 designation (see
  [`bench/README.md`](../../bench/README.md)).
- **q4opt**: the DEC8 Qwen4 engine/pack optimization stream (campaign
  label).
- **FC1 / FC2**: DEC8 focused-comparison window identifiers — FC1 = the
  NVFP4-vs-MXFP8 arms (v0.7.2 era), FC2 = the FlashNext single/dual arms
  (v0.7.3 era). The acronyms themselves are not expanded in public
  sources.
- **W1 / W2 / W3**: DEC8 measurement-window labels — W1 = baseline
  measurement windows, W2 = the 900 s candidate-stream windows, W3 = the
  production-finalization windows.
- **"owner" in campaign records**: the platform/repository owner. Owner
  directives (window lengths, metric corrections, acceptance gates) are
  recorded as decision provenance, not reviewer commentary.
- **Inline references** like "18 §7" or "21 sections 1/8": the source
  study's campaign documents, which do not ship here; the convention is
  explained in [`README.md`](README.md) ("How to inspect the
  evidence").
- **Phase-1**: the DEC8 production-gate stream stage (2026-12-13) that
  produced candidate C's tool-reliability record (NGC-009/010); a
  campaign-internal stream label, not a repository phase.
- **E-phase**: the DEC8 coexistence test phase (full-load soak +
  concurrency); deferred at a guard WARN (defer-not-abandon), so the
  128 GiB insufficiency verdict rests on partial-load measurement
  (decision record 006).
- **hold-band / HOLD**: the gate decision band between the tool-class
  floor (0.926) and the pass threshold (0.95); a tool-class score inside
  the band records a HOLD disposition, below the floor a decisive FAIL
  (0.833 < 0.926 → decisive FAIL, not HOLD).
- **a-ladder**: the DEC7 W1 a-arm decode ladder sweep (excluded from
  headline comparisons; corrections C25).
- **B-stream**: the FC1 MXFP8 arm stream (15.6-min window; unequal to the
  NVFP4 arm's 45.7 min by owner directive).
- **C-replica**: a campaign-local label for the config-C reproduction run
  inside the DEC8 q4opt W2 window; its GPU-placement bug aborted the
  window (no data produced; diagnosed, corrected, regression-guarded —
  negative-results §10.8, evidence NGC-019).

**Official-pack revision trap (DEC7 vs DEC8).** Both campaigns use the
engine-author's public Qwen4 pack at **different upstream revisions**:
DEC7 config D = rev `8d5b2768`, sha256 `82d6bdee`, 34,384,266,513 B;
DEC8 q4opt config C = rev `4fb875b2`, sha256 `09bc931b`, same byte size.
Same repository, different snapshot — the hashes are never merged, and
the two "official pack" references are not the same artifact.

## Host software (campaign era)

- OS: Ubuntu 26.04.1; kernel 7.0.0-44-generic (`amd_iommu=on iommu=pt`).
- NVIDIA driver: **620.70.06** (open kernel module, built 2026-12-04
  06:52:55 UTC; 615.71.09 packages removed 06:58 UTC same day). **All
  recorded benchmark runs post-date this migration**; DEC1 historical runs
  have unrecorded driver state (Nov-30 snapshot: 615.71.09). Migration
  rationale undocumented.
- CUDA: driver API 13.5 / runtime 13.4 (engine-reported); toolkit
  cuda-13.4 present.
- Storage: benchmark root on local NVMe ext4 (916 G), `noatime`.

## Model packs and provenance (DEC5)

| Pack | Identifier / hash | Notes |
|---|---|---|
| Calibrated ("RadixArk") | `Qwen4-35B-A3B-RadixArk-NVFP4.basalt`, 46,176,597,942 B, sha256 `d8766aa8…` | Recorded at conversion; audit recomputation MATCH. [NVIDIA Model Optimizer](https://github.com/NVIDIA/Model-Optimizer) 0.48.0 calibrated expert scales (512 packed samples @ 2048 seq, `local_hessian`, layerwise QDQ); runtime load 19.4 GiB. |
| DQ8 | `…-DQ8.basalt`, 46,516,336,441 B, sha256 `48994d84…` | Audit recomputation MATCH. Dense projections Q8_0 instead of Q6_K (+324 MiB); runtime load 19.7 GiB; converter unit tests 26/26. |
| "Standard" | `Qwen4-35B-A3B-NVFP4.basalt`, 46,176,601,478 B, sha256 `40f7b2c0…` | **NO conversion record or hash existed at conversion time**; audit pinned it by recomputation only — provenance GAP (hash pins file identity, not route). |
| DFlash2 draft | `RadixArk/Qwen4-35B-A3B-Dflash2` | `DFlash2DraftModel`, 5 layers, hidden 2048, block_size 8, target layers [19,23,27,31,35], 395,158,784 params (upstream README), 753.7 MB safetensors; **no sha256 recorded for the checkpoint**; upstream acceptance tables were measured on different hardware (GB300/SGLang) — not this machine. |
| MTP drafter | built-in 1-layer, from the pack | "draft layer loaded, 571 MiB of VRAM (experts 216, dense 42)" on Qwen4. |

Model architecture (`qwen4_moe`): 40 layers; `full_attention_interval=4`
→ 10 full-attention layers (16 q heads, 2 KV heads, head_dim 256) + 30 GDN
linear-attention layers (constant per-sequence state); 256 experts, top-8;
built-in MTP drafter; `context_length` 1,048,576.

Terminology (used consistently in this repository):

- **NVFP4** = expert-weight format (4-bit float, group-16 scales).
- **DQ6 / DQ8** = study naming for **dense-projection** precision (Q6_K vs
  Q8_0); experts stay NVFP4 in both.
- **Calibrated** = ModelOpt-calibrated expert scales (the RadixArk pack).
- **Standard** = the unrecorded-provenance pack; do not assume it equals
  any specific conversion route.
- **KV precision** = engine `--kv int8|fp16` (source checkpoint KV is
  unquantized; the engine quantizes at runtime). KV precision was **never
  explicitly logged** in any run; int8/fp16 identity rests on directory
  names + kv-slot byte signatures.
- **MXFP8** = a different expert format evaluated in DEC8; see case study 4
  for the rejection evidence with per-figure comparison contexts.

## Vendor quality table (attribution required)

The engine documentation carries a vendor KLD table (BF16-route pack KLD
0.0230±0.0028, top-1 95.19±0.29%; RadixArk calibrated KLD 0.0196±0.0022,
top-1 95.69±0.28%; 28 conversations, 12,383 rows, teacher-forced, RTX
5090, `--kv fp16`). This is an **engine-author measurement, not this
study's**; cite it separately, attributed to the engine docs, never mixed
with study measurements.

## Launch configurations

Recorded ([RECORDED]) vs reconstructed ([RECONSTRUCTED]) labeling follows
the source study's convention.

Standard server args (recorded, DEC5 serving era):

```
--kv int8 --max-context 1048576 --max-running {1,2} --pool-workers 15
--ple-io ram --ram-reserve-mib 4096 --spec 8 --drafter dflash2
--vision dynamic
```

- Validation runs add `--python <venv>`; cache runs add `--prompt-cache 6
  --prompt-cache-every 16384`. Exact per-experiment argv for the cache and
  final-validation experiments is recorded in their `command.json` files /
  published driver script (see the source study's REPRODUCING §2 for the
  verbatim recorded commands, carried in
  [`../reproducing.md`](../reproducing.md)).
- Dual variants: `--gpu 0,1 --gpu-mode peer --gpu-share {1,1 | 3,2}`
  `--expert-cache 2048`; layer-split: K=19 (CUDA0 layers 0–18 / CUDA1
  19–39) or layers 20–39 on GPU1, with MTP.
- DEC4 sweeps: peer mode, `--peer-exclusive`, `--kv int8`, `--max-context
  262144`, `--resident-experts`, `--ram-reserve-mib 4096`, `--ple-io ram`,
  `--conversation-cache-mib 4096`, `--vision`, `--grammar on`, worker
  counts, affinity masks, env gates. **The suffix and mtp-window sweeps
  recorded flags only as directory names** — exact flag values are
  inference from naming, and are labeled as such wherever used.
- Most DEC5 directories recorded **no launch args**; configs are
  reconstructable from engine-log lines only. Flags NOT recoverable from
  artifacts (disclose if you re-run): exact fixture file selection per
  test, prompt-cache settings (pre-cache experiments), CPU pinning/governor
  state, whether `--mmap-experts` was explicit or default.

Standing engine warnings in every run: no-AVX-512→AVX-2 expert kernels;
"PLE table lock incomplete (mlock failed — raise ulimit -l)" (the
environment was never fully configured for locked memory — consistent
across runs, so comparisons stand, but it deviates from intended config);
"prefill gemm: … a chunk's bits may depend on its width"; dual configs:
"device-planned MoE tail is off: an expert format the kernels do not
cover" (the placement-policy confound behind case study 1's caveats).

## Topology vocabulary (do not conflate)

| Term | Meaning here | Measured? |
|---|---|---|
| Independent serving lanes | One full-model server per GPU; no cross-GPU data movement; capacity through isolation | Yes — F4 / 1.93× aggregate (short-output scope) |
| Expert placement (peer / gpu-share) | One server; experts distributed across both GPUs by engine policy; decode expert reads cross PCIe for the remote share | Yes — case study 1 |
| Model splitting (layer-split) | One server; transformer layers partitioned across GPUs; activations cross PCIe per layer boundary | Yes — RC1-R11/R16 (decode worse than single-MTP) |
| Tensor parallelism | Per-layer weight-matrix parallelism with all-reduce communication | **No measurements exist** — evaluated and rejected as a design option with zero local data ([decision record 002](../decision-records/002-expert-split-not-tensor-parallel.md)); never presented as tested |

## Evaluation software (DEC5 accuracy track)

- Eval harness: per-task API client (`run_eval.py`), orchestrators
  (`eval_precision.py`, `eval_flash_next.py`), suite generator (advanced
  suite generator survives only in shell history), three grader versions
  with hashes and a documented reconciliation.
- Request params: temperature 0, seed 20261205, max_tokens 4096,
  non-stream, `reasoning_effort ∈ {off, high}`.
- Code sandbox: Docker `python:3-alpine` (`--pull never`), `--network
  none`, `--read-only`, `--cap-drop ALL`, no-new-privileges, uid 65534,
  128 MiB memory limit, 1 CPU, pids-limit 32, 30 s timeout, `python -I -B`.
- Scoring: strict-shape canonical JSON equality; `finish_reason != stop` →
  incorrect; float `isclose(rel_tol=1e-9, abs_tol=1e-12)`; `raises` tests
  match exception type; mutation check for the intervals task.

## Era boundaries (do not splice)

1. **Engine era**: DEC5 dual-GPU Qwen4 evidence is 0.6.2-era; the 0.7.x
   dual retest was skipped; 0.7.3-era dual figures exist only for the
   FlashNext model family (reported separately in case study 1).
2. **Campaign disjointness**: DEC4 vs DEC5 differ in model, engine build,
   drafter, and topology — no cross-campaign throughput comparison.
3. **Driver boundary**: DEC1 runs pre-date the 620.70.06 migration; driver
   state unrecorded.
4. **Model-file boundary (DEC5 02:04)**: runs ≤01:54 used the unhashed
   "standard" pack; runs ≥02:15 used the hashed RadixArk pack.
   Comparisons crossing this boundary compare different model files. The
   calibration study deliberately spans it (that IS the comparison).
5. **Context-limit boundary**: early dirs `--max-context 262144`;
   RadixArk-era dirs 1048576. KV slot accounting and expert-cache sizing
   differ accordingly.
6. **Drafter boundary**: plain/MTP (early) vs DFlash2 (all RadixArk-era
   serving configs).
7. **Monitoring boundary**: the campaign-era telemetry (gpu-monitor.csv:
   util/mem/temp/power at ~1 s) is the campaign-era telemetry source
   itself; it lacks clock/voltage fields, and the repository's current
   monitoring stack post-dates all campaigns and cannot retro-fill gaps.

## Licensing note

The basalt engine is third-party open-source code
([jesdga95/basalt](https://github.com/jesdga95/basalt), a fork of
[Strata](https://github.com/Niko1221/Strata)); this repository links
upstream and does not redistribute it. Checkpoint licenses per their
upstream cards. Model **weights are not redistributed** here — only hashes
and references. Evaluation scripts, chart code, dataset tables, and the
fixture runner in this repository are owner-authored work (see
[`../../README.md`](../../README.md) attribution and AI-assistance note).
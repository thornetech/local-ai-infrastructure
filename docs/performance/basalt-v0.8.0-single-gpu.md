# Basalt v0.8.0 Single-GPU Evaluation (Qwen4-35B-A3B)

**Campaign date:** 2026-12-18 (UTC)  
**Scope:** Single-GPU (`--gpu 1`, RTX 5090 32 GiB) on the reference workstation; GPU 0 remained isolated on production serving (`v0.7.1`) throughout the matrix and tuning runs (§1–3). The gate and re-conversion runs (§4–5) ran on the same single-GPU configuration. No multi-GPU testing was performed.

## Purpose

Measure the engine-only delta from **Basalt `v0.7.1`** (`7f065b409ba3`) to **Basalt `v0.8.0`** (`bb70ebecd4`) on identical hardware and flags, compare four Qwen4-35B-A3B `.basalt` packs across both **DFlash2** and **MTP** speculative drafters, and evaluate strictly lossless (`0%` accuracy loss) runtime tuning knobs. Sections 4–5 extend the campaign with the production reliability gates for the two NVFP4 packs on `v0.8.0` (§4) and a hypothesis test (§5): re-converting `RadixArk/Qwen4-35B-A3B-NVFP4` with the `v0.8.0` converter into the published pack's fast layout, to test whether layout — not weights — explains the official pack's speed advantage and the RadixArk pack's tool-calling reliability. Section 6 reports the follow-up isolation campaign for §5's open question: cross-pack section transplants of the re-converted pack's three differing sections, plus a second-checkout expert-code revision and an fp16 dense-scale form, each gated under the production reliability protocol.

## Provenance & Configuration

- **Hardware:** Single NVIDIA GeForce RTX 5090 (32,607 MiB VRAM, GPU 1, PNY VBIOS `98.02.2E.40.0D`, 600 W configured power limit, non-stock LACT tuning as documented in [`hardware-and-software.md`](hardware-and-software.md)).
- **Driver / CUDA:** NVIDIA open kernel module `620.70.06`, CUDA `13.4` (`sm_120`, Release build).
- **Engine flags (main 10-run matrix):**
  `basalt-bench --model <pack> -p 16384,32768,65536,131072 -t conv,struct,prose --seed 42 -- --gpu 1 --kv int8 --max-context 1048576 --pool-workers 15 --ple-io ram --ram-reserve-mib 4096 --spec 8 --drafter <dflash2|mtp>`
- **Telemetry:** 1-second `nvidia-smi` sampling on GPU 1 for power draw (W), VRAM used (MiB), and temperature (°C).
- **Machine-readable datasets:**
  - Main matrix: [`data/basalt-v0.8.0-single-gpu.json`](data/basalt-v0.8.0-single-gpu.json)
  - Lossless tuning sweep: [`data/basalt-v0.8.0-lossless-tuning.json`](data/basalt-v0.8.0-lossless-tuning.json)
  - Gates + re-conversion: [`data/basalt-v0.8.0-radixark-reconvert.json`](data/basalt-v0.8.0-radixark-reconvert.json)
  - 7-of-7 isolation campaign: [`data/basalt-v0.8.0-radixark-7of7.json`](data/basalt-v0.8.0-radixark-7of7.json)
  - Explorer records: [all v0.8.0-era measurements](https://thornetech.github.io/local-ai-infrastructure/explorer/#s=%7B%22f%22%3A%7B%22campaign%22%3A%5B%22V080-SINGLE-GPU%22%5D%7D%7D) · [engine-progression path](https://thornetech.github.io/local-ai-infrastructure/explorer/#s=%7B%22preset%22%3A%22engine-progression%22%7D) — the canonical dataset rows behind this report (filter/compare/download; era-disjointness applies to the DEC-era rows in the same dataset).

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

## 4. Reliability & Acceptance Gates on `v0.8.0` (GPU 1)

Both NVFP4 packs were scored through the campaign's production reliability gates while served single-GPU on GPU 1 with the production serving flags (`--kv int8 --max-context 1048576 --max-running 4 --pool-workers 15 --ple-io ram --ram-reserve-mib 4096 --spec 8 --drafter dflash2 --vision dynamic`):

| Gate | `radixark-nvfp4` | `official-nvfp4` (`09bc931b`) |
|---|---|---|
| Tool-probe suite (P1–P7, one run each) | **7/7** | 6/7 — **P3 fail** |
| 15-check acceptance suite | **14/14 functional** | **14/14 functional** |

- **P3 (parallel tool calls)** — the probe asks for two cities' weather and a comparison; second-round calls receive a fixed fallback response. `radixark-nvfp4` issued both lookups in one round and compared the returned data. `official-nvfp4` issued one call per round, so the real second-city result never entered the first-round context; its final comparison cited the second city's weather (15 °C, overcast) from that later fallback exchange instead (verdict fields: `comparison_uses_both=false`, `final_uses_data=false`). P1/P2/P4–P7 passed on both packs.
- **Acceptance suite** — every check passes on both packs except `3_identity_gpu`, which pins a pre-`v0.8.0` identity (engine SHA of the `v0.7.3`-era binary; official-pack SHA/path) and therefore fails by design on `v0.8.0` with either pack. It is an identity-pin check, not a functional one: functional judgment **14/14 on both packs**.
- **Reading** — the `official-nvfp4` pack's +69% prefill / +10–18% decode advantage (§2) comes with a measured tool-calling reliability regression on P3; per [decision record 005](../decision-records/005-production-gate-beats-peak-throughput.md), throughput alone does not promote a pack to production.

## 5. Hypothesis Test: RadixArk Weights in the Published Pack's Fast Layout

**Question.** `official-nvfp4` is ~11 GB smaller and much faster at prefill (§2), but fails P3 (§4); `radixark-nvfp4` passes 7/7 but is slow (§2). Is the speed advantage a property of the pack **layout** rather than the **weights**? If re-converting `RadixArk/Qwen4-35B-A3B-NVFP4` into the published layout keeps both properties, layout explains the speed and the weights explain the reliability.

**Why the 33 GB pack is smaller — and faster** (section-level size/SHA-256 comparison of the two `v0.8.0` packs):

| Section | `radixark-nvfp4` (46.18 GB) | `official-nvfp4` (34.38 GB) | Role |
|---|---:|---:|---|
| `experts` (NVFP4) | 18,119,557,120 B | 18,119,557,120 B | Same size; different rounding — ModelOpt-calibrated codes vs error-feedback GPTQ from calibration statistics |
| `gguf` (n-gram table + embedding) | 24,803,921,920 B | 12,060,602,368 B | **The dominant delta (+12.74 GB): Q8_0 n-gram table (~20.3 GiB) vs IQ4_NL (~10.7 GiB)**; the older pack also keeps Q6_K dense projections and the Q8_0 head inside `gguf` |
| `dense_i8` / `head_i8` / `hc_fp8` | — | 1,420,887,040 / 509,552,640 / 353,740,800 B | Published layout: int8-row dense (tensor-core prompt path), int8 head, E4M3 hyper-connections |
| `dflash2` | 790,326,352 B (raw BF16 copy) | 549,472,768 B (Q8_0 tensors form) | Drafter storage form |

The prefill gain is consistent with the IQ4_NL table halving the n-gram read volume (`--ple-io ram` streams the whole table) and the int8-row dense / FP8 hyper-connection path running on tensor cores; the decode gain with the same plus the Q8_0 drafter.

**Re-conversion.** Basalt [jesdga95/basalt](https://github.com/jesdga95/basalt) `v0.8.0` (`bb70ebecd4`) converter, run against the local `RadixArk/Qwen4-35B-A3B-NVFP4` checkpoint (upstream revision `7d83fac3`; all 11 shard fingerprints match the `d8766aa8` pack's recorded sources) plus `RadixArk/Qwen4-35B-A3B-Dflash2`: the upstream published-pack recipe (IQ4_NL n-gram table, `--dense-i8 only`, `--head-i8`, `--hc-fp8`, DFlash 2 attach, `--one-copy`) minus the calibration-statistics step — an NVFP4 checkpoint keeps its own expert codes. 427 s, no errors.

- Pack: `Qwen4-35B-A3B-RadixArk-NVFP4-v080.basalt`, 34,384,262,498 B, sha256 `dc2242e9…` (full hash in the JSON dataset).
- **The `experts` section is byte-identical (SHA-256) to the 7/7 `radixark-nvfp4` pack** — the calibrated codes and scales are preserved exactly. `dflash2`, `head_i8`, `experts.layout` and the tokenizer sections are byte-identical to `official-nvfp4`; `dense_i8` / `hc_fp8` / `gguf` match `official-nvfp4`'s sizes (bytes differ: quantized from the RadixArk checkpoint's BF16 dense/HC tensors and FP8 n-gram table).
- Known deviations, recorded: `mtp/draft_vocab` uses the `v0.8.0` tree's shipped 24,000-id base vocabulary (older packs carry a 106,056-id file) — affects `--drafter mtp` only, which this pass does not run; the pack is format version 3 (comparison packs are version 2; the `v0.8.0` engine reads both); `vision/mmproj` is +32 B (v0.8.0 writer).

### Benchmark (identical flags to §2, `--drafter dflash2`, single run)

| Metric | `radixark-nvfp4` (§2) | `official-nvfp4` (§2) | **re-converted `-v080`** | vs radixark | vs official |
|---|---:|---:|---:|---:|---:|
| pp16384 (tok/s) | 23,323 | 39,517 | **39,705** | +70.2% | +0.5% |
| pp32768 (tok/s) | 22,379 | 35,640 | **35,601** | +59.1% | −0.1% |
| pp65536 (tok/s) | 22,176 | 34,787 | **34,787** | +56.9% | 0.0% |
| pp131072 (tok/s) | 22,512 | 35,370 | **35,352** | +57.0% | −0.1% |
| tg conv (tok/s, acc%) | 597, 61.0% | 656, 60.2% | **617, 58.3%** | +3.4% | −5.9% |
| tg struct (tok/s, acc%) | 1,145, 93.5% | 1,354, 93.3% | **1,351, 93.0%** | +18.0% | −0.2% |
| tg prose (tok/s, acc%) | 468, 54.0% | 498, 49.0% | **505, 48.7%** | +7.9% | +1.4% |
| Peak VRAM (MiB) | 25,450 | 25,408 | **25,392** | −58 | −16 |
| Peak power (W) | 554.2 | 601.1 | **601.8** | +47.6 | +0.7 |

- **Prefill and structured-decode throughput match the official pack within ±0.5%** and beat the old RadixArk pack by +57–70% (prefill) and +18% (struct decode) — while carrying the old pack's expert codes byte-for-byte. The speed advantage is **layout-driven, not weight-driven**.
- `tg conv` is the exception: 617 tok/s (−5.9% vs official), acceptance 58.3% (vs official 60.2%, old radixark 61.0%), draft length 2.72 (vs 3.01 / 3.19). The re-converted pack's `dflash2` section is the official pack's Q8_0 tensors form (byte-identical) rather than the old pack's raw BF16 copy, and the target-side roundings changed with the layout; draft acceptance is a drafter×target interaction and landed below both comparison packs on this fixture.
- Prose acceptance followed the official pack (48.7% vs 49.0%), not the old RadixArk pack's 54.0% — the old pack's elevated prose acceptance did not survive the layout change; prose throughput is still the highest of the three packs (505 tok/s).
- Power follows the official pack (peak 601.8 W vs 601.1 W; old radixark 554.2 W): same work, same energy profile.

### Gates (cold in-suite gate protocol; two runs + one fresh check)

The re-converted pack was served under the same research-lane configuration as §4 and scored with the same gates. Both comparison packs' recorded gate runs were in the same cold in-suite context (old-radixark: zero completed requests between its 07:57:54 restart and its 08:20 gate; official: gate ~2 min after its 08:25:14 restart).

| Gate | re-converted `-v080` | Reproduction |
|---|---|---|
| Tool-probe suite (P1–P7) | **6/7 — P2 fail** (P3 passes: 2 parallel calls, both results used) | two gate runs + one fresh-restart check: identical P2 refusal text 3/3 |
| Acceptance suite | **13/14 functional — `7_tools` fail** (`shape_gate`: `plus_city` shape refusal; `3_identity_gpu` is the expected identity-pin fail) | two runs: identical failures 2/2 |

- **Shape-specific refusal.** The refusal ("I don't actually have access to a weather tool…") fires when the injected tool result carries a `"city":"Paris"` JSON field — the acceptance suite's `plus_city` shape and the probe's P2 injection. The `uppercase` / `yaml` / `nested` / `prose` shapes pass, as do P1/P3–P7 and the rest of the acceptance suite (vision 6/6, four-concurrent, continuity, perf sanity 835.9 tok/s, error scan clean).
- **Attribution.** The expert codes are byte-identical to the 7/7 pack: the P3 pass (the official pack's failure point) is attributable to the RadixArk weights. The P2 / `plus_city` refusal arose from the combination — RadixArk's calibrated codes × the re-converted pack's byte-level layout roundings (FP8-source IQ4_NL table, RadixArk-derived dense/HC): neither comparison pack's combination reproduces it (old pack: same codes, prior layout → pass; official: fast layout, different codes/sources → pass), both in identical-protocol gate runs.
- **Mechanism: open, flagged not resolved.** Post-gate replays were ambiguous. Standalone verbatim P2 (the probe's own function; the probe's round-2 request carries no `tools` field by design) refused 3/3 on fresh and warmed servers — with different wording ("no tools are defined for me to call"). A reduced-schema variant (round-1 tools cut to `get_weather` only) passed 3/3 — but that observation differs in both schema and server state, so it is not cleanly attributable. Every observation carrying the probe's exact schema refused (6/6); a controlled schema × state matrix is the follow-up.
- **Verdict on the hypothesis.** Speed: confirmed — layout-driven (benchmark above). Reliability: refuted as stated — 7/7 does not transfer under the gate protocol (6/7 + 13/14 functional). The fast layout fixes the official pack's P3 failure (weights-side); the new tool-followup refusal is not layout-alone — it arose from the re-converted pack's specific combination (RadixArk codes × its layout roundings), which neither comparison pack reproduces. Per [decision record 005](../decision-records/005-production-gate-beats-peak-throughput.md), the re-converted pack is not promoted on throughput alone, and the refusal is a tool-use production concern pending mechanism isolation.

## 6. Isolation Campaign: the Tool-Result Refusals (`P2` / `plus_city`) — Section Transplants

**Question.** The re-converted pack (§5) passes the official pack's failure point (P3, parallel calls — the RadixArk expert codes carry over) but refuses tool-result follow-ups in two forms: probe P2 (6/7; reproduced 3/3 in-suite and 3/3 standalone verbatim, cold and warm) and the acceptance suite's `7_tools` `plus_city` shape (13/14 functional). §5's attribution had narrowed it to a combination — RadixArk codes × the re-converted layout roundings — with a controlled follow-up. This campaign tests that follow-up at section level: which section's bytes carry which refusal form, and does any ~34 GB variant pass both gates (7/7 probe with P2 and P3 at 3/3, plus 14/14 functional acceptance)?

**Method — cross-pack section transplants.** The official source checkpoint is not on the host, so the official pack's own roundings were transplanted directly: for each variant, one section (or all three) was copied byte for byte from `official-nvfp4` (`09bc931b`) into a copy of the re-converted base, in the engine's own splice idiom (staged writer, per-section SHA-256 verification against the source header digest, base `meta` carried unchanged). Geometry safety was verified before building: the section sets are identical, the three sections have equal sizes, and `meta.tensors` records identical per-tensor offsets/bytes/types in both packs (0 mismatches), so the base meta stays valid over the transplanted bytes.

**Section diff (base vs official), measured:**

| Section | Size (B, both) | Differing bytes | % | Diff region |
|---|---:|---:|---:|---|
| `gguf` | 12,060,602,368 | 2,939,025,441 | 24.37% | single span after the first 540 MB (the IQ4_NL n-gram table region; the embedding region matches) |
| `dense_i8` | 1,420,887,040 | 1,399,453,921 | 98.49% | whole section (re-rounding of the dense projections) |
| `hc_fp8` | 353,740,800 | 9,708,410 | 2.74% | the last 12.6 MB span (the leading 341 MB matches) |

**Variants** (all ~34.4 GB, format v3, production serving flags per §5). Gate protocol: unit-managed serving with a pack-identity guard on the engine argv (the health endpoint reports the alias, identical for every variant), tool probe full suite ×3 (run 1 cold = first traffic after the restart; runs 2–3 warm on the same server), acceptance ×1. Winner criterion: 7/7 probe on all three runs + 14/14 functional (`3_identity_gpu` expected-fail excluded).

| Tag | Factor | Probe (3 runs) | Acceptance (functional) | Pack sha256 |
|---|---|---|---|---|
| baseline control (re-converted, hand-launched) | — | 6/7 — P2 refusal verbatim | not runnable hand-served (§5's 13/14 record stands) | `dc2242e9…` |
| `v1-gguf` | official IQ4_NL table | 6/7 — P2 refusal ×3 | **14/14** (`7_tools` passes) | `8f5a062c…` |
| `v2-dense` | official `dense_i8` | 1/7 — P1–P6 fail ×3 | 9/14 (inference, coding fixtures, tools, vision, continuity fail) | `e7614aad…` |
| `v3-hc` | official `hc_fp8` | 6/7 — P2 ×3 | 13/14 (`7_tools` fail) — baseline twin | `e8c53bd7…` |
| `v-all` | all three sections official | 1/7 — P1–P6 fail ×3 | 9/14 (same five as v2) | `0c1beff7…` |
| `v4-b5e5f103` | second RadixArk revision (shard 11 differs), v080 recipe | 6/7 — P2 ×3 | 13/14 (`7_tools` fail) | `995c0c7f…` |
| `v5-dense-fp16` | `--dense-i8-scale fp16` row scales | 1/7 — P1–P6 fail ×3 (P2 text empty) | 9/14 (same five as v2) | `56d014fa…` |

**Findings.**

- **No winner.** No variant reaches 7/7 + 14/14; the pack-side lever space within the campaign's constraints (~34 GB, production flags) is exhausted.
- **The table carries `plus_city` only.** `v1` (official IQ4_NL table) is the acceptance-side fix — 14/14 functional, the `7_tools` shape gate including `plus_city` passes — but P2 still refuses 3/3 verbatim. The FP8-source table roundings are causal for the acceptance-side form and exonerated for the probe-side form.
- **`hc_fp8` is neutral.** `v3` behaves exactly like the baseline on both forms (consistent with its diff profile: the leading 341 MB identical).
- **The official `dense_i8` is the wrong weights, not a different rounding.** `v2`/`v-all` fail broadly (probe P1–P6; acceptance 9/14): the RadixArk checkpoint carries different BF16 dense projections (fine-tune lineage), so official dense bytes are a semantic mismatch for the rest of the pack. The `dense_i8` factor cannot be isolated by official-source transplant.
- **The fp16 dense-scale form destabilizes the pack.** `v5` (same recipe, `--dense-i8-scale fp16`; the pack shrinks by exactly 2 B per scale row) reproduces the broad-failure signature — a format/precision break, not a rounding refinement. The knife-edge hypothesis (the refusal is case-sensitive: `uppercase` passes, lowercase `Paris` fails) took the wrong turn through this lever.
- **The refusal is robust across RadixArk revisions.** `v4` (second local revision `b5e5f103`, differs in shard 11, same recipe) refuses P2 3/3 + `7_tools` — not specific to the `7d83fac3` codes.
- **Attribution (measured).** `plus_city`/`7_tools` ← table roundings × expert codes. P2 verbatim ← expert codes × the int8-row dense form of the RadixArk-sourced dense weights — the one factor that can be neither swapped (source-incompatible) nor reformatted (fp16 destabilizes). §5's combination claim is refined accordingly: layout-roundings necessity confirmed; the table component applies to the acceptance-side form only. `head_i8`/`dflash2` are byte-identical to the passing official pack (innocent by construction). The passing old layout remains the slow 46 GB pack; a Q8_0-table v080 variant would be ~44.7 GB, violating the size constraint.

**Speed confirmation (`v1`; identical flags to §5; single run).** Struct decode **1,373 tok/s** (+1.4% vs official 1,354; +1.6% vs the base re-conversion 1,351); prefill 38,872 / 35,564 / 34,733 / 35,267 tok/s (−0.2…−1.6% vs the official matrix row; −0.1…−2.1% vs the base re-conversion); `tg conv` 621 (acceptance 59.9% — between base 58.3% and official 60.2%); prose 520 (the highest of the three packs); peak VRAM 25,392 MiB; peak power 601.3 W. `v1` = official-class speed with the acceptance-side fix; the probe-side P2 remains unresolved → per [decision record 005](../decision-records/005-production-gate-beats-peak-throughput.md), not promotable.

**Hot-expert profile question (negative).** In `v0.8.0` the adaptive expert tier is Flash-Next-only; `--expert-profile` accepts shipped-format binary profiles (`data/profiles/qwen4exp-40x256.prof`) with no writer tool in the tree; and the engine's own placement plan for this pack on a 32 GiB card placed 19.1 GiB on the GPU with a 0.0 GiB RAM-copy target and 0.0 GiB of experts on SSD — full residency, so a workload-tuned profile has no residency headroom to reclaim.

**Verdict.** The isolation follow-up is resolved at section level: the refusal decomposes into two forms with different causal sections; no ~34 GB pack passes both gates; nothing is promoted. The base re-converted pack remains the fast-layout candidate at 6/7 + 13/14; `v1` dominates it on the acceptance side (14/14) at speed parity but keeps the probe-side refusal. The token-level mechanism (why the int8-row dense form of the RadixArk-sourced weights flips tool-availability self-awareness on exactly the lowercase compact-JSON context) and §5's schema × state matrix follow-up remain open.

## Limitations & Caveats

- **Single-host, single-repetition (`-r 1`)**: Measured in one continuous session on GPU 1; no multi-day replication.
- **Throughput only**: These runs measure prefill/decode throughput, acceptance rate, VRAM, and GPU power. Production tool-calling reliability and KLD quality gates were not re-run in this pass (§4 records the reliability-gate pass separately; KLD quality gates remain unrun); per [decision record 005](../decision-records/005-production-gate-beats-peak-throughput.md), throughput alone does not promote a pack to production.
- **Power scope**: Power values are GPU-only telemetry (`nvidia-smi`, 1 s sampling), not whole-system AC wall power.
- **Gate scope (§4–5)**: the gate record is one run per probe/check; §5 adds a rerun, a fresh-restart check and post-gate replays for the re-converted pack. The tool-probe suite is seven fixed prompts, not a statistical sample. `3_identity_gpu` fails by design on `v0.8.0` (identity pin predates it) and is excluded from the functional judgment, as recorded per check.
- **Re-conversion bench conditions (§5)**: GPU 0 ran the idle `v0.8.0` official-pack service during the re-conversion runs (the §1–3 matrix ran with GPU 0 on `v0.7.1` production serving); both states idle, measurement single-GPU on GPU 1. One conversion, one bench run, no replication.
- **MTP rows invalid for the re-converted pack (§5)**: its `mtp/draft_vocab` deviates from the matrix packs' (24,000 vs 106,056 ids); only the `dflash2` drafter was run.
- **Isolation campaign (§6)**: each variant gated once (probe ×3 on one server: run 1 cold, runs 2–3 warm) — refusal/pass determinism observed across the three runs per variant; no multi-day replication. The `v1` bench is a single run. The baseline control was hand-launched (probe evidence valid; acceptance requires unit-managed serving, so §5's record stands as the acceptance baseline). The `v2`/`v-all`/`v5` broad-failure readings rest on source-lineage inference — the official source checkpoint is not on the host, so its BF16 dense weights cannot be diffed directly against the RadixArk checkpoint's.
- **Shared-infrastructure caveat (§6)**: the gate server's port doubles as a model-provider endpoint for agent infrastructure on this host; provider traffic can interleave with gate runs. Qwen4-35B-A3B is a full-residency model (greedy tokens bitwise identical alone and batched), so interleaving does not change temperature-0 probe/acceptance outcomes; residency was verified from the engine's placement plan (19.1 GiB on the GPU, 0.0 GiB RAM-copy target, 0.0 GiB experts on SSD).

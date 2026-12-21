# 01. Model and engine comparisons

[Benchmark research index](../README.md) · [Dataset schema](../data/schema.md) ·
[Explorer](../explorer/README.md) · [Methodology](../methodology.md) ·
[Limitations](../limitations.md)

Every number in this category is generated from the canonical dataset
([`../data/measurements.csv`](../data/measurements.csv),
[`../data/evidence-index.csv`](../data/evidence-index.csv)) by
`generate_categories.py`; float artifacts display rounded to at most 4
decimals (the dataset keeps recorded literals).

## Question

Which engine versions, model packs, and quantization configurations were
measured on this platform? The comparisons below are within-era; each
table states its recorded confounders.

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
- **Engines (basalt family, third-party):** 0.6.0 (DEC4) → 0.6.2/0.6.2-dev
  (DEC5, DEC7-A) → v0.7.0 (DEC7-B) → v0.7.1 (DEC7-C/D, DEC8 production pin)
  → v0.7.2 (DEC8 FC1) → v0.7.3 (DEC8 FC2/q4opt candidate era).
- **Model packs:** Qwen4-35B-A3B NVFP4 (RadixArk calibrated `d8766aa8`,
  standard `40f7b2c0`, DQ8 `48994d84`, updated `f4730222`), Qwen3.8 Flash
  Next (DEC4/DEC8 FC2 era), official engine-author packs (DEC7-D FP8-HC/
  IQ4_NL `82d6bdee`; DEC8 NVFP4 `09bc931b`, MXFP8 `70435cde`).
- **Era boundaries:** campaigns are disjoint eras (model, engine, pack,
  topology, and driver state differ). Cross-era splicing is forbidden;
  every comparison below is within-era unless explicitly labeled a
  historical reference.

## Methodology

Grid and ladder measurements are single-request cells with recorded
repetition counts and per-cell variability where the source retained it
(DEC7: 3 reps/cell with median + sd; DEC8: 2 reps/cell medians, n=1 probes
variance-flagged; DEC5: ABBA ×2 families, single-pass elsewhere, prefill
best-of-3). Concurrency and stream semantics differ per campaign and are
labeled per row (`concurrency_semantics`). Acceptance figures are
engine-reported, not externally validated (standing caveat). Verification:
recovered rows carry `verification_level=script-verified`: a deterministic
parser extracted them from the retained source artifacts with an
independent-transcription crosscheck (private recovery ledger).

## Results

### DEC7 engine × pack chain (within-era, 2026-12-07)

**DEC7 engine × pack chain (A→C→D, all contexts, within-era)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 723.5 | 34.013 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 509.6 | 39.907 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 712.8 | 26.202 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 747.5 | 30.042 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 538.8 | 39.76 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 445.4 | 19.903 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 574.8 | 31.383 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 591.5 | 11.6 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 447.4 | 24.484 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 439.2 | 31.662 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 500000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 495.1 | 17.251 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 284.6 | 35.229 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 271.0 | 27.317 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | 1000000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 309.5 | 44.789 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 608.0 | 113.925 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 546.9 | 2.05 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 588.9 | 0.557 | tok/s |
| DEC7-TPM-GRID | decode_tps | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 689.5 | 2.234 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 688.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 628.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 765.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 32768 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 749.3 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 535.4 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 436.2 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 501.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | 250000 | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 582.8 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.6.2-dev @ 0b31983148e9 | drafter=dflash2;spec=8 | 606.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.0 @ bf55f01d0fca | drafter=dflash2;spec=8 | 546.9 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 591.6 | 0.0 | tok/s |
| DEC7-TPM-P2 | decode_tps | conv | short | single | FP8 HC / int8 dense / IQ4_NL n-gram | basalt v0.7.1 @ 7f065b409ba3 | drafter=dflash2;spec=8 | 685.2 | 0.0 | tok/s |

Baseline-conditional: DEC7-A is a 0.6.2-DEV build (+618 commits over tagged v0.6.2; CMP7-013). DEC7-B omitted 500K/1M by design and carried the v0.7.0 tail-loss defect. Official-pack revisions are byte-size-equal across eras with different hashes; never merged (C26). Campaign-local config letters map to recorded fields: A = 0.6.2-dev @ 0b31983148e9; B = v0.7.0 @ bf55f01d0fca; C = v0.7.1 @ 7f065b409ba3 + RadixArk NVFP4 (d8766aa8); D = v0.7.1 + official engine-author pack (82d6bdee, FP8 HC / IQ4_NL): the engine/quant columns carry them; letters are campaign-local, never spliced.

### DEC8 configuration matrix (within-era, 2026-12-08→13)

**DEC8 configuration matrix (stream + short/250K decode, within-era)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 134.0 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | as recorded | basalt v0.7.1 | — | 277.3 |  | tok/s |
| DEC8-1M-PROBES | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 400.0 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 680.3 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 516.6 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 676.6 |  | tok/s |
| DEC8-F1-MEMORY | decode_tps | conv | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 566.8 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | short | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 188.0 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | short | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 685.0 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 32768 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 206.2 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 32768 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 679.4 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 131072 | independent-instances | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 163.4 |  | tok/s |
| DEC8-F2-VERDICT | decode_tps | conv | 131072 | independent-instances | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 623.1 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 692.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | short | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 565.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 690.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 32768 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 540.25 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 646.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 250000 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 322.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | — | 429.9 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 1000000 | single | MXFP8 experts | basalt 0.7.2 | — | 275.0 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 692.2 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 641.35 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt 0.7.2 | drafter=dflash2;spec=8 | 637.6 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 8192 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 522.75 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 65536 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 449.75 |  | tok/s |
| DEC8-FC1-LADDER | decode_tps | conv | 131072 | single | MXFP8 experts | basalt 0.7.2 | drafter=dflash2;spec=8 | 464.4 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 186.65 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 354.7 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | short | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 204.9 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 32768 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 232.0 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 32768 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 383.25 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 250000 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 215.15 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 250000 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 366.1 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 226.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 65536 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 217.25 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 131072 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 206.05 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 415.3 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 65536 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 376.85 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 131072 | dual-peer | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 426.15 |  | tok/s |
| DEC8-FC2-LADDER | decode_tps | conv | 8192 | single | NVFP4 experts + DQ6_K dense | basalt 0.7.3 | drafter=dflash2;spec=8 | 200.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 622.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 632.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 713.7 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 529.95 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 645.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | short | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 554.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 549.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 541.25 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 677.9 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 540.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 645.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 32768 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 710.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 463.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 473.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 578.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 164.3 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 250000 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 651.4 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | — | 250.0 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | NVFP4 | basalt v0.7.3 | — | 511.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 1000000 | single | MXFP8 experts | basalt v0.7.3 | — | 291.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 561.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 587.1 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.1 | drafter=dflash2;spec=8 | 451.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 601.65 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 660.5 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts + Q6_K dense | basalt v0.7.3 | drafter=dflash2;spec=8 | 579.55 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 714.15 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 662.8 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 656.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 8192 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 559.6 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 65536 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 515.85 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | MXFP8 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 445.05 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 experts | basalt v0.7.3 | drafter=dflash2;spec=8 | 633.2 |  | tok/s |
| DEC8-Q4OPT-LADDERS | decode_tps | conv | 131072 | single | NVFP4 | basalt v0.7.3 | drafter=dflash2;spec=8 | 636.2 |  | tok/s |

FC1 A-vs-B arms differ in slot count, expert placement, and window length (limitations §2.22); not a clean single-variable comparison. FC2 FlashNext arms failed strict batch identity (NGC-016; exploratory). n=1 probes are variance-flagged.

### DEC5 pack comparisons (ABBA-designed, within-era, 2026-12-05)

**DEC5 pack comparisons (ABBA-designed, within-era)**
| experiment | metric | workload | context | gpu | quant | engine | config | value | sd | unit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| — | decode_tps_conv | conv decode, DQ8 (Q8_0 dense) | 262144 | — | NVFP4 experts + Q8_0 dense; KV int8 (signature) | basalt 0.6.2 @ 0b31983148 | — | 512.5 |  | tok/s |
| — | decode_tps_conv | conv decode, KV fp16 | 262144 | — | NVFP4 experts + Q6_K dense; KV fp16 | basalt 0.6.2 @ 0b31983148 | — | 551 |  | tok/s |
| — | decode_tps_conv | conv decode, calibrated NVFP4 pack | 262144 | — | NVFP4 experts + Q6_K dense; KV int8 (signature) | basalt 0.6.2 @ 0b31983148 | — | 608 |  | tok/s |

ABBA ×2 passes interleaved across the recorded model-file boundary. The flash-next accuracy cell is triple-confounded (engine build + topology + drafter); invalid for quantization claims. n=1 accuracy cells are exploratory. Rows are the curated comparison averages; per-pass ABBA detail remains in the published case-study narrative (quantization-and-efficiency.md).

Chart: [engine-version.svg](../charts/engine-version.svg) (published
baseline chain).

## Interpretation

- The DEC7 chain (A → C → D: engine version, then pack) is the platform's
  most complete controlled engine×pack matrix: 54 single-request cells ×
  3 workloads × 5 contexts with per-cell sd. TTFT improved monotonically
  down the chain at 1M; the pack change (C → D) carries the official-pack
  revision-trap caveat (same byte size as the DEC8 NVFP4 pack, different
  revision; hashes never merged (C26).
- DEC8 compares production-era configurations on identical stream
  workloads; the fastest candidate was rejected at the production gate
  (see [category 11](11-quality-and-reliability.md)); raw throughput did
  not decide the production choice.
- DEC5 ABBA families isolate pack/quantization effects by interleaving
  passes across the recorded model-file boundary; n=1 accuracy cells are
  exploratory and never combined with throughput claims.

## Limitations

- Baseline-conditional: DEC7-A ran a 0.6.2-DEV build (+618 commits over
  tagged v0.6.2; CMP7-013); its "baseline" status is era-internal.
- DEC7-B omitted 500K/1M cells by design and carried the v0.7.0
  tail-loss defect; B >2K results are unsuitable for useful-work
  comparisons (CMP7-005).
- FC1 A-vs-B arms differ in slot count (4 vs 2), expert placement, and
  window length (45.7 vs 15.6 min, owner-shortened); not a clean
  single-variable comparison (limitations §2.22).
- FC2 FlashNext arms failed strict batch identity (owner-approved
  exploratory amendment; NGC-016); never presented as a correctness pass.
- Official-pack revisions are byte-size-equal across eras with different
  hashes; never merge them (C26).
- The standard Qwen4 pack has a provenance gap (no conversion record at
  conversion time; audit recomputation only (RC1-R25).

## Evidence

- Evidence records: CMP7-001…016 (DEC7), NGC-001…026 (DEC8),
  RC1-Rnn/RC1-Snn (DEC5 study rows), plus recovery records
  (REC5/REC7/REC8 schemes in
  [`../data/evidence-index.csv`](../data/evidence-index.csv)).
- Downloadable sanitized measurements:
  [`../data/measurements.csv`](../data/measurements.csv) ·
  [`../data/evidence-index.csv`](../data/evidence-index.csv) ·
  [`../data/repetitions.csv`](../data/repetitions.csv) ·
  [`../data/telemetry-summaries.csv`](../data/telemetry-summaries.csv).
- Interactive view: [benchmark explorer](../explorer/index.html) (filter
  by campaign, engine, quantization, context, workload).
- Historical references (pre-basalt eras, separate table):
  [`../data/historical-references.csv`](../data/historical-references.csv)
  NInfer-era rows are attributed references, not controlled comparisons.
# Hardware reference and capacity planning

A practical capacity-planning guide for self-hosted inference workstations,
built around one worked example: the sanitized historical **reference
workstation** this repository's evidence comes from. The platform is
described as a worked example, not a recommendation; every figure is
classified, and the planning methods generalize to hardware you actually
own (including hardware much cheaper than the reference).

## Evidence classes used in this document

| Class | Meaning |
|---|---|
| **measured-historical** | Observed on the reference platform during its 2026 campaign era; single host, engine-era-specific; not re-measured since |
| **verified-at-assessment** | Observed directly during the 2026-12-13 infrastructure assessment — the read-only verification pass over the reference platform performed before the evidence-track integration; the assessment record itself is private, its observations ship here as this class |
| **theoretical** | Derived from published platform specifications with stated assumptions |
| **illustrative** | Planning arithmetic with chosen assumptions; not a measurement of anything |
| **owner-reported** | Reported by the platform owner; not independently verifiable from the available evidence |

`owner-confirmed` is a scoped glossary-level variant of **owner-reported**,
not a sixth class: the platform owner has confirmed the installed
configuration (memory population / ECC / channels; the P2P patch
configuration), but it is still not independently verifiable from the
retained artifacts.

Figures never travel without their class. Where a number is historical, the
campaign-era and single-host caveats from `bench/README.md` apply.

## Units conventions (read before the math)

Decimal and binary units are different numbers; loose conversion is how
capacity plans go wrong.

- **Storage and pack sizes**: decimal — `GB` = 10⁹ bytes.
- **Memory and VRAM**: binary — `GiB` = 2³⁰ bytes, `MiB` = 2²⁰ bytes.
  Memory capacity is conventionally sold in binary units ("128 GB" DDR4
  means 128 GiB in practice).
- **Per-token figures**: decimal KB where quoted (for example 12.19 KB per
  token), with the binary equivalent stated alongside when it matters.
- Recorded VRAM figures in the historical evidence are in MiB; converting
  them "loosely" to GB loses the point. State which context a byte total
  refers to (per token, per session, allocated, resident, peak).

Conversions used repeatedly below (compute your own before trusting mine):

- 32,607 MiB = 31.84 GiB = 34.19 GB
- 34,384,266,513 B = 32.02 GiB = 34.38 GB
- 46,176,597,942 B = 43.01 GiB = 46.18 GB
- 12,189 B = 11.90 KiB (per-token KV, int8, historical configuration)

## The reference platform (worked example)

| Component | Value | Class |
|---|---|---|
| CPU | AMD Threadripper PRO 5955WX — 16 cores / 32 threads, Zen 3, single NUMA node (logical CPUs 0–31) | verified-at-assessment + current system inspection |
| CPU ISA note | no AVX-512 (AVX-2 path); engine builds emitted an AVX-2 warning every run | measured-historical |
| BIOS | American Megatrends Inc. 2.4a (2025-07-17) | current system inspection |
| System memory | 128 GB DDR4 ECC RDIMM (123 GiB online at assessment; firmware/kernel reservations), quad-channel | verified-at-assessment (capacity) + current system inspection (population) |
| DIMM population | 4 × 32 GB DDR4 ECC RDIMM, quad-channel — Kingston Server Premier, retail SKU KSM32RD8/32MFR (owner-confirmed); SMBIOS part number 9965754-053.C00G; CL22, dual-rank 2Rx8, 1.2 V; slots DIMMC1/DIMMD1/DIMG1/DIMMH1 | current system inspection + owner-confirmed retail SKU |
| Memory speed | all four DIMMs configured at **3200 MT/s** (current system inspection); DDR4-3200 is also the module rated spec; the owner confirms no physical hardware changes between benchmark configurations; campaign-era artifacts do not log memory speed | current system inspection (configured) + owner-confirmed (continuity) |
| GPU 0 / GPU 1 | 2× NVIDIA GeForce RTX 5090 (GB202), 32,607 MiB (31.84 GiB) VRAM each — GPU0 is an MSI board (VBIOS 98.02.2E.40.A0), GPU1 is a PNY board (VBIOS 98.02.2E.40.0D) | verified-at-assessment (capacity) + current system inspection (boards/VBIOS) |
| GPU interconnect | none — no NVLink; GPU0↔GPU1 topology = same NUMA node (`NODE`) via PCIe host bridges; patched/enabled PCIe peer-to-peer between the cards (non-stock); campaign-era driver 620.70.06 is the upstream **QuixiAI/open-gpu-kernel-modules** fork (Eric Hartford, derived from tinygrad P2P work), commit `40b9ec2a177433fa9c22c9c96295ef177661caed` (2026-11-28, clean tree), retained compiled `nvidia.ko` == installed `nvidia.ko` (SHA-256-identical; full module hash in private provenance record) → installed-module provenance strongly established; current bidirectional P2P read/write confirmed (`nvidia-smi topo -p2p r`/`w` OK); owner confirms P2P enabled throughout benchmarking; historical 615.71.09 (DEC1/Nov-30 era) used a separate EKI-INDRADI/open-gpu-kernel-module-ai-patch checkout with local CXL changes — do not attribute QuixiAI 620.70.06 to pre-installation campaigns; no stock-vs-patched comparison claimed; upstream benchmarks not incorporated | verified-at-assessment (topology/no NVLink) + current system inspection (P2P r/w, module hash) + owner-confirmed (historical enablement) |
| GPU tuning (non-stock) | both RTX 5090 cards run owner-configured LACT VRAM overclocking + increased custom fan curves. Current inspection reports a 14501 MHz memory clock (14701 MHz max) — **spot readings, NOT sustained benchmark clocks**; exact overclock offsets must **not** be inferred from them; exact offsets and historical per-campaign applicability under separate investigation, not retained in artifacts; no stock-performance claim | current system inspection (tuning active) + owner-confirmed; applicability unverified |
| PCIe link | Gen4 x16 negotiated per GPU (16.0 GT/s × 16). Cards are Gen5-capable; the workstation platform ceiling is Gen4 | verified-at-assessment |
| GPU power cap | 600 W per card (configured limit = maximum, not consumption) | verified-at-assessment |
| GPU driver / kernel | NVIDIA open kernel module 620.70.06 (QuixiAI/open-gpu-kernel-modules fork, commit `40b9ec2a177433fa9c22c9c96295ef177661caed`, locally compiled 2026-12-04); Linux kernel 7.0.0-44-generic; historical driver change 615.71.09 (EKI-INDRADI checkout) → 620.70.06 (QuixiAI) migration 2026-12-04 preserved | current system inspection + measured-historical |
| Model storage | dedicated 1 TB NVMe, ext4 `noatime`, separate from the LVM root disk | verified-at-assessment |
| OS disk | 914 GB LVM volume on a separate NVMe | verified-at-assessment |
| UPS | present, with monitored shutdown policy | verified-at-assessment |

> **Configuration provenance discipline.** Three evidence classes are kept
> distinct and are NOT collapsed: (1) **current system inspection**
> (owner-supplied direct output, 2026-12-15); (2) **owner-confirmed
> historical configuration**; (3) **independently retained campaign-specific
> configuration** (what campaign artifacts recorded). A current-inspection
> fact is not automatically a campaign-era recorded fact. No private
> hostnames, usernames, filesystem paths, GPU UUIDs, or hardware serial
> numbers are published (part numbers, SKUs, board models, VBIOS/BIOS
> versions, and slot labels are model-level identifiers).

Historical note: this platform evolved through several serving generations
before settling into the two-lane architecture described in
`architecture.md`. Treat every configuration mentioned anywhere in this
repository's historical evidence as era-bound, not current.

## Measured platform characteristics (historical)

From the reference platform's campaign-era hardware probes. Three different
RAM-bandwidth methodologies existed on this host; **they are not
interchangeable and must never be conflated**:

| Characteristic | Value | Class / caveat |
|---|---|---|
| PCIe host→device bandwidth | 27.3–28.4 GB/s | measured-historical |
| GPU↔GPU staged peer copy | 24.8–25.1 GB/s | measured-historical |
| GPU↔GPU peer round-trip time | 22.9 µs | measured-historical |
| GPU 0 VRAM bandwidth probe | 1,579–1,585 GB/s | measured-historical (GPU 1 was never measured — documented gap) |
| System RAM bandwidth | 74.7–74.8 GB/s (engine probe); 81.9–85.9 GB/s (guard harness); 66–70 GB/s under load | measured-historical — three methodologies; pick one and stay with it |
| CPU pool-worker scaling | 8→15→23→31 workers: zero throughput effect on GPU-bound workloads | measured-historical (negative result: CPU was not the bottleneck) |

Theoretical PCIe ceiling for comparison (theoretical):

- Gen4 x16: 16 GT/s × 16 lanes × (128/130) encoding ÷ 8 ≈ **31.5 GB/s per
  direction**.
- Measured host→device 27.3–28.4 GB/s ≈ 87–90% of that ceiling — normal
  overhead, not a fault.
- Gen5 would double the lane rate; the reference platform's ceiling was the
  *workstation board*, not the cards. When planning upgrades, check the
  platform's negotiated link, not the card's marketing rate.

## Capacity planning

### 1. Model weight sizing

Raw weight size follows from parameter count and quantization format:

- **theoretical**: a 35B-parameter model at 4-bit-class weights ≈
  35 × 10⁹ × 0.5 B ≈ 17.5 GB ≈ 16.3 GiB of raw quantized weights.
- **measured-historical**: the reference platform's two production packs
  were 32.02 GiB (34.38 GB) and 43.01 GiB (46.18 GB) on disk.

The gap is the lesson: **pack file size is not raw weight size**. Packs
carry metadata, non-quantized components, and (in some engines) drafter
assets. Plan storage from measured pack sizes; plan VRAM from the engine's
resident-footprint reporting, not from parameter-count arithmetic.

### 2. Runtime overhead

Beyond weights and KV cache, a serving process carries runtime overhead:
kernel/workspace allocations, graph or compile caches, expert-cache
residency, and engine bookkeeping. On the reference platform the historical
resident VRAM per lane was ~22.4–22.9 GiB with ~17.5 GiB of experts tiered
in system RAM (measured-historical, per-lane production configuration).
Treat runtime overhead as an engine-version-dependent constant you measure
per configuration, not a fixed tax.

### 3. KV-cache budgeting and context scaling

KV-cache memory scales linearly with context length:

```
KV_bytes(context) = context_tokens × bytes_per_token
```

The historical reference configuration used int8 KV on a hybrid-attention
model (10 of 40 layers full-attention), measured at **12,189 B per token**
(≈12.19 KB decimal). Decomposition (measured-historical, derived
arithmetic): 9,920 B/token of quantized K/V (doubles with precision) plus
2,269 B/token of invariant state (constant). The fp16 alternative therefore
costs 9,920×2 + 2,269 = **22,109 B/token** — an int8:fp16 byte ratio of
**1.814, not 2.0**. Two clarifications: the "invariant state" is the
engine-recorded per-token invariant, and the GDN layers' constant
per-sequence state is a separate fixed allocation outside the B/token
figure; and the architecture constants do not close the quantized portion
exactly — naive arithmetic (10 full-attention layers × 2 K/V × 2 KV heads
× 256 head_dim × 1 B) gives 10,240 B/token against the measured 9,920
(−3.1%), because the engine's KV layout/packing detail is not recorded in
the artifacts. The recorded byte totals are authoritative.

Worked examples (illustrative arithmetic from the measured per-token
figures):

| Context | int8 KV | fp16 KV | int8 saving |
|---|---|---|---|
| 256K tokens (262,144) | 3.20 GB (2.98 GiB) | 5.80 GB (5.40 GiB) | 2.42 GiB |
| 1M tokens (10⁶) | 12.19 GB (11.35 GiB) | 22.11 GB (20.59 GiB) | 9.24 GiB |

The engine's *allocation* at the configured 1,048,576-token context was
12,781,219,328 B = 11.90 GiB (measured-historical) — allocation, resident
backing, and peak are three different numbers; the historical evidence
distinguishes them and discloses where its own accounting did not close
exactly.

Context-window sizing rule of thumb: **decide the context budget first,
then the precision**, because at long contexts the precision choice moves
gigabytes, not megabytes. Precision tradeoffs (throughput cost of fp16 KV:
8–10% decode / 5.4–5.9% prefill, measured-historical) are decision record 003's
subject.

### 4. GPU memory limits — independent, not pooled

Each GPU is a separate budget. Historical peak at 1M-token serving on one
reference lane: **31,358–31,418 MiB (30.6–30.7 GiB) of 32,607 MiB
(31.84 GiB)** — measured-historical, leaving ~1.2 GiB headroom at peak.
Consequences:

- Headroom must cover fragmentation and transient allocations; a plan that
  budgets to 100% of VRAM is a plan to OOM under load.
- Aggregate VRAM across GPUs is **not** available to one process unless the
  engine explicitly splits the model across devices — and that split has
  measured PCIe costs (section 7; decision record 002).
- Two lanes on one 2×32 GiB host each plan against ~31.8 GiB, not 63.7.

### 5. CPU and system-memory requirements

- **Expert tiering**: MoE expert weights can live in system RAM and be
  promoted to VRAM as needed (engine-dependent). Historical reference
  configuration: ~20 GiB PLE/RAM table plus expert complement per lane
  class, with ~17.5 GiB of experts tiered in RAM on the production lanes
  (measured-historical).
- **Reserve**: keep an explicit reserved budget for the OS, page cache, and
  monitoring (the historical configuration reserved 4096 MiB for the
  engine's own accounting and still saw pressure; plan more than the
  engine's internal reserve).
- **Coexistence math (measured-historical)**: a next-generation candidate
  campaign measured **peak demand 114.6 GiB against a 13.4 GiB
  MemAvailable floor** on the 128 GiB host — coexistence of the two large
  candidate packs was infeasible, and 256 GiB was projected to resolve it
  (theoretical projection, not measured). The general lesson: sum the
  *peak* demands of everything you want resident, subtract a realistic OS
  floor, and compare against total RAM before promising coexistence.
- **CPU workers**: scale engine worker pools to core count, then measure.
  The historical 8→15→23→31 null result shows GPU-bound workloads do not
  benefit from worker heroics; CPU-bound stages (tokenization, sampling on
  some engines) do. Measure per stage before buying cores.

### 6. Storage capacity and I/O path

- Historical pack inventory on the reference platform: two production
  packs = 32.02 + 43.01 = **75.03 GiB** (byte counts authoritative),
  plus a 753.7 MB drafter checkpoint (measured-historical).
- **illustrative** sizing rule: dedicated model storage ≥ (largest pack
  set you keep resident) × (retention factor) + headroom for conversion
  scratch space (conversion can temporarily need source + output packs).
  For the historical pack set, a 1 TB NVMe with ~44% used at assessment
  was comfortable; the same rule on a 250 GB drive would not be.
- The I/O path matters for cold-load times: packs are read in full at lane
  start. Keep model storage on its own device where possible; the
  historical platform separated OS (LVM NVMe) from models (dedicated NVMe,
  `noatime`).
- Backup storage is a separate budget — section 9.

### 7. PCIe considerations

The defining platform constraint on the reference workstation was the
**Gen4 x16 ceiling with no NVLink**. Measured-historical consequences:

- Host→device 27.3–28.4 GB/s; peer GPU copy 24.8–25.1 GB/s — both below
  VRAM bandwidth by roughly 56–64× across the measured pairs, so anything
  that streams weights across PCIe during decode pays.
- In expert-split dual-GPU configurations, **12.6–74.7% of decode expert
  reads crossed PCIe** (corrected historical range), producing prefill
  gains up to ~1.8× at ≥250K context (1.82× at 1M) against decode
  regressions of 2.4–32.8% at 32K–500K (the study-recorded corrected
  range; the shipped peer ladder's plotted range is 10.8–32.8% —
  findings F3).
- Planning rule: on platforms without fast GPU interconnect, treat
  multi-GPU *model placement* as a prefill-oriented option with decode
  costs, and treat independent lanes (the "GPU assignment and lanes"
  section of `architecture.md`) as the capacity-through-isolation option.

### 8. Cooling and sustained power

- Historical caps: 600 W per card; idle temperatures 32–37 °C; sampled
  campaign runs stayed ≤62 °C (measured-historical). DEC5-era sampled
  power stayed below the cap; the DEC8 FC1 maxima (603.9/605.6 W) and six
  DEC7 telemetry-window maxima (602.68–609.3 W) sit a few watts above the
  nominal cap — flagged, not reconciled (power-and-efficiency.md §2;
  limitations.md §2).
- Sustained inference is a *continuous* load class: size cooling and PSU
  headroom for hours-at-load, not burst. Two 600 W-capped cards plus a
  16-core workstation CPU means a PSU and chassis chosen for sustained
  draw, with airflow matched to the card spacing on the board.
- Campaign-era telemetry lacked clock/throttle records; clock drops could
  be neither confirmed nor refuted (documented gap). If you measure,
  capture clocks and temperatures *during* runs.
- Power events are a capacity input: the UPS-driven shutdown policy lives
  in `docs/operations/backup-and-power.md`.

### 9. Backup storage requirements

Backups do not need to mirror model storage 1:1:

- **Tier 1 (irreplaceable)**: service configuration, unit files, lane
  definitions, inventory manifests, runbooks — kilobytes to megabytes.
  Back up frequently, encrypted, off-host.
- **Tier 2 (project data)**: measurement results, decision records,
  sanitized evidence — megabytes to gigabytes.
- **Tier 3 (regenerable bulk)**: model packs. Usually *not* worth
  duplicating: packs are re-downloadable or re-convertible from recorded
  provenance. What you must back up is the **inventory + checksum manifest
  and the provenance record** (source checkpoint, conversion notes,
  hashes), so regeneration is verifiable. Back up the bytes themselves
  only with a documented reason (for example, an upstream that vanished).
- **illustrative** sizing: tier 1+2 for the historical platform was well
  under 10 GB; a second on-prem copy plus one off-site copy covered the
  irreplaceable set comfortably.

### 10. Upgrade planning

Ordered by what changes the analysis, not by price:

1. **System RAM** — the coexistence gate (section 5). The historical
   128 GiB host could not co-resident the next-generation candidate pair;
   256 GiB was the projected fix. RAM is often the cheapest constraint to
   relieve.
2. **GPU interconnect / platform ceiling** — Gen4→Gen5 lanes or NVLink-
   class interconnect changes the multi-GPU placement math entirely
   (section 7). On consumer boards the ceiling is fixed by the platform.
3. **VRAM per card** — moves the context/precision frontier (sections 3–4)
   more than raw card count does.
4. **CPU cores** — only for CPU-bound stages; the historical null result
   says GPU-bound serving does not care.
5. **Storage** — capacity and device separation; cheap, and it removes
   cold-load and retention friction early.

## Guidance for less expensive hardware

The architecture is useful without dual flagship GPUs:

- **One consumer GPU (16–24 GiB class)**: run one lane. Scale the context
  budget down with the KV formula (section 3): at 12 KB-class per-token
  KV, a 32K-token budget is ~0.4 GB while 256K is ~3.2 GB — the context
  decision dominates. Reduce the concurrency budget until measured peak VRAM
  leaves headroom (section 4's rule). Expert tiering may be unavailable or
  counterproductive at this size; prefer smaller quantization classes or
  smaller models over tiering gymnastics.
- **64 GiB-class system RAM**: coexistence of two large packs is off the
  table (section 5's math gets worse, not better); run one lane at a time
  or one lane plus a small companion model. Keep the OS floor explicit.
- **No dedicated model NVMe**: acceptable; separate *logically* at minimum
  (separate directory, known I/O neighbor) and remember cold loads compete
  with whatever else that device serves.
- **CPU-only**: mode A of this repository (validation, dry-runs, quality
  gate) needs no GPU at all. CPU *inference* at this model class is
  outside this repository's measured evidence; do not extrapolate the
  workstation numbers to it.
- **What does not change**: loopback-only discipline, lane isolation,
  bounded restarts, inventory/manifest hygiene, change control, and the
  headroom rules. Those are hardware-independent.

## Limitations of this document

- Every measured figure is single-host, campaign-era (2026), and
  engine-specific; none is a universal hardware claim.
- The reference platform's DIMM configuration (quad-channel, 4 × 32 GB DDR4
  ECC RDIMM — Kingston KSM32RD8/32MFR; slots DIMMC1/DIMMD1/DIMG1/DIMMH1) is
  confirmed by current system inspection (2026-12-15): all four modules
  configured at **3200 MT/s**. DDR4-3200 is also the module rated spec; the
  owner confirms no physical hardware changes between benchmark
  configurations; campaign-era artifacts do not log memory speed.
- The patched/enabled PCIe peer-to-peer configuration is non-stock. The
  campaign-era driver (620.70.06, DEC4/DEC5/DEC7/DEC8) is the upstream
  **QuixiAI/open-gpu-kernel-modules** fork (Eric Hartford, derived from the
  tinygrad P2P work), commit `40b9ec2a177433fa9c22c9c96295ef177661caed`
  (2026-11-28, clean tree); the retained compiled `nvidia.ko` and the
  installed one are SHA-256-identical (full module hash in the private
  provenance record), so installed-module provenance is **strongly
  established**. The historical 615.71.09 driver (DEC1/Nov-30 era) used a
  separate `EKI-INDRADI/open-gpu-kernel-module-ai-patch` checkout with local
  CXL changes — do not attribute QuixiAI 620.70.06 to pre-installation
  campaigns. Current bidirectional P2P read/write is independently confirmed
  (`topo -p2p r`/`w` OK); the owner confirms P2P was enabled throughout
  benchmarking. **No stock-versus-patched comparison is claimed** (no
  retained local stock-vs-patched measurement exists), and upstream
  benchmark results are not incorporated. The owner's contribution is
  deployment/configuration/measurement, not authoring the kernel module.
- Both RTX 5090 cards run non-stock LACT tuning (owner-configured VRAM
  overclock + custom fan curves; GPU0 is an MSI board, GPU1 is a PNY board).
  Current inspection reports a 14501 MHz memory clock (14701 max) — spot
  readings, NOT sustained benchmark clocks; exact overclock offsets must not
  be inferred from them and historical per-campaign applicability is under
  separate investigation, not retained in artifacts. No stock-performance
  claim is made.
- Current system inspection, owner-confirmed historical configuration, and
  independently retained campaign-specific configuration are three distinct
  evidence classes and are not collapsed. No private hostnames, usernames,
  filesystem paths, GPU UUIDs, or hardware serial numbers are published.
- Theoretical and illustrative figures state their assumptions inline;
  recompute them for your hardware before planning around them.
- Gaps are recorded, not papered over: GPU 1 VRAM bandwidth was never
  measured; campaign clock/throttle telemetry did not exist; one
  multi-GPU retest on the newest engine era was skipped. See
  `bench/README.md` for the full evidence-boundary statement.
# Reference architecture

This document describes the reference architecture this repository implements:
how to run self-hosted LLM inference on a single Linux workstation with
production-shaped discipline — isolated serving lanes, loopback-only
endpoints, bounded restarts, deliberate capacity budgets, and change control
you can roll back.

**What this is:** a deployable reference pattern, generalized from real
operational experience on a dual-GPU workstation, plus the evidence and
decision records behind its design choices.

**What this is not:** a product, a hosted service, a client engagement, or a
claim that any configuration here is universally optimal. The inference
engine discussed in the examples and decision records is third-party work
(see the attribution section of the README); the contributions documented
here are deployment, configuration, measurement, and operations.

## The architecture at a glance

![Reference architecture: a Linux host boundary contains an optional UI layer
that talks over loopback to two systemd serving lanes; lane A is pinned to
GPU 0 (endpoint 127.0.0.1:8081) and lane B to GPU 1 (endpoint
127.0.0.1:8082). Below them: per-GPU VRAM budgets, system RAM used for
expert tiering, and dedicated NVMe model storage. A dashed monitoring box
marks a separate project boundary.](diagrams/reference-architecture.svg)

*Equivalent written explanation.* Inside one Linux host, two systemd serving
lanes run as independent services. Lane A is pinned to GPU 0 and serves an
OpenAI-compatible API on `127.0.0.1:8081`; lane B is pinned to GPU 1 and
serves `127.0.0.1:8082`. Each lane is a separate process tree with its own
service user, sandboxing, restart policy, concurrency budget, model pack,
and VRAM budget. An optional UI layer (container or host process) talks to
the lanes over host loopback only. Model packs live on dedicated NVMe
storage, separate from the OS disk; system RAM holds expert-tiered weights
and a reserved budget. Monitoring is a separate concern with an explicit
boundary (below). The two lanes fail, restart, and are upgraded
independently; neither depends on the other for liveness.

## Supported operating modes

The repository supports three modes, positioned honestly:

| Mode | Status in this repository | What you get |
|---|---|---|
| **A. CPU-only validation** | Implemented and validated here | The full quality gate (`scripts/check`), example dry-runs, disclosure audit, negative controls — no GPU, no model download, no network |
| **B. Single-GPU serving** | Documented reference pattern (guide + single-lane template) | The lane pattern generalized to one GPU; adapt and validate on your hardware. A fully validated consumer-GPU run is deliberately not claimed |
| **C. Multi-GPU independent lanes** | Documented pattern + historical measured evidence | The lane model with per-GPU isolation, plus the measured tradeoffs that shaped it. Not a plug-and-play recipe: the dual-GPU evidence is engine-era-specific and single-host |

Mode A exists so that anyone — including CI — can exercise the repository's
executable content without inference hardware. It validates configuration
structure, example behavior, documentation links, and disclosure hygiene. It
does **not** run inference, and it never pretends to.

Modes B and C share one template: a lane is a lane. Mode C is mode B with a
second (or Nth) lane and the discipline of keeping lanes independent.

## Component responsibilities and separation

- **Serving lanes** own inference: model loading, KV-cache allocation,
  request scheduling, endpoint serving. One lane = one GPU = one process
  tree = one restart domain.
- **Model storage** owns pack persistence: dedicated NVMe, separate from the
  OS disk. Lanes read packs at start; storage failures affect every lane
  reading from them (a shared dependency, stated plainly).
- **The UI layer** is optional and stateless apart from its own database.
  It consumes lane endpoints; it never owns GPU state.
- **Monitoring** is a separate project boundary. This repository documents
  where engine-level and host-level metrics would plug in, but ships no
  monitoring stack (see "Monitoring integration boundary" below).
- **Backup and power** are operations concerns with their own chapter and
  example scripts; they observe and plan, they do not serve.

## GPU assignment and lanes

The reference model assigns **one GPU per lane, permanently**:

- Assignment is explicit per lane (the engine's GPU selection flag plus a
  per-lane environment variable), never auto-detected at start time. A lane
  that cannot get its assigned GPU must fail loudly, not silently grab
  another GPU.
- GPUs are **not pooled**. Consumer GPUs in this class have no NVLink; VRAM
  on GPU 0 is not available to a process on GPU 1, and aggregate VRAM is a
  planning fiction unless your engine explicitly splits a model across
  devices (see decision record 002 for why that was evaluated and not
  adopted).
- Why not one shared server for all consumers: a shared server couples
  unrelated workloads (concurrency, model choice, upgrade cycles) into one
  failure and change domain. Lanes decouple them. The measured historical
  evidence for two independent instances is in decision record 001.

## Process isolation

Each lane runs as:

- a **dedicated unprivileged service user** (all lanes can share one
  service user; per-lane users are a valid stronger variation),
- a **sandboxed systemd unit**: `NoNewPrivileges`, restrictive `UMask`,
  private `/tmp`, protected home/system paths,
- its own **cgroup and restart domain**: `Restart=on-failure` with a
  bounded start limit, so a crash-looping lane stops and waits for a human
  instead of consuming restart cycles,
- its own **environment files**, so a lane misconfiguration cannot leak into
  another lane.

Isolation is not free: each lane carries its own weights, KV allocation,
and runtime overhead in VRAM and RAM. The capacity math lives in
`hardware-reference.md`.

## Endpoint allocation

Loopback-only endpoint discipline:

- Serving endpoints bind `127.0.0.1` (or `::1`) and distinct ports. Example
  values in this repository: lane A `127.0.0.1:8081`, lane B
  `127.0.0.1:8082`. They are examples, not assignments you must copy.
- Distinct ports per lane because consumers address lanes individually; a
  shared port would reintroduce the coupling lanes exist to remove.
- **Container loopback is not host loopback.** A container on a bridge
  network has its own `127.0.0.1`; it cannot reach a host-loopback bind.
  The UI-layer example in `examples/docker/` documents the two viable
  network models and why the shipped one uses host networking. Do not
  "fix" connectivity by rebinding serving endpoints to `0.0.0.0`.
- Publishing a serving endpoint beyond loopback is a deliberate exposure
  decision with an authentication story, not a debugging shortcut.

## Service dependencies

- `RequiresMountsFor=` on the model storage root: if storage is not
  mounted, the lane refuses to start instead of failing obscurely (or worse,
  serving from a wrong directory).
- Startup guards in the unit template print readable journal messages when
  a prerequisite is unmet (mountpoint guard; mutex guard against a known
  competing unit).
- No `network-online` dependency: binding a loopback endpoint does not
  require the network to be up. Lane startup ordering depends on storage,
  not on the internet.

## Storage requirements

- **Dedicated model storage**, separate from the OS disk. Model packs in
  this class run tens of gigabytes each (examples in `hardware-reference.md`);
  the I/O path matters for cold-load times, and a serving workload should
  not compete with OS paging for the same spindles/volumes.
- Mount options that reduce pointless writes (for example `noatime`) are a
  reasonable default for read-mostly model storage; decide deliberately.
- Keep an inventory + checksum manifest of packs (example script in
  `examples/scripts/model-inventory.sh`) so drift and corruption are
  detectable, and so restore rehearsals have something to verify against.

## Resource budgets

Per lane, four budgets interact (full worked math in `hardware-reference.md`):

1. **VRAM per GPU**: resident weights + KV-cache allocation + runtime
   overhead + expert-cache residency, with headroom left for fragmentation
   and transient graphs. VRAM headroom is per GPU; it does not pool.
2. **System RAM**: expert-tiered weights (when the engine tiers
   mixture-of-experts (MoE) experts
   into RAM), a reserved budget for the OS and page cache, and any
   co-located workloads. Total RAM capacity gates whether two large packs
   can coexist at all — a measured historical infeasibility case is decision
   record 006.
3. **CPU**: engine worker pools scale with cores. Historical measurement on
   the reference platform showed zero effect from scaling pool workers
   8→15→23→31 on GPU-bound workloads — a clean negative result: the CPU was
   not the bottleneck, and spec-sheet heroics were wasted effort.
4. **Power and thermals**: sustained inference loads approach card power
   limits; cooling and PSU headroom are capacity-planning inputs, not
   afterthoughts. UPS-driven shutdown policy lives in
   `docs/operations/backup-and-power.md`.

## Model selection considerations

- **Quantization format** trades VRAM against measured throughput and
  behavior changes: draft-acceptance shifts, identity failures, and decode
  regressions are real, measured outcomes (decision records 003–005 and the
  historical evidence in `bench/README.md`), not theoretical risks.
- **Pack provenance** matters: an engine author's public pack and a
  third-party public checkpoint converted locally are different artifacts
  with different provenance stories; the historical reference deployment
  ran one of each on the two lanes and kept the locally converted pack on
  one lane for measured tool-reliability reasons (decision record 005).
- **Drafter dependencies**: speculative decoding configurations may depend
  on a separate drafter checkpoint; treat it as a versioned dependency of
  the lane, inventoried like the pack itself.
- **Size vs capability**: bigger is not automatically better for your
  workload; the production-gate story (record 005) is the canonical
  reminder that the fastest measured configuration lost to a reliability
  requirement.

## Context-window sizing

Context length scales KV-cache memory linearly. The historical reference
configuration served a 1M-token context on a single 32 GiB card (32,607 MiB) with int8 KV
at 12,189 bytes per token (≈12.19 KB decimal per token) — the decomposition
and the fp16 alternative (ratio 1.814, not 2.0) are worked out in
`hardware-reference.md` and decision record 003. Two cautions that ship
with the number: quality at extreme context was validated by retrieval only
(no long-context reasoning evaluation exists), and single-night, single-host
measurements do not generalize.

## Request concurrency

- Concurrency is a **per-lane budget** (`--max-running`-class settings),
  sized against the lane's VRAM and latency headroom — not against user
  demand alone. The historical reference deployment ran 2 on one lane and 4
  on the other, after measuring headroom; eight slots were explicitly not
  authorized on the higher-concurrency lane at the time.
- Distinguish **offered** load from **active** slots when reading any
  concurrency result; the historical campaign data does both, and mixing
  them misrepresents saturation behavior.
- Measured scope: up to 8 slots on short prompts; no sustained
  long-output concurrency data exists. Anything beyond that is unmeasured
  territory — say so if you operate there.

## Failure boundaries

- **Lane crash**: one lane's restart domain contains it. The other lane
  keeps serving; the bounded start limit prevents crash-loops from
  consuming resources indefinitely.
- **Storage failure**: every lane reading packs from the affected storage
  is affected. This is the shared dependency; mitigate with inventory,
  checksums, and restore rehearsal — not with lane isolation.
- **Host-level events** (power loss, kernel/driver failure): the UPS-driven
  shutdown policy and boot-recovery decision govern. The historical
  reference deployment initially kept serving units boot-disabled — a
  recorded gap; the lesson is to make the boot-recovery policy an explicit,
  documented decision either way.
- **Driver/runtime changes** are host-wide events with their own rollback
  kit discipline (`docs/operations/troubleshooting.md`).

## Change management

Serving changes follow the pattern in `docs/operations/service-management.md`:

1. dated snapshot of the unit/env/build state before the change,
2. one class of change at a time (unit, environment, engine build),
3. pre-change verification and post-change acceptance checks,
4. a rehearsed rollback path,
5. a recorded decision (what, why, verification results).

The production-gate decision record (005) is the worked example of step 3
doing its job: a faster candidate failed an acceptance gate and stayed out
of production.

## Operational recovery

- **Restore rehearsal** on a schedule (`examples/scripts/restore-rehearsal.sh`
  pattern): an unrehearsed restore is a hypothesis.
- **Inventory + checksums** (`examples/scripts/model-inventory.sh` pattern)
  make corruption and drift detectable.
- **Rollback kits** for driver/runtime changes: keep the previous known-good
  artifacts (packages, configs, unit snapshots) outside the serving path.
- **Boot-recovery policy**: decide and document whether lanes start at boot
  (enablement) or start manually, and what the recovery procedure is.

## Monitoring integration boundary

This repository deliberately ships **no monitoring stack**. Monitoring
content (metrics collectors, dashboards, alerting) belongs to a companion
project outside this repository (not published with it); here the boundary
is documented so integrators know where to plug in:

- **Engine-level**: serving engines in this class commonly expose a
  `/metrics`-style endpoint (queue depth, KV utilization, token rates).
  Scraping it is an engine-version-dependent integration; verify against
  your engine's documentation. The historical reference deployment did not
  scrape engine metrics during its measurement campaigns — recorded as a
  gap, not hidden.
- **Host-level**: GPU utilization/VRAM/temperature/power and system
  telemetry are standard exporter territory; the reference platform used a
  read-only textfile-collector pattern (atomic writes, read-only sources),
  documented in that companion project (outside this repository).
- **What this repo does ship**: the discipline that metrics are
  read-only, atomic, and label-hygienic (no private hostnames or device
  identities in metric labels), plus the honest note that campaign-era
  measurements lacked clock/throttle telemetry and cannot be retro-fitted.

The operational detail behind this boundary — the metric catalog, what
was verified during the campaign era versus what requires additional
instrumentation, and the label-hygiene rules for any integration — lives
in [`operations/monitoring-integration.md`](operations/monitoring-integration.md).

## What scales independently

- **Lanes**: concurrency budget, model pack, context limit, engine version,
  restart cadence — all per lane. Two lanes can run different models at
  different concurrency on the same host.
- **GPUs**: capacity arrives as *more lanes* (aggregate throughput for
  independent work), not as pooled memory.
- **System RAM and storage I/O**: shared. They do not scale per lane; they
  gate coexistence and cold-load times respectively.
- **The UI layer**: scales with its own state, independent of lanes.

## Tradeoffs: single instance vs independent lanes vs multi-GPU placement

All historical figures below are from the reference platform's 2026
campaign era, single-host, engine-specific; they are evidence for the
decision framework, not universal claims.

- **Single serving instance** (one engine, one GPU): simplest budgeting,
  one failure domain, one change domain. Right answer for one consumer or
  one workload class.
- **Independent GPU lanes** (one engine per GPU): measured historical
  aggregate for simultaneous independent work was **1.93×** a single
  instance (1691.3 vs 878.0 tok/s on a 128K retrieval workload; scope:
  short outputs, 118–125 completion tokens — not continuous batching).
  Costs: duplicated weights/KV/runtime per lane, more change domains to
  manage. Decision record 001.
- **Multi-GPU model placement** (splitting one model across GPUs):
  historically measured expert-split across two GPUs on a PCIe Gen4
  platform (no NVLink) traded **prefill gains up to ~1.8× at ≥250K context
  (1.82× at 1M) against decode regressions of 2.4–32.8% at 32K–500K**, the study-recorded
  corrected range (the shipped peer ladder's plotted range is 10.8–32.8% — findings F3); the
  mechanism quantified: 12.6–74.7% of decode expert reads crossed PCIe. Short-context
  dual-GPU int8 was notably worse. Decision record 002 covers expert
  placement versus tensor parallelism; **no tensor-parallel measurements
  exist on this platform** — TP is documented as evaluated-and-rejected on
  platform grounds, with zero local data, and no TP performance claim is
  made anywhere in this repository.

## Glossary

- **Serving lane**: one systemd-managed inference service instance pinned
  to one GPU, with its own endpoint, model pack, concurrency budget, and
  restart domain.
- **Loopback-only endpoint discipline**: serving endpoints bind
  `127.0.0.1`/`::1`; exposure beyond loopback is a deliberate, documented
  decision.
- **Model pack**: a quantized/converted model artifact in an engine's pack
  format. Referenced by provenance category in this repository, never
  redistributed.
- **Expert tiering**: keeping MoE expert weights in system RAM and
  promoting them to VRAM as needed, per engine support.
- **KV cache**: per-session key/value state whose size scales with context
  length; precision (int8 vs fp16) is a capacity/throughput tradeoff
  (decision record 003).
- **Speculative decoding / drafter**: a small draft model proposes tokens
  the main model verifies; acceptance rate determines the speedup
  (decision record 004).
- **Acceptance gate**: a measured reliability requirement a candidate
  configuration must pass before production adoption (decision record 005).
- **Fixture mode / synthetic fixtures**: KB-scale fake inputs that exercise
  code paths deterministically without models, GPUs, or real data.
- **The RC1 study**: the historical benchmark study whose sanitized evidence
  track is integrated at `docs/performance/` (boundary rules:
  `bench/README.md`).
- **Reference workstation**: the sanitized dual-GPU workstation the
  historical evidence comes from (`hardware-reference.md`).
- **MoE (mixture-of-experts)**: model architecture whose weights split
  into experts routed per token; expert tiering places expert weights in
  system RAM and promotes them to VRAM as needed (engine-dependent).
- **NUT (Network UPS Tools)**: the Linux UPS monitoring/shutdown stack
  (`upsd`, `upsmon`, `upsc`) whose status format the power examples parse.
- **PLE / GDN / FC1**: engine-internal or campaign-internal labels from
  the historical evidence (an expert-tiering table; an auto-tuner split
  behavior; a comparison-context identifier). No public expansion exists;
  they appear only where the source evidence uses them.
- **measured-historical / verified-at-assessment / theoretical /
  illustrative / owner-reported**: the five evidence classifications used
  throughout this repository (canonical table in `hardware-reference.md`).
  Decision records additionally use scoped historical labels —
  operational-historical and platform-historical (measurement-backed
  scoped variants of measured-historical) and methodological-historical
  (the capacity-planning worksheet: a recorded methodology artifact, not
  a measurement). The canonical five above remain the classification
  table; the scoped labels are glossary-level variants, not new classes.
  Measured figures carry their campaign-era and single-host caveats;
  theoretical figures show their assumptions; owner-reported details lack
  independent verification.

## Limitations of this architecture document

- Single-host evidence base; campaigns were single-night in places and
  engine-era-specific in others. Every figure above carries that caveat by
  reference to its decision record or `bench/README.md`.
- The reference engine is third-party; flags and behaviors quoted anywhere
  in this repository are version-labeled and must be re-verified against
  your engine build.
- Consumer-class hardware assumptions (no NVLink, PCIe-attached GPUs,
  workstation RAM ceilings) shape most tradeoffs here; datacenter
  interconnects change the analysis, and this document does not cover them.
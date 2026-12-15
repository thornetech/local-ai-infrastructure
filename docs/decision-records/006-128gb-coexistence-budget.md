# 006 — System-memory coexistence and capacity planning (128 GiB budget)

Status: adopted (historical reference deployment; the coexistence promise
was withdrawn by measurement). Evidence era: 2026 campaign era, single
host, engine-specific.

## Context

The reference workstation has 128 GiB DDR4 (123 GiB online; DIMM
population four 32 GiB modules — owner-reported, not independently
verified). The two-lane architecture tiers MoE experts into system RAM
(engine-dependent), so system RAM is a serving resource, not just OS
headroom. The next-generation campaign wanted two large candidate packs
co-resident on the host.

## Problem statement

Can system memory host both lanes' expert-tiered weights plus the OS and
monitoring floor simultaneously — and if not, what is the planning method
that catches this before a campaign wastes GPU hours?

## Constraints

- 123 GiB online (firmware/kernel reservations).
- Engine expert-tiering tables and complements consume tens of GiB per
  lane class (historical: ~20 GiB PLE/RAM table class plus expert
  complement; ~17.5 GiB of experts tiered in RAM on production lanes).
- Measured MemAvailable floor under load: **13.4 GiB**.
- GPU hours on this platform are owned by the owner's production
  schedule; failed coexistence attempts cost more than planning does.

## Alternatives considered

1. **Promise coexistence at 128 GiB.** Rejected by measurement: peak
   demand **114.6 GiB** against the 13.4 GiB MemAvailable floor — the
   arithmetic does not close with margin, and the campaign measured the
   collapse behavior directly (250K-context conversational −71.6% in one
   comparison context: RAM-expert collapse).
2. **Serialize the lanes (one large pack resident at a time).** Capacity
   loss; acceptable fallback, not the goal.
3. **Upgrade system memory to 256 GiB (projected fix, deferred).**
   Theoretical projection: resolves the measured deficit; not measured
   on this host.

## Evidence available

- measured-historical: coexistence peak demand 114.6 GiB vs MemAvailable
  floor 13.4 GiB at 128 GiB total → **coexistence infeasible**. These
  prose figures are campaign-record values; the shipped dataset's
  coexistence row (M110/NGC-005) carries a separate estimate — 147 GiB
  peak demand vs ~117 GiB available — as ESTIMATED. The verdict rests on
  partial-load operation: the E-phase full-load soak was deferred at a
  guard WARN (defer-not-abandon), so full-load coexistence is UNMEASURED
  and 114.6 GiB is a conservative lower-bound demand measurement.
- measured-historical (labeled by comparison context, because the figures
  span two contexts): MXFP8 candidate rejection — mean decode **−24.1%**
  vs NVFP4 (FC1 comparison context); 250K conversational **−71.6%**
  (q4opt decision-register context); identity failures; VRAM 98.1% of
  card; small-n tool-class quality gain (n=204/n=660), CIs disjoint.
- theoretical: 256 GiB projection to resolve coexistence (stated as
  projection, not measurement).
- methodological-historical: the campaign's capacity-planning worksheet
  (sum peak demands, subtract a realistic OS floor, compare against total)
  is the reusable artifact; this record generalizes it.

## Decision

- **Do not promise coexistence at 128 GiB.** Plan every co-residency
  claim against measured peak demands plus an explicit OS floor.
- Institutionalize the planning method: sum peaks → subtract floor →
  compare against total RAM → if the margin is thin, serialize or
  upgrade, and say which.
- Treat 256 GiB as the upgrade path when coexistence becomes a
  requirement (upgrade-planning order in `hardware-reference.md`).

## Consequences

- Positive: no repeated GPU-hour waste on arithmetic that cannot close;
  a reusable capacity-planning method; honest capacity statements.
- Negative: when two large packs exceed the budget, lanes are scheduled
  or serialized — a real capacity cost the hardware cannot buy back at
  this RAM size.
- Documentation: every coexistence claim in this repository now carries
  its peak-demand arithmetic or is labeled theoretical.

## Limitations

- Single-host measurement; the 13.4 GiB floor is load-state-specific.
- The 256 GiB projection is unmeasured on this host.
- MXFP8 figures span two comparison contexts and are labeled accordingly;
  accuracy cells were n=1 (exploratory).
- Engine tiering behavior is engine-version-specific; another engine's
  RAM profile changes the arithmetic.

## Conditions that would justify revisiting

- 256 GiB installed and coexistence measured (converts the projection
  into evidence).
- Engine tiering changes that reduce peak RAM demand per lane.
- Workload consolidation to a single large pack (coexistence question
  dissolves).
# Backup and power

What to back up, how to verify it, how to rehearse restoring it, and how
power events are planned for. The example scripts in `examples/scripts/`
implement the planning, inventory, verification, rehearsal, and decision
patterns in harmless (dry-run, synthetic-fixture) mode; this chapter is
the policy around them.

## Backup classification

Classify every backup candidate before choosing tooling:

| Tier | Contents | Size class | Policy |
|---|---|---|---|
| 1 — Irreplaceable | Service configuration, unit files, lane definitions, inventory manifests, runbooks, decision records, keys *metadata* (never key values in the backup repo without encryption at rest) | KB–MB | Frequent, encrypted, off-host copy; restore-verified |
| 2 — Project data | Measurement results, sanitized evidence, dashboards-as-code, campaign summaries | MB–GB | Regular; encrypted; off-host copy optional per sensitivity |
| 3 — Regenerable bulk | Model packs, build trees, caches | GB–TB | Usually NOT duplicated: back up the **inventory + checksum manifest + provenance record** instead, so regeneration is verifiable. Duplicate bytes only with a documented reason (vanished upstream, expensive conversion) |

The classification is the design; tooling (restic-class encrypted
snapshot tools, rsync-class sync with guards, or anything else) is
implementation. The historical reference deployment used a tiered
encrypted snapshot design with retention policy and path-shape guards on
bulk syncs; the patterns, not the tooling, are what generalize.

## What backups must NOT contain

- Credential values in the backup repository unless the repository is
  encrypted at rest *and* the decryption key is managed separately (the
  backup repo's password living only on the backed-up host is a recorded
  weakness pattern; keep an off-host copy of the repository password).
- Conversation data, request logs, or anything private-evidence-class.
  This repository's examples never touch such data; your backups should
  exclude it deliberately, not accidentally.

## Backup verification

A backup that has never been verified is a hypothesis:

1. **Integrity check** on the repository (tool-native check command).
2. **Manifest recomputation**: stored checksums re-derived from stored
   bytes and compared (`examples/scripts/backup-verify.sh` pattern).
3. **Inventory comparison**: snapshot contents vs the expected tier
   inventory (did tier 1 actually capture the config set?).
4. Schedule it; record results. Verification failure is an incident, not
   a footnote.

## Restore validation (rehearsal)

- Rehearse restores on a schedule (quarterly is a common cadence) and
  after any tooling or layout change.
- Rehearse into a scratch target, verify checksums against the snapshot
  manifest, then discard (`examples/scripts/restore-rehearsal.sh`
  pattern). Never rehearse over live state.
- Time the rehearsal: restore duration is a recovery-time objective; if
  it exceeds what the incident window allows, the plan is wrong.
- Record what was restored, what was verified, and what remained
  unrecovered (for example: tier-3 packs regenerated from provenance
  instead of restored).

## Power-loss planning

Power events are a capacity-planning input, not a surprise:

- **UPS monitoring concepts**: telemetry (status, charge, estimated
  runtime, input transfer reason) sampled on an interval; classification
  (on-line / on-battery / bypass / unknown); thresholds that map state to
  action categories. `examples/scripts/power-monitor.sh` implements the
  observe-and-classify pattern against synthetic fixtures. Status
  classification follows the RFC 9271 (NUT) section 5.1 token set;
  recognized critical indicators (low battery, forced shutdown, alarm,
  overload) are reported as warnings, never silently becoming independent
  action triggers.
- **Controlled shutdown decision logic**: two-strike confirmation — act
  (recommend action) only on *confirmed* battery state below thresholds,
  never on line power, never on unknown state. Missing or unreadable
  telemetry is unknown (never zero, never headroom): with no valid
  below-threshold reading the decision claims no headroom, while ONE
  valid below-threshold reading confirms with the other field
  unavailable. Genuinely contradictory primary power-source information
  classifies UNKNOWN, and an invalid power-status observation breaks the
  confirmation sequence (best-effort reset, exit 1).
  `examples/scripts/shutdown-decision.sh`
  implements the decision pattern, **never executes shutdown in any
  mode**, and persists its strike state atomically (documented
  invocation model: a single sequential poller). Wiring a decision into
  actual shutdown automation is a deliberate, separately-authored step
  with its own failure analysis.
- **Thresholds are workload facts**: estimated runtime at discharge
  depends on load; measure it (or use the UPS's modeled runtime) rather
  than inheriting defaults.
- **Bypass is not protection**: UPS in bypass means no battery
  backing; treat as an alert condition.
- **Post-power procedures**: after an unclean shutdown, verify storage
  integrity, lane startup order, and endpoint binding before declaring
  recovery; the boot-recovery policy (service-management doc) governs
  whether lanes come up automatically.

## UPS policy watchdog pattern (historical, generalized)

The historical reference platform ran a small watchdog on a timer that:

- acted **only** on confirmed on-battery status (never on line power or
  unknown),
- required **two consecutive confirmations** before forced shutdown,
- logged every evaluation and action to a dedicated log,
- ran with restrictive permissions and no service-control powers beyond
  the shutdown decision itself.

Generalized: keep the decision logic separate from the execution
mechanism; keep the confirmation requirement; keep the log. The example
scripts here implement the decision half only.

## Failure cases and limitations of these patterns

- Manifest verification detects corruption and drift, not a compromised
  repository with rewritten manifests (pair with immutability/off-site
  copies per threat model).
- Apparent-size planning underestimates compression/sparse effects.
- Static power fixtures teach parsing, not real UPS behavior; real
  telemetry varies and unrecognized statuses must be treated as unknown.
- No encryption, off-site replication, or credential handling is shipped
  here by design; those are deployment decisions with their own failure
  analysis.

## Destructive-operation labeling

Operations in this domain that destroy state (pruning old snapshots,
`--delete` syncs, volume removal, rehearsal-target cleanup) are labeled
explicitly wherever they appear: in the examples they exist only as
documented warnings or bounded scratch cleanup; in your runbooks, label
them, test them against copies first, and never let a script invoke them
by default.
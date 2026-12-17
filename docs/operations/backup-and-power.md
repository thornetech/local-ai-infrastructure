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
| 1 (Irreplaceable) | Service configuration, unit files, lane definitions, inventory manifests, runbooks, decision records, keys *metadata* (never key values in the backup repo without encryption at rest) | KB–MB | Frequent, encrypted, off-host copy; restore-verified |
| 2 (Project data) | Measurement results, sanitized evidence, dashboards-as-code, campaign summaries | MB–GB | Regular; encrypted; off-host copy optional per sensitivity |
| 3 (Regenerable bulk) | Model packs, build trees, caches | GB–TB | Usually not duplicated: back up the **inventory + checksum manifest + provenance record** instead, so regeneration is verifiable. Duplicate bytes only with a documented reason (vanished upstream, expensive conversion) |

The classification is the design; tooling (restic-class encrypted
snapshot tools, rsync-class sync with guards, or anything else) is
implementation. The historical reference deployment used a tiered
encrypted snapshot design with retention policy and path-shape guards on
bulk syncs; the patterns, not the tooling, are what generalize.

## What backups must not contain

- Credential values in the backup repository unless the repository is
  encrypted at rest *and* the decryption key is managed separately (the
  backup repo's password living only on the backed-up host is a recorded
  weakness pattern; keep an off-host copy of the repository password).
- Conversation data, request logs, or anything private-evidence-class.
  This repository's examples never touch such data; your backups should
  exclude it deliberately, not accidentally.

## Backup verification

Treat an unverified backup as untested:

1. **Integrity check** on the repository (tool-native check command).
2. **Manifest recomputation**: stored checksums re-derived from stored
   bytes and compared (`examples/scripts/backup-verify.sh` pattern).
3. **Inventory comparison**: snapshot contents vs the expected tier
   inventory (did tier 1 actually capture the config set?).
4. Schedule it; record results. Treat a verification failure as an incident.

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

Power events are a capacity-planning input:

- **UPS monitoring concepts**: telemetry (status, charge, estimated
  runtime, input transfer reason) sampled on an interval; classification
  (on-line / on-battery / bypass / unknown); thresholds that map state to
  action categories. `examples/scripts/power-monitor.sh` implements the
  observe-and-classify pattern against synthetic fixtures. Status
  classification follows the RFC 9271 (NUT) section 5.1 token set;
  recognized critical indicators (low battery, forced shutdown, alarm,
  overload, battery replacement) are reported as warnings, never silently
  becoming independent action triggers. The full classification policy is
  in "UPS status classification policy" below.
- **Controlled shutdown decision logic**: two-strike confirmation: act
  (recommend action) only on *confirmed* battery state below thresholds,
  never on line power, never on unknown state. Missing or unreadable
  telemetry is unknown (never zero, never headroom): with no valid
  below-threshold reading the decision claims no headroom, while one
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

## UPS status classification policy (RFC 9271 section 5.1)

Canonical policy for the example power scripts and the historical
watchdog pattern below. Status tokens follow RFC 9271 (NUT) section 5.1:
`ALARM BOOST BYPASS CAL CHRG COMM DISCHRG FSD LB NOCOMM OB OFF OL OVER
RB TEST TICK TOCK TRIM`, plus the legacy `ON_LINE` alias (same online
semantics as `OL`). The example scripts classify in this order:

1. Any unsupported token: UNKNOWN, with the token(s) listed in the
   warning. Unrecognized tokens are never treated as healthy.
2. `NOCOMM` (no effective contact) or `OFF` (UPS off; does not react to
   public-power failure): UNKNOWN. Telemetry or protection cannot be
   trusted, whatever else the status claims.
3. Contradictory primary power-source information: UNKNOWN with an
   explicit warning. Contradictory sources never establish confirmed
   battery operation. Contradictory pairs: `OL`/`ON_LINE` with `OB`;
   `OL`/`ON_LINE` with `DISCHRG`; `OB` with `BYPASS`; `DISCHRG` with
   `BYPASS`; `CHRG` with `DISCHRG`. Unambiguous combinations are
   preserved: `OB` with `DISCHRG` or `CHRG`; `OL`/`ON_LINE` with `CHRG`;
   `OL`/`ON_LINE` with `BYPASS` (mains-derived; the unprotected-bypass
   semantics still win the classification).
4. Priority: battery (explicit `OB` only) > bypass > online (`OL`,
   `ON_LINE`). `DISCHRG` is a discharge indicator, not a primary source:
   RFC 9271 says it usually implies `OB` (with a documented `OFF`
   exception), but this conservative recommendation-only reference
   requires explicit `OB` evidence before an observation can contribute
   a battery confirmation. `DISCHRG` without `OB` classifies UNKNOWN
   with an insufficient-primary-source warning. `CHRG`, `COMM`, `BOOST`,
   `TRIM`, `CAL`, `TEST`, `TICK`, `TOCK`, and `RB` are indicators, never
   a state by themselves; indicator-only statuses are UNKNOWN.
5. `LB` (low battery), `FSD` (forced-shutdown sequence begun), `ALARM`
   (intervention required), `OVER` (overloaded), and `RB` (replace
   battery) are reported as warnings only. Treating any of them as an
   independent shutdown trigger would change the decision policy; make
   that change deliberately, not as a side effect.

An online status carrying condition indicators yields the narrow advisory
categories (`MONITOR_ADVISORY` in `power-monitor.sh`,
`ALL_CLEAR_WITH_ADVISORY` in `shutdown-decision.sh`) instead of an
unqualified all-clear.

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
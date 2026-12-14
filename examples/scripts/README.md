# Operations example scripts

Conservative, generic example patterns for backup planning, model
inventory, backup verification, restore rehearsal, power-state monitoring,
and shutdown *decision* logic. Every script:
- **defaults to a harmless mode**: it runs against the synthetic fixtures in
  `fixtures/` and performs read-only operations — with one documented
  exception: `shutdown-decision.sh` maintains a strike-state file under
  `$XDG_STATE_HOME/local-ai` or `$HOME/.local/state/local-ai` (outside
  the repository tree; see the script header and `--state-file`);
- **never performs a destructive action** — there is no `--force`, no
  `--delete`, no pruning, and no automatic host shutdown in any mode;
- **is CPU-only and network-free**, so the repository quality gate can run
  them anywhere;
- documents its failure cases below.

These are teaching patterns generalized from real operational practice.
They are **not** a backup product, a UPS policy engine, or a replacement
for the tools they map onto (restic, NUT). Read the safety invariants
before adapting anything.

## Scripts

| Script | Pattern it teaches | Default (dry-run) behavior |
|---|---|---|
| `backup-plan.sh` | tiered backup planning: classify sources into irreplaceable config / project data / regenerable bulk before any tooling exists | read-only scan of `fixtures/mini-tree` per `fixtures/backup-plan.conf`; prints a TSV plan manifest |
| `model-inventory.sh` | model inventory + SHA256SUMS manifest for drift detection and backup/restore comparison | read-only scan of `fixtures/model-store`; prints inventory + manifest |
| `backup-verify.sh` | verify backups by recomputing stored checksums against per-snapshot manifests | verifies the synthetic fixture repository (`fixtures/backup-repo`) |
| `restore-rehearsal.sh` | rehearse restores into a scratch directory and verify checksums — an unrehearsed restore is a hypothesis | restores the newest fixture snapshot into a TMPDIR scratch dir, verifies, removes only its own scratch dir |
| `power-monitor.sh` | parse power-state telemetry (NUT `upsc` format) and classify it; observe-and-report only | parses `fixtures/ups-status-*.txt`; prints state + recommendation category |
| `shutdown-decision.sh` | two-strike confirmation logic for controlled-shutdown *recommendations* | parses a fixture status file; prints a decision category and the recommended operator action |

Run any script with `--help` for its options. All exit 0 on success and
non-zero with a readable message on misuse or missing inputs.

## Safety invariants (by construction)

1. **No automatic host shutdown.** `shutdown-decision.sh` prints a decision
   and an operator recommendation; it never invokes `shutdown`, `poweroff`,
   `halt`, `reboot`, or service-stop commands — in any mode. The
   `safety-invariants` check in `scripts/check` statically enforces this
   across all example scripts. A real deployment wires the decision output
   into an operator workflow or a supervised automation you author
   deliberately; that wiring is out of scope for this repository.
2. **No interaction with real infrastructure by default.** Real UPS
   querying (`power-monitor.sh --upsc`) exists as a documented code path
   but is never exercised by the gate; the repository ships no UPS
   addresses, no backup destinations, no credentials, no production device
   identifiers.
3. **Fixtures are synthetic and stay that way.** Everything under
   `fixtures/` is filler text (kilobytes), clearly labeled. The gate hashes
   the fixture tree before and after dry-runs to prove the scripts do not
   modify it.
4. **Scratch cleanup is bounded.** `restore-rehearsal.sh` deletes only a
   directory it created itself via `mktemp` (and only when you do not pass
   `--keep-target`); it refuses to touch a user-specified non-empty target.

## Fixture layout

```
fixtures/
├── backup-plan.conf          # tier|path|glob|note plan lines
├── mini-tree/                # synthetic source tree for planning
│   ├── config/               # tier 1 example (app configuration)
│   ├── data/                 # tier 2 example (project records)
│   └── bulk/                 # tier 3 example (regenerable)
├── model-store/              # synthetic "packs" + one non-model file
├── backup-repo/              # synthetic snapshot repository
│   ├── snapshots.tsv         # id <TAB> date <TAB> tier <TAB> manifest path
│   └── data/<snapshot-id>/   # stored files + SHA256SUMS manifest
├── ups-status-ol.txt         # power fixtures (NUT upsc key: value format)
├── ups-status-onbattery.txt
└── ups-status-critical.txt
```

The synthetic repository format is intentionally tool-agnostic. To map
onto a real backup system: a [restic](https://restic.net/) repository's equivalents are
`restic check` (integrity of packed data), `restic snapshots` (inventory),
and `restic restore <id> --target <dir>` (rehearsal) — run those against a
copy of the repository first, and keep the manifest-recomputation idea for
any file-level backups you maintain separately.

## Adapting to a real deployment

- **backup-plan.sh**: replace fixture paths with real source roots in your
  plan file. Keep tier 3 (regenerable bulk) excluded from frequent runs
  unless a documented reason says otherwise; model packs are usually
  regenerable from upstream sources plus recorded checksums.
- **model-inventory.sh**: point `--model-dir` at real model storage. For
  multi-gigabyte packs, run under `nice`/`ionice` and expect I/O contention
  with serving reads; schedule inventories when load is low. Record the
  manifest beside the packs or in your backup index.
- **backup-verify.sh / restore-rehearsal.sh**: rehearse restores on a
  schedule (quarterly is a common cadence), not only after incidents. A
  rehearsal that has never been run is indistinguishable from no backup.
- **power-monitor.sh / shutdown-decision.sh**: thresholds (charge floor,
  runtime floor, confirmation count) are examples. Tune them to your UPS
  capacity, your load's runtime-at-discharge curve, and your tolerance for
  false positives. The two-strike pattern exists so a transient power
  event does not trigger a shutdown recommendation; it deliberately trades
  speed for confirmation.

## Failure cases and limitations

- **GNU/Linux tooling assumed**: `stat -c`, `sha256sum`, `du -cb`, `find
  -name`, `grep`/`sed` basic usage. macOS/BSD equivalents differ
  (`shasum -a 256`, `stat -f %z`); adapt before use off-Linux.
- **Checksum scope**: SHA256SUMS manifests detect corruption and drift;
  they do not detect a compromised backup store with rewritten manifests.
  Pair with immutable/off-site copies and access controls per your threat
  model (see `docs/operations/backup-and-power.md`).
- **SHA256SUMS format**: the restore-rehearsal manifest parser expects
  text-format SHA256SUMS (`sha256sum` default: `hash␣␣name`, plain
  filenames). Binary-mode manifests (`sha256sum -b`, `hash*name`) and
  escaped filenames (leading backslash) are not parsed; generate
  manifests with the default text format, as `model-inventory.sh` does.
- **Apparent sizes**: `du -cb` reports apparent bytes; plans based on them
  underestimate sparse-file or compression effects on real storage.
- **Power fixtures are static samples**: real UPS telemetry varies; the
  parsers handle the documented `upsc` key: value format only, treat
  unrecognized statuses as UNKNOWN, and treat non-numeric charge/runtime
  telemetry as unknown as well (never act on unknown state; unknown
  numeric fields are never treated as zero).
- **Not a policy engine**: the decision script models one confirmation
  pattern. Real UPS policies involve load state, time-of-day, operator
  presence, and coordination across multiple hosts — design those
  deliberately if you need them.
- **No encryption, no off-site logic**: this repository's examples stop at
  planning, inventory, verification, and rehearsal patterns. Encryption at
  rest, off-site copies, and credential handling are deployment decisions
  documented in the operations guide, not shipped here.
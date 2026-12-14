# Service management

How to run serving lanes as long-lived services without surprising
yourself: deployment planning, routine management, change control,
verification, version tracking, and rollback. The example unit template
lives in `examples/systemd/`; this chapter is the operating discipline
around it.

## Initial deployment planning

Before the first lane starts:

1. **Inventory the dependencies**: engine build (version + commit), model
   packs (paths + checksums), drafter checkpoints, storage mounts, service
   user, ports. Write them down; the inventory is the baseline every later
   change is measured against.
2. **Decide the boot-recovery policy explicitly.** Enablement at boot or
   manual start are both defensible; an *undocumented* choice is not. The
   historical reference deployment ran boot-disabled for a period and
   recorded the gap (a reboot left serving down); the lesson is the
   decision, not the setting.
3. **Create the service user and directory layout** per
   `examples/systemd/README.md` (dedicated unprivileged user;
   configuration directory group-restricted; model storage read-accessible).
4. **Verify the storage mount** is real and persistent (mount unit,
   `fstab`/`systemd.mount` entry, or equivalent). `RequiresMountsFor=`
   protects startup ordering; it does not create the mount.
5. **Set expectations for logs and metrics** before serving: where logs
   land, what verbosity the engine runs at, who consumes them.

## Routine service management

Daily operations are boring on purpose:

```sh
systemctl status serving-lane@lane-a.service        # state + recent logs
journalctl -u serving-lane@lane-a.service -f        # follow logs
systemctl restart serving-lane@lane-a.service       # restart one lane
ss -tlnp | grep 8081                                # endpoint sanity (loopback only)
```

- Check the **start-limit state** after any restart storm: a unit that hit
  `StartLimitBurst` stays failed until `systemctl reset-failed` plus a
  human decision. That is the designed behavior, not a bug.
- Verify **loopback-only** binding periodically (`ss -tlnp`); endpoint
  discipline decays silently if nobody checks.
- Watch **lane asymmetry**: one lane healthy, one degraded is the normal
  failure shape of isolated lanes; compare statuses, not just one.

## Configuration change control

Every change to units, environment files, engine builds, or packs follows
the same loop:

1. **Snapshot** the current state with a dated suffix or into a dated
   directory outside the live tree (unit files, env files, build
   metadata, pack checksums).
2. **Change one class at a time.** Unit change ≠ environment change ≠
   engine build change ≠ pack change. Bundling makes rollback ambiguous.
3. **Pre-change verification**: the snapshot exists and is restorable
   (test the restore path at least occasionally); the planned change is
   written down (what, why, expected effect).
4. **Apply**: edit, `systemctl daemon-reload` (unit changes), restart the
   affected lane only.
5. **Post-change acceptance** (below).
6. **Record**: what changed, why, verification results, rollback artifact
   location. The decision records in this repository are the model:
   context, decision, consequences, limitations.

## Pre-change verification

- Snapshot verified restorable (not just present).
- Current lane state captured: `systemctl status`, endpoint check, one
  smoke request if the workload allows.
- Disk space for the new state (builds, packs, logs).
- For engine-build changes: the candidate's known issues reviewed
  (changelog/release notes), and the acceptance gate defined *before*
  measuring (decision record 005's pattern: the gate is not negotiable
  after the fact).

## Post-change acceptance

- Service reaches `active (running)` and stays there through the start
  limit window.
- Journal shows clean startup: guards passed, model loaded, endpoint
  bound (loopback only).
- Endpoint responds to a smoke request appropriate to the lane's
  concurrency budget.
- No regression in the lane's observable behavior (latency class, error
  rate) compared with the captured pre-change baseline.
- For reliability-sensitive workloads: the **acceptance gate** runs before
  adoption, not after (decision record 005).

## Version tracking

Track, per lane: engine version/commit, pack identity (path + checksum +
provenance category), drafter checkpoint identity, unit/env file snapshot
dates, and the OS/driver generation. The inventory script pattern
(`examples/scripts/model-inventory.sh`) covers packs; the same manifest
idea covers configurations. "Which version is production?" should have a
one-command answer.

## Rollback preparation

- At least one **known-good snapshot set** per lane, outside the live
  tree, with a dated name.
- The rollback procedure written down: restore snapshot → `daemon-reload`
  → restart → re-verify acceptance. It is only real if exercised; the
  restore-rehearsal script pattern (`examples/scripts/restore-rehearsal.sh`)
  is the rehearsal habit.
- For engine builds: keep the previous build tree and its metadata
  (commit, flags, binary hashes) outside the serving path — the historical
  reference deployment kept driver rollback kits the same way.
- **Destructive-operation warning**: rollback that deletes state (clearing
  caches, removing failed builds) must be labeled in the runbook and
  tested against copies first. The examples in this repository never do.

## Log discipline

- Default sink: journald via unit stdout/stderr. Query by unit, boot,
  priority. Persistent journald + distro logrotate for system logs is the
  baseline.
- **Append-file logs need rotation entries.** Engine log files outside the
  journal do not rotate themselves; the historical reference deployment
  recorded missing logrotate entries for append-file logs as a real gap.
  If your engine appends to files, add rotation (size or time based,
  compress, keep bounded) and verify it by watching the files age.
- Verbosity: high-volume decode-interval logging floods journals. Prefer
  engine-side verbosity controls; do not solve verbosity by suppressing
  the journal.
- Privacy: never log request payloads or credentials at default
  verbosity; review engine log levels against your privacy requirements.

## What this chapter does not cover

- GPU allocation and endpoint policy: `gpu-allocation.md`.
- Backup, power, and shutdown policy: `backup-and-power.md`.
- Failure diagnosis: `troubleshooting.md`.
# Systemd serving-lane examples

Generic, adaptable reference configurations for running one inference
"serving lane" per GPU as a hardened systemd service. These are **reference
configurations**, not drop-in production files: every path, user, port, and
engine argument is a placeholder or an explicitly labeled historical example
value.

Contents:

| File | Purpose |
|---|---|
| `serving-lane@.service` | Template unit: one instance per lane (`lane-a`, `lane-b`, ...) |
| `lane-defs/common.env` | Shared configuration (engine binary path, model storage root) |
| `lane-defs/lane-a.env` | Lane definition: GPU 0, example port 8081, concurrency 2 |
| `lane-defs/lane-b.env` | Lane definition: GPU 1, example port 8082, concurrency 4 |

Design context (why lanes, why these directives): `docs/architecture.md` and
decision record [`docs/decision-records/001-two-lanes-one-gpu-each.md`](../../docs/decision-records/001-two-lanes-one-gpu-each.md).

## Installation layout (reference)

```
/opt/local-ai/engine/bin/serving-engine     # engine build; literal program path
                                            # in the unit (placeholder)
/srv/local-ai/models/                        # mount point + model directory
                                            # (placeholder; may differ)
/etc/local-ai/serving-lanes/common.env       # shared configuration
/etc/local-ai/serving-lanes/lane-a.env       # lane definitions (one per lane)
/etc/local-ai/serving-lanes/lane-b.env
```

One-time setup as root, run from this directory (`examples/systemd/`) and
adjusting paths to your deployment:

```sh
# Dedicated unprivileged service user for all lanes.
sudo useradd --system --home-dir /srv/local-ai --shell /usr/sbin/nologin local-ai

# Configuration directory: root-owned, group-readable by the service user.
sudo install -d -o root -g local-ai -m 0750 /etc/local-ai/serving-lanes

# Install the unit and the lane definitions. Ownership and mode are set by
# install itself (chown/chmod after install would race a fresh glob and
# miss the ownership goal on first run).
sudo install -D -m 0644 serving-lane@.service /etc/systemd/system/serving-lane@.service
sudo install -o root -g local-ai -m 0640 \
     lane-defs/common.env lane-defs/lane-a.env lane-defs/lane-b.env \
     -t /etc/local-ai/serving-lanes/

sudo systemctl daemon-reload
```

Then start a lane and verify:

```sh
sudo systemctl start serving-lane@lane-a.service
systemctl status serving-lane@lane-a.service
journalctl -u serving-lane@lane-a.service -n 50
ss -tlnp | grep 8081   # expect 127.0.0.1:8081 only (loopback-only discipline)
```

## Service user

All lanes run as one dedicated system user (`local-ai` here; your choice).
Rationale: lanes are mutually isolated from user sessions and from each
other's filesystem state; `UMask=0077` plus group-restricted configuration
keeps anything they write owner-only. A per-lane user is a valid variation
(stronger isolation, more management overhead); the template works with
either. The service user needs read (and for some engines, write to cache
directories) access to the model storage root and the engine binary.

## Directive-by-directive

### `[Unit]`

- **`Description=... (%i)`**: `%i` is the instance name (lane-a, ...), so
  each lane gets a distinct journal identity.
- **`RequiresMountsFor=/srv/local-ai/models`**: hard dependency on the model
  storage mount. If the filesystem is not mounted, systemd refuses to start
  the unit instead of letting the engine fail obscurely (or worse, start
  against a wrong/empty directory). The mount-point path must match
  `MODEL_MOUNT_POINT`, and the guard checks `MODEL_STORAGE_DIR` beneath
  it; `scripts/check` enforces both synchronizations.
- **`StartLimitIntervalSec=600` / `StartLimitBurst=3`**: bounded restart
  behavior: 3 starts per 600 s window, then the unit stays failed. This is
  the loop guard: a crash-looping engine stops consuming restart cycles and
  waits for a human.

### `[Service]`

- **`Type=exec`**: the engine stays in the foreground; systemd tracks the
  main process directly (cleaner signal handling than `Type=simple` + fork
  wrappers). If your engine requires a supervisor wrapper process, keep
  `Type=exec` and let the wrapper `exec` the engine, or use `Type=simple`
  and account for the wrapper in shutdown behavior.
- **`User=` / `Group=`**: dedicated unprivileged service user (above).
- **`EnvironmentFile=`**: `common.env` first, then `%i.env` (`%i` expands
  to the instance name, so one template serves all lanes). Neither line
  carries the `-` prefix: both files are required, and a missing file fails
  the unit start loudly instead of exec-ing an engine with empty lane
  variables. Environment files are read immediately before exec, after any
  previous unit state has terminated.
- **`PrivateTmp=true`**: private `/tmp` per lane; prevents cross-lane
  temp-file collisions and leakage.
- **`ProtectHome=true` / `ProtectSystem=full`**: `/home` inaccessible;
  `/usr`, `/boot`, `/etc` read-only. Engines that write caches or logs
  elsewhere need review (next section).
- **`UMask=0077`**: owner-only files by default.
- **`NoNewPrivileges=true`**: the process tree cannot gain privileges
  (setuid/setgid/file capabilities ineffective). Standard for services that
  do not need them.
- **`ExecStartPre=` guards**: two reference guards, both printing readable
  messages to stderr (which lands in the journal):
  1. *Mountpoint + model-directory guard*: refuses to start unless
     `MODEL_MOUNT_POINT` is actually a mount point (checked with
     `mountpoint -q`, because a directory-existence test would pass
     against a root-filesystem directory when the storage mount is
     absent), and `MODEL_STORAGE_DIR` exists at or beneath it. The
     message names which of the two failed. The mount point may differ
     from the model directory: this example keeps them equal, while the
     historical reference deployment mounted storage at a parent directory
     and kept packs in a subdirectory.
     **Percent rule:** the guard contains no literal percent signs.
     systemd expands `%` specifiers in `Exec*` lines (systemd.unit(5)
     SPECIFIERS; systemd.service(5)), so a literal percent must be
     written `%%` and `%m` would be replaced by the machine ID before
     the shell runs. An earlier `stat -c %m` form of this guard was
     wrong for exactly that reason. `mountpoint -q` avoids the problem;
     `scripts/check` rejects stray percent sequences in `Exec*` and
     `Description` lines (only `%%` and `%i` are permitted here).
  2. *Mutex guard*: refuses to start while a known competing unit
     (`serving-legacy.service` placeholder) is active. The historical
     reference deployment used this pattern so a retired dual-GPU server
     could never start alongside per-GPU lanes claiming the same GPUs.
     Rename to your deployment's competing unit, or delete the guard.
- **`ExecStart=`**: engine invocation. The program-path position must be
  a literal path: systemd does not allow a variable there ("the first
  argument (i.e. the program to execute) may not be a variable",
  systemd.service(5), "Command lines"), so the engine binary path is a
  placeholder you edit in the unit. Argument positions may use variables,
  but the two forms differ (systemd.service(5), "Command lines"): the
  braced `"${VAR}"` (or any braced form) is replaced by the exact value
  "always resulting in exactly a single argument", while `$VAR` as a
  separate word is "replaced by the value of the environment variable
  split at whitespace, resulting in zero or more arguments". Therefore
  every scalar is braced/quoted (one argument each) and the multi-flag
  `LANE_ENGINE_EXTRA_ARGS` is the unbraced separate-word form so its
  flags split into separate arguments. A literal dollar sign in an
  argument must be written `$$`.
- **`Restart=on-failure` / `RestartSec=15`**: restart on non-zero exit or
  fatal signal, after a 15 s pause. Clean exits (code 0) are not restarted,
  and systemd's `on-failure` additionally does not restart on SIGHUP,
  SIGINT, SIGTERM, or SIGPIPE deaths (they count as clean exits). A
  cleanly-exiting hang or intentional stop stays stopped. Pair with the
  start-limit above; consider `Restart=always` only if your engine can
  exit 0 spuriously (document why if you do).
- **`TimeoutStopSec=60` / `KillMode=control-group`**: graceful shutdown:
  the whole unit cgroup receives SIGTERM and gets 60 s to drain in-flight
  requests before SIGKILL escalation. Tune the budget to your engine's
  drain behavior; too short truncates generations, too long delays reboots.

### `[Install]`

- **`WantedBy=multi-user.target`**: enables the lane at boot *when you
  explicitly enable it*. Enablement is a policy decision, not a default:
  the historical reference deployment kept its serving units
  boot-disabled for a period and recorded that as a known gap (a reboot
  left serving down). Decide deliberately: enable for reboot recovery, or
  keep manual start and document the recovery procedure. Either choice is
  defensible; an undocumented choice is not.

## Sandboxing review

`ProtectSystem=full` + `ProtectHome=true` + `PrivateTmp=true` is a baseline,
not a guarantee. Before production use, check what your engine writes:

- Disk caches, scratch directories, or log files outside the journal →
  add `ReadWritePaths=` for exactly those paths, or relax the specific
  directive and record why.
- Engines that need broad `/tmp` visibility or home-directory access should
  be re-evaluated for the sandboxing story, not silently exempted.

## Logging guidance

- Default: engine stdout/stderr → journald. Query with
  `journalctl -u serving-lane@<lane>`; filter by unit, boot, or priority.
- High-volume decode logging can flood the journal. Prefer engine-side log
  verbosity controls over host-side suppression; if your engine appends to
  files, add logrotate entries (see
  `docs/operations/service-management.md#log-discipline`).
- Never log request payloads or credentials at default verbosity. Review
  engine log levels against your privacy requirements.

## Adapting to your engine

1. Edit the engine binary path in the unit's `ExecStart=` program position
   (a literal path; variables are not allowed there), and set
   `MODEL_MOUNT_POINT` and `MODEL_STORAGE_DIR` in `common.env` (keep the
   mount-point path in sync with `RequiresMountsFor=` and the guard).
2. Per lane: GPU index, loopback port, model path, concurrency budget.
3. Replace `LANE_ENGINE_EXTRA_ARGS` with your engine's documented flags.
   The shipped values are historical reference values (engine v0.7.1 era)
   kept for traceability only. **Do not copy flags across engine versions
   or vendors without checking that version's documentation**. The command
   shape in `ExecStart=` (subcommand + positional model path + flags)
   follows the reference engine's documented serve invocation; restructure
   it for yours.
4. Scale `--pool-workers`-style CPU worker counts to your core count.
5. Re-run `./scripts/check` from the repository root after edits (it
   validates the example tree, not your installed copies; keeping the
   tree consistent keeps the documentation accurate).

You can syntax-check an adapted unit without installing it:

```sh
systemd-analyze verify /path/to/your/unit.service
```

## Safe adaptation and rollback

The full change-control discipline (snapshot, one-class-at-a-time
changes, pre-change verification, post-change acceptance, recording) is
in `docs/operations/service-management.md`. The systemd-specific loop:

1. **Snapshot before change.** Copy the unit and env files with a dated
   suffix (for example `lane-a.env.pre-2026-12-14`) into a dated backup
   directory outside the live tree.
2. **Change one thing at a time.** Unit, env, and engine build changes
   are separate changes; bundling them makes rollback ambiguous.
3. **Apply and verify.** `systemctl daemon-reload` after unit edits;
   restart the lane; check `systemctl status`, journal output, the
   loopback endpoint (`ss -tlnp`), and a smoke inference request if your
   workflow allows.
4. **Accept or roll back.** Acceptance = the step-3 checks pass.
   Rollback = restore the dated copies, `daemon-reload`, restart,
   re-verify. Keep at least one known-good snapshot set; a rollback
   procedure is only real once exercised.
5. **Record the change.** What changed, why, when, verification
   results, and the rollback artifact location.

Destructive-operation note: none of the procedures above deletes state. If
you add cleanup steps (cache eviction, old-snapshot pruning), label them
clearly in your runbook and test them against copies first.
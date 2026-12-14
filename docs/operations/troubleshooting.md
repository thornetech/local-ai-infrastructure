# Troubleshooting

Failure classes this reference architecture has actually encountered (or
designed against), in symptom → likely cause → verification → corrective
action → recovery-validation form. The structures are the point: adapt
them to your stack. Nothing in this chapter instructs changes to anyone's
production systems; every procedure assumes a copy or a maintenance
window you control.

## Lane fails to start: storage guard message

- **Symptom**: unit fails at `ExecStartPre` with the mountpoint-guard
  message ("model mount point ... is missing or is not a mount point" or
  "model directory ... is missing beneath the mount point").
- **Likely cause**: the dedicated storage filesystem is not mounted (the
  path exists only on the root filesystem), or the mount is healthy but the
  model directory beneath it is missing/inaccessible to the service user.
- **Verification**: `findmnt` on the mount-point path; `systemctl status`
  on the mount unit; compare the guard's variables (`MODEL_MOUNT_POINT`,
  `MODEL_STORAGE_DIR`) against the unit's `RequiresMountsFor=` path (the
  repo's consistency check enforces the synchronization in the example
  tree). If the mount is healthy, check ownership/mode against the service
  user (for example `sudo -u local-ai test -r /srv/local-ai/models && echo
  readable`).
- **Corrective action**: restore the mount; do not bypass
  `RequiresMountsFor=` or edit the guard to skip the check.
- **Recovery validation**: start the lane; confirm guard passes, model
  loads, endpoint binds loopback; smoke request.

## Lane fails to start: mutex guard message

- **Symptom**: guard reports a competing unit active.
- **Likely cause**: a previous-generation server or a second lane config
  claims the same GPU.
- **Verification**: `systemctl is-active` on the named competing unit;
  GPU occupancy queries.
- **Corrective action**: resolve deliberately which unit owns the GPU;
  stop or disable the competitor; record the decision.
- **Recovery validation**: as above, plus confirm the competitor stays
  stopped across reboots if that was the decision.

## Service starts but endpoint is wrong or absent

- **Symptom**: unit active; no listener on the expected loopback port, or
  listener on an unexpected interface.
- **Likely cause**: lane env not loaded (missing env file), port variable
  typo, or engine bind-flag mismatch.
- **Verification**: `ss -tlnp` for the port; journal for the engine's
  bind line; compare env file contents against the unit's
  `EnvironmentFile=` paths.
- **Corrective action**: fix the env/config; restart the lane only.
- **Recovery validation**: listener on `127.0.0.1:<port>` only; smoke
  request; confirm no listener on other interfaces.

## Unintended CPU fallback (slow, healthy-looking service)

- **Symptom**: decode latency class changes by an order of magnitude;
  errors absent.
- **Likely cause**: GPU not visible to the service process (driver
  mismatch, sandbox blocking device nodes, enumeration shift after
  reboot/driver change).
- **Verification**: engine device-visibility diagnostics;
  `nvidia-smi`-class queries run *as the service user*; compare with the
  lane's measured baseline.
- **Corrective action**: fix device visibility/driver cause; re-verify
  pinning after enumeration changes.
- **Recovery validation**: latency returns to baseline class; device
  visible from the service user; recorded in the lane inventory.

## Memory exhaustion (VRAM)

- **Symptom**: allocation failures in the journal during load or under
  concurrency; possible restart loop bounded by the start limit.
- **Likely cause**: budget overrun — context × per-token KV + weights +
  caches + headroom exceeded the card's VRAM (headroom rule violated).
- **Verification**: engine allocation logs name the exhausting component;
  compare against the budget math in `hardware-reference.md` sections 3–4.
- **Corrective action**: reduce context/concurrency/cache budget
  deliberately; record the new budget; respect headroom.
- **Recovery validation**: lane stable at the new budget under a
  representative load; peak VRAM below capacity with headroom.

## Memory exhaustion (system RAM / coexistence)

- **Symptom**: OOM-killer activity or MemAvailable collapse when two
  large lanes (or candidate packs) are resident.
- **Likely cause**: peak demand of co-resident tiered experts exceeds
  total RAM minus OS floor — the measured infeasibility class of record
  006.
- **Verification**: MemAvailable-class signals during peak; per-lane RAM
  tiering footprint; sum peaks and compare against total minus floor.
- **Corrective action**: serialize the lanes, reduce tiering, or plan the
  RAM upgrade (recorded, not improvised).
- **Recovery validation**: peak MemAvailable stays above the floor under
  the scheduled load; documented in the capacity inventory.

## Service dependency failure cascade

- **Symptom**: multiple lanes fail after a host event (storage outage,
  driver change, reboot).
- **Likely cause**: shared dependency (storage mount, driver, service
  user) — not per-lane faults.
- **Verification**: check the shared dependency first (mount state,
  driver version, user existence/permissions); lane journals should show
  the same guard/permission message, not divergent errors.
- **Corrective action**: fix the shared dependency once; restart lanes in
  a defined order; do not "fix" lanes individually.
- **Recovery validation**: all lanes active, endpoints correct, smoke
  requests pass, inventory unchanged.

## Driver/runtime incompatibility

- **Symptom**: lanes fail at engine init or misbehave after a driver or
  toolkit change.
- **Likely cause**: engine build and driver/runtime pair mismatch.
- **Verification**: engine init logs; driver version vs the engine's
  documented supported range; whether the change coincided with the
  failure window.
- **Corrective action**: roll back using the rollback kit (previous
  package set, module build, initrd, cmdline) outside the serving path;
  record the rationale this time (the historical migration with an
  undocumented rationale is the cautionary example).
- **Recovery validation**: lane startup + smoke requests per lane;
  inventory updated with the new known-good pair.

## Restore rehearsal failure

- **Symptom**: rehearsal checksum mismatch or missing stored file.
- **Likely cause**: backup corruption, incomplete snapshot, or manifest
  drift after a layout change.
- **Verification**: `backup-verify`-class recomputation on the
  repository; compare snapshot inventory against expected tier contents.
- **Corrective action**: re-capture the snapshot from live state; if the
  repository itself is suspect, treat as an incident (integrity +
  off-site copy check).
- **Recovery validation**: rehearsal passes end-to-end; recorded with
  restore duration.

## UI container cannot reach a loopback-only serving endpoint

- **Symptom**: the UI layer starts but every request fails (connection
  refused / timeout) while the serving lane is healthy on the host.
- **Likely cause**: container loopback is not host loopback — a container
  on a bridge network has its own `127.0.0.1` and cannot reach a
  host-loopback bind; or the compose network model was changed without a
  deliberate rebind decision.
- **Verification**: from the host, curl the lane endpoint (must succeed);
  from inside the container, the same address must fail on a bridge
  network. Compare `network_mode` / `networks:` in
  `examples/docker/compose.yaml` against the lane bind address.
- **Corrective action**: use the documented network model (host
  networking for the shipped example) — see `examples/docker/README.md`
  "Network model". Do NOT "fix" connectivity by rebinding serving
  endpoints to `0.0.0.0`; publishing beyond loopback is a deliberate
  exposure decision with an authentication story.
- **Recovery validation**: UI requests succeed through the documented
  model; serving endpoints remain loopback-only (`ss -ltnp` shows
  127.0.0.1/::1 binds).

## Lane start fails: port already in use / bind failure

- **Symptom**: lane fails to start or crash-loops with a bind error
  ("address already in use") in the journal.
- **Likely cause**: another process (or a second lane misconfigured with
  the same port) holds the lane's endpoint port; a stale lane process
  survived a failed restart.
- **Verification**: `ss -ltnp` (or `lsof -i :<port>`) to identify the
  holder; compare against the lane's env endpoint config; check for a
  duplicate lane definition (endpoint uniqueness is enforced across the
  example tree by the repo consistency checks).
- **Corrective action**: free the port deliberately (stop the holder) or
  reassign the lane's port in its env file; never run two lanes on one
  port — distinct ports per lane is the endpoint discipline.
- **Recovery validation**: lane binds its loopback endpoint; smoke
  request; other lanes unaffected.

## Engine fails to load the model pack

- **Symptom**: lane starts but the engine exits or errors during model
  load (missing file, wrong path, checksum/identity mismatch).
- **Likely cause**: pack path wrong or storage unmounted beneath a cached
  path; pack corrupted or drifted from the inventory manifest; wrong
  pack for the configured lane.
- **Verification**: compare the engine's error path against the lane env
  (`MODEL_*` vars); run the inventory/checksum pattern
  (`examples/scripts/model-inventory.sh`) against the storage root;
  verify the pack hash against the recorded manifest.
- **Corrective action**: restore the mount or fix the path; re-capture
  the pack from the verified source if the hash mismatches (inventory +
  restore-rehearsal patterns); do not bypass the identity check.
- **Recovery validation**: lane loads the expected pack (engine log
  identity lines); smoke request; inventory manifest matches.

## Quality gate reports FAIL, BLOCKED, or SKIPPED

- **Symptom**: `./scripts/check` (or the CI workflow) does not report a
  clean pass.
- **Likely cause**: FAIL (exit 1) = a structural/consistency defect — the
  validator output names the file and rule; BLOCKED (exit 2) = the
  environment cannot run required checks (for example python3 missing);
  SKIPPED = an optional check whose tooling is absent (honest skip with
  a stated reason — never converted into a pass).
- **Verification**: read the failing check's output lines (they cite the
  file/rule); rerun the named validator alone for detail; for optional
  skips, confirm the stated reason matches a tool that is genuinely
  absent.
- **Corrective action**: fix the named defect; do not weaken or delete a
  check to obtain a pass (the negative-control suite exists precisely to
  catch weakened checks); install the optional tool only if you want
  that check to run.
- **Recovery validation**: full gate passes (required checks PASS or
  honestly SKIPPED with reasons); negative controls all ok.

## The undiagnosed fault (honesty template)

- **Symptom**: historical note — one 7× throughput collapse on the
  reference platform whose post-reboot diagnostics contained no fault
  evidence.
- **Handling**: recorded as an open problem. If you encounter a fault you
  cannot diagnose: preserve the artifacts, record the observation with
  timestamps and scope, and never present it as resolved or explained in
  documentation. Negative and unexplained results are evidence too;
  hiding them is worse than the fault.

## General escalation shape

1. Preserve evidence (journal extracts, telemetry, configs) before
   restarting anything that destroys state.
2. Classify: per-lane fault vs shared-dependency fault (above).
3. Fix the smallest thing that explains all symptoms.
4. Validate recovery against the pre-incident baseline, not against hope.
5. Record: symptom, cause (or "undiagnosed"), fix, validation, and the
   date — the same shape as the decision records, at incident scale.
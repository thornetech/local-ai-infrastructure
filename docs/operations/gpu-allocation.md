# GPU allocation and endpoint discipline

How GPUs are assigned to serving work, why the assignment is explicit,
and how endpoints are exposed (or deliberately not).

## The lane model

One GPU per serving lane, permanently assigned (decision record 001):

- Assignment is **explicit per lane**: the engine's GPU-selection setting
  plus a per-lane environment value (`LANE_GPU` in the examples). Never
  auto-detected at start time — a lane that cannot obtain its assigned GPU
  must fail loudly, not silently claim another GPU.
- The GPU inventory is small and fixed (two cards on the reference
  platform). "Which lane owns which GPU" is a documented fact, checkable
  with `nvidia-smi`-class tools and the lane definitions.
- Lanes are **not** GPU-sharing arrangements. Two lanes on one GPU is a
  resource-contention configuration outside this reference model; if you
  run one deliberately, document the contention behavior you measured.

## GPU pinning mechanics

- Engine-level GPU selection (for example an `--gpu`-class flag) combined
  with the unit's environment contract is the pinning mechanism in the
  examples.
- Where the platform exposes NUMA/topology information, note it in the
  inventory: the reference platform was single-NUMA with both GPUs behind
  PCIe host bridges (`NODE` topology), which simplifies affinity work but
  does not create bandwidth.
- **VRAM is per GPU.** Aggregate VRAM across cards is a planning fiction
  unless the engine explicitly splits a model across devices (record 002:
  measured PCIe costs; not adopted).
- Check pinning after every host reboot or driver change: enumeration
  order can shift; explicit pinning by index assumes stable enumeration.
  Verify with topology queries, not assumption.

## Memory exhaustion behavior

When a lane exceeds its VRAM budget the engine fails the request or the
allocation; systemd sees an error or a dead process; `Restart=on-failure`
restarts within the start limit. The operational response is not "restart
and hope":

1. Read the journal: allocation failures name the exhausting component
   (KV allocation, expert cache, weights).
2. Re-check the lane's budget math (`hardware-reference.md` sections 3–4):
   context limit × per-token KV + resident weights + caches + headroom.
3. Reduce the budget (context, concurrency, cache sizing) or the workload
   — deliberately, recorded, with the headroom rule respected.
4. System-RAM exhaustion (expert tiering + OS floor) is the coexistence
   failure mode of record 006: check MemAvailable-class signals before
   blaming the engine.

## Unintended CPU fallback

Some engines and stacks silently fall back to CPU execution when GPU
initialization fails (driver mismatch, missing device visibility,
container GPU passthrough mistakes). Symptoms: sudden multi-second-per-
token latency with healthy-looking service state.

- Prevention: the lane's guard structure fails fast on missing storage;
  add an engine-level check that the assigned GPU is visible at startup
  where your engine supports it; monitor decode-rate telemetry against
  the lane's measured baseline.
- Detection: latency class change without error logs is the signature.
  Verify with the engine's device-visibility diagnostics and
  `nvidia-smi`-class queries from the service user's perspective
  (permissions can hide devices from a sandboxed unit).
- Correction: fix the device visibility/driver cause; do not "accept" CPU
  fallback as a degraded mode unless it is a documented, capacity-planned
  decision.

## Driver and runtime compatibility

- Driver and engine builds are a compatibility pair; the historical
  platform recorded a driver migration (2026-12-04) with an undocumented
  rationale — a lesson: **record the rationale** when you migrate drivers.
- Keep rollback kits for driver changes (previous package set, kernel
  module build, initrd, service cmdline) outside the serving path.
- After any driver/runtime change: re-verify lane startup, endpoint
  binding, and one smoke request per lane before declaring success.
- CUDA toolkit coexistence (multiple toolkits installed) is common; the
  engine's required runtime version is the contract, not the newest
  toolkit on disk.

## Endpoint allocation and exposure discipline

- **Loopback-only by default**: serving endpoints bind `127.0.0.1`/`::1`
  on distinct ports per lane (examples: 8081/8082 — example values).
- Distinct ports because consumers address lanes individually; a shared
  port reintroduces coupling.
- **Container loopback ≠ host loopback**: a bridge-networked container
  cannot reach a host-loopback bind. The UI-layer example documents the
  viable network models (`examples/docker/README.md`). Never "fix"
  connectivity by rebinding serving endpoints to `0.0.0.0`.
- **Exposure patterns when a UI or remote consumer is required** (all
  documented, none applied by this repository):
  1. Reverse proxy binding loopback in front of the UI/serving endpoint,
     with TLS and authentication configured at the proxy; publish nothing.
  2. Host-networking UI container (the shipped example) plus firewall
     restriction to loopback sources.
  3. VPN/tunnel overlay for remote access, with the serving endpoint
     still loopback-only on the host.
  Each pattern has an authentication story; "it worked on the LAN" is not
  one.
- The historical reference platform's binding discipline varied by era
  (loopback-only current lanes; older generations bound broader
  interfaces). That inconsistency is recorded as a lesson: binding policy
  should be a policy, not an artifact of when a service was deployed.

## Storage availability as a GPU-adjacent dependency

Lanes read model packs at start; storage unavailability is a lane-start
failure, not a GPU failure — but it presents similarly (lane fails to
come up). Distinguish the two with the mount guard's journal message
(`examples/systemd/serving-lane@.service`) before touching GPU config.

## Service dependency failures

- Storage mount down → guards refuse start with readable messages; fix
  the mount, then start. Do not bypass `RequiresMountsFor=`.
- Competing unit active → the mutex guard refuses start; resolve the
  conflict deliberately (which unit owns the GPU), then start.
- Service user permissions → model storage or engine binary not readable
  by the service user fails at exec with a permission error in the
  journal; fix ownership/mode, not sandboxing wholesale.
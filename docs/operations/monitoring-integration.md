# Monitoring integration boundary and metric contract

This repository ships **no monitoring stack**. Metrics collection,
dashboards, and alerting belong to a companion project outside this
repository (not published with it). What this chapter fixes is the
integration contract: which measurements this architecture produces or
consumes, what was actually available during the evidence era versus what
requires additional instrumentation, and the disciplines any integration
must follow. Integrators plug into the companion stack at the points
listed here; nothing in this document is a shipped collector, dashboard,
or alert rule.

The boundary is stated the same way in the *Monitoring integration
boundary* section of [`architecture.md`](../architecture.md); this
chapter is the operational detail behind it.

## Metric catalog

Status legend:

- **verified-historical** — the measurement existed and was used during
  the reference platform's campaign era (read-only telemetry); figures
  carry their campaign-era, single-host caveats.
- **pattern-shipped** — an example pattern ships in this repository
  (fixture-verified, CPU-only) that an operator can adapt.
- **requires-instrumentation** — did not exist during the campaign era;
  stated as a gap, never estimated or back-filled.

| Measurement | Typical source | Status here | Notes |
|---|---|---|---|
| GPU utilization | `nvidia-smi`-class read-only queries / vendor exporter | requires-instrumentation as a metrics pipeline | Campaign-era telemetry captured power/VRAM/temperature samples, not a utilization metrics pipeline; do not infer utilization from power alone |
| GPU memory consumption | read-only VRAM queries | verified-historical | Peak VRAM 31,358–31,418 MiB of 32,607 MiB per card recorded read-only; capacity is per GPU — VRAM never pools (architecture.md) |
| GPU temperature | read-only thermal queries | verified-historical | Idle 32–37 °C; sampled campaign runs ≤62 °C (measured-historical) |
| GPU power (watts) | read-only power telemetry | verified-historical | Sampled ranges and 1-Hz integrations exist (e.g. 535–572 W sampled single-GPU 1M decode; DEC8 campaign averages 364–647 W across families). **GPU telemetry is never whole-system wall power**; the configured 600 W cap is a limit, never consumption |
| GPU clock behavior | vendor telemetry (clock/throttle records) | requires-instrumentation | Campaign-era telemetry lacked clock/throttle records; clock drops could be neither confirmed nor refuted — a documented gap that cannot be retro-fitted |
| Service availability | systemd unit state, journal | pattern-shipped | `systemctl status` / `journalctl -u` discipline, start-limit semantics, and lane-asymmetry checks are documented in [`service-management.md`](service-management.md); the unit template's guards emit readable journal messages |
| Request throughput | engine-side metrics or harness streams | requires-instrumentation as a pipeline | Campaign throughput came from benchmark harness streams, not a service metrics pipeline; engines in this class commonly expose a `/metrics`-style endpoint — engine-version-dependent, verify against your engine's documentation |
| Request latency (TTFT, decode rate) | engine-side metrics or proxy instrumentation | requires-instrumentation as a pipeline | Same boundary as throughput; the engine's own rate definitions govern (see the units table in [`../performance/data/schema.md`](../performance/data/schema.md)) |
| Queue depth (where supported) | engine `/metrics`-class endpoint | requires-instrumentation | Engine-version-dependent; the historical reference deployment did not scrape engine metrics during its campaigns — recorded as a gap, not hidden |
| Error rates | journal/log analysis; engine counters | requires-instrumentation as a pipeline | Campaign error analysis was journal/log-based (see [`troubleshooting.md`](troubleshooting.md)); a metrics pipeline needs engine or proxy counters |
| Host memory consumption | OS-level signals (MemAvailable-class) | verified-historical | Used directly in the coexistence math of decision record 006 (114.6 GiB peak demand vs 13.4 GiB MemAvailable floor) |
| Storage capacity | `df`-class observation + inventory manifests | pattern-shipped | [`model-inventory.sh`](../../examples/scripts/model-inventory.sh) produces the pack inventory + checksum manifest; capacity planning lives in [`hardware-reference.md`](../hardware-reference.md) sections 6/9 |
| Telemetry freshness | collector scrape-health semantics | requires-instrumentation | No collector ships here; any integration must expose scrape/ingest health so stale telemetry is distinguishable from healthy-zero |
| UPS / power state | NUT `upsc`-format telemetry | pattern-shipped | [`power-monitor.sh`](../../examples/scripts/power-monitor.sh) and [`shutdown-decision.sh`](../../examples/scripts/shutdown-decision.sh) parse and classify synthetic UPS fixtures; observe-and-report only, two-strike confirmation before any shutdown *recommendation* |

## What an integration must follow

1. **Read-only and atomic.** Telemetry collectors in this architecture
   read sources and write atomically (the reference platform used a
   read-only textfile-collector pattern: atomic writes, read-only
   sources). A collector must never mutate serving state.
2. **Label hygiene.** No private hostnames, device identities, account
   handles, or personal paths in metric labels or generated strings.
   The repository's disclosure audit
   ([`scripts/disclosure-audit`](../../scripts/disclosure-audit))
   enforces this over everything shipped; your generated dashboards and
   recording rules inherit the same rule.
3. **Scope labels travel with values.** GPU telemetry is never presented
   as wall power; GPU-scope and system-wall-scope numbers are never
   interchanged; a configured limit is never presented as consumption.
   The evidence dataset's unit conventions
   ([`schema.md`](../performance/data/schema.md)) are the model.
4. **Loopback-only by default.** Scrape targets and collectors respect the
   endpoint discipline of [`gpu-allocation.md`](gpu-allocation.md):
   loopback binds, distinct ports, no publishing to "fix" connectivity.
5. **Alerts map to catalogued failure modes.** The symptom→cause
   structures in [`troubleshooting.md`](troubleshooting.md) (lane fails
   to start, silent CPU fallback, storage-vs-GPU confusion, start-limit
   exhaustion, latency-class change without error logs) are the natural
   basis for alert rules; an alert that does not correspond to a
   catalogued failure mode or a stated capacity rule is noise.
6. **Honest gaps.** Missing telemetry is stated as a gap in dashboards
   and runbooks, not interpolated. The campaign era's own gaps (era-
   limited clock/throttle records, engine metrics) are the precedent.
   Wall power is different in kind: whole-system AC-input telemetry
   (a boundary distinct from per-card GPU telemetry) was recorded
   continuously from 2026-10-27 through 2026-12-17 — benchmark harnesses did
   not natively log wall telemetry, so correlation is retrospective, not a
   never-instrumented one.

## Illustrative metric-line shape (synthetic)

What a compliant textfile-collector line looks like — **synthetic values,
no private identifiers, scope in the metric or label names**:

```text
# HELP lane_gpu_power_w GPU power telemetry (GPU scope; not wall power)
# TYPE lane_gpu_power_w gauge
lane_gpu_power_w{lane="lane-a",gpu="0"} 542.0
lane_vram_used_mib{lane="lane-a",gpu="0"} 30122
lane_service_up{lane="lane-a"} 1
host_mem_available_gib{host="WORKSTATION-PLACEHOLDER"} 41.7
```

Notes on the example: `lane` and `gpu` labels carry no device serials or
host identities (the host label is a placeholder by rule 2); the power
metric name and HELP text state the scope explicitly (rule 3); values are
synthetic. Real deployments choose their own metric names, but the label
and scope rules above are not optional.

## What an engagement would add on top of this contract

This repository intentionally ships the contract and the patterns, not
the running stack. A paid infrastructure engagement built on top of this
repository would typically add, in this order:

1. A read-only lane healthcheck pattern wired into the operator's
   workflow (for example a systemd timer running `systemctl
   is-active`, a loopback `ss -tlnp` bind check, and a MemAvailable
   floor probe per lane), whose output feeds the operator workflow —
   deliberately not an automatic shutdown or remediation path (the
   shutdown-decision example shows the confirmation discipline).
2. The companion stack's collector, scrape configuration, dashboards,
   and alert rules — with the alert set derived from the troubleshooting
   catalog rather than invented.
3. Retention, alert routing, and on-call policy decisions owned by the
   project that owns the stack.

None of these ship here by design; the boundary keeps the serving
pattern independently usable and monitoring decisions with the project
that owns them.

## Where the stack lives

The companion observability project (separate repository, not published
with this one) owns collectors, storage, dashboards, and alerting. This
repository intentionally does not link to, duplicate, or depend on it:
the boundary keeps the serving pattern independently usable and keeps
monitoring decisions (retention, alert routing, on-call policy) with the
project that owns them. If you operate both, integrate at the points in
the table above and keep this repository's gate
(`./scripts/check`) green as the serving-side contract.
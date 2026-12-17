# Worked example: operating with this repository

A concise walkthrough of how an infrastructure operator would use this
repository in practice: from understanding the reference architecture
through capacity planning, configuration review, CPU-only validation,
fixture-runner exercises, benchmark interpretation, an evidence-based
deployment decision, backup/rollback readiness, and monitoring
requirements.

**Scenario (synthetic).** You operate a small self-hosted AI service on a
workstation you own — two consumer GPUs, one Linux host, a handful of
internal consumers. You want the lane pattern, honest capacity arithmetic,
and a way to evaluate candidate engine configurations without fooling
yourself. This walkthrough is how you would work through that with this
repository.

**Ground rules for this document.**

- Every command shown is CPU-only and runs against the shipped synthetic
  fixtures or the repository's own validators. Nothing requires a GPU, a
  model download, or network access.
- Output blocks are real captures from runs of the commands shown. Local
  filesystem paths and `mktemp` suffixes are shown in portable form
  (`<repo>` = the repository root); no other content is altered.
- This is **not** a production-deployment transcript. No inference was
  run, no service was started, and no number in this document may be
  cited as a measured result. Fixture data is labeled `SYNTHETIC-FIXTURE`
  by construction.

---

## 1. Understand the reference architecture

Read the README's *The research at a glance* table and
[`docs/architecture.md`](../architecture.md). The model in one paragraph:
one serving lane per GPU; each lane is a separate systemd service with its
own service user, sandboxing, restart policy, concurrency budget, model
pack, and VRAM budget; endpoints bind loopback only; GPUs are never
pooled; monitoring is a separate project boundary.

What you take from this step:

- The failure/change domains are per lane — a lane crash, upgrade, or
  misconfiguration cannot take the other lane with it.
- Capacity arrives as *more lanes*, not pooled memory (decision record
  002 measures what splitting a model across PCIe actually costs).
- Three supported modes are stated up front: CPU-only validation
  (implemented), single-GPU serving (documented pattern), multi-GPU
  independent lanes (documented pattern + historical evidence).

## 2. Plan GPU allocation

[`gpu-allocation.md`](gpu-allocation.md) is the policy chapter. For a
two-GPU host the reference model gives you:

- Lane A → GPU 0 → `127.0.0.1:8081`; lane B → GPU 1 → `127.0.0.1:8082`
  (example values, not assignments you must copy).
- Assignment is explicit per lane (engine GPU flag + `LANE_GPU` env),
  never auto-detected; a lane that cannot get its GPU fails loudly.
- Two lanes on one GPU is outside this model — if you run it deliberately,
  document the contention behavior you measured.

Decision for the scenario: two independent lanes, distinct GPUs, distinct
loopback ports. If you own one GPU, the same pattern applies with one
lane (mode B); the guide's cheaper-hardware section in
[`hardware-reference.md`](../hardware-reference.md) scales the math down.

## 3. Calculate resource requirements

[`hardware-reference.md`](../hardware-reference.md) sections 3–5 carry the
arithmetic. The order that matters: **decide the context budget first,
then the precision**, because at long contexts the precision choice moves
gigabytes.

The historical per-token KV figure (measured, int8, hybrid attention):
12,189 B/token. Illustrative arithmetic for a cheaper card — say a 16 GiB
(16,384 MiB) consumer GPU and a 32K-token context budget:

```text
KV(32K, int8)  = 32,768 × 12,189 B  ≈ 0.40 GB
KV(256K, int8) = 262,144 × 12,189 B ≈ 3.20 GB
KV(256K, fp16) = 262,144 × 22,109 B ≈ 5.80 GB   (ratio 1.814, not 2.0)
```

(Those per-token figures are the reference platform's measured values;
your engine's resident footprint and per-token KV will differ — measure
per configuration, per section 1–2 of the same chapter.)

Planning rules you apply from the chapter:

- Peak VRAM must leave headroom for fragmentation and transient
  allocations; a plan budgeted to 100% of VRAM is a plan to OOM under
  load. The reference lane peaked at 31,358–31,418 MiB of 32,607 (≈3.6–3.8%
  headroom — measured, not guaranteed).
- Sum the *peak* demands of everything you want co-resident, subtract a
  realistic OS floor, and compare against total RAM before promising
  coexistence (decision record 006: 114.6 GiB peak demand vs a 13.4 GiB
  MemAvailable floor on a 128 GiB host was measured infeasible).
- CPU worker pools: scale to core count, then measure — the reference
  platform's 8→31 worker scaling was a measured null result on
  GPU-bound work.

## 4. Review example configuration

Three example surfaces, each with its own README stating what is a
placeholder and what is the pattern:

- [`examples/systemd/`](../../examples/systemd/) — the
  `serving-lane@.service` template plus `lane-defs/` environment files.
  Read the template's comments: the mount guard (`mountpoint -q` plus
  directory check, not a bare existence test), the mutex guard against a
  competing unit, bounded restarts (`StartLimitBurst=3` / 600 s), and the
  `%`-specifier rules for `ExecStart` lines are the teachable content;
  paths, the service user, and the engine binary are placeholders.
- [`examples/docker/`](../../examples/docker/) — the optional UI layer;
  the network-model table explains why host networking with a
  loopback-bound UI is the only viable model against loopback-only
  serving endpoints.
- [`examples/scripts/`](../../examples/scripts/) — operations patterns
  (step 10 below), all dry-run by default.

Consistency between these files is machine-enforced: `scripts/check`
verifies env-file synchronization with the unit template, GPU-index
uniqueness across lanes, and endpoint uniqueness.

## 5. Run CPU-only validation

From the repository root:

```sh
./scripts/check
```

Real capture (abridged to the summary; full output lists every check;
captured before the explorer-fidelity check was added to the gate — the
current gate runs 29 checks, and a shellcheck-less host reports 28
passed + 1 skipped):

```text
== summary ==
passed: 27  failed: 0  skipped: 1  blocked: 0
skipped (optional tooling missing; stated reasons above): shellcheck-optional
```

plus the negative-control suite: every registered control resolved ok,
none bad, none skipped (the live count is in the gate output).

Two things to notice: the one skip is an *honest* skip (shellcheck not
installed on the run host) and is never converted into a pass; and the
negative controls prove the validators reject synthetic defects — a green
gate means the checks work, not merely that files exist.

## 6. Exercise the deterministic fixture runner

The [fixture runner](../../bench/harness/README.md) parses, validates, and
reports on synthetic measurement records. Start with validation:

```sh
python3 bench/harness/fixture_runner.py validate-records
```

Real capture:

```text
# total records: 25  valid: 20  invalid: 5

INVALID RECORDS (excluded from all other subcommands):
  line 21: SYNTH-M101 - missing required field: unit
  line 22: SYNTH-M102 - duration_s must be a positive number: 0
  line 23: SYNTH-M103 - pct_change out of range [-100.0, 1000.0]: 1500.0
  line 24: SYNTH-M104 - value is not a finite number: 'fast'
  line 25: SYNTH-M001 - duplicate record_id: SYNTH-M001 (first seen at line 1)

RESULT: 20 valid record(s) available for the other subcommands.
```

The five invalid records are intentional negatives shipped with the
fixtures; the runner rejects them with reasons and excludes them from
every other subcommand. Every subcommand is deterministic: two consecutive
runs produce byte-identical stdout, and the committed expected outputs in
[`bench/sample-output/`](../../bench/sample-output/) are compared against
live output by the quality gate.

## 7. Interpret benchmark results

```sh
python3 bench/harness/fixture_runner.py compare
```

Real capture:

```text
# baseline config: synth-a
# metric: decode_tps
# baseline mean: 1000.00 tok/s (n=3; scopes: gpu-telemetry, system-wall)
# rule: (candidate_mean - baseline_mean) / abs(baseline_mean) * 100
#       (dataset derivation rule 1; the baseline must be present and positive)

config synth-b: +45.00% (mean 1450.00 tok/s vs baseline 1000.00 tok/s, n=3)
config synth-c: +15.00% (mean 1150.00 tok/s vs baseline 1000.00 tok/s, n=3)
config synth-d: -11.00% (mean 890.00 tok/s vs baseline 1000.00 tok/s, n=2)
```

How to read these (the skills transfer to real data):

- **Scopes travel with values.** `summarize` groups by config/metric/
  scope; a `system-wall` number and a `gpu-telemetry` number are different
  measurement scopes and are never interchanged — the same discipline the
  evidence dataset enforces (GPU telemetry is never equated with
  whole-system wall power).
- **Denominators are validated.** The baseline must be present and
  positive; invalid percentages are rejected with clear messages.
- **n matters.** synth-d's −11% rests on n=2; small samples are reported
  with their sample counts, not hidden.
- `efficiency` derives performance-per-watt and energy-per-token only
  from synthetic power+throughput records, echoing each record's scope
  label; `report` combines everything into one deterministically ordered
  JSON document.

## 8. Evaluate a faster but unreliable candidate

This is the repository's defining lesson, demonstrated on synthetic data:

```sh
python3 bench/harness/fixture_runner.py gate
```

Real capture:

```text
== candidates (mean decode_tps, descending) ==

  synth-b: 1450.00 tok/s, reliability 0.800 -> REJECTED (reliability 0.800 < threshold 0.950)
  synth-c: 1150.00 tok/s, reliability 0.960 -> PASS
  synth-a: 1000.00 tok/s, reliability 0.980 -> PASS
  synth-d: 890.00 tok/s, reliability 0.990 -> PASS

== gate outcome ==

REJECTED-DESPITE-FASTER: synth-b is the fastest candidate (1450.00 tok/s)
  but fails the reliability gate (reliability 0.800 < threshold 0.950).
  It is rejected in favor of slower gate-passing candidates - the production-gate
  lesson, demonstrated with synthetic data.

SELECTED: synth-c (1150.00 tok/s, reliability 0.960 >= 0.950) - the fastest
  gate-passing candidate.
```

The historical version of this story is real and measured: the fastest
candidate configuration of the December 2026 campaign (+10% useful
tasks/hour over the production baseline) was rejected at a tool-reliability
gate — 0.833 (190/228 tool tasks) against a 0.95 threshold — and production
kept the conservative configuration. Full analysis:
[production-gate case study](../performance/case-studies/production-gate-case-study.md)
· [decision record 005](../decision-records/005-production-gate-beats-peak-throughput.md).

## 9. Make an evidence-based deployment decision

The decision loop is [`service-management.md`](service-management.md)
(change control) plus decision record 005 (gates before adoption). For
the scenario, a defensible decision record looks like this — note what it
does *not* claim:

```text
Decision (synthetic example — not a production record):
- Adopt the two-lane pattern (lane A: GPU 0, concurrency budget 2;
  lane B: GPU 1, concurrency budget 4) as the serving architecture.
- Context/precision budget: decide context first; int8 KV unless a
  measured precision delta justifies the VRAM cost.
- Candidate engine/pack changes must pass the reliability gate defined
  BEFORE measurement (threshold agreed in advance, e.g. tool-class
  reliability >= 0.95); a faster candidate that fails the gate is
  rejected regardless of throughput.
- Acceptance after any change: service active through the start-limit
  window, clean journal startup, loopback-only bind verified, one smoke
  request per lane, no regression vs the captured pre-change baseline.
- Rollback: dated snapshot set per lane exists and has been rehearsed.
- Open items (stated, not hidden): headroom on this hardware is
  unmeasured until a smoke campaign runs; no long-context reasoning
  evaluation exists in the repository's evidence.
```

The pattern to copy: the gate is fixed before the data, the decision
records its scope and open items, and the record ships next to the
numbers it produced.

## 10. Review backup and rollback readiness

[`backup-and-power.md`](backup-and-power.md) is the policy chapter; the
example scripts implement the patterns harmlessly. Real captures:

```sh
examples/scripts/backup-plan.sh
```

```text
# backup-plan manifest (read-only planning; nothing is copied or deleted)
# plan: <repo>/examples/scripts/fixtures/backup-plan.conf
# base: <repo>/examples/scripts/fixtures
tier	path	files	bytes	note
1	mini-tree/config	2	361	irreplaceable application configuration
2	mini-tree/data	1	110	project records (synthetic rows)
3	mini-tree/bulk	1	192	regenerable bulk - nightly runs may skip this tier
```

```sh
examples/scripts/backup-verify.sh
```

```text
VERIFY-OK snap-2026-001 (2026-12-01T03:17:00Z, tier 1, 2 file(s))
VERIFY-OK snap-2026-002 (2026-12-08T03:17:00Z, tier 2, 1 file(s))
snapshots verified: 2/2
```

```sh
examples/scripts/restore-rehearsal.sh
```

```text
RESTORE-OK snap-2026-002 (2026-12-08T03:17:00Z, tier 2): 1 file(s) restored and verified
target: /tmp/restore-rehearsal.XXXXXX
[cleanup] removed the scratch target created by this script: /tmp/restore-rehearsal.XXXXXX
```

```sh
examples/scripts/power-monitor.sh
```

```text
POWER-STATE: ON_LINE (source: file:<repo>/examples/scripts/fixtures/ups-status-ol.txt)
battery.charge: 100.0
battery.runtime: 1800
thresholds: charge<=20% or runtime<=300s
recommendation: NO_ACTION
```

```sh
examples/scripts/shutdown-decision.sh
```

```text
DECISION: ALL_CLEAR
power-state: ON_LINE (charge=100.0, runtime=1800s)
confirmation-strikes: 0/2
recommended-operator-action: no action; utility power is healthy
[invariant] this script never executes shutdown, power-off, reboot, or service-stop actions
```

The tier policy is the design: tier 1 (irreplaceable config) is backed up
frequently and encrypted off-host; tier 2 (project data) regularly; tier 3
(regenerable model bulk) is usually *not* duplicated — instead the
inventory + checksum manifest + provenance record is backed up so
regeneration is verifiable (`model-inventory.sh` produces that manifest;
see its README row). Restore rehearsals run on a schedule: *an unrehearsed
restore is a hypothesis*. Power-side patterns (`power-monitor.sh`,
`shutdown-decision.sh`) parse synthetic UPS telemetry and print decision
categories; the two-strike confirmation logic exists so a transient power
event does not trigger a shutdown recommendation — and no script ever
executes shutdown, power-off, reboot, or service-stop actions in any mode
(statically enforced by the `safety-invariants` gate check).

## 11. Understand monitoring requirements

Monitoring is a deliberate boundary, not an omission: this repository
ships **no monitoring stack**; the stack belongs to a companion project
(see the *Monitoring integration boundary* section of
[`architecture.md`](../architecture.md)). What this repository does fix
is the integration contract — see
[`monitoring-integration.md`](monitoring-integration.md) for the metric
catalog, what is verified here versus what requires additional
instrumentation, and the label-hygiene/read-only/atomic discipline any
collector must follow.

The short version for an operator: GPU power, VRAM, and temperature were
available as read-only telemetry during the campaign era; GPU clock
records are era-limited (DEC5 retains none; DEC7/DEC8 retain SM-clock
fields; throttle behavior is recorded in no era), and engine-level request
metrics are stated as gaps rather than estimated. Whole-system wall power
is a **separate measurement boundary** — AC input at the wall outlet,
inclusive of both GPUs, CPU, platform, cooling, and PSU conversion
losses, not the per-card GPU telemetry above: that telemetry was recorded
continuously from 2026-10-27 through 2026-12-17 (99.878% of the record span
supported); benchmark harnesses did not natively log wall telemetry, so
wall correlation is retrospective (Whole-system AC wall-power category).

---

## What this walkthrough deliberately does not show

- No production deployment transcript, no live service start, no inference
  run. The repository's executable content is CPU-only by design.
- No measured results. Every number above is either repository evidence
  (clearly historical, single-host, campaign-era, with its limitations
  traveling with it) or synthetic fixture output (labeled as such by the
  runner itself).
- No plug-and-play recipe. Modes B and C are documented patterns to adapt
  and validate on hardware you own; the guide chapters say exactly where
  the adaptation work is.

Where to go next: [`service-management.md`](service-management.md) for the
operating discipline, [`troubleshooting.md`](troubleshooting.md) for
failure diagnosis, and [`../performance/`](../performance/README.md) for
the evidence behind every historical figure quoted here.
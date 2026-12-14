# Fixture-mode runner (CPU-only, synthetic)

`fixture_runner.py` is a CPU-only runner that parses, validates, and
reports on **synthetic** measurement records. It is **new work** for this
repository: it is NOT a port of the historical study's tooling — the
source study ships no serving/performance harness, and this runner never
claims otherwise. It performs no inference, touches no GPU, and reaches
no network. Python 3 standard library only.

## Quick start

From the repository root:

```sh
python3 bench/harness/fixture_runner.py summarize
python3 bench/harness/fixture_runner.py compare
python3 bench/harness/fixture_runner.py efficiency
python3 bench/harness/fixture_runner.py gate
python3 bench/harness/fixture_runner.py report
python3 bench/harness/fixture_runner.py validate-records
```

Every subcommand accepts `--fixtures PATH` (default:
[`../fixtures/measurements.jsonl`](../fixtures/measurements.jsonl)) and
exits 0 on success. Expected outputs are committed verbatim in
[`../sample-output/`](../sample-output/README.md).

| Subcommand | What it does | Notable flags |
|---|---|---|
| `summarize` | Per-config throughput summary: human-readable text + machine-readable JSON on stdout | `--format text\|json\|both` (default `both`) |
| `compare` | Percentage changes vs a named baseline config, with denominator validation (baseline must be present and positive; invalid percentages rejected with clear messages) | `--baseline NAME` (default `synth-a`), `--metric NAME` (default `decode_tps`) |
| `efficiency` | Performance-per-watt and energy-per-token metrics computed ONLY from synthetic power+throughput records; scope labels echoed from the records | — |
| `gate` | Illustrative reliability gate: candidates failing the gate are rejected EVEN IF faster | `--threshold FLOAT` in (0.0, 1.0], default `0.95` |
| `report` | Combined JSON report of all analyses, deterministically ordered | `--baseline`, `--metric`, `--threshold` |
| `validate-records` | Standalone record validation listing invalid records with reasons | — |

## Records

The fixture file [`../fixtures/measurements.jsonl`](../fixtures/measurements.jsonl)
holds 25 JSON-lines records in the repository's measurements-schema shape
(long format, one value per record; column semantics per
[docs/performance/data/schema.md](../../docs/performance/data/schema.md)):
20 valid records plus 5 intentional invalid negatives. Every record
carries `campaign: "SYNTHETIC-FIXTURE"`, a `SYNTH-` evidence-id prefix,
round fake values, and a `limitations` note. Records lacking the
synthetic label are rejected by the validator.

Required fields: `record_id`, `evidence_id`, `campaign`, `config`,
`metric`, `value`, `unit`, `scope`. Optional numeric fields:
`duration_s` (> 0), `power_w` (>= 0), `pct_change` (within
[-100.0, 1000.0]), `sample_count` (positive integer). Validation rules
implemented in `validate-records`: missing fields (including missing unit),
non-positive duration, percentage out of range, duplicate record id,
value/type errors, non-synthetic campaign labels, non-positive
throughput values, and reliability scores outside [0.0, 1.0]. The
shipped fixtures exercise five of these rules (missing unit,
non-positive duration, out-of-range percentage, value/type error,
duplicate id); the remaining implemented rules are not exercised by the
shipped fixture set. Invalid records are excluded from every other
subcommand.

## What the runner demonstrates

- Parsing and validating synthetic records, and rejecting invalid ones
  with reasons.
- Per-config throughput summaries grouped by config / metric / scope.
- Percentage changes vs a baseline config with denominator validation.
- Efficiency metrics (performance-per-watt, energy-per-token) with
  explicit scope labels echoed from the records.
- An illustrative reliability gate: in the fixture data the fastest
  config (`synth-b`, synthetic reliability score 0.80) is REJECTED for
  failing the 0.95 threshold, and the slower gate-passing config
  (`synth-c`) is selected instead. This demonstrates the
  [production-gate lesson](../../docs/decision-records/005-production-gate-beats-peak-throughput.md)
  with synthetic data; it is not a measured reliability result.
- A combined, deterministically ordered JSON report.

## What the runner is NOT

- NOT a benchmark harness for real engines. It never runs, launches, or
  measures an engine.
- NOT the historical study's tooling. The source study ships no
  performance harness; this runner is new work and does not reimplement
  or stand in for the study's pipelines.
- NOT a source of measurements. Every number it prints derives from
  records labeled `campaign=SYNTHETIC-FIXTURE`; nothing here may be
  cited as a measured result, and the repository's honesty statements
  in [`../README.md`](../README.md) still govern.
- NOT GPU-, network-, or model-aware: no downloads, no inference, no
  hardware access of any kind.

## Determinism guarantee

The runner uses no wall-clock timestamps, no randomness, and no
dict-order dependence; every output list is sorted and every capture is
verbatim-reproducible. Two consecutive runs of any subcommand produce
byte-identical stdout. The repository's `fixture-runner` quality-gate
check ([scripts/validate.py](../../scripts/validate.py)) enforces this:
it runs each subcommand twice, requires exit code 0 and identical
output, and compares the committed sample outputs against live runner
output.

Cross-platform determinism: emitted repo-relative paths
always use forward slashes (never the Windows backslash separator), and
stdout line endings are normalized to `\n`, so the committed samples are
byte-identical when regenerated on Windows, Linux, or macOS. The
`fixture-runner` check unit-tests the separator normalizer against
Windows-style and POSIX-style representations and asserts no backslash
separator appears in runner output.

## Exit codes

- `0` — success.
- `1` — data error: empty fixture file, no valid records, missing or
  non-positive baseline, invalid percentage, no gate-eligible candidates.
- `2` — usage/environment error: unknown subcommand, missing fixture
  file, invalid flag value.
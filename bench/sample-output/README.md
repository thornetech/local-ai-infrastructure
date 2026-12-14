# Sample outputs — synthetic demonstration only

**These files contain NO measured results.** Every file here is a verbatim
capture of `bench/harness/fixture_runner.py` stdout run against the
synthetic fixture file [`../fixtures/measurements.jsonl`](../fixtures/measurements.jsonl),
whose records are explicitly labeled `campaign=SYNTHETIC-FIXTURE`. The
numbers are plausible-but-clearly-fake round numbers invented to exercise
the runner's code paths. They say nothing about any engine, any model, or
any hardware, and they must never be cited as performance evidence.

## Contents

| File | Captured from |
|---|---|
| `summarize.txt` | `fixture_runner.py summarize --format text` (human-readable only) |
| `summarize.json` | `fixture_runner.py summarize --format json` (valid standalone JSON) |
| `compare` | `fixture_runner.py compare` |
| `efficiency` | `fixture_runner.py efficiency` |
| `gate` | `fixture_runner.py gate` |
| `report` | `fixture_runner.py report` |
| `validate-records` | `fixture_runner.py validate-records` |

The two `summarize` captures are deliberately separated: `summarize.txt`
is the human-readable summary alone, and `summarize.json` is valid
standalone JSON (it parses with `json.load`) — the machine-readable form,
not human text with an embedded JSON block. The runner's `summarize`
command takes `--format {text,json,both}`; the default `both` emits the
human section, a `== machine-readable JSON ==` separator, then the JSON.
The shipped samples capture `text` and `json` separately so the `.json`
file is a real JSON document.

## Regenerating

Run from the repository root (Python 3 standard library only; no GPU, no
network, no model downloads):

```sh
python3 bench/harness/fixture_runner.py summarize --format text > bench/sample-output/summarize.txt
python3 bench/harness/fixture_runner.py summarize --format json > bench/sample-output/summarize.json
python3 bench/harness/fixture_runner.py compare > bench/sample-output/compare
python3 bench/harness/fixture_runner.py efficiency > bench/sample-output/efficiency
python3 bench/harness/fixture_runner.py gate > bench/sample-output/gate
python3 bench/harness/fixture_runner.py report > bench/sample-output/report
python3 bench/harness/fixture_runner.py validate-records > bench/sample-output/validate-records
```

The output is deterministic: no wall-clock timestamps, no randomness,
sorted ordering. Regenerating must reproduce these files byte-for-byte.

## Verification

The repository's `fixture-runner` quality-gate check (`scripts/validate.py`)
re-runs every subcommand twice (output must be byte-identical across
runs), requires exit code 0, and compares every capture whose stem is a
subcommand against live runner output (whitespace-normalized). The
extension-less captures (`compare`, `efficiency`, `gate`, `report`,
`validate-records`) run the subcommand default; the `summarize` captures
run `--format text` (for `.txt`) and `--format json` (for `.json`). The
check also requires every shipped `.json` document to parse. Manual
check, if desired:

```sh
python3 bench/harness/fixture_runner.py compare | diff - bench/sample-output/compare
```
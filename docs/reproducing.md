# Reproducing this repository

This repository has two reproduction surfaces, and they must not be
confused:

1. **The repository's own executable content** — reproducible today, on any
   CPU-only machine, deterministically.
2. **The historical benchmark evidence** it documents — governed by the
   source study's honesty statements, reproduced below verbatim where
   mandated, and bounded by version and platform limits.

## Surface 1: what you can reproduce today (CPU-only)

From a fresh clone, with nothing but bash, Python 3 (stdlib only — no
third-party packages; the gate is verified on Python 3.14), git, and
optionally Docker Compose / systemd tooling:

```sh
./scripts/check
```

Expected result: every required validator reports `PASS` (or an honest
`SKIPPED` with a stated reason for optional tooling), the disclosure audit
exits clean, example dry-runs exit 0 against synthetic fixtures, and the
negative-control suite proves the validators reject synthetic defects.
Exit code 0.

What this exercises, and nothing more:

- shell and Python syntax of every script,
- required documentation presence,
- relative Markdown link resolution,
- configuration consistency across the example tree (unit ↔ env contracts,
  mount-path synchronization, endpoint uniqueness, GPU-assignment
  conflicts),
- systemd template structure,
- Compose syntax where Docker Compose is available,
- diagram validity (XML well-formedness, sanitization-safe structure),
- example dry-run behavior (fixtures bit-identical before/after),
- evidence-track dataset validity (schema, evidence-ID uniqueness, unit
  consistency, percentage/duration sanity, derivation labels, campaign
  disjointness, synthetic/measured separation, power-scope labeling),
- evidence/measurement citation resolution in the documentation and the
  tensor-parallel claim guard,
- chart-data sourcing and deterministic chart regeneration
  (byte-identical from chart-data),
- fixture-runner determinism, sample-output match, and synthetic
  labeling,
- power-chapter scope discipline (no unsourced whole-system wall-power
  claims) and required caveat statements.
- the disclosure audit over tracked content and filenames,
- negative controls (deliberate synthetic defects must be rejected).

What it deliberately does **not** do: download models, touch a GPU, reach
the network, start services, or run inference. If a check depends on
optional tooling that is missing, the outcome is `SKIPPED` with the reason —
never a silent pass.

## Surface 2: the historical evidence — verbatim honesty statements

The benchmark study behind this repository's evidence track carries the
following statements from its own reproduction documentation. They are
reproduced **verbatim** (public-upstream identifiers only; the study's
disclosure policy permits these references) because the integration policy
requires them to travel with any reuse of the study's material:

> Honest reproducibility statement first: **full reproduction is NOT
> claimable for most experiments.** Launch arguments were recorded
> (command.json / process cmdlines) only for the cache experiment, the
> final-validation runs, and the live serving configs; the rest must be
> reconstructed from engine-log lines. The `basalt-bench`/`basalt-probe`
> harnesses are engine-repo binaries, not scripts in this release.
> Reconstructed commands below are labeled **[RECONSTRUCTED]**; recorded
> commands are labeled **[RECORDED]**.

And the environment requirements for attempting any re-run of the historical
campaigns, verbatim from the source study:

> - basalt engine at commit `0b31983148` (public repo) built Release, CUDA
>   13.x, arch sm_120; or the Dec-4-era `dc1b6cf34d` for the Flash Next
>   campaign.
> - 2× RTX 5090 (32 GB), PCIe 4.0 x16, no NVLink; Threadripper PRO
>   5955WX-class CPU (AVX-2 path); ~128 GB system RAM (19.4 GiB
>   GPU-resident weights + ~20 GiB PLE table in RAM + expert complement).
> - Model packs: rebuild from `RadixArk/Qwen4-35B-A3B-NVFP4` + DFlash2
>   draft via the engine's converter (conversion logs are raw artifacts,
>   cited by the private audit; converter unit tests 26/26).
> - 600 W power limit; mlock ulimit NOT configured in the original runs
>   (matches published results only if left unset).
> - Docker for the coding sandbox.

Reading the two blocks together: reproducing the historical *measurements*
requires the reference-era engine builds, the reference-class hardware, the
reference packs, and reconstruction work that the study itself labels
incomplete. Reproducing *this repository* requires none of that.

## Version boundaries (historical evidence)

Every historical figure in this repository is era-bound. The boundaries
that matter when reading or reusing evidence:

- **Engine era**: dual-GPU expert-split evidence predates the current
  engine era; a 0.7.x-era dual retest was skipped, and the only newer-era
  dual data comes from a different model family's campaign. Do not splice
  eras into one comparison.
- **Campaign disjointness**: the Dec-4 and Dec-5 campaigns differ in
  model, engine build, drafter, and topology; no cross-campaign throughput
  comparison is meaningful.
- **Driver boundary**: all recorded benchmark runs post-date the platform's
  driver migration (2026-12-04); earlier runs have unrecorded driver state.
- **Model-file boundary**: runs inside the Dec-5 campaign cross a pack
  change mid-campaign; comparisons crossing that boundary compare different
  model files.
- **Correction history**: some headline ranges were corrected during
  audit (for example, the PCIe expert-read share range and the decode
  regression range). This repository uses the corrected ranges; the
  correction trail ships with the evidence track at
  `performance/corrections.md`.

## Single-host limitations

The historical evidence base is one machine. Specifically (summarized from
the source study's limitations document; this repository's shipped
limitations document is [`performance/limitations.md`](performance/limitations.md)):

- Headline campaigns were single-night, single-boot-window, one driver, one
  engine build — internally consistent, externally unreplicated. No
  multi-day replication exists.
- Acceptance-rate instrumentation is engine-reported, not externally
  validated.
- Only successful runs survived into headlines; negative and aborted
  experiments are preserved and catalogued separately.
- Campaign-era telemetry lacked GPU clock/throttle records and engine-level
  metrics; those gaps cannot be retro-fitted.
- One platform fault (a 7× throughput collapse) remains **undiagnosed**; it
  is preserved as an open problem, never presented as resolved.

## Synthetic fixtures vs measured results

Three kinds of numbers appear in this repository, and they are kept
strictly apart:

- **Synthetic fixtures** (`examples/scripts/fixtures/`, `bench/fixtures/`):
  kilobyte-scale fake inputs and synthetic measurement records, clearly
  labeled (`SYNTHETIC-FIXTURE` campaign tag, `SYNTH-` evidence IDs),
  deterministic. They exercise code paths and prove the result-processing
  pipeline behaves; they say nothing about performance and are never
  presented as measurements.
- **Measured results** (historical evidence, `docs/performance/data/`):
  campaign-era measurements on the reference platform with the caveats
  above. They never ship without their limitations counterpart, and every
  value carries an evidence ID, unit, verification level, and derivation
  where applicable.
- **Derived values**: arithmetic over measured values (ratios, percentage
  changes, aggregates), labeled `DERIVED` with the arithmetic shown in the
  dataset's `derivation` column.

The CPU-only **fixture-mode runner** (`bench/harness/fixture_runner.py`)
is new repository functionality that demonstrates the result-processing
pipeline on synthetic data. It is NOT a port of any historical harness:
the source study ships no serving/performance harness (its published
scripts are chart/data/accuracy pipelines plus an evaluation client that
requires a live server). The fixture runner never manufactures apparent
historical measurements, and its output lives in `bench/sample-output/`,
strictly separate from the measured evidence track.

## Reproducing the evidence track on a CPU-only machine

The integrated evidence track is reproducible as *data and documentation*
without any GPU, model, or engine — only bash and Python 3 (stdlib):

```sh
# 1. Validate the evidence dataset (schema, uniqueness, units, ranges,
#    derivations, campaign disjointness, power-scope labeling):
python3 scripts/validate.py evidence-dataset --root .

# 2. Confirm every evidence/measurement ID cited in the docs resolves:
python3 scripts/validate.py claim-references --root .

# 3. Regenerate the charts deterministically from the committed
#    chart-data (byte-identical output is enforced by the gate):
python3 docs/performance/charts/generate.py --check

# 4. Run the fixture-mode demonstration (synthetic; deterministic):
python3 bench/harness/fixture_runner.py report
```

Expected: each validator reports `PASS`; `generate.py --check` reports
byte-identical regeneration; the fixture runner prints a deterministic
comparison summary matching `bench/sample-output/`. The full gate is
`./scripts/check`.

### Spot-check procedure (headline → study row)

Every headline number in `docs/performance/` cites an evidence ID
(`RC1-Rnn`, `RC1-Snn`, `CMP7-nnn`, `NGC-nnn`) and/or a measurement ID
(`Mnnn`). To spot-check a headline:

1. Find the evidence ID in `docs/performance/data/evidence-index.csv`
   (campaign, hardware, engine, workload, sample count, verification
   class, limitations, sanitized source reference).
2. Find the measurement ID(s) in `docs/performance/data/measurements.csv`
   (metric, value, unit, baseline, verification level, derivation).
3. Recompute any derived value directly from the `derivation` arithmetic
   (e.g. `899.7 + 791.6 = 1691.3`; `1691.3 / 878.0 = 1.93×`).
4. Read the limitation counterpart (inline in the finding, or in
   `limitations.md` / `negative-results.md`).

The sanitized source references point at campaign directories and files
by their recorded (non-private) names. The full source-path mapping is
held in the private audit record and never enters this repository.

### Chart regeneration

Chart footers and generated strings historically carried the source
study's codename; this repository's charts are therefore **regenerated**,
not label-edited. `docs/performance/charts/generate.py` renders
deterministic SVG (Python 3 stdlib only) from
`docs/performance/data/chart-data/*.csv`. Regenerate with:

```sh
python3 docs/performance/charts/generate.py          # write SVGs
python3 docs/performance/charts/generate.py --check   # verify committed == regenerated
```

Two consecutive runs are byte-identical; the quality gate fails if a
committed chart diverges from its chart-data source.

[`bench/README.md`](../bench/README.md) remains the boundary document for the evidence track:
what the study measured, what can and cannot be reproduced, version
boundaries, and the rule that no headline figure ships without its
limitation counterpart.
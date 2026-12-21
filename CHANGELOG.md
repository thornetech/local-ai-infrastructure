# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project aims to follow [semantic versioning](https://semver.org/spec/v2.0.0.html)
once a public release line is established. The repository is public; no tags
or releases are published yet.

## [Unreleased]

Post-0.1.0 work: the benchmark dataset was recovered and published, the
interactive dashboard and explorer went live, operations documentation
grew, and the example scripts and quality gate were hardened after
review.

### Added

- Evidence-integration phase 2 (2026-12-21): 1,264 recovery-package
  measurement rows integrated into the canonical dataset (4,476 rows /
  177 records; IDs allocated from the M3213+ block with gaps where ties
  were suppressed); 172 semantic duplicate ties suppressed per the
  dataset duplicate-key contract (auditable ledger kept privately);
  6 rows remain quarantined (3 ENERGY attachment decision, 3 empty
  evidence FK); 30 recovery-series evidence records (`RCV-<FAM>-nn`)
  integrated; five source-honest measurement units added to
  `UNIT_VOCAB` with schema-documented semantics (the `flag` unit is
  categorical, not physical); corrections C42–C44; unit-vocabulary and
  verdict/flag-encoding negative controls added; dataset-derived
  surfaces regenerated.
  Disclosure pass: internal service/harness aliases and owner-personal
  references in published rows and evidence records were rewritten to
  owner-neutral wording, and private directory/script names inside
  source references were sanitized (values and verdicts unchanged);
  179 dec8 verification fields were filled per the package's extraction
  convention (MEASURED / direct-open); two range-orientation swaps
  (M4331/M4332 recorded min/max were transposed; values preserved).

- Evidence-integration phase 3 (2026-12-21, pre-publication review):
  identity contract extended — the duplicate key now carries
  `tuning_config`, so identical values across distinct worker/engine
  configurations stay distinguishable; 9 cpu-workers distinct-condition
  rows restored, 3 empty-evidence-FK rows integrated under
  `RCV-DEC8-03` per the dec8 reconciliation mapping, and a second
  restore pass recovered 9 more distinct-configuration rows (DQ8 arm,
  chunk-8192, ple-io arms) that phase-2 suppression had collapsed
  under the old key (3 same-config duplicate pairs suppressed in
  exchange); 154 semantic ties remain suppressed, per-run/per-check
  detail lives in the private candidates and the deferred repetition
  layers. Model-family coverage reconciled: 566 rows corrected or
  filled (511 blanks by campaign convention; 55 generic/pack labels
  replaced by the authoritative family) — Qwen4-35B-A3B 3,519 ·
  Qwen3.8-FlashNext 873 · Muse 105 · unrecorded 0. Internal aliases
  hardened: v0.8.0 JSON keys and the integration script renamed to
  neutral identifiers (coordinated); the privacy scrub gained
  case-insensitive alias matching (capitalized/lowercase/two-word)
  with regression controls; 4,497 measurements / 177 records.

- Public-usability polish (portfolio review follow-up, 2026-12-21): the
  README gains a 30-second tour, CI/Pages status badges, and a
  rendered-dashboard hero screenshot (`docs/screenshots/`); the explorer
  pins four featured research paths above the results, carries a
  one-line reference-platform summary, and labels the quantization
  column by recorded dimension (weight precision; KV-cache precision;
  dense-layer form); the dashboard hero links the reference-architecture
  diagram.

- Campaign-level disclosures for the Muse Glimmer campaign, following
  the independent 2026-12-20 evidence audit: every campaign measurement
  is single-run (no repetition variance; per-row run basis in
  `sample_count`); arm A's telemetry window is filtered to the bench
  window (01:21:37–01:22:30) from an over-running capture — a runner
  records-gap SIGTERM orphaned the idle-GPU sampler, while arm A's bench
  had already completed all 7 measurements and was not rerun (a rerun
  would clobber the window). Disclosed in the case-study verdict, the
  MGG-003 evidence record, and the explorer path description; the
  audit's other flags (unfinished private draft sections, private
  workspace status files, destroyed step-3 temperature evidence in the
  isolation campaign) exist only in private historical materials and
  make no corresponding public claim.
- Dynamic facet counts in the explorer: every filter option's count
  is conditioned on all other active filters (plus search and numeric
  ranges), never on the dimension's own selection — selecting one
  option no longer leaves other options showing dataset-wide counts;
  zero-result options stay visible, dimmed, and marked 0. A new
  `facet-counts` validation check recomputes the counts
  independently from the canonical dataset (partition, monotonicity,
  and payload/CSV reconciliation over 22 facet columns and four
  filter bases) and pins the generator mechanism; negative controls
  cover payload tamper and canonical-value tamper, plus a real-tree
  positive (175 registered).
- Dashboard "Recent campaigns (v0.8.0 → v0.10.0)" section: six
  interactive charts (v0.8.0 pack × drafter matrix, lossless tuning
  sweep, DFlash2 engine matrix, DFlash2 with model soup, Muse
  concurrency scaling, Muse GPU power) plus a Muse-vs-Qwen4
  reliability table; every card links to the explorer with its
  prefiltered state encoded in the URL hash, and the case studies
  link into the explorer records they discuss (46 visualizations).
- `dataset-integration` validation contract: the canonical CSVs are
  reconciled against the campaign JSON sources (row existence,
  numeric value equality parsed from the sources, evidence-record
  and telemetry-window coverage, identifier and pack integrity, and
  the research-integrity reconstruction rules); the dashboard and
  explorer fidelity validators reconcile the embedded payload counts
  against the canonical dataset.
- `docs/performance/proposed-research-plan.md`: planning-only
  proposal set (P1–P9) for future research, including the matched
  Muse-vs-Qwen4 concurrency campaign (levels 1–64) from the external
  review; nothing in it is executed or implied by current results.
- Interactive explorer overhaul (research-path browser): multi-select
  searchable filters across 36 dimensions (15 primary, 21 advanced;
  model family / exact /
  variant-pack, weight and KV-cache quantization kept as separate
  dimensions, engine + version, GPU model / count, serving
  configuration, metric, context, concurrency semantics, workload
  family, plus a collapsible advanced set), explicit `(unrecorded)`
  buckets so missing metadata is never silently hidden, numeric ranges
  with visible exclusion counts, active-filter chips, shareable
  URL-hash state with back/forward navigation, a sortable paginated
  table with configurable columns, filtered CSV + JSON export, a full
  measurement-detail drawer (identity, quantization, engine, hardware,
  token accounting, provenance, related records, source-document
  links), 2–4-way comparison with the integrity typing extended
  (historical-reference cross-era side-by-side, insufficient-metadata,
  incompatible refusal, GPU-scope placement-label refinement), 16
  curated research paths, a charts view, and light/dark themes. The
  embedded dataset is column-major-encoded (smaller self-contained
  page; same fields, same fidelity gate).
- The EXT-H1 negative control decodes the explorer's column-major
  embedded payload and asserts each charted power average as a
  value+unit pair — a stronger check than the former row-major
  substring grep.
- Canonical-dataset integration of the three 2026-12-18→20 campaigns
  (V080-SINGLE-GPU, DF2-DOMAIN-ADAPT, MGG-VS-QWEN4): `measurements.csv`
  grew from 2,584 to 3,212 rows (+628), `evidence-index.csv` from 126 to
  147 records (+21), and the telemetry-window set gained the three
  retained Muse arm windows (+3), via the deterministic idempotent
  generator `docs/performance/data/integrate_recent_campaigns.py`
  (`--check` byte-compares); 34 additive research-integrity metadata
  columns (empty = unrecorded, surfaced explicitly, never hidden);
  generated category tables keep the era-disjointness boundary (DEC-era
  scoped; no cross-era splicing).
- Documentation integration for the three new eras: campaign-timeline
  rows and a "Recent campaign eras (v0.8.0 → v0.10.0)" subsection in
  `docs/performance/README.md`; findings F11–F13; negative-results §11
  (v0.8.0-era and adaptation negatives); the campaign-to-environment map
  extended to the v0.8.0/v0.10.0 eras; the inventory §2 era table
  extended with the three integration-era campaigns; root and research
  README scope corrections (1.93× baseline boundary, 1M prompt-identity
  distinction, Muse/DFlash2 bullet scopes, prose counts 3,212/147).
- Basalt `v0.8.0` single-GPU Qwen4-35B-A3B evaluation
  (`docs/performance/basalt-v0.8.0-single-gpu.md`): the 10-run
  four-pack × two-drafter matrix and the lossless tuning sweep
  (`data/basalt-v0.8.0-single-gpu.json`,
  `data/basalt-v0.8.0-lossless-tuning.json`); the production
  reliability gates for the two NVFP4 packs on `v0.8.0` (tool-probe
  7/7 vs 6/7 — the official pack failing parallel tool calls;
  acceptance 14/14 functional on both packs); and the re-conversion
  hypothesis test (`data/basalt-v0.8.0-radixark-reconvert.json`):
  RadixArk weights in the published pack's fast layout match the
  official pack's prefill/decode speed within ±0.5% (speed is
  layout-driven) but score 6/7 + 13/14 functional under the gate
  protocol (the official pack's parallel-call failure is weights-side;
  the refusal required the re-converted pack's specific codes ×
  layout-roundings combination) — a negative result for the
  both-properties-at-once hypothesis, recorded per decision record 005.
- Basalt `v0.8.0` RadixArk 7-of-7 isolation campaign
  (`docs/performance/basalt-v0.8.0-single-gpu.md` §6,
  `data/basalt-v0.8.0-radixark-7of7.json`): cross-pack section
  transplants of the re-converted pack's three differing sections
  (IQ4_NL n-gram table, int8-row dense, FP8 hyper-connections), a
  second-checkout expert-code revision, and an fp16 dense-scale form —
  each gated under the production reliability protocol (tool probe ×3 +
  15-check acceptance). No variant reaches 7/7 + 14/14: the table
  transplant fixes the acceptance-side `plus_city` refusal only, the
  official dense bytes are semantically incompatible with the
  RadixArk-sourced pack, and the refusal is robust across RadixArk
  revisions — attribution narrows to the expert codes × the int8-row
  dense form. Recorded as a negative result per decision record 005;
  the best partial (table transplant) benches at official-class speed
  with 14/14 functional acceptance.
- Benchmark recovery and publication: `measurements.csv` grew from the
  156-row baseline to 2,584 measurements, with 126 evidence records,
  1,220 repetition records, 14 telemetry windows, and 442
  historical-reference records (`docs/performance/data/`). The 16
  research categories in `docs/performance/categories/` are generated
  from the dataset; the quality gate regenerates them byte-identically
  and rejects unexpected empty tables.
- Interactive benchmark dashboard (`docs/performance/dashboard/`): a
  chart-first static single-file dashboard generated deterministically
  from the canonical CSVs, covering scaling, context scaling,
  concurrency, engine/model-pack comparisons, quantization, speculative
  decoding, watts-first power, the reliability gate, hardware topology,
  and negative results. Every chart carries its caveats, evidence
  sources, and CSV export. Published through GitHub Pages behind a
  byte-fidelity gate.
- Benchmark explorer (`docs/performance/explorer/`): a self-contained
  offline interactive explorer over the dataset (presets, filters,
  typed comparisons that label differing conditions before any delta,
  a power view, and CSV download), also published through GitHub Pages.
- Operations worked example (`docs/operations/worked-example.md`): an
  eleven-step operator walkthrough from architecture review through
  deployment decision, backup/rollback readiness, and monitoring
  requirements, with captured CPU-only fixture output.
- Monitoring integration contract
  (`docs/operations/monitoring-integration.md`): a metric catalog with
  per-metric verification status and integration disciplines. No
  monitoring stack is shipped.
- Regression coverage for the UPS examples: status-token classification
  matrices, contradictory and unknown power-source handling,
  confirmation sequences under telemetry loss, and state-persistence
  behavior are pinned by the negative-control suite.

### Changed

- Theme resolution unified across dashboard and explorer: an explicit
  saved preference first (shared `lai-theme` key; legacy per-page keys
  honored on read), then the OS preference, then a dark fallback; both
  pages write all three keys so the choice follows the reader between
  the two surfaces.

- Explorer visual density: the introductory header is reduced to two
  short sentences; dataset scale, scope, and hardware detail move into an
  expandable "Dataset scale, scope & hardware" section; research
  paths move into a collapsible fold that opens automatically while
  a path is active, so filters and measurements are visible
  immediately. All disclosures are retained (moved, not removed).
- Dataset refinements from the explorer overhaul: MGG workload strings
  no longer embed model labels (workload describes the workload; model
  identity lives in the model columns — matched cross-model comparisons
  now type as controlled configuration comparisons); Muse deep-eval rows
  carry their recorded KV-cache precision (nvfp4); DEC5/DEC7/DEC8 rows
  whose recorded model text names no family inherit the campaign-era
  Qwen4 family under a documented reconstruction rule (schema.md); DF2
  comparison rows name their baselines.
- Dashboard concurrency charts (`conc-aggregate` / `conc-per-request` /
  `conc-ttft`) are scoped to their declared source campaigns
  (DEC7/DEC8): rows from other eras never pool into their underlying
  tables even when they share metric and concurrency semantics
  (campaigns are disjoint eras).
- Research-integrity corrections C35–C38 (2026-12-20 integration),
  appended to the corrections history (append-only; C1–C34 verbatim):
  the Muse verdict's "+17% above upstream's 400 W reference of 1,545
  tok/s" is disclosed as an uncontrolled external-reference comparison
  with no efficiency claim (C35); the v0.8.0 control-row discrepancy
  against the 2026-12-18 matrix row is flagged, not reconciled (C36);
  the DFlash2 campaign JSON target-checkpoint field vs the
  report-identified splice base is flagged, not reconciled (C37); the
  unsupported "cleaner post-error tool-call handling" claim is removed
  — no Qwen4 tool-probe result exists (C38). The Muse case study now
  carries the matched-concurrency scope (no comparative high-concurrency
  winner is declared), the configured-vs-exercised context distinction,
  and the harness-vs-model tool-probe split.
- UPS example scripts (`examples/scripts/power-monitor.sh` and
  `shutdown-decision.sh`): recognized status tokens follow RFC 9271
  (NUT) section 5.1 through one shared conservative classifier;
  unsupported or malformed tokens are reported and treated as unknown;
  strike-state persistence is atomic (temp file plus rename, mode 600,
  read-back verification); contradictory primary power-source
  combinations classify UNKNOWN and can never confirm battery operation;
  DISCHRG alone is a discharge indicator, not a primary source; and an
  online status carrying condition indicators yields advisory guidance
  instead of an all-clear.
- Validation isolation: `scripts/check` and the negative-control suite
  run example scripts against a disposable state directory instead of
  the invoking user's real state directory.
- Quality gate: new checks for dashboard and explorer byte fidelity,
  category-table content, chart-data registry coverage, source-reference
  format, editorial standards, and the Pages workflow. `.gitattributes`
  pins LF for byte-compared artifacts and marks genuinely generated
  files.
- Documentation corrections from review: whole-system AC wall-power
  status is stated accurately (wall telemetry was recorded continuously
  2026-10-27 through 2026-12-17; retrospective correlation is published
  in Category 16 and in the dashboard's Whole-system AC power section,
  with explicit AC-outlet scope labels separate from per-card GPU
  telemetry; published energy figures remain GPU-scoped); tested-memory
  configuration and
  the non-stock P2P/LACT provenance are documented in
  `docs/hardware-reference.md`; the README was restructured as a
  concise landing page; decision records, case studies, and category
  wording were corrected against the shipped dataset.
- Campaign attribution: five benchmark campaign generations produced
  the 2,584 canonical measurements; the pre-basalt NInfer-era work
  remains a historical side track in the research inventory.
- Operations examples: `model-inventory.sh`, `backup-plan.sh`, and
  `restore-rehearsal.sh` gained input validation and failure handling
  from review (empty predicate lists, ARG_MAX-safe batching, exact
  snapshot-id matching, and reported failures on empty globs or failing
  finds).

### Fixed

- Explorer URL handling: a shared link carrying only a research-path
  id now applies that path's deterministic filter state (previously
  the path description rendered while the table stayed unfiltered),
  and "Reset all" clears the comparison selection and output so no
  stale comparison content survives a reset.
- UPS scripts: missing or malformed telemetry warns, resets
  confirmations, and does not claim headroom; the displayed strike count
  always reflects the persisted state; strike-state writes are atomic
  and failures propagate; malformed state files are rejected instead of
  escalated; and created state directories come up with private
  permissions.
- Explorer GPU classification prefers the measurement's own
  `gpu_config` over the evidence-text fallback, fixing rows previously
  mis-bucketed by single-text evidence records; comparison typing
  labels material-condition differences before any delta.
- Category generation: metric/workload predicate matching was fixed,
  previously empty tables are populated, and cross-era baseline/
  recovered twins are suppressed.
- `scripts/check` exits BLOCKED when the repository root cannot be
  resolved instead of running validators from the wrong directory, and
  the ShellCheck scan scope covers every shipped shell script.
- 976 measurement `source_ref` citations that embedded a redundant
  arm-letter subdirectory were corrected; every corrected reference
  resolves uniquely and all measurement values are unchanged.

## [0.1.0] - 2026-12-14

Pre-publication reference-implementation candidate. Not published;
no release tag. Scope: deployable reference architecture, generic examples,
operations documentation, decision records, the integrated sanitized
benchmark evidence track, and the repository quality gate.

### Added

- Reference architecture documentation (`docs/architecture.md`) with an original
  SVG diagram and three supported operating modes: CPU-only validation,
  single-GPU serving pattern, and multi-GPU independent-lane pattern.
- Hardware reference and capacity-planning guide (`docs/hardware-reference.md`)
  built around a sanitized dual-GPU workstation worked example, with measured,
  theoretically derived, and illustrative figures explicitly distinguished.
- Reproduction boundary documentation (`docs/reproducing.md`), including the
  verbatim honesty statements of the source benchmark study.
- Six engineering decision records (`docs/decision-records/001`–`006`):
  independent GPU serving lanes; expert placement versus tensor parallelism;
  KV-cache precision and long-context capacity; speculative decoding selection;
  production reliability versus peak throughput; system-memory coexistence.
- Operations documentation (`docs/operations/`): service management, GPU
  allocation, backup and power, troubleshooting.
- Generic systemd serving-lane example (`examples/systemd/`): hardened template
  unit, shared and per-lane environment examples, adaptation and rollback
  procedures.
- Minimal UI-layer Docker Compose example (`examples/docker/`): versioned image,
  environment-file configuration, named persistent volume, documented network
  model.
- Conservative operations example scripts (`examples/scripts/`): backup
  planning, model inventory and checksums, backup verification, restore
  rehearsal, power-state monitoring, shutdown decision logic. All run in
  dry-run/simulation mode by default against synthetic fixtures; none performs
  destructive actions.
- Benchmark-track boundary documentation (`bench/README.md`) and the
  integrated sanitized benchmark research track (`docs/performance/`):
  findings, methodology, hardware/software provenance, power and
  operating economics (GPU-telemetry scope, stated explicitly),
  limitations, negative results, corrections history, four engineering
  case studies, a machine-readable evidence dataset
  (`docs/performance/data/`: evidence index + measurements with stable
  evidence IDs, verification classes, derivations), and regenerated
  deterministic SVG charts (`docs/performance/charts/`).
- CPU-only fixture-mode runner (`bench/harness/fixture_runner.py`) with
  KB-scale synthetic fixtures (`bench/fixtures/`) and committed sample
  output (`bench/sample-output/`). New repository functionality — not a
  port of any historical harness; synthetic output is strictly separated
  from measured evidence.
- One-command quality gate (`scripts/check`) with structural validators,
  example dry-run checks, and negative-control tests; disclosure audit
  (`scripts/disclosure-audit`) with committed generic patterns and an optional
  gitignored owner-local pattern file.
- CPU-only GitHub Actions workflow (`.github/workflows/ci.yml`) mirroring the
  local quality gate.
- Repository foundation: README, MIT LICENSE, CHANGELOG, CONTRIBUTING,
  SECURITY, .gitignore.

### Notes

- Third-party inference engines referenced in documentation are the work of
  their upstream authors; this repository documents deployment, measurement,
  and operations practice only. See the attribution section of README.md.
- No model files, engine source code, credentials, or private infrastructure
  identifiers are included. See SECURITY.md for the disclosure-audit scope and
  its limitations.
- External research-review reconciliation (pre-publication):
  corrected the production-gate reliability attribution (the
  0.926 hold-band floor is a tool-class criterion and is not applied to the
  overall 0.9333 score), reconciled the FC1 energy figures to the recorded
  45.7 / 15.6-minute integration windows, made `summarize.json` a valid
  standalone JSON document, normalized fixture-runner output paths and line
  endings for cross-platform determinism, classified the evidence records
  that carry no measurement row, and added a grouped GPU-wattage comparison
  chart (`power-comparisons.svg`). The quality gate, validators, and
  negative controls were extended to cover these corrections.
- External-review re-verification (pre-publication):
  re-verified the DEC8 power integrations against the shipped
  1-Hz telemetry — FC1 averages/maxima/gross reproduce within rounding,
  while the recorded net-energy residuals are flagged UNRESOLVED (the
  per-sample idle-floor hypothesis is excluded: it is bounded by the flat
  20 W model, opposite direction); corrected the FlashNext power-ratio
  presentation (published averages round to 1.78×; the campaign record's
  1.77× quote is preserved with attribution and the truncation noted);
  replaced bare spec-width "−40%" shorthand with the exact per-workload
  deficits (study headline attributed). Recorded as C30–C32 in the
  corrections history.
- Pre-publication presentation and review cycle: redesigned the README as
  the project entry point (60-second orientation, the featured
  reliability-gate decision, watts-first power section, navigation,
  hardware context); applied independent reviewer findings (script safety
  guards for non-numeric UPS telemetry and manifest path containment;
  chart alt-text/annotation accuracy; dataset citation and precision
  fixes; campaign-vocabulary definitions; new troubleshooting entries);
  added an arithmetic-notes validator (regression coverage for the
  C30–C32 correction class) and additional negative controls. The
  quality gate and negative-control suite were extended accordingly.
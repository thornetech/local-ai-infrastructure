# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project aims to follow [semantic versioning](https://semver.org/spec/v2.0.0.html)
once a public release line is established. The repository is public; no tags
or releases are published yet.

## [Unreleased]

Post-0.1.0 candidate refinements from the independent release-candidate
audit: operational worked example, monitoring integration contract,
schema and README clarity fixes, and doc-drift regression controls.

### Added
- Phase 6R.1 discharge-indicator regression coverage: 1 new control
  (registered controls 164 → 165) — an exact table over 13 synthetic
  statuses x 2 telemetry regimes with a seeded confirmation count:
  DISCHRG alone, DISCHRG+LB (both token orders), DISCHRG+BYPASS
  (both orders), OB / OB DISCHRG / OB LB battery confirmations,
  OL DISCHRG, CHRG DISCHRG, and unchanged online handling (OL,
  OL CHRG, OL LB advisory). Demonstrated to fail against the
  pre-6R.1 implementation (3 controls failing there: the 6G.2
  matrix row, the Q-05b combination, and the Q-09 table).

- Phase 6Q.2 final-source-verified corrections regression coverage:
  9 new controls (registered controls 155 → 164) — contradictory
  power-source exact UNKNOWN behavior with explicit warnings and
  seeded-confirmation resets (9 combinations x 2 telemetry regimes),
  legitimate unambiguous combination exact behavior (8 combinations),
  invalid-status observations breaking the confirmation sequence (6
  invalid types; confirms-required 2 and 3), CLI-misuse
  non-mutation, loud failure reporting when the state location is
  inaccessible, GNU mv -f vs -fT directory-destination semantics, a
  deterministic injection regression for the destination-becomes-a-
  directory case, and the narrow advisory guidance categories on both
  scripts (7 cases).

- Phase 6Q.1 review-remediation regression coverage: 5 new controls
  (registered controls 150 → 155) — OL LB utility-source semantics
  (seeded strikes reset; LB never confirms a battery shutdown; both
  telemetry regimes; both scripts), LB-alone never establishing battery
  operation, contradictory/unknown primary-source combinations never
  classifying healthy with cross-script state agreement, validation
  isolation (simulated sentinels preserved, suite default-runs
  disposable, failure-path cleanup), and recurring-telemetry-loss
  confirmation sequences including a non-default confirms-required 3.

- Phase 6O/6P UPS-example hardening: RFC 9271 (NUT) section 5.1 status
  token coverage in `power-monitor.sh` and `shutdown-decision.sh` (OB LB
  now classifies as on-battery with a low-battery warning; LB, FSD,
  ALARM, OVER, RB, NOCOMM, OFF, CAL, TEST, BOOST, TRIM, COMM, TICK, TOCK
  are recognized; unsupported tokens are listed in a warning and never
  silently dropped); atomic strike-state persistence (temp file in the
  destination directory + rename, mode 600, read-back verification,
  interruption cleanup, non-regular-destination refusal); a shared
  telemetry classifier (missing/blank/non-numeric/out-of-range is
  unknown — never zero, never headroom); literal field-name matching
  with duplicate-field ambiguity detection; 22 new regression controls
  (registered controls 128 → 150), 17 of them verified to fail against
  the pre-hardening implementation.
- `.gitattributes`: `linguist-generated=true` narrowly scoped to
  genuinely deterministic generated artifacts (dashboard/explorer
  generated HTML, generated category Markdown, generated chart SVGs,
  fixture-runner sample captures) — each with a committed generator and
  a byte-fidelity gate. Hand-authored docs, canonical datasets,
  generator sources, and the architecture diagram are not classified;
  no `-diff` attributes; LF normalization unchanged.

- Phase 6M interactive benchmark dashboard
  (`docs/performance/dashboard/`): a chart-first, static, single-file
  dashboard generated deterministically from the canonical CSVs — 35
  visualization specs (28 interactive native-SVG charts + 7 table cards)
  covering single vs dual GPU scaling, context scaling to 1M tokens,
  concurrent serving grids, engine/model-pack comparisons, quantization,
  speculative decoding, watts-first power and efficiency, the production
  reliability gate, hardware topology, and negative results. Every chart
  carries its question, caveats, evidence sources, underlying table, and
  CSV/SVG/PNG export; per-chart shareable links, hash-routed navigation,
  dark/light themes, and a mobile layout are included. New
  `dashboard-fidelity` gate check (byte-identical regeneration + embedded
  payload contract: unique ids/figs, valid sections/types, non-empty
  caveats/sources/tables, known color keys) + 3 negative controls and
  1 positive control (registered controls 121 → 125).
- Phase 6M Pages deployment shape: the allowlisted artifact becomes
  exactly two inspected files — the generated dashboard at the site root
  and the generated explorer under `/explorer/` — with per-file
  byte-comparison before upload; the `pages-workflow` check and its
  controls were extended to the two-file contract (reason recorded in
  the workflow header: independently generated, independently
  byte-fidelity-gated artifacts).

- Phase 6M.1 external-review remediation: horizontal-bar CSV exports
  corrected to a consistent `label,value,unit,min,max,note` schema with
  server-side generation (`dashlib.csv_for`) embedded in the payload; the
  gate now validates EVERY embedded export with a real CSV parser
  (`_csv_schema_problems`), with three controls (original 6-field-header/
  5-field-row defect rejected; corrected schema accepted; tampered
  embedded CSV rejected end to end) — registered controls 125 → 128.
  Mobile horizontal-chart geometry rewritten: narrow mode places labels
  above bars with word wrapping and a fixed value column, guaranteeing
  positive plotting widths from 320 px upward (the previous layout
  computed negative widths for long-label charts at phone widths).
  Mobile opening polish: redundant dataset-scale line hidden on phones
  (counts remain in the KPI tiles), top-bar links collapse into the
  sidebar disclosure menu, hero/KPI compaction brings the flagship chart
  into the opening viewport. Also: production-gate bars carry the
  repository's recorded role vocabulary; concurrency table/caveat wording
  corrected to recorded median-summary rows stratified by engine version
  and pack (not raw repetitions); SVG/PNG exports resolve theme variables
  per theme; the "nothing is hardcoded" claim narrowed to chart series
  and dataset counts with editorial quotations labelled as such.

- Phase 6J.1 explorer-integrity contracts: new `explorer-semantics`
  quality-gate check (GPU-classification precedence — measurement
  `gpu_config` authoritative with the conservative evidence fallback;
  dataset-wide evidence/measurement placement consistency; comparison-
  typing token contract) + 4 negative controls (precedence removal, two
  misleading-evidence regressions, comparison-typing removal) and a
  positive control on the real tree.

- Phase 6J.2 editorial standard: new `editorial-standards` quality-gate
  check — case-insensitive scan of every repository text file for one
  prohibited informal placeholder term (the term is assembled at
  runtime; no shipped file embeds the literal word) + negative/positive
  controls. README "why it matters" line reworded to precise,
  professional terminology.

- Phase 6J.2 source-citation integrity: new `source-ref-format`
  quality-gate check — measurement `source_ref` citations must not
  carry redundant arm-token subdirectories (the 976-row DEC8
  construction-error class); the arm letter lives in the filename
  prefix only. Negative/positive controls included.
- Phase 6L public explorer deployment: GitHub Pages workflow
  (`.github/workflows/pages.yml`) — main-branch-only, validation-gated on
  the full quality gate (ShellCheck v0.12.0 in isolated runner temp
  storage), least-privilege OIDC deployment (top-level contents: read;
  deploy job adds only pages: write + id-token: write), non-cancelling
  concurrency guard, full-commit-SHA action pins, and an allowlisted
  single-file artifact (the generated explorer) inspected before
  publishing. New `pages-workflow` gate check + negative/positive
  controls. Explorer: research-areas navigation (11 curated deterministic
  entry points linking the published research categories), a
  dataset-scale + tested-hardware strip (counts computed at generation
  time from the canonical CSVs), a concurrency-semantics filter,
  limitations in the search haystack, useful empty states, absolute
  public-GitHub documentation navigation, and the README quick-start
  clone URL.

- Phase 6J benchmark recovery and publication: 15 research categories
  (`docs/performance/categories/`) generated from the canonical dataset —
  `measurements.csv` grown from the 156-row baseline to 2,584 measurements
  (2,428 recovered rows + 156 preserved baseline rows; recovered IDs
  M157+), 126 evidence records, 1,220 repetition rows (DEC7-only), 14
  telemetry-window rows, 442 historical-reference rows
  (`historical-references.csv`). Every category table renders FROM the
  dataset via declarative specs (`table_specs.py`); the generation
  pipeline (`generate_categories.py`) and the gate's new `table-content`
  check keep the committed documents byte-identical with no unexpected
  empty tables.

- Operations worked example (`docs/operations/worked-example.md`): an
  eleven-step operator walkthrough (architecture → GPU allocation →
  capacity math → configuration review → CPU-only validation → fixture
  runner → benchmark interpretation → unreliable-candidate rejection →
  deployment decision → backup/rollback readiness → monitoring
  requirements) with real captured CPU-only fixture output; local paths
  shown in portable form; explicitly not a production-deployment
  transcript. Linked from the README navigation table.
- Monitoring integration contract
  (`docs/operations/monitoring-integration.md`): metric catalog covering
  GPU/host/service/request measurements with verified-historical,
  pattern-shipped, and requires-instrumentation status; six integration
  disciplines (read-only+atomic, label hygiene, scope labels, loopback
  default, alerts mapped to the troubleshooting catalog, honest gaps);
  one labeled synthetic metric-line example. No monitoring stack is
  shipped (boundary preserved); cross-linked from `architecture.md`.
- Owner-local disclosure-audit configuration in use
  (`scripts/disclosure-audit.local.json`, gitignored), populated from
  the approved owner-pattern set recorded in the private assessment;
  resolves the prior phase's "owner-local config absent" limitation.
- Three positive regression controls: the worked example's quoted
  fixture-runner and example-script outputs are checked against live
  runs, and the gate entrypoints' executable bits are checked
  (controls 82 → 85).
- `.gitattributes`: LF pinning for the text artifact classes that
  participate in byte-comparison or gate parsing (chart SVGs, sample
  outputs, CSVs, scripts, docs), so Windows checkouts with
  `core.autocrlf=true` cannot produce false byte-mismatch findings.
- Benchmark explorer (`docs/performance/explorer/`): a self-contained,
  offline, deterministic interactive explorer over the canonical dataset
  (presets, filters, guarded typed comparisons, power view, CSV download)
  with gate-enforced byte fidelity. EXT-H1 adds canonical measurement rows
  M155 (FC2 FlashNext dual 647.0 W) and M156 (FC1 MXFP8 471.4 W) so all six
  charted power averages are discoverable, plus a regression control proving
  it; EXT-H2 renders range measurements (e.g. 535–572 W) without manufactured
  midpoints; EXT-H3 labels comparison types and lists differing conditions
  before any delta. Regression controls 96 → 99.

### Changed
- Phase 6R.1 (Q-09): discharge-indicator classification — this
  conservative recommendation-only reference implementation requires
  explicit OB evidence before an observation can contribute a battery
  confirmation. DISCHRG is a discharge indicator (RFC 9271: usually
  implies OB, with a documented OFF exception), not a primary source:
  DISCHRG alone (or with BYPASS) classifies UNKNOWN with an explicit
  insufficient-primary-source / contradictory-status warning and never
  confirms. OB, OB DISCHRG, OB LB, and all online/bypass/advisory/
  OFF/NOCOMM/unsupported-token handling, numeric thresholds, and the
  consecutive-confirmation policy are preserved. Both scripts share
  the identical classifier (byte-identity parity control).
- Phase 6R.1 (Q-10): README opening campaign attribution corrected —
  five benchmark campaign generations (DEC1-HISTORICAL,
  DEC4-FLASHNEXT, DEC5-QWEN4, DEC7-ENGINE-PACK, DEC8-NEXTGEN)
  produced the canonical 2,584 measurements (grouping verified
  independently from the shipped CSVs: 1 + 89 + 352 + 1,123 + 1,019);
  pre-basalt NInfer-era work is preserved as a retained historical
  side track within the broader research inventory (inventory.md §2),
  not as part of the canonical measurement population. No underlying
  data changed.

- Phase 6Q.2 (Q-05): UPS classification policy corrected — genuinely
  contradictory primary power-source information (OL/ON_LINE with OB;
  OL/ON_LINE with DISCHRG; OB with BYPASS; CHRG with DISCHRG) now
  classifies UNKNOWN with an explicit contradictory-status warning in
  both scripts; contradictory sources can never establish confirmed
  battery operation. Legitimate unambiguous combinations are preserved
  exactly (OB with DISCHRG or CHRG; DISCHRG alone; OL/ON_LINE with
  CHRG; OL/ON_LINE with BYPASS). Pinned expectations that had
  permitted contradictory-source confirmations were replaced with
  stronger exact assertions (evidence recorded in the controls).
- Phase 6Q.2 (Q-08): an online status carrying condition indicators
  (LB/RB/ALARM/OVER/FSD) now yields narrow advisory guidance
  (ALL_CLEAR_WITH_ADVISORY / MONITOR_ADVISORY) instead of an
  unqualified all-clear; ordinary healthy OL and OL CHRG behavior is
  unchanged; zero battery confirmations preserved.
- Phase 6Q.2 (Q-06): documentation now states the telemetry semantics
  precisely — ONE valid below-threshold reading confirms while the
  other field is unavailable; when no valid below-threshold reading
  exists, missing or unusable evidence never implies adequate
  headroom; the threshold policy is unchanged.
- Phase 6Q.2: README opening restructured for first impressions
  (platform/purpose + research scale → prominent dashboard/explorer
  links → architecture → findings); the "what this is not" boundary
  content moved into the research-scope section; the four-facets
  overview moved into the documentation section; the 15-category
  navigation now sits in a GitHub-compatible details/summary block
  (all links and validation requirements preserved). No dataset,
  dashboard, explorer, generator, or SVG changed.

- Phase 6Q.1 (Q-02): automatic validation isolation —
  `scripts/validate.py` gains `isolated_state_dir()`; the dry-run
  validator and the negative-controls suite now route example-script
  default state resolution (XDG_STATE_HOME) to a disposable directory.
  `./scripts/check` (and either entrypoint run directly) no longer
  writes synthetic state into the invoking user's real state directory.
  HOME/PATH stay intact (tool discovery, git functionality); explicit
  `--state-file` arguments are unaffected; example scripts are
  unchanged outside validation; cleanup runs on normal and failed
  exits.
- Phase 6Q.1 (Q-03/Q-04): documentation precision — the confirmation
  policy now states that recovery requires the full fresh consecutive
  confirmation count and that recurring telemetry loss can delay a
  recommendation indefinitely (the deliberate tradeoff: never act on
  stale evidence); the atomic-persistence description now distinguishes
  a lost confirmation (delays a later recommendation) from a lost reset
  (can leave a stale-high count), documents the rename-based success
  semantics, and states the state-directory trust model (parent
  components, TMPDIR fallback caution).

- Phase 6O: the root README is restructured as a concise engineering
  landing page (~29.8 KB → ~15.4 KB) that keeps every validator-
  enforced element (single-line dataset marker, links to all 15
  research categories, scoped findings with their qualifications,
  attribution, CPU-only validation instructions) and states the local
  prerequisites explicitly: bash, Python 3 standard library only, git;
  optional tooling reports an honest SKIPPED.
- Phase 6O navigation/publication cleanup: the explorer link now
  points at the live /explorer/ path; obsolete "next authorized Pages
  deploy", "privately maintained", and "CI awaiting its first
  execution" statements are corrected (root and performance READMEs,
  explorer hosting section, CONTRIBUTING, ci.yml header, serving-lane
  unit Documentation comment). Historical changelog and decision
  records are deliberately left untouched.
- Phase 6O: serving-lane@.service comment corrections — the
  RequiresMountsFor sync statement now names MODEL_MOUNT_POINT (the
  enforced contract; MODEL_STORAGE_DIR may be the mount point or a
  subdirectory beneath it); historical debugging detail is condensed
  (examples/systemd/README.md already carries it); the legacy-service
  mutex guard is documented as a deliberate refusal (do not convert to
  Conflicts=, which would stop a possibly-intentional competing
  service).
- Phase 6O: the broader historical decode-regression range (2.4–32.8%)
  in docs/architecture.md and docs/hardware-reference.md is now
  scope-labeled against the shipped peer-ladder range (10.8–32.8%,
  findings F3). Headline ranges are unchanged.
- Phase 6P: the UPS scripts pass numeric comparisons to awk via -v
  variables (no interpolation into program source); missing option
  values fail with a prefixed message and exit 2 (consistent with
  unknown-argument handling); the invocation-model assumption is
  documented (a single sequential poller; atomic visibility is not
  crash durability and not serialization of overlapping
  read-modify-write cycles).

- Phase 6J wall-power status and measurement-boundary corrections: the
  stale "whole-system wall power does not exist" claims are replaced by
  the accurate status everywhere power/energy content appears —
  whole-system AC-input telemetry (measured at the wall outlet, inclusive
  of both GPUs, CPU, motherboard/chipset, system RAM, storage, cooling,
  PSU conversion losses, and all other powered internal hardware) was
  recovered through a separate external analysis; benchmark-level
  correlation and validation are pending; no preliminary findings are
  published, none are estimated, and no current reading is applied
  retrospectively to campaign-era results. The GPU-scoped telemetry
  (NVIDIA monitoring tools, per card) vs whole-system wall-power boundary
  is now explicit in the power chapter §1 (incl. the gross-vs-incremental
  -above-idle requirement for any future whole-system result),
  methodology §12.3, limitations §6, inventory, both READMEs, case
  studies, chart generator + `gpu-power.csv` scope notes, explorer
  README, the monitoring-integration contract, and decision record 005.
  Published energy figures remain GPU-scoped by source (J/token chain =
  GPU0 telemetry × client wall time; DEC8 Wh records = 1-Hz GPU power
  integration); "GPU telemetry is never wall power" survives everywhere.
  The gate's `power-dimensions` check now requires the recovered/pending
  formulation + boundary tokens and bans non-existence phrasing across
  the public tree.

- Phase 6H.3 hardware-documentation corrections: tested-memory configuration
  stated as owner-confirmed 128 GB DDR4 ECC quad-channel (4 × 32 GB DIMMs),
  removing the owner-reported / not-independent-verification caveat for the
  installed configuration (memory frequency is not claimed — not in retained
  evidence); patched/enabled PCIe peer-to-peer between the two RTX 5090s
  documented (owner-confirmed, non-stock) with the platform-connectivity /
  enabled-P2P / engine-utilization distinction and the preserved DEC4 P2P
  negative results (RC1-R36 zero end-to-end gain; no P2P inference speedup
  claim); stale "privately maintained / public publication pending" statements
  removed (the repository is public).
- Root README and benchmark landing page redesigned benchmark-first (hardware,
  software, measured scope, and reproduction on the first screen; watts-first
  power; priority research questions with named gaps); measurement-count
  references updated 154 → 156 for the two added power rows.

- README: the sixty-seconds table names the engine and model class once
  (third-party attribution referenced); the opening paragraph is split
  into two sentences; the campaign-label parenthetical now states the
  hierarchy (five campaigns DEC1/DEC4/DEC5/DEC7/DEC8; FC1/FC2 and q4opt
  are DEC8 sub-streams); a no-clone reviewer note was added to the
  quickstart.
- `docs/performance/data/schema.md`: the `context_length` column
  description now enumerates what the column actually carries (decimal
  prompt-token counts, engine-configured binary contexts, ranges,
  workload-window descriptors) and points at the FINDINGS distinction.
- `docs/architecture.md`: the monitoring-boundary section cross-links
  the new integration contract.
- Release-review hardening: `REQUIRED_FILES` now includes the two new
  operations docs; `chart-data` enforces that every committed chart SVG
  is in the `generate.py` CHARTS registry (orphan SVGs would never be
  regenerated); `markdown-links` resolves cross-file `#anchor` links
  against the target's heading slugs.
- `bench/harness/fixture_runner.py`: an unreadable fixture file now
  exits 2 (usage/environment class) with a readable message instead of
  escaping as a traceback with exit 1.
- `scripts/check`: the summary now names BLOCKED checks (parity with
  failed/skipped lists).
- `.github/workflows/ci.yml`: tool-version recording moved before the
  gate so a failing gate still leaves a runtime record.
- `SECURITY.md` and the `disclosure-audit` docstring: audit-scope
  wording aligned with implemented behavior (tracked plus
  untracked-not-ignored files in git mode); the unit-reference email
  suppression residual risk is now stated explicitly.
- Documentation clarifications from the independent methodology
  review: `charts/README.md` struct-gap annotation now carries all four
  depths and the non-monotonic label; `negative-results.md` §10.5
  reconciles the 13.4 GiB planning floor with the instantaneous guard
  readings; the production-gate case study distinguishes the 0.926
  in-window score provenance from the gate population and links the
  hold-band definition.
- Client-review hardening of the operations examples:
  `model-inventory.sh` rejects an empty extension-predicate list with a
  usage error instead of a broken `find` invocation;
  `backup-plan.sh` batches file sizing through `xargs`/`stat` so real
  source trees cannot exceed ARG_MAX (output bytes unchanged — apparent
  size semantics preserved).
- `monitoring-integration.md`: a "what an engagement would add on top
  of this contract" subsection (healthcheck pattern, companion-stack
  artifacts, ownership decisions) closes the client-facing gap without
  crossing the no-monitoring-stack boundary.
- Documentation-review clarifications: the README `decode-context`
  alt text now matches case study 1 (dual-GPU trails below 1M; at 1M the
  families are near parity and struct favors dual); the sixty-seconds
  cell lists both model families (Qwen4 track plus the FlashNext family);
  `docs/performance/README.md` says every number *cites an evidence ID
  resolvable in the dataset* rather than "links to its dataset row".
- Chart description corrections (via `generate.py`, then regeneration —
  the two affected SVGs changed, the other thirteen stayed
  byte-identical): `spec-decode-short` scope line no longer contradicts
  its own 2-pass whiskers; `vram-peak` desc names all four run classes
  (including the dual-long single 1M decode peak) and points at the
  chart-data CSV for per-point provenance.
- Sysadmin-review hardening of the operations examples and the Docker
  example: `power-monitor.sh` / `shutdown-decision.sh` now reject
  malformed numeric telemetry (multiple dots, lone dots) with the
  documented "treated as unknown" warning instead of letting it reach
  `awk`, and validate threshold/strike flags at parse time (exit 2 on
  misuse); `model-inventory.sh` normalizes a trailing slash in
  `--model-dir` so manifest names stay `sha256sum -c`-compatible;
  `restore-rehearsal.sh` announces the kept scratch target on the
  checksum-failure path.
- `examples/docker/README.md`: the endpoint section now notes that
  upstream documents both `OPENAI_API_BASE_URL` (singular) and
  `OPENAI_API_BASE_URLS` (plural, semicolon-separated, defaulting to the
  singular) and that the pinned tag's docs govern; the static-validation
  list no longer claims "no embedded credentials" as a compose-validator
  rule — credential detection is credited to the disclosure audit with
  its pattern-scope caveat.
- `examples/scripts/README.md`: documents the text-format SHA256SUMS
  limitation of the restore-rehearsal manifest parser.
- Technical-review corrections (independent AI-infrastructure pass):
  findings F1 now states each run's prompt length (RC1-R21 used a
  996,223-token prompt; RC1-R05 the exact 10⁶ prompt) instead of
  bundling them; F2 carries a scope note for the depth-resolved drafter
  comparison (the long-decode DFlash2 series and the final-scaling
  single-int8 ladder — drafter unrecorded — disagree 10–23% at 250K/500K
  single-GPU (int8) decode (recomputed from the shipped rows);
  limitations §3 item 16 now records the divergence and the no-splicing
  rule); the KV decomposition no longer claims the architecture
  constants close the fit exactly (naive arithmetic 10,240 vs measured
  9,920 B/token quantized K/V, −3.1%; engine KV layout unrecorded;
  per-token vs per-sequence invariant state clarified in findings and
  hardware-reference); prefill ratio ranges state 1.5–1.82× so the
  1.82× 1M data point is no longer hidden behind "1.8×" (findings, DR002,
  hardware-reference, architecture); DR003's prefill bullet states
  per-run prompt lengths; DR004's width sweep is described as 2–8 (no
  width beyond 8 exists in any artifact), "plain" is no longer called a
  drafter family, and the reproduction claim is scoped to the 1M struct
  arm; DR001/DR006 evidence labels map onto the canonical five classes;
  architecture.md's "32 GB card" corrected to 32 GiB per the units
  convention; bench/harness README states the shipped fixtures exercise
  five of the implemented validation rules; bench README qualifies the
  accuracy-reproducibility row (suite generator in shell history only;
  some suite hashes unrecorded); M070's warm-path note aligns with
  findings' DEC5/DEC1 metric-family separation.
- Sysadmin-review follow-ups (second-pass findings):
  `restore-rehearsal.sh --snapshot` now matches the snapshot id as an
  exact TSV field instead of a grep regex prefix; `backup-plan.sh`
  warns (and exits 1) on an empty glob field or a failing `find`
  instead of silently reporting a zero-file tier;
  `examples/scripts/README.md` documents that `shutdown-decision.sh`
  maintains a strike-state file outside the repository tree, so the
  "read-only operations" bullet no longer overstates.
- External-review and advisory corrections: `negative-results.md` §10.5
  now cites the NGC-019 row (W1 guard abort) for the 13.8–14.0 GiB
  readings — the NGC-018 row carries the E-phase 13.6/12.7 deferral
  readings; the inter-ladder divergence statistics are recomputed from
  the shipped chart01/chart04 rows (single-GPU int8 10–23% at 250K/500K;
  dual configurations diverge further where recorded; the ≤1.7% at 32K
  and ≤0.4% at 1M agreement clauses verified by recomputation) across
  findings, limitations, and this file; the warm-path 4.9k–5.5k bounds
  are documented as definition-dependent (a fresh-tokens/warm-time
  recomputation from the shipped chart07 series spans ≈3.6k–5.4k);
  the `bench/README.md` accuracy-reproducibility row now cites
  limitations §4 items 3–4 for the shell-history/suite-hash caveats
  (the statement lives there, not in methodology §4); the README
  sixty-seconds cell attributes the FlashNext family to the DEC1
  historical record (attribution inferred), DEC4, and the DEC8 FC
  windows, and the "fastest measured configuration" wording is
  reconciled to "the fastest configuration to reach the reliability
  gate (candidate C)" with candidate D's separate bench-stage
  disposition recorded in decision record 005; decision records 001/006
  keep their scoped historical labels and the architecture glossary now
  acknowledges them as scoped variants (methodological-historical labels
  a recorded methodology artifact, not a measurement).
- `shutdown-decision.sh`: with malformed/unknown telemetry the operator
  action now states that the comparison was unavailable ("investigate
  rather than assume headroom") instead of claiming thresholds were
  compared. New positive control pins misuse/malformed failure behavior
  (bad flags exit 2; unknown telemetry warns and never escalates; an
  unknown snapshot id fails loudly); `backup-plan.sh` is pinned by the
  doc-drift control (controls 85 → 86).

### Fixed

- Phase 6R.1 (Q-09): DISCHRG alone could establish a confirmed
  battery operation — and DISCHRG+BYPASS classified as ON_BATTERY
  because the contradiction check tested only OB x BYPASS — so a
  seeded strike plus below-threshold telemetry could reach
  SHUTDOWN_NOW_RECOMMENDED from discharge-only evidence, despite the
  RFC 9271 distinction between discharge indicators and primary
  power-source identification. Corrected to require explicit OB
  evidence (see Changed above); pinned expectations that had
  permitted discharge-only confirmations (the 6G.2 matrix row and the
  Q-05b combination) were replaced with stronger exact assertions.

- Phase 6Q.2 (Q-05): contradictory primary power-source combinations
  (e.g. OL OB) could establish battery confirmations — a seeded
  strike plus below-threshold telemetry reached
  SHUTDOWN_NOW_RECOMMENDED despite documentation stating that
  contradictory status resets confirmations. Now: UNKNOWN + warning +
  reset, never a recommendation from contradictory sources.
- Phase 6Q.2 (Q-06): an invalid power-status observation (missing /
  unreadable / unparseable / ambiguous-duplicate status) exited
  before state handling, preserving a previous confirmation — LOW ->
  INVALID -> LOW could satisfy the two-strike requirement. Now such
  an observation exits 1 AND breaks the sequence via a best-effort
  reset; an inaccessible state location reports the failed reset
  loudly (never a false success claim).
- Phase 6Q.2 (Q-07): the atomic strike-state replacement used
  `mv -f`, which GNU mv resolves by moving the temp file INSIDE an
  existing directory destination while returning success (verified:
  coreutils 9.7) — contradicting the published success guarantee. Now
  `mv -fT`: a directory destination fails the replacement, the
  failure propagates, and the temp file is cleaned up.

- Phase 6P (examples/scripts): three confirmed operational defects
  fixed. (1) Missing telemetry bypassed the non-numeric warning and
  could print an "above thresholds" headroom claim without evidence —
  missing/blank/unreadable telemetry is now unknown: it warns, resets
  confirmations, and never claims headroom. (2) The displayed
  confirmation-strike count could disagree with the persisted state
  file after a reset branch — the displayed count now always reflects
  the successfully persisted state. (3) Strike-state persistence was a
  direct redirection (non-atomic; a FIFO destination could block
  forever; success could be claimed around a failed write) — replaced
  with a verified atomic replacement that preserves the previous valid
  state on failure and propagates the failure. Also: field-name
  matching no longer treats the "." in key names as a regex
  metacharacter (a decoy "ups-status:" line can no longer satisfy the
  "ups.status" key), and conflicting duplicate fields are treated as
  unknown with a warning.

- Phase 6J.1 (external-review remediation): explorer GPU classification
  now prefers the measurement's own `gpu_config` (authoritative) with the
  conservative evidence-text fallback — fixing 261 dual-peer rows that
  single-text evidence records had bucketed as single (F-1); nine
  multi-configuration `gpu_placement` evidence descriptions corrected
  (REC5-001, REC8-003/005/007, RC1-R01..R05 — gpu_placement field only);
  comparison typing extended with the offered-concurrency axis and five
  material-condition classes — M1070-vs-M1088 (conc 1 vs 8) now labels
  "Concurrency-scaling comparison — a LOAD-CHANGE comparison, never an
  equivalent-workload pair" with every material difference listed before
  any delta (F-2); `gpu_classification` column added to the filtered CSV
  export; schema documents the precedence + multi-configuration
  convention.

- Phase 6J.2 (external-review + owner findings): corrected 976 DEC8
  measurement `source_ref` citations (40 distinct paths across 8
  experiments) that embedded a redundant arm-letter subdirectory
  (`evidence/<dir>/<arm>/<arm>-fn.json` → `evidence/<dir>/<arm>-fn.json`);
  every corrected reference verified to resolve uniquely against the
  retained campaign tree with values verbatim (private resolution
  audit retained); parser path construction fixed; all measurement
  values untouched (numeric columns byte-identical). Explorer
  comparison taxonomy: scaling classifications (concurrency / context)
  now require matched material configuration — a scaling axis
  co-varying with material config changes (engine, quantization,
  model, hardware, GPU config, spec config, samples) is classified
  Confounded with the changing conditions identified explicitly;
  genuine isolated scaling and controlled comparisons preserved.

- Phase 6L explorer presentation: research-entry documentation links now
  resolve from any host (absolute public-GitHub URLs; offline explorer
  functionality unchanged — the data stays embedded); the explorer README
  describes the current five labeled comparison types plus refusal of
  incompatible pairs, and the Pages deployment. No research content changed: dataset, categories, and
  charts are untouched; the explorer regenerates byte-identically under
  the gate.

- Phase 6J category-table corrections: generation-pipeline metric/
  workload regex semantics fixed (`q()` performed exact equality on
  documented regex/substring predicates — every bare-regex spec matched
  zero rows); anchored decode grid specs now match the DEC4/DEC5
  workload-suffixed decode metrics (`decode_tps_conv/struct/prose`),
  populating the eight previously empty tables; cross-era tables no
  longer double-publish baseline/recovered twins of the same measurement
  (twin suppression, disclosed in the schema); grid tables gained
  metric/gpu/quant/config columns, render baseline-era experiment cells
  as "—" (vocabulary introduced with the 6J recovery), and render range
  records as the recorded `value_min`–`value_max` band; broad queries
  that rendered off-title rows were re-scoped (t05_cache, t06_official_
  packs → DEC7-D official-pack scope with the C26 revision-trap note,
  t08_dec7, t08_instances → narrative pointer, t10_peak_ladder/slot/
  bandwidth, t11_correctness/identity/gates, t12_v070/tailloss/ttft_
  tail/collapse, t13_affinity/nulls/fma/bandwidth, t14_transport/stress
  → narrative pointers); the DEC7-only rep-level retention boundary and
  the campaign-generation counting (five campaign generations + the
  pre-basalt NInfer era = six eras with retained measurements) are
  documented; templates 09–13/15 carry the platform/P2P non-stock
  disclosure that 01–08/14 already carried.

- Re-review correction pass (post-21e9132, from the three-perspective
  PubReview re-run): grid tables gained an engine (engine_version)
  column; DEC7 config-letter mapping + arm-provenance notes (t01_dec7_
  chain, t02_dec4_probes, t02_dec8_ladders); band rendering extended to
  t14_layers/t06_mxfp8 (+ scope tightened: generic vram rows out of the
  MXFP8 bundle); stale counts corrected (schema evidence-coverage
  126/78/48; explorer README 2,584/126; corrections range C22–C34);
  above-cap sample flags extended to the six DEC7 telemetry-window
  maxima (hardware-reference, limitations, power chapter, templates
  09/15); DEC1 multi-rate config rows annotated (t15_historical); dead
  columns dropped (t13_bandwidth/t13_fma experiment, t09 min-W);
  t05_cache now renders the DEC5 cold/warm ladder rows its note quotes;
  narrative figures labeled as campaign-record citations (q4opt B-arm
  1M: negative-results §10.1, case study 2, categories 02/12); the
  struct depth claim corrected against the rendered ladders
  (findings.md F2 values) in categories 02/05; acceptance-range note
  aligned with findings.md F2; cross-era caveat added under the depth
  matrix (category 05); t08 tables gained workload/engine/model
  labeling columns; DR006 reconciliation pointers added (114.6 vs
  147 GiB coexistence figures); "(row below)" note directions fixed;
  charts README wall-power wording tightened.

- Example UPS telemetry handling, remediated from the first GitHub
  Actions run (shellcheck-optional failure) and independent review:
  - `power-monitor.sh` / `shutdown-decision.sh`: the overlapping
    substring case patterns (SC2221/SC2222 — `*OL*` swallowed
    `*" OL "*` and classified any status containing "OL" anywhere,
    including conflicting `OL OB`, as online, while multi-token
    `ON_LINE CHRG` fell through to UNKNOWN) are replaced by one shared
    token-aware classifier: whitespace-separated NUT tokens; any
    unsupported token forces UNKNOWN (an unknown or malformed status
    never silently becomes a healthy online state); conservative
    priority OB/DISCHRG > BYPASS > OL/ON_LINE (CHRG alone is not a
    state). A 28-status synthetic matrix control pins both copies to
    identical, conservative results.
  - `shutdown-decision.sh`: `mkdir -p -m 700` (SC2174 — `-m` applied
    only to the deepest created directory) is replaced by a
    `(umask 077; mkdir -p ...)` subshell: every directory the script
    creates comes up private (700) and existing directories are never
    chmod'ed. The explicit `--state-file` no-side-effect rule and the
    symlinked-state refusal are unchanged; new controls pin 700-on-
    creation, untouched existing modes, and the symlink refusal.
  - `shutdown-decision.sh`: the strike counter no longer pre-converts
    state with `tr -dc '0-9'` (which let malformed state such as
    `error1` become a valid strike count and escalate toward a
    shutdown recommendation). The original contents are now validated
    first: canonical `0` or a leading-nonzero digit run of at most
    9 digits is honored; mixed text, signs, whitespace, multiple
    lines, leading zeros, and oversized values are rejected with the
    existing warning and never contribute (strikes stay 0). The
    documented two-strike confirmation policy is preserved; a
    13-case control pins canonical acceptance and malformed rejection.
  - ShellCheck at CI severity (`-S warning`) is clean across all six
    example scripts; a parity control runs the same check whenever the
    tool is present (honest skip otherwise — never a converted pass).
    New regression controls bring the suite to 95 (86 → 95).
- Quality-gate hardening of `scripts/check` itself (the extensionless
  gate entry point sat outside the ShellCheck scan scope): both of its
  warnings are fixed. `cd "$ROOT"` now carries a failure guard
  (SC2164) — if the repository root cannot be resolved or entered, the
  gate exits BLOCKED (2) with a stated message instead of silently
  running validators from the wrong directory; the unused `nc_status`
  capture is removed (SC2034, a dead assignment — the negative-controls
  failure branch still reports FAIL exactly as before). The
  `shell-syntax` and `shellcheck-optional` checks, and the CI parity
  control, now cover every shipped shell script through one shared
  shebang-aware `shipped_shell_scripts` enumerator (including
  extension-less entry points); the parity control imports the same
  enumerator, so scan scope cannot drift from the gate. Two regression
  controls: ShellCheck parity across all seven shipped shell scripts,
  and a behavioral check that `scripts/check` exits BLOCKED when its
  repository root is unresolvable (controls 95 → 96).
- Accuracy corrections from independent review: power-and-efficiency §6 no
  longer draws PSU/UPS sizing implications from GPU telemetry; the
  power-comparisons chart face now carries the record-quote and two-cards /
  600 W-limit caveats (the annotation band no longer silently drops notes);
  case-study-1's 2.4 %-floor itemization replaced with the findings-F3
  disclosure and the 1M sign convention corrected; the landing-page
  comparison sign convention aligned; explorer overview/preset prose scoped
  correctly (DEC5 decode 1M exception; DEC8 FC2 power); explorer README
  comparison bullet updated to the shipped behavior.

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
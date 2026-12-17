# Limitations

The disclosure backbone for the benchmark research track. Every limitation
below is artifact-evidenced (the private audit holds full source paths).
This document ships **next to** every headline figure in the track: a
figure without its limitation counterpart does not ship.

## 1. Scope limits — what this research is NOT

1. **Not a million-token reasoning evaluation.** The only 1M-context
   quality evidence is a 3-code needle retrieval at 128K/500K/1M (n=9
   deterministic samples, temperature 0, no controls, no variance).
   Retrieval success at depth does not establish comprehensive long-context
   reasoning. No QA-at-depth, no needle suite at 1M, no reasoning eval
   beyond ~32K exists.
2. **Not a quality/accuracy study of quantization.** DQ6/DQ8/KV/
   calibration comparisons measured throughput and draft acceptance only.
   Acceptance shifts are distribution-change signals, not quality scores.
   The engine repo's vendor KLD table is a separate engine-author
   measurement — never mixed with study measurements.
3. **Not an engine benchmark of basalt.** basalt is used as a fixed tool
   (one build per campaign). Engine-version comparisons (DEC7/DEC8)
   measure *this workload on these builds*, not engine quality in general.
4. **Disjoint campaigns, not one comparable matrix.** DEC4 (Flash Next
   model, basalt 0.6.0, dual-peer, internal MTP) and DEC5 (Qwen4-35B-A3B,
   basalt 0.6.2, single/peer/split topologies, DFlash2) differ in model,
   engine build, drafter, and topology. No cross-campaign throughput
   comparison is meaningful. DEC7/DEC8 are later eras on the current model
   family; their figures are labeled per comparison context.
5. **No real-world agent/advisor performance data.** Role attribution,
   advisor accuracy, ≥8-concurrency sweeps, and sustained generation under
   concurrency remain open evidence gaps; the supplemental concurrency case
   study (F10) is journal-verified observation, not a controlled study.
6. **No tensor-parallel measurements exist** on this platform. TP appears
   only as evaluated-and-rejected design reasoning.
7. **No cross-engine head-to-head rankings.** Vendor performance tables
   (upstream engine docs) are other machines' data; community benchmark
   directories belong to other hosts; foreign-datacenter-machine outputs
   are excluded entirely.
8. **Not a stock-hardware benchmark.** Both RTX 5090 cards run non-stock
   LACT tuning (owner-configured VRAM overclock + custom fan curves for
   reduced temperatures; one MSI board, one PNY board). Current system
   inspection reports a 14501 MHz memory clock (14701 max) — these are
   **spot readings, not sustained benchmark clocks**, and exact overclock
   offsets must not be inferred from them; exact offsets and historical
   per-campaign tuning applicability are under separate investigation and
   are not retained in the benchmark artifacts. No stock-performance claim
   is made: every temperature, power, and VRAM figure in this repository
   reflects the platform **as configured at measurement time**.
9. **Three configuration-provenance classes, not collapsed.** (1) Current
   system inspection (owner-supplied direct output, 2026-12-15): all four
   DIMMs configured at 3200 MT/s (Kingston KSM32RD8/32MFR; slots
   DIMMC1/DIMMD1/DIMG1/DIMMH1); current bidirectional PCIe P2P read/write
   independently confirmed (`topo -p2p r`/`w` OK). (2) Owner-confirmed
   historical configuration: no physical hardware changes between benchmark
   configurations; P2P enabled throughout benchmarking; patch source
   checkout located with exact provenance pending owner verification.
   (3) Independently retained campaign-specific configuration: what the
   campaign artifacts recorded (e.g., campaign-era artifacts do not log
   memory operating speed). A current-inspection fact is not automatically
   a campaign-era recorded fact. No private hostnames, usernames,
   filesystem paths, GPU UUIDs, or hardware serial numbers are published.
   Era differences across campaigns are software/model/driver, not hardware.

## 2. Measurement limitations

1. No launch-argument records in most DEC5 directories; configs
   reconstructable from engine-log lines only. Exceptions: cache and
   final-validation directories record exact args (command.json).
2. KV precision never explicitly logged in any run; int8/fp16 identity
   rests on directory names + kv-slot byte signatures.
3. Server-mode runs record no engine build stamp (accuracy evals,
   validation); identical-checkout attribution is inference.
4. No GPU throttle telemetry; clock fields are era-limited (DEC5 sampled
   telemetry retains no clock/voltage fields; DEC7/DEC8 telemetry
   summaries retain SM-clock min/avg/max aggregates). DEC5-era sampled
   power stayed below the 600 W cap and temps ≤62 °C; recorded above-cap
   samples — the DEC8 FC1 maxima (603.9 / 605.6 W) and six DEC7
   telemetry-window maxima (602.68–609.3 W) — sit a few watts above the
   nominal cap (flagged in power-and-efficiency.md §2, not reconciled);
   clock drops can be neither confirmed nor refuted.
5. No CPU governor/thread-pin record for any DEC5 run (DEC4 recorded
   powersave+EPP-performance; one governor comparison — null).
6. Generated-token counts vary across configs and runs (922–7230; DQ8 conv
   unstable between passes 1084/1005). Per-test t/s comparisons are not
   identical-output comparisons.
7. Engine-recorded non-determinism caveats: chunk-width-dependent GEMM
   bits; expert-cache placement affecting rounding. Bit-exactness not
   claimable; throughput comparisons stand.
8. pp16384 first-run warm-up penalty inflates variance (±1912) in early
   tables; mean±sd over only 2 passes.
9. Most long-context runs are single-pass; only the early single-GPU dir
   and the calibration/DQ8/KV studies have interleaved repeats.
10. Dual 32K-cold lacked the harness calibration warm-up — first-request
    effects contaminate dual-int8 32K numbers (visible decode inversion
    32K→250K).
11. mlock failed on every `--ple-io ram` run (PLE table resident but
    unlocked) — environment not fully configured; consistent across runs,
    so comparisons stand, but it deviates from intended config.
12. Expert placement differs between compared topologies: single-GPU
    "every expert is resident" vs dual/peer "device-planned MoE tail is
    off: an expert format the kernels do not cover". Decode comparisons
    across topologies conflate placement policy with GPU count.
13. Three RAM-bandwidth methodologies are not interchangeable; hardware
    baseline recorded in only 2 of ~28 DEC5 dirs; the membench-nt guard
    harness script was not found on disk.
14. GPU1 VRAM bandwidth never measured; standalone micro-bench binaries
    have zero recorded results; bundled datacenter-machine outputs belong
    to a different (H100) machine and are excluded.
15. 1M-context inputs are synthetic fixtures (opaque token-ID fixtures;
    generated filler records). Natural-text 1M behavior (KV locality,
    attention sparsity effects on real corpora) is untested.
16. Backed-KV residual: the recorded 11,496 MiB elastic backing at 1M runs
    ~1.1% below allocated×tokens (12,189 B/token × 1,000,000 = 11,624
    MiB); the engine's per-cell accounting does not close exactly from
    recorded lines. Disclosed, not explained.
17. Journal retention (F10 evidence): the serving journals span
    2026-09-06→present. The audited concurrency windows
    (2026-12-05 12:17–12:31 UTC) are fully retained inside the current
    boot; two short inter-boot gaps fall outside every audited window —
    disclosed, not concealed.
18. Case-study limits (F10): one 94 s window and one 4-request burst (no
    repetition, no scaling sweep); client-side denominators (95 s, 6.37 s)
    owner-reported; request intervals derived from server-reported decode
    rates; per-request role attribution unrecorded.
19. **DEC7/DEC8 telemetry discrepancies (flagged, not reconciled):** the
    DEC7 narrative's D-row average power (527.2 W) differs from its
    telemetry CSV (507.8 W); a "468–533 W average" is not reproducible
    from the CSV; "GPU1 avg 20–32 W" differs from the CSV. Open
    discrepancies between campaign narrative and its own telemetry.
20. **DEC7 8-slot VRAM unit looseness:** the documented "28.5–30.6 GiB"
    peak carries MiB-value decimal looseness; telemetry CSV exact peaks
    are 28,894–30,554 MiB = 28.2–29.8 GiB (corrections C27).
21. **DEC8 1M probes are n=1 in-campaign** (variance flagged); the
    production 1M-struct confirmation used 3 reps. Small-sample figures
    are labeled as such wherever they appear.
22. **DEC8 FC1 arm asymmetry:** the NVFP4 and MXFP8 arms differed in slot
    count (4 vs 2) and expert placement, and windows were unequal
    (45.7 vs 15.6 min, owner directive; nominal 45/15 labels rounded) —
    the MXFP8 statistics carry
    ~1.7× wider confidence intervals (≈3× the variance; ~3× less data).
23. **DEC8 coexistence verdict rests on partial load:** the E-phase
    full-load soak + concurrency test was deferred at a guard WARN
    (defer-not-abandon); the 128 GiB insufficiency verdict is a
    conservative lower-bound demand measurement, not a full-load one.
24. **DEC8 FC2 exploratory scope:** strict batch-identity FAILED on both
    FlashNext arms (preserved; owner-approved exploratory amendment —
    explicitly NOT a correctness pass, NOT production approval);
    sustained workloads were owner-shortened to ~15 min.

## 3. Comparability limits (confounded comparisons)

1. **flash-next vs qwen4 accuracy columns**: three simultaneous confounds —
   different engine tree/build (unrecorded stamps), dual-GPU peer vs
   single-GPU, no external drafter vs DFlash2 spec-8. Exploratory only.
2. **Model-file boundary (DEC5 02:04)**: runs ≤01:54 used the unhashed
   "standard" pack; runs ≥02:15 used the RadixArk pack (hashed).
   Comparisons crossing this boundary compare different model files. The
   calibration study deliberately spans it (that IS the comparison), but
   the standard pack's provenance is unrecorded.
3. **Context-limit boundary**: early dirs ctx 262144; RadixArk-era dirs
   1048576. KV slot accounting and expert-cache sizing differ accordingly.
4. **Drafter boundary**: plain/MTP (early) vs DFlash2 (all RadixArk-era
   serving configs).
5. **Driver boundary**: all recorded benchmark runs post-date the
   615.71.09→620.70.06 migration (2026-12-04 ~06:58 UTC); DEC1 historical
   runs have unrecorded driver state.
6. **Decode comparisons across topologies** carry the placement-policy
   confound (§2.12) and, for dual/peer, PCIe expert-read shares
   (12.6–74.7% recorded across dual/peer configs).
7. **suffix/mtp-window DEC4 sweeps**: per-run flags recorded only as
   directory names.
8. **Accuracy evals**: n=1 per cell; 1 task = 5.6/8.3 pp; 1–3 task gaps
   within noise; off-condition = floor effect; strict-shape scoring
   converts format deviations into failures; truncation at max_tokens
   under high effort is a harness artifact; single-task categories not
   reportable; the baseline server was manually started (no command.json)
   while fp16/dq8 servers were orchestrated fresh.
9. **Grader corrections**: the v3 phrase heuristic fired once, post-hoc,
   variant-specific, in the improving direction. Both pre- and
   post-correction numbers are published with the rule text; the corrected
   cell is excluded from headline conclusions.
10. **Concurrency**: 2 instances measured; `--max-running 2` configured on
    live servers; capacity beyond 2 never exercised; 1M context verified
    at 1 instance only.
11. **MXFP8 figures** (DEC8) come from distinct comparison contexts (a
    mean-decode comparison vs a 250K conversational comparison); they are
    labeled per figure and never combined into one delta.
12. **DEC7/DEC8 letter-scheme collision:** the two campaigns use
    A/B/C/D labels with different meanings (DEC7 C = v0.7.1 + RadixArk;
    DEC8 C = v0.7.3 + official NVFP4; DEC7 D = v0.7.1 + official pack;
    DEC8 D = v0.7.3 + MXFP8, rejected). Letters are campaign-local; the
    two schemes are never spliced (corrections C26).
13. **DEC7 baseline-conditional comparisons:** config A is 0.6.2-DEV
    (+618 commits over v0.6.2), not the exact "main before 0.7.0" point;
    DEC7 deltas are conditional on that baseline.
14. **Official-pack revision trap:** DEC7 D and DEC8 C use the
    engine-author's public Qwen4 pack at different upstream revisions
    (sha256 82d6bdee vs 09bc931b; same byte size) — same repo, different
    snapshot; hashes are never merged.
15. **DEC8 window shortening:** sustained workloads were owner-shortened
    to ~15 min in places (FC1 B-stream, FC2 streams); wall-clock
    aggregates over shortened windows are not comparable to full-length
    windows without the shortening noted.
16. **Depth-resolved decode ladders are directory-specific**: the
    long-decode DFlash2 series (chart04) and the final-scaling
    single-int8 series (chart01; RC1-R03/R04; drafter launch args not
    recorded) disagree by 10–23% at 250K/500K single-GPU (int8) decode
    (dual configurations diverge further where recorded; agreement
    ≤1.7% at 32K, ≤0.4% at 1M — recomputed from chart01/chart04); the
    spread's cause is not
    recorded in the artifacts. Depth-resolved decode figures must not be
    spliced across ladders/directories (findings F2 scope note).

## 4. Attribution and provenance gaps

1. DEC1 run logs: no headers/identity; **engine attribution UNRESOLVED
   (basalt-or-vLLM era) and model identity UNRESOLVED** (study inferred
   Qwen3.8 Flash Next; the owner's 2026-12-15 clarification refers to the
   record as Qwen3.8-27B and leaves it unresolved pending additional
   evidence) — correction C34.
2. "Standard" NVFP4 pack: no conversion artifact, no recorded hash at
   conversion time; pinned by audit recomputation only.
3. DFlash2 draft checkpoint and Flash Next pack: no sha256 recorded.
4. Intelligence suite: no hash file; advanced-suite generator survives
   only in shell history (suite.json hash verified by recomputation).
5. Platform fault (DEC4/5 boundary): one 7× throughput collapse;
   post-reboot diagnostics contain no fault evidence. Cause UNRESOLVED.
6. A `recovery-kernel.txt` artifact in the DEC5 tree contains only
   apparmor denials; no crash artifact exists there despite the filename.
7. Upstream README numbers (DFlash2 acceptance tables; checkpoint evals on
   other hardware) are not this study's measurements.
8. Harness provenance: the bench/probe harnesses are engine-repo binaries;
   the guard-script that emitted RAM probes was not found.
9. Pack nicknames used internally during the campaigns are genericized in
   this repository; packs are identified by public upstream identifiers or
   category labels only.

## 5. Statistical limitations

1. Repeats: 2 passes per config in calibration/DQ8/KV studies (mean±sd);
   single pass elsewhere. No confidence intervals beyond ±sd of 2 samples.
2. No replication across days for DEC5 results (one night, one boot
   window, one driver, one engine build — internally consistent, externally
   unreplicated).
3. Acceptance/draft-length instrumentation is engine-reported, not
   externally validated.
4. The calibration "+12.2% via acceptance" consistency check was post-hoc
   (derived after the fact), not pre-registered.
5. Selection effects: only successful directories survived into headlines;
   negative/aborted experiments are preserved and catalogued
   ([negative-results.md](negative-results.md)) but not systematically
   re-run.

## 6. Units and accounting conventions

1. All VRAM figures are MiB as recorded (binary). Recorded capacity
   32,607 MiB = 31.8 GiB = 34.2 GB decimal. Peak at 1M: 31,358–31,418 MiB
   (30.6–30.7 GiB). Do not convert loosely.
2. Pack sizes: 46,176,597,942 B = 43.01 GiB = 46.18 GB decimal. KV totals:
   12,781,219,328 B (int8, engine allocation at the configured 1,048,576
   context) = 11.90 GiB = 12.78 GB; for a 10⁶-token prompt at 12.19 KB/
   token the KV is 12.19 GB (11.35 GiB). State which context a byte total
   refers to.
3. KV accounting distinguishes **allocated** (session KV at full context,
   engine kv-slot totals), **resident** (elastic-backed cells; e.g.
   11,496 MiB at 1M with expert cache shrinking 10240→9189 slots), and
   **peak** (observed VRAM ceiling incl. weights/caches). The engine's
   "KV cache and state per slot" lines are layout-dependent and not
   comparable across configs.
4. int8:fp16 KV byte ratio is 1.814, not 2.0: exact decomposition =
   quantized K/V portion 9,920 B/token (doubles) + invariant state
   2,269 B/token (constant). Derived arithmetic; recorded bytes quoted
   verbatim.
5. Power figures are **GPU telemetry** (NVIDIA monitoring tools, per card) —
   never whole-system wall power. Wall power is a separate measurement
   boundary: AC input at the wall outlet, inclusive of both GPUs, CPU,
   platform, cooling, and PSU conversion losses. That telemetry was recorded
   continuously from 2026-10-27 through 2026-12-17 (99.878% of the record
   span supported); campaign harnesses did not natively log wall telemetry,
   so wall correlation is retrospective and published findings live in the
   Whole-system AC wall-power category. The 600 W figure is a configured cap,
   never measured consumption. Energy figures
   carry their metric definition (see
   [power-and-efficiency.md](power-and-efficiency.md)).
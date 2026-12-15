# Negative and null results

Preserved on purpose. These are measurements, failures, and nulls that the
research ran and did not discard. They constrain what the positive results
can claim, and several are as useful as the wins. This document is an
engineering feature of the repository, not an apology section.

Per-entry structure: original expectation → test method → observed result →
impact → independent reproduction → what can reasonably be concluded →
what remains unknown → influence on production decisions.

## 1. Catastrophic configuration: speculative width 2 (DEC4)

- **Expectation:** wider speculative windows should not hurt; width is a
  tuning knob with a monotone-ish response.
- **Method:** cold 400-token probe decode at `--spec 2` vs widths 4/6/8,
  identical fixtures, 2 runs per width (DEC4 FlashNext campaign).
- **Observed:** collapse to 245.7/235.9/225.9 tok/s (conv/struct/prose) at
  width 2 vs ~398/507/329 at width 8 — the study's recorded headline
  **−40%**. Per-workload deficits vs width 8 (2-run means from the chart
  data): conv −38%, struct −53%, prose −31% (mean ≈ −41%). RC1-R32.
- **Mechanism (recorded in the run's engine log):** the engine's
  auto-tuner chose a GDN-mixer split at T=2 windows ("saves 0.33 ms per
  2.0-token window, costs 0.26 (1.00 GB of experts off the peer, read as
  decode misses) -> split"), shrinking the expert cache 9512→9206 slots and
  staging 168 MiB of GDN state to the peer per request (~12.5 ms/window).
- **Impact:** width 4 best for conv/prose (406–410); width 8 best for
  struct (506–508). The production configuration avoided width 2.
- **Independent reproduction:** yes — the mechanism line is verbatim in the
  run's engine.log; two dirs per width agreed.
- **Concluded:** spec width is NOT monotonic; engine auto-tuning can pick a
  pathological layout. Tune width per workload class and watch expert-cache
  sizing side effects.
- **Unknown:** whether other engine versions fixed the auto-tuner trap.
- **Production influence:** yes — informed decision record 004 and the
  width choices in later campaigns.

## 2. Null optimizations (verified active, zero measurable effect)

| Experiment | Expected | Observed | Evidence |
|---|---|---|---|
| CCD-aware worker pinning + grouped scheduling (env-gated patch) | L3-locality gains | ~0% (all within ±1%); patch activation verified in engine logs ("CCD_PIN: verified 12 workers"; "CCD_GROUPS: enabled 2 L3 groups"; "synchronous grouped path reached"); never merged upstream | RC1-R37 |
| P2P head transport (direct-pitched vs host-staged) | decode gain from ~2× faster peer copy | ~0% end-to-end (~1% noise). Microbench showed ~2× at every T (T=1: 23.969 vs 51.381 µs; T=8: 134.414 vs 265.140 µs; parity PASS) and greedy identity PASS (SHA256-identical 400-token outputs) — but the head hand-off is off the 400-token cold-decode critical path. **No P2P inference speedup claim exists.** Experimental engine had no build stamp | RC1-R36 |
| CPU governor powersave → performance | throughput gain | no measurable difference; recorded governor files both ways | RC1-R38 |
| CPU expert-pool workers 8→15→23→31 (DEC5, 1M prompt, dual) | scaling with workers | ~0%: prefill spread 17,127.1–17,154.0 tok/s (0.16%); decode 224.3–224.4 tok/s; identical acceptance/draft-length everywhere. Pipeline is GPU/prefill-bound; CPU workers are not the bottleneck ("Threads: 4" lines in those dirs are the RAM-probe harness, not engine workers) | RC1-R28 |
| CPU affinity: single-CCD masks | minimal cost | −2…−5% struct vs full/interleaved; interleaved 16-CPU mask ≈ full machine | RC1-R38 |
| Peer transport: direct-vram vs mapped-host (stress + timing) | one layout wins | direct-vram wins only T=1–2; mapped-host wins T≥5 and aggregate wall; 5000-window stress, bitwise parity held on both | RC1 (study negative-results §2) |

- **Independent reproduction:** the nulls are reproducible in the sense
  that the artifacts record activation + flat results; they were not
  re-run on other hardware.
- **Concluded:** on this workload class, GPU/prefill bounds dominate;
  CPU-side heroics (workers, pinning, governors) do not move throughput.
  Microbenchmark wins do not automatically become end-to-end wins — the
  P2P case is the cleanest example in the evidence base.
- **Unknown:** whether any of these matter on CPU-bound stages or other
  model classes (not tested).
- **Production influence:** yes — worker counts sized to core count without
  expectation of scaling gains; no P2P dependency in any deployment claim.

## 3. Quantization and capacity rejections (DEC5 / DEC8)

- **DQ8 (Q8_0 dense):** expected neutral-to-positive (more precision).
  Observed: decode −15.8% conv / −15.2% prose / −3.7% struct vs DQ6,
  prefill unchanged, +324 MiB load, conv generated-length instability
  between passes (1084/1005), acceptance drop (conv 75.6→68.8 —
  distribution-change signal). ABBA×2. **Rejected for production** on
  performance. RC1-R26.
- **MXFP8 experts (DEC8):** expected competitive with NVFP4. Observed
  across distinct comparison contexts: mean-decode **−24.1% vs NVFP4**
  (from the FC1 comparison document) and a 250K-conversational **−71.6%
  RAM-expert collapse** (from the q4opt decision register) — the two
  figures come from different comparisons and are never combined; identity
  failures; VRAM 98.1% utilization; coexistence-infeasible at 128 GiB
  system RAM (peak demand 114.6 GiB against a 13.4 GiB MemAvailable floor).
  **Rejected for production** on performance + capacity. Decision record
  006. Evidence rows: NGC-nnn (DEC8 campaign).
- **KV fp16:** expected free accuracy-side benefit. Observed: 8–10% decode
  / 5.4–5.9% prefill cost, acceptance drop, auto-sizing confound. Kept
  int8 for the 1M-context production configuration (decision record 003).
  RC1-R27.

## 4. Faster configurations rejected for reliability (DEC7/DEC8)

The production-gate case (case study 2) is itself a negative result about
the fastest candidate: a configuration measured ~+10% useful tasks/hour
(stream 3,089.2 useful tasks/hour) **failed the production
tool-reliability gate (0.833 against a 0.95 threshold)** with deterministic
"no tools available" refusals, and was rejected; production kept the
conservative configuration and re-verified acceptance 14/14 twice. See
[case study 2](case-studies/production-gate-case-study.md) for the full
treatment, sample-size caveats, and the distinction between raw token
throughput and useful completed work.

Related engine-era defects (DEC7 campaign, confirmed on the
RadixArk (calibrated) pack):

- **v0.7.0 decode regression:** conv/32K −29.6% vs the 0.6.2-dev
  baseline; acceptance
  61–68% vs 69–82%. 0.7.1 recovers it (±5%).
- **v0.7.0 long-prompt tail-loss defect:** FAIL 2K–32K prompts, forensics
  preserved.
- **v0.7.1 anomaly (open):** a 1M-context request leaves a +5.5 s TTFT tail
  on the *next* short request; reproducible; no fix claim exists.

## 5. The undocumented platform fault (UNRESOLVED)

- **Expectation:** n/a — this is an observed failure, not a hypothesis.
- **Method:** mid-series, one DEC4 run (`mtp-window` run-6) collapsed
  ~7×: prefill 811.6 tok/s vs ~10,400 in runs 1–5; decode 49.4 ms/window
  vs ~7; weights load 74 s vs 33 s — with acceptance identical to run-1
  (deterministic config) and **no engine error logged**. RC1-R40.
- **Diagnostics:** a 451 KB post-reboot snapshot exists, but it contains no
  December BMC events, no Xid/MCE text, no hung-task records. A similarly
  named `recovery-kernel.txt` in the DEC5 tree contains only apparmor
  denials — no crash artifact exists there either.
- **Impact:** the run series around the fault was flagged; the fault was
  not attributable.
- **Independent reproduction:** no other run reproduced it.
- **What can be published:** one sustained 7× throughput collapse occurred
  once, reproduced by no other run, cause undiagnosed; diagnostics
  collected post-reboot contain no fault evidence.
- **What cannot:** any causal claim. This repository does not attribute
  the fault to power, thermal, MCE, GPU, or anything else.
- **Production influence:** none directly; it is preserved as an open
  problem in the operations troubleshooting guidance.

## 6. Cache-related measurement artifacts

- **Expectation (naive):** warm-prefix runs are "faster prefill".
- **Observed:** warm-path "t/s over total prompt" yields 4.9k–5.5k tok/s
  on the DEC5 ladder — cache-hit artifacts (the DEC1 historical
  warm-cache references of 100k–560k tok/s are a different campaign and
  metric family); the warm 0.226 s at 1M is engine processing of ~813
  fresh tokens after a 99.919%-reuse prefix hit, not a prefill of 1M
  tokens).
- **Rule adopted:** never publish warm-path t/s as throughput; publish TTFT
  + reuse % only (F6; METHODOLOGY §1).
- **Impact:** this rule removed an entire class of misleading numbers from
  the public record — the artifact was caught by methodology, not by a
  later correction.

## 7. Failed / invalid / aborted experiments (preserved)

Catalogued in the study's evidence inventory and preserved as artifacts
(RC1-R41):

1. **Conversion crash** (DEC5 02:02): `ModuleNotFoundError: No module
   named 'regex'` during the first conversion attempt; traceback preserved;
   fix between attempts unrecorded.
2. **Quality-smoke server crash**: first API request killed the server
   (same missing module; launch lacked the `--python <venv>` flag that
   every later launch included).
3. **Empty experiment dir** (`qwen4-single-013446`): zero artifacts —
   aborted before any measurement.
4. **Aborted context run** (`qwen4-million-context-032432`): 0-byte RAM-
   probe file; engine never started.
5. **Truncated capture** (`qwen4-calibration-021523`): results file cut
   after one line; engine log complete — the run finished; only the
   capture died.
6. **Peer-MTP launch refusal**: engine refused `gpu-mode peer` with all
   experts on the main card ("GPU 1 would hold nothing: use gpu 0");
   MTP-on-peer was never measured; later peer runs used DFlash2 instead.
7. **Invalid profiling run**: `--profile --wait-stats` produced degenerate
   captures (2–4 token generations, 0 dependent launches, absurd window
   timings) — numbers unusable.
8. **Aborted nsys capture**: `--cuda-graph-trace=node` incompatible with
   the engine's verify-window graph capture ("verify: begin capture
   failed"); engine exited before READY. Graph-level tracing worked
   (overhead conv −5.8% / struct −4.1% / prose +2.1%).
9. **1M/500K peer prompt-split failures**: only the int8 expert-cache
   2048+8192 layout split the million-token prompt across GPUs
   (20,843.3–20,923.6 tok/s); 5120+5120 (int8) and 2048+8192 (fp16) fell
   back to single-card reads ("999993 tokens do not fit CUDA1's slots").
   The peer-prefill win exists in exactly one recorded layout. RC1-R30.
10. **Dual-fp16 1M decode outlier**: one run recorded 152/188/158 tok/s
    with expert-cache hit collapse (47.7–68.5%); a later re-run recorded
    224/578/203. The re-run is published with the mechanism; the outlier
    is not representative. RC1-R31.
11. **Duplicate directories**: two peer-tags-stress dirs are
    content-identical; two worker-comparison dirs 7 minutes apart record no
    difference between themselves (unexplained repeat).
12. **Probe adapt test**: skipped in every peer run ("not with more than
    one peer card or an exclusive peer tier").
13. **mlock failures**: every `--ple-io ram` run warned "PLE table lock
    incomplete (mlock failed — raise ulimit -l)" — the environment was
    never fully configured for locked memory.

## 8. Grader failures (accuracy evaluation)

1. Original coding grader **crashed** the grading pass on ambiguous
   multi-fence responses (uncaught RuntimeError; traceback preserved).
2. v2 AST grader converted grader failure into graceful test failure —
   such cells are *grader errors*, not model errors (exactly one cell
   affected, later re-graded).
3. v3 added a response-string-specific heuristic that fired **once**,
   post-hoc, in the improving direction. Full disclosure and both score
   states are published in the study's grader reconciliation; the
   corrected cell is excluded from headline conclusions.
4. Orchestrator port-collision bug (hardcoded port, no SO_REUSEADDR)
   crashed one variant transition; fixed mid-study with per-variant ports;
   traceback preserved.

## 9. Missing-evidence nulls (absence of artifacts)

- No 1M reasoning/quality evaluation beyond retrieval exists.
- No sha256 for: the "standard" pack (at conversion time), the DFlash2
  checkpoint, the Flash Next pack, the intelligence suite.
- No launch args in most DEC5 dirs; no governor record (DEC5); no clock
  telemetry; no GPU1 VRAM bandwidth.
- No standalone micro-bench results on disk; the RAM-probe harness script
  was not found.
- No real-world agent/advisor performance artifacts (role attribution,
  advisor accuracy, ≥8-concurrency sweep, sustained generation under
  concurrency — all outstanding).
- The 204800-token fixture set was prepared but never used by any
  experiment.
- No tensor-parallel measurements of any kind; no 0.7.x-era Qwen4 dual-GPU
  numbers (the dual retest was skipped; newer-era dual figures exist only
  for the FlashNext family).

## 10. Campaign-era (DEC7/DEC8) negative results

Preserved from the engine/pack comparison (DEC7) and next-generation
(DEC8) campaigns, per the same "evidence preserved, not deleted" policy.

### 10.1 v0.7.3-era 1M-structured collapse

1M-context **structured** decode collapsed on every v0.7.3 config in the
q4opt ladder (B 23.2 / C 21.7 / D 21.7 tok/s vs A 137.6, n=1
variance-flagged); production confirmation recorded a 24.1 tok/s median
over 3 reps. This was the second Phase-1 disqualifier for candidate C
(after the tool-reliability gate). 1M structural workloads are a known
v0.7.3-era regression surface. Evidence: NGC-010 (production
confirmation); ladder-probe figures are retained campaign records
(q4opt-q1/q2 *-ladder-1m summaries — the B-arm 1M figure is a
campaign-record citation, not a published measurement row).

### 10.2 MXFP8 identity failures

The MXFP8 pack failed output-identity checks at **all** tested sizes
(2/4/8) in q4opt W1/W2 — non-reproducibility recorded alongside its
long-context decode collapse. (The NVFP4 arms passed; the v0.7.1 +
RadixArk production config separately failed identity size-8 but was
unused in production at that slot count and was fixed on v0.7.3.)
Evidence: NGC-003.

### 10.3 FlashNext ple-io-ram swap storm at 128 GiB

FC2 window-1: FlashNext with `--ple-io ram` on the 128 GiB host produced
a swap storm (si/so 1.6 GB/s, SwapFree fell to 1.76/7 GiB, MemAvailable
to 8.0 GiB); the owner abort was honored ≤5 s and retry blocked.
FlashNext ple-io-ram is NOT viable at 128 GiB; ple-io direct was viable
(C: 0 swap, min 27.7 GiB). Evidence: NGC-017.

### 10.4 Strict batch-identity FAILED (FlashNext arms)

FC2 strict batch-identity FAILED on both the single and dual FlashNext
arms; preserved with an owner-approved exploratory amendment —
explicitly NOT a correctness pass and NOT production approval. Evidence:
NGC-016.

### 10.5 E-phase coexistence deferred (defer-not-abandon)

The E-phase full-load soak + concurrency test was deferred at a guard
WARN (MemAvailable 13.6/12.7 GiB). Full-load coexistence behavior is
therefore UNMEASURED; the 128 GiB insufficiency verdict rests on
partial-load operation — a conservative lower-bound demand measurement.
The planning arithmetic in decision record 006 uses the separately
measured under-load MemAvailable floor of **13.4 GiB**; the guard
readings above (and the 13.8–14.0 GiB warning readings recorded in the
NGC-019 row for the W1 guard abort) are instantaneous values at different moments. The
infeasibility verdict is insensitive to the choice: 114.6 GiB peak
demand exceeds every one of them by a factor of ~8–9×.
Evidence: NGC-018.

### 10.6 DMTP drafter structurally unsupported

No pack carries a `dmtp` section (official 20 sections; RadixArk/CAND
18); `--drafter dmtp` is an engine fatal. Affected cells were deferred
with skip records. Evidence: NGC-020.

### 10.7 KV nvfp4 subtest regressions

The `--kv nvfp4` subtest recorded short/conv decode −22.3% (SINGLE REP —
variance caveat recorded) and 128k −3.1%; its workload mix differs from
the main comparison and is not comparable across subtests. Evidence:
NGC-021.

### 10.8 Campaign operational aborts and controller defects

W1 guard abort (MemAvailable 13.8–14.0 < 15 GiB warning; a-ladder
preserved; RECOVERY-REQUIRED marker); W2 window aborted at a C-replica
GPU-placement bug (produced no data; diagnosed, corrected,
regression-guarded); FC1 first-launch abort (sha-wiring — "the gate
worked as designed; the window wiring was wrong"); FC2 window-3 D-abort
(CRIT floor 228 MiB < 512 VRAM-free → peer-reserve 1536 fix); evaluator
filename defects (buggy verdicts preserved; corrected verdicts
recomputed from existing raw artifacts, no benchmark repeated). Evidence:
NGC-019.

### 10.9 v0.7.0 decode regression + tail-loss (DEC7)

The v0.7.0 (B) decode regression (conv/32K −29.6%) and the long-prompt
tail-loss defect (FAIL at 2K–32K, forensics preserved) are detailed in
case study 2 and were caught before production adoption. Evidence:
CMP7-004, CMP7-005.
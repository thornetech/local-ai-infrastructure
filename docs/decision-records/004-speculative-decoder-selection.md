# 004 — Speculative decoding selection

Status: adopted (historical reference deployment). Evidence era: 2026
campaign era, single host, engine-specific.

## Context

Decode throughput on the reference lanes is draft-verified: the engine
supports speculative decoding with several configurations (no drafter at
all, MTP-style draft heads, the DFlash2 drafter checkpoint, plus other
engines' options). Speculative decoding trades VRAM and
draft-compute for verified-token throughput, and its benefit is
workload-dependent.

## Problem statement

Which speculative-decoding configuration should production lanes run, and
what methodology must accompany the numbers?

## Constraints

- Workload mix on the lanes spans conversational, structured (tool-like),
  and prose generation; acceptance rates differ sharply by class.
- Draft width is not monotonic in benefit (measured collapse at width 2).
- Acceptance-rate instrumentation is engine-reported, not externally
  validated.
- The drafter is a separate checkpoint: a versioned dependency of the
  lane, inventoried like the model pack.

## Alternatives considered

1. **Plain (no speculation)**: baseline; lowest decode throughput in the
   measured set.
2. **MTP-style drafter**: middle performance; at 1M context notably
   weaker than DFlash2 on structured prompts (315 vs 545 tok/s).
3. **DFlash2 drafter at width 8 (adopted)**.
4. **Width sweep (2–8; adopted width 8)**: width 2 collapsed
   −31…−53% per workload (DEC4-FlashNext campaign; not comparable with
   the DEC5 arms; study headline: −40%; engine auto-tuner GDN-split
   trap); no width beyond 8 exists in any artifact — width behavior is
   not monotonic and must be tuned per engine build.

## Evidence available

- measured-historical (DEC5 — Qwen4, basalt 0.6.2; decode tok/s,
  conv/struct/prose at the study's primary decode test point): plain
  337/338/336; MTP 508/684/477; DFlash2 524/**1155**/474.
  Structured-prompt gain **3.42× plain** (1155 vs 338 tok/s) at **95.4%
  acceptance**.
- measured-historical: at 1M context, DFlash2 structured 545 vs MTP 315
  tok/s (+73%).
- measured-historical: two-directory reproduction of the 1M struct arm
  within 0.4% (543 vs 545, RC1-R05/R06); the short-context headline
  arms were single-directory — the comparison survived replication
  where replicated.
- measured-historical (negative, published alongside; DEC4-FlashNext —
  basalt 0.6.0; not comparable with the DEC5 arms): spec width 2
  collapsed **−31…−53% per workload** (study headline: **−40%**) — the
  auto-tuner's GDN-split trap; width is not a monotonic knob.
- methodological note that ships with the numbers: acceptance-rate
  methodology must be published alongside throughput claims; acceptance
  is engine-reported.

## Decision

Run **DFlash2 at width 8** on the production lanes; publish acceptance
rates and the width-2 negative result next to any throughput figure; treat
the drafter checkpoint as an inventoried, versioned lane dependency.

## Consequences

- Up to 3.42× decode on structured prompts (historical, workload-scoped).
- One more versioned artifact per lane (drafter checkpoint) in inventory
  and backup planning.
- Width changes require measurement per engine build; no inherited
  default is trusted.

## Limitations

- Workload-dependent: structured prompts benefit most; conversational and
  prose gains are smaller (524 vs 337; 474 vs 336 historical).
- Acceptance instrumentation is engine-reported; not externally validated.
- Single host; two campaign eras, each internally scoped; never spliced
  — the negative width result shows the knob can regress badly if tuned
  blindly.

## Conditions that would justify revisiting

- Workload mix shifts toward classes where the drafter's acceptance drops.
- An engine version changes drafter behavior (re-measure width and
  acceptance before trusting inherited settings).
- External acceptance-rate validation becomes available (removes the
  instrumentation caveat).
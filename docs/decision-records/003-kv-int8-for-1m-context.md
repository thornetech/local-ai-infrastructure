# 003 — KV-cache precision and long-context capacity (int8 KV for 1M context)

Status: adopted (historical reference deployment). Evidence era: 2026
campaign era, single host, engine-specific.

## Context

The reference lane serves a 1M-token maximum context on a single 32 GiB
VRAM card (32,607 MiB = 31.84 GiB). The model uses hybrid attention (10 of
40 layers full-attention), which keeps per-token KV modest but not
trivial. KV-cache memory scales linearly with context length, so the
context decision and the precision decision are the same decision.

## Problem statement

Choose KV-cache precision (and thereby the affordable context budget) for
long-context serving on a single consumer-class card, given measured
throughput costs and retrieval-only quality evidence at extreme context.

## Constraints

- 31.84 GiB VRAM per card, not poolable; peak must leave headroom for
  fragmentation and transient allocations.
- Weights + runtime already consume a large share of VRAM (historical
  resident ~22.4–22.9 GiB per lane with experts tiered in RAM).
- Quality at extreme context was validated by needle retrieval only; no
  long-context reasoning evaluation exists.

## Alternatives considered
1. **fp16 KV** (baseline precision): 22,109 B/token vs int8's 12,189
   B/token (ratio 1.814); measured cost 8–10% decode / 5.4–5.9% prefill; at
   1M tokens the KV alone would be 22.11 GB (20.59 GiB) — incompatible
   with the weights budget on this card.
2. **int8 KV (adopted)**: 12,189 B/token measured (9,920 B/token
   quantized K/V + 2,269 B/token invariant state); int8:fp16 byte ratio
   **1.814, not 2.0**.
3. **Sub-int8 KV precision**: not evaluated; no evidence either way.

## Evidence available

- measured-historical: int8 KV at the configured 1,048,576-token context
  allocated 12,781,219,328 B (11.90 GiB); peak VRAM during 1M serving
  31,358–31,418 MiB (30.6–30.7 GiB) of 32,607 MiB; cold 1M-class prefill
  11,483.7 tok/s on a 996,223-token prompt (client wall 87.324 s;
  `cached_tokens: 0` verified); the exact-10⁶ reproduction directory
  recorded 11,556.6 tok/s with engine-reported 86.53–86.69 s.
- measured-historical: fp16 KV costs 8–10% decode / 5.4–5.9% prefill. The
  source study's "+128.9% per-slot" notation is percent-of-baseline:
  fp16 per-slot = 128.9% of int8 per-slot = a +28.9% increase
  (corrections C22); its
  accounting conventions (study LIMITATIONS §6.3) note that per-slot
  engine lines are layout-dependent and not comparable across configs,
  so the capacity arithmetic in this record uses the per-token
  decomposition (ratio 1.814) only. The two figures are not reconciled
  here: a fixed per-slot overhead can only dilute the ratio below 1.814,
  and the per-slot scope is not reconstructable from per-token
  arithmetic.
- measured-historical (quality scope): 1M-context quality evidence is a
  3-code needle retrieval, 3/3 success, n=9 deterministic samples; **no
  1M-context reasoning evaluation exists** — the biggest credibility gap
  in the evidence base, stated up front.
- disclosed accounting gap: engine per-cell KV accounting does not close
  exactly from recorded lines (~1.1% residual at 1M); disclosed, not
  explained, in the source study.

## Decision

Run **int8 KV with a 1M-token context budget** on the single card, with
the retrieval-only quality caveat attached to every use of the 1M figure.
Decide context budget first, precision second.

## Consequences

- 1M-token serving becomes possible on a 32 GiB card (9.24 GiB of KV
  saved vs fp16 at 1M tokens).
- Throughput at long context is favorable (cold prefill ~11.5k tok/s
  historical).
- Precision-sensitive long-context workloads must be evaluated before
  trust; the retrieval-only caveat is not optional prose.

## Limitations

- Quality at 1M is retrieval-only (n=9); reasoning at depth is untested.
- Single night, single boot window; no multi-day replication.
- Per-token KV figures are model-architecture-specific (hybrid
  attention); other architectures will differ.
- Engine KV accounting residual (~1.1%) remains unexplained.

## Conditions that would justify revisiting

- A long-context reasoning evaluation exists and shows quality regression
  at int8 KV (or at depth in general).
- A different attention architecture changes per-token KV materially.
- A VRAM class change makes fp16-at-1M affordable (removes the capacity
  constraint that forced the choice).
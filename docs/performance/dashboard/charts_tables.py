#!/usr/bin/env python3
"""Table cards, editorial info cards, and the platform topology diagram.

Some research questions are honestly represented as tables or prose cards
rather than charts (single recorded rows, bundle evidence that must never
be combined, documented absences). Values shown in tables are read from
the canonical CSV rows at generation time; prose cards quote the research
record with links and never fabricate numbers.
"""

GH_PERF = ("https://github.com/thornetech/local-ai-infrastructure"
           "/blob/main/docs/performance")


def build(ctx):
    """Return table-type chart specs (section + data-driven tables)."""
    specs = []
    m069 = ctx.mid("M069")
    specs.append({
        "id": "retrieval-1m", "section": "context-scaling", "fig": 90,
        "type": "table", "unit": "",
        "title": "1M-token retrieval evidence (retrieval only)",
        "question": "What quality evidence exists at one million tokens?",
        "table": {
            "columns": ["measurement", "value", "unit", "context",
                        "conditions"],
            "rows": [[m069["metric"], m069["value"], m069["unit"],
                      m069["context_length"],
                      m069["limitations"][:220]]],
        },
        "caveats": [
            "Quality at 1M is retrieval only: three embedded codes at 128K/500K/1M recovered at temperature 0 with cached_tokens 0; n=9 deterministic samples.",
            "No million-token reasoning evaluation exists; do not read this row as a reasoning claim.",
        ],
        "sources": ["RC1-R21", "measurements M069"],
    })
    mx = [ctx.mid(i) for i in
          ("M104", "M105", "M106", "M107", "M108", "M109", "M110", "M111")]
    specs.append({
        "id": "mxfp8-bundle", "section": "quantization", "fig": 91,
        "type": "table", "unit": "",
        "title": "MXFP8 rejection bundle (DEC8, recorded contexts kept apart)",
        "question": "Why was MXFP8 rejected, and which comparisons may be combined?",
        "table": {
            "columns": ["metric", "value", "unit", "context",
                        "verification class", "comparison baseline"],
            "rows": [[r["metric"], r["value"], r["unit"],
                      r["context_length"] or "—",
                      r["verification_class"], r["baseline"][:120]]
                     for r in mx],
        },
        "caveats": [
            "The −24.1% FC1 mean-decode figure and the −71.6% q4opt 250K-conversational figure come from different comparisons and are never combined.",
            "Identity failures at all tested sizes and 98.1% VRAM utilization are recorded alongside the performance deltas; coexistence-infeasible at 128 GiB system RAM.",
            "E-phase full-load coexistence was deferred (defer-not-abandon): the infeasibility verdict rests on partial-load measurement.",
        ],
        "sources": ["NGC-003", "NGC-006", "measurements M104–M111"],
    })
    m137 = ctx.mid("M137")
    specs.append({
        "id": "dual-conc-n4", "section": "concurrency", "fig": 92,
        "type": "table", "unit": "",
        "title": "FlashNext dual at concurrency 4 (single recorded cell)",
        "question": "What does the dual-instance FlashNext arm do at n=4 offered load?",
        "table": {
            "columns": ["metric", "value", "unit", "workload",
                        "baseline", "limitations"],
            "rows": [[m137["metric"], m137["value"], m137["unit"],
                      m137["workload"], m137["baseline"][:120],
                      m137["limitations"][:200]]],
        },
        "caveats": [
            "A single recorded cell: exploratory scope, not a scaling curve; observed concurrency is not configured capacity.",
            "The 32K n=8 queue-collapse (KV pressure) remains recorded as a negative result.",
        ],
        "sources": ["NGC family", "measurements M137"],
    })
    m090 = ctx.mid("M090")
    specs.append({
        "id": "p2p-null", "section": "hardware", "fig": 93,
        "type": "table", "unit": "",
        "title": "P2P head transport: microbenchmark win, zero end-to-end gain",
        "question": "Did patched PCIe peer-to-peer change inference performance?",
        "table": {
            "columns": ["metric", "value", "unit", "baseline"],
            "rows": [[m090["metric"], m090["value"] or "null (≈1% noise)",
                      m090["unit"] or "%", m090["baseline"] or "host-staged path"]],
        },
        "caveats": [
            "No P2P inference speedup claim exists: the microbenchmark showed ~2× pitched-vs-host copy at every T, but the head hand-off is off the 400-token cold-decode critical path.",
            "Greedy identity passed (SHA256-identical 400-token outputs); the experimental engine had no build stamp.",
        ],
        "sources": ["RC1-R36"],
    })
    m089 = ctx.mid("M089")
    specs.append({
        "id": "worker-null", "section": "negative-results", "fig": 94,
        "type": "table", "unit": "",
        "title": "CPU expert-pool worker scaling: recorded null",
        "question": "Does scaling CPU workers move throughput?",
        "table": {
            "columns": ["metric", "workload", "context", "limitations"],
            "rows": [[m089["metric"], m089["workload"], m089["context_length"],
                      m089["limitations"][:240]]],
        },
        "caveats": [
            "Zero scaling 8→31 workers (prefill spread 0.16%; decode 224.3–224.4 tok/s): the pipeline is GPU/prefill-bound on this workload class.",
            "CCD-aware pinning and governor changes are recorded nulls in the same document; verified active, zero measurable effect.",
        ],
        "sources": ["RC1-R28", "RC1-R37", "RC1-R38"],
    })
    return specs


def _card(title, body_html, sources):
    return (f'<div class="card info-card"><h3>{title}</h3>{body_html}'
            f'<p class="src">Sources: {sources}</p></div>')


def extra(ctx):
    """Static editorial cards and the topology diagram, per section id."""
    extra = {}
    extra["gpu-scaling"] = "".join([
        _card("Dual prefill throughput varies by expert-cache layout",
              "<p class=\"q\">The 1.5–1.82× dual prefill range at ≥250K spans "
              "two recorded dual layouts (peer-share worker-sweep configuration "
              "≈17.1k tok/s and cache/final-scaling configuration ≈20.9k at 1M); "
              "it is not one dual layout. The 1M prompt-split win exists in "
              "exactly one recorded expert-cache layout (int8 2048+8192); other "
              "recorded layouts fell back to single-card reads.</p>",
              "RC1-R10 · RC1-R28 · RC1-R30 · case study 1"),
        _card("Placement-policy confound, stated",
              "<p class=\"q\">Topology AND expert-placement policy differ "
              "between the single- and dual-GPU arms (“device-planned MoE tail "
              "is off” on dual runs). GPU count and expert placement moved "
              "together; this is not a clean GPU-count experiment. Expert "
              "splitting is not tensor parallelism, and no tensor-parallel "
              "measurements exist on this platform.</p>",
              "case study 1 · decision record 002"),
    ])
    extra["context-scaling"] = "".join([
        _card("Documented absence: 1M-token reasoning",
              "<p class=\"q\">No million-token reasoning or QA evaluation "
              "exists. Retrieval-only evidence (n=9) is the entire 1M quality "
              "record. A long-context reasoning evaluation would require a "
              "new campaign.</p>",
              "limitations.md · negative-results.md §9"),
        _card("Documented absence: warm-path throughput",
              "<p class=\"q\">Warm-path “tokens per second over total prompt” "
              "is a cache artifact (4.9k–5.5k tok/s recorded bounds on the DEC5 "
              "ladder) and is never published as throughput. The shipped "
              "figures are TTFT plus reuse % only.</p>",
              "methodology.md §1 · findings F6"),
    ])
    extra["power"] = "".join([
        _card("Documented absence: a perf-per-watt suite",
              "<p class=\"q\">A reliable performance-per-watt chart was "
              "deliberately not generated: campaign telemetry does not support "
              "the per-run attribution precision a chart would imply. The "
              "supported precision is carried by the throughput-vs-watts "
              "scatter (defined-metric records only) and the energy-per-task "
              "records above. Whole-system wall power is a separate "
              "measurement boundary: separately recovered whole-system "
              "electrical telemetry is pending benchmark correlation and "
              "validation; no preliminary wall-power findings are published.</p>",
              "power-and-efficiency.md §1/§3"),
    ])
    extra["negative-results"] = "".join([
        _card("The undiagnosed platform fault (UNRESOLVED)",
              "<p class=\"q\">One sustained ~7× throughput collapse occurred "
              "once (DEC4 mtp-window run-6: prefill 811.6 tok/s vs ~10,400 in "
              "runs 1–5), reproduced by no other run, with no engine error "
              "logged. Post-reboot diagnostics contain no fault evidence. This "
              "repository does not attribute the fault to power, thermal, MCE, "
              "GPU, or anything else; it is preserved as an open problem.</p>",
              "RC1-R40 · negative-results.md §5"),
        _card("Failed / invalid / aborted experiments (preserved)",
              "<p class=\"q\">Thirteen failed, invalid, or aborted experiments "
              "are catalogued and preserved: conversion crash, quality-smoke "
              "server crash, empty experiment dir, aborted context run, "
              "truncated capture, peer-MTP launch refusal, invalid profiling "
              "run, aborted nsys capture, peer prompt-split failures, the "
              "dual-fp16 1M outlier (re-run published with mechanism), "
              "duplicate directories, skipped probe adapt test, and mlock "
              "failures. Evidence preservation, not cleanup, is the policy.</p>",
              "RC1-R41 · negative-results.md §7"),
        _card("Missing-evidence nulls",
              "<p class=\"q\">Stated gaps, not results: no 1M reasoning "
              "evaluation; no launch args in most DEC5 directories; no clock "
              "telemetry in DEC5; no standalone micro-bench results on disk; "
              "no real-world agent/advisor performance artifacts; no "
              "tensor-parallel, PCIe Gen5, or cross-engine measurements; the "
              "204800-token fixture set was prepared but never used.</p>",
              "negative-results.md §9"),
    ])
    extra["hardware"] = extra.get("hardware", "") + _diagram_card()
    return extra


def _diagram_card():
    svg = """
<svg viewBox="0 0 760 330" role="img" aria-label="Platform topology: host boundary with Threadripper PRO 5955WX, quad-channel DDR4 ECC, two RTX 5090 cards on PCIe Gen4 x16 with patched peer-to-peer and no NVLink, NVMe storage, and two serving lanes">
  <rect x="8" y="8" width="744" height="314" rx="6" fill="none"
    stroke="var(--line)" stroke-dasharray="4 3"/>
  <text x="20" y="28" fill="var(--dim2)" font-size="11"
    font-family="var(--mono)">reference workstation — single host boundary</text>
  <rect x="30" y="44" width="220" height="86" rx="4" fill="var(--panel2)"
    stroke="var(--line)"/>
  <text x="42" y="64" fill="var(--ink)" font-size="12"
    font-family="var(--mono)">AMD Threadripper PRO 5955WX</text>
  <text x="42" y="80" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">16C/32T Zen 3 · single NUMA node</text>
  <text x="42" y="94" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">no AVX-512 (expert kernels: AVX-2)</text>
  <text x="42" y="112" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">Supermicro M12SWA-TF · BIOS 2.4a</text>
  <rect x="30" y="146" width="220" height="64" rx="4" fill="var(--panel2)"
    stroke="var(--line)"/>
  <text x="42" y="166" fill="var(--ink)" font-size="12"
    font-family="var(--mono)">128 GB DDR4 ECC RDIMM</text>
  <text x="42" y="182" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">4 × 32 GB quad-channel · 3200 MT/s</text>
  <text x="42" y="196" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">Kingston KSM32RD8/32MFR (owner-confirmed)</text>
  <rect x="290" y="44" width="200" height="104" rx="4" fill="var(--panel2)"
    stroke="var(--line)"/>
  <text x="302" y="64" fill="var(--c-gpu0)" font-size="12"
    font-family="var(--mono)">GPU0 · MSI RTX 5090</text>
  <text x="302" y="80" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">32,607 MiB · PCIe Gen4 x16</text>
  <text x="302" y="94" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">non-stock LACT VRAM overclock</text>
  <text x="302" y="108" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">lane A endpoint 127.0.0.1:8081</text>
  <text x="302" y="130" fill="var(--dim2)" font-size="10"
    font-family="var(--mono)">VBIOS 98.02.2E.40.A0</text>
  <rect x="530" y="44" width="200" height="104" rx="4" fill="var(--panel2)"
    stroke="var(--line)"/>
  <text x="542" y="64" fill="var(--c-gpu1)" font-size="12"
    font-family="var(--mono)">GPU1 · PNY RTX 5090</text>
  <text x="542" y="80" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">32,607 MiB · PCIe Gen4 x16</text>
  <text x="542" y="94" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">non-stock LACT tuning + fan curves</text>
  <text x="542" y="108" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">lane B endpoint 127.0.0.1:8082</text>
  <text x="542" y="130" fill="var(--dim2)" font-size="10"
    font-family="var(--mono)">VBIOS 98.02.2E.40.0D</text>
  <line x1="250" y1="88" x2="290" y2="88" stroke="var(--c-gpu0)"
    stroke-width="1.6"/>
  <line x1="490" y1="88" x2="530" y2="88" stroke="var(--c-gpu1)"
    stroke-width="1.6"/>
  <line x1="390" y1="148" x2="390" y2="188" stroke="var(--dim2)"
    stroke-width="1.2" stroke-dasharray="3 3"/>
  <text x="398" y="172" fill="var(--dim2)" font-size="10"
    font-family="var(--mono)">PCIe host bridges (shared NUMA)</text>
  <path d="M 390 148 C 390 168, 630 168, 630 148" fill="none"
    stroke="var(--c-cand)" stroke-width="1.6" stroke-dasharray="5 3"/>
  <text x="452" y="182" fill="var(--c-cand)" font-size="10.5"
    font-family="var(--mono)">patched PCIe P2P (non-stock) · NO NVLink</text>
  <rect x="290" y="208" width="440" height="52" rx="4" fill="var(--panel2)"
    stroke="var(--line)"/>
  <text x="302" y="228" fill="var(--ink)" font-size="12"
    font-family="var(--mono)">dedicated NVMe model storage (ext4, noatime)</text>
  <text x="302" y="244" fill="var(--dim)" font-size="10.5"
    font-family="var(--mono)">Ubuntu 26.04.1 · kernel 7.0.0-44-generic ·
    driver 620.70.06 (QuixiAI fork) · CUDA 13.4</text>
  <text x="30" y="240" fill="var(--dim2)" font-size="10"
    font-family="var(--mono)">two independent 32 GiB budgets —</text>
  <text x="30" y="254" fill="var(--dim2)" font-size="10"
    font-family="var(--mono)">not a unified 64 GiB pool</text>
  <text x="30" y="286" fill="var(--dim2)" font-size="10"
    font-family="var(--mono)">campaign-era provenance: driver/module hashes,
    era boundaries and do-not-splice rules in hardware-and-software.md</text>
</svg>"""
    return _card("Reference platform topology (original schematic)",
                 f'<div class="chart-mount" style="pointer-events:none">{svg}</div>'
                 '<p class="q">Inspection and owner-confirmed configuration '
                 'facts; current inspection spot readings are not sustained '
                 'benchmark clocks; exact overclock offsets are not '
                 'inferable and historical per-campaign applicability is '
                 'under separate investigation.</p>',
                 "hardware-and-software.md · README hardware table")
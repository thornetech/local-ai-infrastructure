#!/usr/bin/env python3
"""Deterministic generator for the benchmark explorer.

Reads the canonical approved dataset (../data/measurements.csv and
../data/evidence-index.csv) and writes a single self-contained index.html
with the data embedded inline, so the explorer works directly from an
extracted archive with no web server and no runtime external dependencies.

Design rules (mirroring ../charts/generate.py):
  - Python 3 standard library only; no network, no third-party imports.
  - Byte-identical output across runs: rows sorted by measurement_id, JSON
    serialized with sort_keys and fixed separators, no timestamps, no
    randomness, no locale-dependent formatting.
  - The browser data representation is DERIVED from the canonical CSVs; no
    benchmark value is hand-maintained here. The quality gate's
    explorer-fidelity check regenerates and byte-compares.
  - Sanitized provenance only: the embedded fields come verbatim from the
    sanitized dataset CSVs (campaign-era labels, relative source refs). No
    study codenames, private paths, or host identifiers are introduced.

Usage:
    python3 generate_explorer.py            # write index.html
    python3 generate_explorer.py --check    # regenerate to a temp dir and
                                            # byte-compare; exit 1 on drift
"""

import csv
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(HERE, "..", "data"))
OUT_PATH = os.path.join(HERE, "index.html")

# measurement.csv columns carried verbatim into the embedded record.
MEASUREMENT_FIELDS = [
    "measurement_id", "evidence_id", "campaign", "metric", "value",
    "value_min", "value_max", "unit", "workload", "context_length", "model",
    "quantization", "engine_version", "hardware", "baseline", "sample_count",
    "verification_class", "verification_level", "measurement_date",
    "source_ref", "limitations", "derivation",
]


def load_records():
    """Return (rows, evidence_count, measurement_count) from the CSVs."""
    with open(os.path.join(DATA_DIR, "measurements.csv"),
              encoding="utf-8", newline="") as fh:
        measurements = list(csv.DictReader(fh))
    with open(os.path.join(DATA_DIR, "evidence-index.csv"),
              encoding="utf-8", newline="") as fh:
        evidence = {r["evidence_id"]: r for r in csv.DictReader(fh)}

    rows = []
    for m in sorted(measurements, key=lambda r: r["measurement_id"]):
        rec = {k: m.get(k, "") for k in MEASUREMENT_FIELDS}
        ev = evidence.get(m.get("evidence_id", ""), {})
        # Joined evidence metadata (gpu_placement is free-text; surfaced for
        # search/detail only, never used for a head-to-head filter).
        rec["gpu_placement"] = ev.get("gpu_placement", "")
        rec["evidence_purpose"] = ev.get("purpose", "")
        rec["evidence_vclass"] = ev.get("verification_class", "")
        rows.append(rec)
    return rows, len(evidence), len(measurements)


def build_payload(rows, evidence_count, measurement_count):
    data = {
        "meta": {
            "generated_from": ["data/measurements.csv",
                               "data/evidence-index.csv"],
            "measurement_count": measurement_count,
            "evidence_count": evidence_count,
            "note": ("Derived deterministically from the canonical sanitized "
                     "dataset. Measured/historically-documented/derived "
                     "research only; synthetic fixture-runner output is "
                     "strictly separate (bench/) and is not part of this "
                     "explorer."),
        },
        "measurements": rows,
    }
    # sort_keys => stable byte output regardless of dict insertion order.
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"))
    # Neutralize any "</" so the payload can never close the script tag.
    return payload.replace("</", "<\\/")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Benchmark explorer — local-ai-infrastructure</title>
<style>
:root{
  --bg:#ffffff; --fg:#111827; --muted:#475569; --line:#e5e7eb;
  --panel:#f8fafc; --accent:#0072B2; --warn:#D55E00; --ok:#009E73;
  --badge-measured:#0072B2; --badge-derived:#6b7280;
  --badge-hist:#E69F00; --badge-est:#CC79A7;
}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  color:var(--fg);background:var(--bg);line-height:1.5;font-size:15px}
header{padding:1rem 1.25rem;border-bottom:1px solid var(--line)}
h1{font-size:1.3rem;margin:0 0 .25rem}
.sub{color:var(--muted);font-size:.9rem;margin:0}
.wrap{max-width:1200px;margin:0 auto;padding:0 1rem}
.controls{display:flex;flex-wrap:wrap;gap:.6rem;align-items:flex-end;
  padding:.9rem 1.25rem;background:var(--panel);border-bottom:1px solid var(--line)}
.field{display:flex;flex-direction:column;gap:.2rem}
.field label{font-size:.72rem;font-weight:600;color:var(--muted);
  text-transform:uppercase;letter-spacing:.03em}
select,input[type=search]{font:inherit;padding:.35rem .5rem;border:1px solid #cbd5e1;
  border-radius:6px;background:#fff;color:var(--fg);min-width:9rem}
input[type=search]{min-width:14rem}
button{font:inherit;padding:.4rem .7rem;border:1px solid #cbd5e1;border-radius:6px;
  background:#fff;color:var(--fg);cursor:pointer}
button:hover{border-color:var(--accent)}
button:focus-visible,select:focus-visible,input:focus-visible{
  outline:2px solid var(--accent);outline-offset:1px}
button.toggle[aria-pressed=true]{background:var(--accent);color:#fff;border-color:var(--accent)}
.status{padding:.6rem 1.25rem;color:var(--muted);font-size:.88rem}
.status strong{color:var(--fg)}
.tablewrap{overflow-x:auto;padding:0 1.25rem 1rem}
table{border-collapse:collapse;width:100%;font-size:.85rem}
th,td{text-align:left;padding:.4rem .55rem;border-bottom:1px solid var(--line);
  vertical-align:top;white-space:nowrap}
th{position:sticky;top:0;background:var(--panel);font-size:.72rem;
  text-transform:uppercase;letter-spacing:.03em;color:var(--muted);z-index:1}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr:hover td{background:#f1f5f9}
.badge{display:inline-block;padding:.05rem .4rem;border-radius:999px;
  font-size:.68rem;font-weight:700;color:#fff;white-space:nowrap}
.b-measured{background:var(--badge-measured)}
.b-derived{background:var(--badge-derived)}
/* Dark ink on the orange/pink fills: white text there measured below
   WCAG AA (≈2.3:1 / ≈3.1:1). Badge text is label-redundant but must
   still meet contrast; blue/gray fills keep white text (≥4.5:1). */
.b-hist{background:var(--badge-hist);color:#111827}
.b-est{background:var(--badge-est);color:#111827}
.rowbtn{font-size:.75rem;padding:.15rem .4rem}
.cmp{width:1rem;height:1rem}
.detail,.comparebox{margin:0 1.25rem 1rem;border:1px solid var(--line);
  border-radius:8px;padding:.9rem 1rem;background:var(--panel)}
.detail h2,.comparebox h2{font-size:1rem;margin:0 0 .5rem}
.kv{display:grid;grid-template-columns:max-content 1fr;gap:.15rem .8rem;font-size:.85rem}
.kv dt{font-weight:600;color:var(--muted)}
.kv dd{margin:0;white-space:normal}
/* Darker warn ink for safety-critical scope text: vermillion #D55E00 on
   the panel measured ≈3.7:1, below AA. Chart/series fills keep the
   Okabe-Ito vermillion where they are label-redundant. */
.scope{font-size:.8rem;color:#9A3412;font-weight:600}
.ref{font-size:.78rem;color:var(--muted);word-break:break-word;white-space:normal}
footer{padding:1rem 1.25rem;border-top:1px solid var(--line);color:var(--muted);
  font-size:.8rem}
footer a{color:var(--accent)}
.note{margin:.3rem 0}
@media (max-width:600px){
  .controls{gap:.5rem}
  .field{flex:1 1 100%}
  select,input[type=search]{min-width:0;width:100%}
  th,td{padding:.35rem .4rem}
}
</style>
</head>
<body>
<header class="wrap">
  <h1>Benchmark explorer</h1>
  <p class="sub">Filter, inspect, and download the measured benchmark evidence
  for <code>local-ai-infrastructure</code>. Historical research data only —
  every row is a measured / derived / historically-documented record from the
  sanitized dataset; synthetic fixture output is separate and not shown here.</p>
</header>

<div class="controls" role="search">
  <div class="field"><label for="f-campaign">Campaign</label>
    <select id="f-campaign"><option value="">All campaigns</option></select></div>
  <div class="field"><label for="f-vclass">Verification</label>
    <select id="f-vclass"><option value="">All classes</option></select></div>
  <div class="field"><label for="f-unit">Measurement type</label>
    <select id="f-unit"><option value="">All types</option></select></div>
  <div class="field"><label for="f-engine">Engine era</label>
    <select id="f-engine"><option value="">All eras</option></select></div>
  <div class="field"><label for="f-context">Context (coarse)</label>
    <select id="f-context"><option value="">All contexts</option></select></div>
  <div class="field"><label for="f-search">Search</label>
    <input type="search" id="f-search"
      placeholder="metric, workload, model, gpu, ref…"></div>
  <div class="field"><label for="f-power">&nbsp;</label>
    <button type="button" id="f-power" class="toggle" aria-pressed="false"
      title="Show only power (W) and energy (Wh, J/token) measurements">
      Power &amp; energy only</button></div>
  <div class="field"><label for="f-reset">&nbsp;</label>
    <button type="button" id="f-reset">Reset filters</button></div>
  <div class="field"><label for="f-csv">&nbsp;</label>
    <button type="button" id="f-csv">Download filtered CSV</button></div>
</div>

<p class="status" id="status" aria-live="polite"></p>

<div class="comparebox" id="comparebox" hidden>
  <h2>Comparison</h2>
  <div id="compare-out"></div>
</div>

<div class="tablewrap">
  <table id="results">
    <thead><tr>
      <th scope="col">cmp</th>
      <th scope="col">ID</th>
      <th scope="col">Campaign</th>
      <th scope="col">Metric</th>
      <th scope="col" class="num">Value</th>
      <th scope="col">Unit</th>
      <th scope="col">Context</th>
      <th scope="col">Workload</th>
      <th scope="col">Verification</th>
      <th scope="col">Detail</th>
    </tr></thead>
    <tbody id="tbody"></tbody>
  </table>
</div>

<div class="detail" id="detail" hidden>
  <h2 id="detail-title">Measurement detail</h2>
  <dl class="kv" id="detail-body"></dl>
  <p><button type="button" id="detail-close">Close</button></p>
</div>

<footer class="wrap">
  <p class="note"><strong>Provenance.</strong> Data is generated
  deterministically from <code>data/measurements.csv</code> and
  <code>data/evidence-index.csv</code> by
  <code>generate_explorer.py</code>; the quality gate byte-compares this file
  against a fresh regeneration. No benchmark value is hand-maintained here.</p>
  <p class="note"><strong>Comparison guard.</strong> Two rows can be compared
  only when they share the same metric, unit, and campaign; cross-campaign or
  cross-metric head-to-heads are refused. Context-depth differences are shown
  as a warning. This mirrors the dataset rule that campaign letters and eras
  must never be spliced.</p>
  <p class="note"><strong>Scope.</strong> Power/energy rows are GPU telemetry
  (never whole-system wall power); the 600 W figure elsewhere in the study is
  a configured limit, not consumption. See
  <a href="../power-and-efficiency.md">power-and-efficiency.md</a>.</p>
  <p class="note"><strong>Hosting.</strong> This is a static, self-contained
  page (no backend, no tracking, no analytics, no remote scripts). It can be
  opened directly from an extracted archive, served with
  <code>python3 -m http.server</code>, or later published via GitHub Pages or
  the project website — publication is a separate owner decision and is not
  enabled here.</p>
</footer>

<script type="application/json" id="explorer-data">__EXPLORER_DATA__</script>
<script>
"use strict";
(function(){
  var DATA = JSON.parse(document.getElementById("explorer-data").textContent);
  var ROWS = DATA.measurements;

  // --- presentation-layer bucketing (raw values are always displayed) ----
  function unitFamily(u){
    u=(u||"").trim();
    if(u==="tok/s")return "Throughput (tok/s)";
    if(u==="s"||u==="ms")return "Time / latency";
    if(u==="W")return "Power (W)";
    if(u==="Wh"||u==="J/token")return "Energy";
    if(u==="%"||u==="x")return "Delta / ratio";
    if(u==="GB/s")return "Bandwidth (GB/s)";
    if(u==="MiB"||u==="GiB"||u==="GB"||u==="B"||u==="B/token")return "Memory / size";
    return "Reliability / count";
  }
  function engineEra(v){
    v=(v||"").trim();
    var m=v.match(/(\d+)\.(\d+)\.(\d+)/);
    if(m)return m[1]+"."+m[2]+"."+m[3];
    if(/server-mode|stamps not recorded|service era|per-config|n\/a/i.test(v))return "unrecorded";
    return "other";
  }
  function contextBucket(c){
    c=(c||"").trim();
    if(c==="")return "(unspecified)";
    if(/\.\.|\/|-\d|\d-/.test(c))return "mixed / range";
    if(/mixed|window|stream|ladder/i.test(c))return "mixed / window";
    if(/^short/i.test(c))return "short";
    if(/1000000|1048576/.test(c))return "1M";
    if(/500000/.test(c))return "500K";
    if(/250000/.test(c))return "250K";
    if(/262144/.test(c))return "256K";
    if(/131072|128000/.test(c))return "128K";
    if(/32768/.test(c))return "32K";
    return "other";
  }
  function vclassBadge(c){
    var cls={"MEASURED":"b-measured","DERIVED":"b-derived",
      "HISTORICALLY DOCUMENTED":"b-hist","ESTIMATED":"b-est"}[c]||"b-derived";
    var label={"MEASURED":"Measured","DERIVED":"Derived",
      "HISTORICALLY DOCUMENTED":"Historical","ESTIMATED":"Estimated"}[c]||c;
    return '<span class="badge '+cls+'">'+label+"</span>";
  }
  function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(ch){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[ch];});}

  // --- populate filter options -------------------------------------------
  function fill(id,values){
    var sel=document.getElementById(id);
    values.forEach(function(v){
      var o=document.createElement("option");o.value=v;o.textContent=v;sel.appendChild(o);});
  }
  function uniq(arr){return Array.from(new Set(arr)).sort();}
  fill("f-campaign",uniq(ROWS.map(function(r){return r.campaign;})));
  fill("f-vclass",uniq(ROWS.map(function(r){return r.verification_class;})));
  fill("f-unit",uniq(ROWS.map(function(r){return unitFamily(r.unit);})));
  fill("f-engine",uniq(ROWS.map(function(r){return engineEra(r.engine_version);})));
  fill("f-context",uniq(ROWS.map(function(r){return contextBucket(r.context_length);})));

  var els={
    campaign:document.getElementById("f-campaign"),
    vclass:document.getElementById("f-vclass"),
    unit:document.getElementById("f-unit"),
    engine:document.getElementById("f-engine"),
    context:document.getElementById("f-context"),
    search:document.getElementById("f-search"),
    power:document.getElementById("f-power"),
    tbody:document.getElementById("tbody"),
    status:document.getElementById("status")
  };
  var powerOn=false;
  var selected=[]; // measurement_ids chosen for comparison (max 2)
  var lastDetailTrigger=null; // row button that opened the detail pane (focus return)

  function filtered(){
    var q=els.search.value.trim().toLowerCase();
    return ROWS.filter(function(r){
      if(els.campaign.value&&r.campaign!==els.campaign.value)return false;
      if(els.vclass.value&&r.verification_class!==els.vclass.value)return false;
      if(els.unit.value&&unitFamily(r.unit)!==els.unit.value)return false;
      if(els.engine.value&&engineEra(r.engine_version)!==els.engine.value)return false;
      if(els.context.value&&contextBucket(r.context_length)!==els.context.value)return false;
      if(powerOn){
        var fam=unitFamily(r.unit);
        if(fam!=="Power (W)"&&fam!=="Energy")return false;
      }
      if(q){
        var hay=(r.metric+" "+r.workload+" "+r.model+" "+r.quantization+" "+
          r.engine_version+" "+r.baseline+" "+r.source_ref+" "+r.gpu_placement+" "+
          r.evidence_purpose+" "+r.campaign+" "+r.unit).toLowerCase();
        if(hay.indexOf(q)===-1)return false;
      }
      return true;
    });
  }

  function render(){
    var rows=filtered();
    var html=rows.map(function(r){
      var checked=selected.indexOf(r.measurement_id)!==-1;
      return "<tr>"+
        '<td><input type="checkbox" class="cmp" data-id="'+esc(r.measurement_id)+'"'+
          (checked?" checked":"")+' aria-label="select '+esc(r.measurement_id)+' for comparison"></td>'+
        "<td>"+esc(r.measurement_id)+"</td>"+
        "<td>"+esc(r.campaign)+"</td>"+
        "<td>"+esc(r.metric)+"</td>"+
        '<td class="num">'+esc(r.value)+"</td>"+
        "<td>"+esc(r.unit)+"</td>"+
        "<td>"+esc(r.context_length)+"</td>"+
        "<td>"+esc(r.workload)+"</td>"+
        "<td>"+vclassBadge(r.verification_class)+"</td>"+
        '<td><button type="button" class="rowbtn" data-id="'+esc(r.measurement_id)+'">view</button></td>'+
      "</tr>";
    }).join("");
    els.tbody.innerHTML=html;
    els.status.innerHTML="<strong>"+rows.length+"</strong> of "+ROWS.length+
      " measurements shown"+(powerOn?" (power &amp; energy filter on)":"")+
      (selected.length?" · "+selected.length+" selected for comparison":"");
  }

  function showDetail(id){
    var r=ROWS.find(function(x){return x.measurement_id===id;});
    if(!r)return;
    document.getElementById("detail-title").textContent=
      "Measurement "+r.measurement_id+" — "+r.metric;
    var body=document.getElementById("detail-body");
    var fields=[
      ["Campaign",r.campaign],["Metric",r.metric],
      ["Value",r.value+(r.value_min||r.value_max?(" (min "+r.value_min+" / max "+r.value_max+")"):"")],
      ["Unit",r.unit],["Context",r.context_length],["Workload",r.workload],
      ["Model",r.model],["Quantization",r.quantization],
      ["Engine",r.engine_version],["GPU placement",r.gpu_placement],
      ["Baseline",r.baseline],["Samples",r.sample_count],
      ["Verification",r.verification_class+" / "+r.verification_level],
      ["Evidence class",r.evidence_vclass],["Evidence purpose",r.evidence_purpose],
      ["Date",r.measurement_date],["Evidence ID",r.evidence_id],
      ["Source ref",r.source_ref],["Limitations",r.limitations],
      ["Derivation",r.derivation]
    ];
    body.innerHTML=fields.map(function(f){
      return "<dt>"+esc(f[0])+"</dt><dd>"+(f[0]==="Source ref"||f[0]==="Limitations"||f[0]==="Derivation"||f[0]==="Workload"?
        '<span class="ref">'+esc(f[1])+"</span>":esc(f[1]))+"</dd>";
    }).join("");
    if(unitFamily(r.unit)==="Power (W)"||unitFamily(r.unit)==="Energy"){
      body.innerHTML+='<dt>Scope</dt><dd><span class="scope">GPU telemetry — never whole-system wall power; the configured 600 W limit is not consumption.</span></dd>';
    }
    document.getElementById("detail").hidden=false;
    document.getElementById("detail-close").focus();
  }

  function num(v){var n=parseFloat(String(v).replace(/[^0-9.\-eE+]/g,""));return isFinite(n)?n:NaN;}
  function doCompare(){
    var out=document.getElementById("compare-out");
    var box=document.getElementById("comparebox");
    if(selected.length!==2){box.hidden=false;
      out.innerHTML='<p class="scope">Select exactly two measurements to compare (currently '+selected.length+").</p>";
      return;}
    var a=ROWS.find(function(x){return x.measurement_id===selected[0];});
    var b=ROWS.find(function(x){return x.measurement_id===selected[1];});
    box.hidden=false;
    function refuse(reason){out.innerHTML='<p class="scope">Comparison refused: '+esc(reason)+"</p>";}
    if(a.unit!==b.unit)return refuse("different units ("+a.unit+" vs "+b.unit+").");
    if(a.campaign!==b.campaign)return refuse("different campaigns ("+a.campaign+" vs "+b.campaign+") — cross-campaign comparisons are invalid.");
    if(a.metric!==b.metric)return refuse("different metrics ("+a.metric+" vs "+b.metric+").");
    var na=num(a.value),nb=num(b.value);
    var diff="";
    if(!isNaN(na)&&!isNaN(nb)&&nb!==0){
      var d=na-nb,p=d/nb*100;
      diff="<p>"+esc(a.measurement_id)+" "+a.value+" vs "+esc(b.measurement_id)+" "+b.value+
        " "+esc(a.unit)+" — delta "+(d>=0?"+":"")+d.toFixed(2)+" ("+(p>=0?"+":"")+p.toFixed(1)+
        "%), "+esc(a.measurement_id)+" relative to "+esc(b.measurement_id)+".</p>";
    }else{diff="<p>(non-numeric value; no ratio computed)</p>";}
    var warn=(contextBucket(a.context_length)!==contextBucket(b.context_length))?
      '<p class="scope">Warning: different context depths ('+esc(a.context_length)+" vs "+esc(b.context_length)+").</p>":"";
    out.innerHTML=diff+warn+
      '<p class="ref">'+esc(a.measurement_id)+": "+esc(a.workload)+" ["+esc(a.evidence_id)+"]<br>"+
      esc(b.measurement_id)+": "+esc(b.workload)+" ["+esc(b.evidence_id)+"]</p>";
  }

  // --- events -------------------------------------------------------------
  ["f-campaign","f-vclass","f-unit","f-engine","f-context"].forEach(function(id){
    document.getElementById(id).addEventListener("change",render);});
  els.search.addEventListener("input",render);
  els.power.addEventListener("click",function(){
    powerOn=!powerOn;
    els.power.setAttribute("aria-pressed",powerOn?"true":"false");
    render();});
  document.getElementById("f-reset").addEventListener("click",function(){
    els.campaign.value="";els.vclass.value="";els.unit.value="";
    els.engine.value="";els.context.value="";els.search.value="";
    powerOn=false;els.power.setAttribute("aria-pressed","false");
    selected=[];document.getElementById("comparebox").hidden=true;
    document.getElementById("detail").hidden=true;render();});
  document.getElementById("detail-close").addEventListener("click",function(){
    document.getElementById("detail").hidden=true;
    if(lastDetailTrigger){lastDetailTrigger.focus();lastDetailTrigger=null;}});
  els.tbody.addEventListener("click",function(e){
    var t=e.target;
    if(t.classList.contains("rowbtn")){lastDetailTrigger=t;showDetail(t.getAttribute("data-id"));return;}
    if(t.classList.contains("cmp")){
      var id=t.getAttribute("data-id");
      if(t.checked){if(selected.indexOf(id)===-1)selected.push(id);
        if(selected.length>2)selected.shift();}
      else{selected=selected.filter(function(x){return x!==id;});}
      doCompare();render();}
  });
  document.getElementById("f-csv").addEventListener("click",function(){
    var rows=filtered();
    var cols=Object.keys(ROWS[0]);
    var lines=[cols.join(",")];
    rows.forEach(function(r){
      lines.push(cols.map(function(c){
        var v=String(r[c]==null?"":r[c]);
        return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;}).join(","));
    });
    var blob=new Blob([lines.join("\n")+"\n"],{type:"text/csv"});
    var url=URL.createObjectURL(blob);
    var a=document.createElement("a");a.href=url;
    a.download="benchmark-explorer-filtered.csv";
    document.body.appendChild(a);a.click();document.body.removeChild(a);
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
  });

  render();
})();
</script>
</body>
</html>
"""


def build_html(rows, evidence_count, measurement_count):
    payload = build_payload(rows, evidence_count, measurement_count)
    return TEMPLATE.replace("__EXPLORER_DATA__", payload)


def main(argv):
    rows, evidence_count, measurement_count = load_records()
    html = build_html(rows, evidence_count, measurement_count)
    if "--check" in argv:
        if not os.path.isfile(OUT_PATH):
            print(f"EXPLORER-FAIL: committed index.html missing at {OUT_PATH}")
            return 1
        with open(OUT_PATH, encoding="utf-8") as fh:
            committed = fh.read()
        if committed != html:
            # Write the regenerated form to a temp dir for inspection.
            tmpdir = tempfile.mkdtemp(prefix="explorer-check-")
            tmp_path = os.path.join(tmpdir, "index.html")
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(html)
            print("EXPLORER-FAIL: index.html is stale or hand-edited; "
                  "regenerated copy at " + tmp_path)
            print(f"  committed bytes={len(committed)} regenerated "
                  f"bytes={len(html)}")
            return 1
        print(f"EXPLORER-OK: index.html regenerates byte-identically "
              f"({len(html)} bytes; {measurement_count} measurements, "
              f"{evidence_count} evidence records)")
        return 0
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"Wrote {OUT_PATH} ({len(html)} bytes; {measurement_count} "
          f"measurements, {evidence_count} evidence records)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
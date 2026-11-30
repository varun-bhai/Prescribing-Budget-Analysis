"""Build a self-contained, offline prescribing-budget report from analysis outputs.

The builder does not calculate the accounting decomposition. It presents the
reconciled results in report_data.json, preserving cost-basis and cohort labels.
Run: python scripts/build_dashboard.py [--project-dir /path/to/project]
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path


TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="A reproducible analysis of prescribing-budget changes, with cost-driver decomposition and source reconciliation.">
<title>__TITLE__</title>
<style>
:root{--ink:#142b40;--muted:#5b6e7c;--line:#dce4e9;--paper:#fff;--bg:#f3f6f8;--navy:#10283d;--teal:#007f81;--teal-light:#e8f4f2;--amber:#bd6c23;--amber-light:#fff4e8;--red:#a94045;--blue:#5275a0;--shadow:0 5px 22px #142b4008}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}button,input,select{font:inherit}button,select{cursor:pointer}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #e5a951;outline-offset:3px}button{color:var(--ink)}a{color:#006c76;text-underline-offset:3px}.masthead{background:var(--navy);color:white}.masthead-inner,.page{max-width:1392px;margin:auto;padding:27px 36px}.masthead-inner{display:flex;align-items:center;justify-content:space-between;gap:24px}.brand{font-size:12px;font-weight:650;letter-spacing:.12em;text-transform:uppercase;color:#d9e8f0}.author{font-size:13px;color:#c3d4df}.hero{padding:29px 0 21px}.eyebrow{font-size:12px;letter-spacing:.09em;text-transform:uppercase;color:var(--teal);font-weight:700}h1{font-size:34px;letter-spacing:-.04em;line-height:1.15;margin:9px 0 10px;font-weight:700}h2{font-size:18px;letter-spacing:-.02em;line-height:1.25;margin:0}h3{font-size:15px;margin:0 0 7px}.lede{font-size:16px;color:var(--muted);max-width:860px;margin:0}.context{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:15px;font-size:13px;color:var(--muted)}.context span+span{border-left:1px solid #cbd7df;padding-left:18px}.toolbar{display:flex;align-items:flex-end;gap:16px;flex-wrap:wrap;padding:17px 20px;border:1px solid var(--line);background:white;border-radius:12px;box-shadow:var(--shadow)}.field{display:flex;flex-direction:column;gap:5px;min-width:220px}.field label,.small-label{font-size:12px;color:var(--muted);font-weight:600}select,input[type=search]{border:1px solid #c4d0d9;border-radius:7px;padding:9px 33px 9px 11px;background:white;color:var(--ink);min-height:41px}select{max-width:440px}.basis-note{margin:0 0 2px;font-size:12px;color:var(--muted);flex:1;min-width:220px;max-width:490px}.status-note{display:none;padding:12px 16px;border-left:3px solid var(--amber);background:var(--amber-light);font-size:13px;margin-top:14px}.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:20px 0}.card{background:white;border:1px solid var(--line);border-radius:11px;padding:18px 20px;box-shadow:var(--shadow)}.card .label{font-size:12px;color:var(--muted);font-weight:600}.card .value{font-size:29px;letter-spacing:-.04em;line-height:1.18;margin-top:9px;font-weight:700;font-variant-numeric:tabular-nums}.card .caption{font-size:12px;color:var(--muted);margin-top:5px}.card.delta{border-top:3px solid var(--teal);padding-top:16px}.tabs{display:flex;gap:24px;border-bottom:1px solid #ccd9e1;margin:6px 0 22px;overflow-x:auto}.tab{background:none;border:0;border-bottom:3px solid transparent;padding:13px 2px 12px;white-space:nowrap;color:var(--muted);font-size:14px;font-weight:600}.tab[aria-selected=true]{color:var(--ink);border-color:var(--teal)}[hidden]{display:none!important}.grid{display:grid;grid-template-columns:minmax(0,2.2fr) minmax(250px,1fr);gap:20px}.panel{background:white;border:1px solid var(--line);border-radius:12px;padding:23px 24px;box-shadow:var(--shadow);min-width:0;margin-bottom:20px}.panel-head{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;margin-bottom:18px}.sub{font-size:12px;color:var(--muted);margin:7px 0 0}.chart{width:100%;overflow:hidden}.chart svg{display:block;width:100%;height:auto;font-family:inherit}.chart text{fill:var(--muted);font-size:11px}.chart .axis{stroke:#dae3e9;stroke-width:1}.chart .gridline{stroke:#e8eef2;stroke-width:1}.key{display:flex;gap:16px;align-items:center;font-size:12px;color:var(--muted);flex-wrap:wrap}.key i{display:inline-block;width:9px;height:9px;margin-right:5px;border-radius:2px}.insight{font-size:19px;letter-spacing:-.02em;line-height:1.4;margin:15px 0;color:var(--ink)}.quiet{font-size:13px;color:var(--muted)}.rule{height:1px;background:var(--line);margin:19px 0}.fact{display:flex;justify-content:space-between;gap:18px;padding:9px 0;border-bottom:1px solid #edf1f4;font-size:13px}.fact:last-child{border-bottom:0}.fact strong{text-align:right;font-variant-numeric:tabular-nums}.note-box{padding:14px 16px;border-radius:8px;background:#f5f8fa;color:var(--muted);font-size:12px}.note-box p{margin:0}.note-box p+p{margin-top:8px}.explanation{max-width:940px;font-size:13px;color:var(--muted);margin:0 0 19px}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th{text-align:left;font-size:11px;letter-spacing:.02em;color:var(--muted);background:#f5f8fa;padding:11px 12px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-weight:650;white-space:nowrap}td{padding:12px;border-bottom:1px solid #e8eef2;vertical-align:top}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}td.name{min-width:230px;max-width:420px}td.name small{display:block;font-size:11px;color:var(--muted);margin-top:3px}.table-tools{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:15px}.search{width:320px;max-width:100%;padding-right:12px!important}.btn{border:1px solid #c7d5de;background:white;padding:8px 12px;border-radius:7px;font-size:12px;font-weight:600;white-space:nowrap}.btn:hover{background:#f1f6f9}.table-count{font-size:12px;color:var(--muted);margin-top:13px}.direction-up{color:var(--amber)}.direction-down{color:var(--teal)}.basis-tag{font-size:11px;font-weight:650;color:var(--teal);border-radius:5px;background:var(--teal-light);padding:4px 7px;white-space:nowrap}details{font-size:12px;color:var(--muted);margin-top:15px}summary{cursor:pointer;font-weight:600;margin-bottom:10px}.driver-table td:first-child{min-width:170px}.driver-table td:last-child{font-size:12px;color:var(--muted)}.driver-table tfoot td{font-weight:650;color:var(--ink);border-top:2px solid #bbcbd7}.check-result{font-weight:600;white-space:nowrap}.check-fail{color:var(--red)}.quality-top{display:flex;gap:20px;align-items:baseline;margin-bottom:17px}.quality-top strong{font-size:27px;letter-spacing:-.03em}.quality-top span{font-size:13px;color:var(--muted)}.note-list{margin:10px 0 0;padding-left:19px;font-size:13px;color:var(--muted)}.note-list li{margin:9px 0}.footer{font-size:12px;color:var(--muted);padding:6px 0 28px;border-top:1px solid var(--line);margin-top:12px}.footer p{margin:13px 0 0}.empty{padding:30px 14px;text-align:center;color:var(--muted)}.data-asof{font-variant-numeric:tabular-nums}.incomplete{color:var(--red)}
@media(max-width:980px){.grid{grid-template-columns:1fr}.cards{grid-template-columns:repeat(2,1fr)}.page,.masthead-inner{padding-left:22px;padding-right:22px}.basis-note{max-width:none}.panel{padding:20px}.hero h1{font-size:29px}.toolbar{gap:13px}}
@media(max-width:580px){.page,.masthead-inner{padding-left:15px;padding-right:15px}.masthead-inner{padding-top:19px;padding-bottom:19px}.brand{font-size:10px}.author{font-size:11px}.cards{gap:10px}.card{padding:15px}.card .value{font-size:24px}.field{width:100%;min-width:0}.field select{width:100%;max-width:none}.context span+span{border:0;padding-left:0}.tabs{gap:20px}.panel{padding:17px}.panel-head{gap:8px}.search{width:100%}.hero{padding-top:24px}.hero h1{font-size:27px}.key{gap:9px}.card .caption{font-size:11px}.chart{overflow-x:auto}.chart svg{min-width:620px}#waterfall-chart svg{min-width:980px}}
@media print{.masthead{background:white;color:var(--ink)}.brand,.author{color:var(--ink)}.page,.masthead-inner{max-width:none;padding:14px}.toolbar,.tabs,.btn,.table-tools{display:none}[role=tabpanel][hidden]{display:block!important}.panel,.card{break-inside:avoid;box-shadow:none}.grid{display:block}body{background:white}.footer{break-inside:avoid}.panel-head{margin-top:8px}}
</style>
</head>
<body>
<header class="masthead"><div class="masthead-inner"><div class="brand">Prescribing intelligence · Budget review</div><div class="author" id="author"></div></div></header>
<main class="page">
  <section class="hero" aria-labelledby="report-title">
    <div class="eyebrow" id="geography"></div>
    <h1 id="report-title">What changed in the prescribing budget?</h1>
    <p class="lede">Trace the cost change to item volume, product mix, quantity per item and effective unit cost.</p>
    <div class="context"><span id="period-label"></span><span id="snapshot-label" class="data-asof"></span><span>GBP · retrospective analysis</span></div>
  </section>
  <section class="toolbar" aria-label="Report filters">
    <div class="field"><label for="scope-select">Medicine scope</label><select id="scope-select"></select></div>
    <div class="field"><label for="basis-select">Cost basis</label><select id="basis-select"><option value="actual_cost">Adjusted actual cost</option><option value="nic">Net ingredient cost (NIC)</option></select></div>
    <p class="basis-note" id="basis-note"></p>
  </section>
  <div id="completeness-note" class="status-note" role="status"></div>
  <section class="cards" aria-label="Period cost comparison" aria-live="polite">
    <div class="card"><div class="label">Base-period cost</div><div id="base-cost" class="value"></div><div id="base-caption" class="caption"></div></div>
    <div class="card"><div class="label">Current-period cost</div><div id="current-cost" class="value"></div><div id="current-caption" class="caption"></div></div>
    <div class="card delta"><div class="label">Cost change</div><div id="delta-cost" class="value"></div><div id="delta-caption" class="caption"></div></div>
    <div class="card"><div class="label">Change versus base</div><div id="delta-pct" class="value"></div><div class="caption">Calculated from the matching period totals</div></div>
  </section>
  <nav class="tabs" role="tablist" aria-label="Analysis views">
    <button class="tab" id="tab-overview" role="tab" aria-controls="overview" aria-selected="true" data-tab="overview">Overview</button>
    <button class="tab" id="tab-drivers" role="tab" aria-controls="drivers" aria-selected="false" data-tab="drivers">Cost drivers</button>
    <button class="tab" id="tab-detail" role="tab" aria-controls="detail" aria-selected="false" data-tab="detail">Products &amp; practices</button>
    <button class="tab" id="tab-quality" role="tab" aria-controls="quality" aria-selected="false" data-tab="quality">Data &amp; validation</button>
  </nav>
  <section id="overview" role="tabpanel" aria-labelledby="tab-overview">
    <div class="grid">
      <article class="panel"><div class="panel-head"><div><h2>Monthly prescribing cost</h2><p class="sub">Observed monthly totals · selected medicine scope</p></div><span class="basis-tag" data-basis-tag></span></div><div id="monthly-chart" class="chart"></div><div class="key"><span><i style="background:var(--teal)"></i>Monthly cost</span><span>Hover or focus chart points for values</span></div><details><summary>Show monthly values</summary><div class="table-wrap"><table><thead><tr><th>Month</th><th class="num">Prescription items</th><th class="num">Cost (GBP)</th></tr></thead><tbody id="monthly-values"></tbody></table></div></details></article>
      <aside class="panel"><div class="eyebrow">Accounting explanation</div><p id="main-insight" class="insight"></p><p class="quiet">These effects allocate an observed cost change. They do not identify causal effects or prescribing appropriateness.</p><div class="rule"></div><div id="scope-facts"></div><div class="rule"></div><div class="note-box"><p><strong>Read the units carefully.</strong> Prescription items are not patients. Quantities are presentation-specific; tablets, millilitres and other units are not pooled as one physical total.</p></div></aside>
    </div>
    <article class="panel"><div class="panel-head"><div><h2>Largest product cost changes</h2><p class="sub">Ranked by absolute change · observed cost contribution, before attribution</p></div><button class="btn" id="export-top-products">Download all product comparisons</button></div><div class="table-wrap"><table><thead><tr><th>Medicine presentation</th><th class="num">Base cost</th><th class="num">Current cost</th><th class="num">Change</th></tr></thead><tbody id="top-products"></tbody></table></div><p class="sub">Product changes include volume, mix, quantities and unit-cost changes. They are not estimates of savings.</p></article>
  </section>
  <section id="drivers" role="tabpanel" aria-labelledby="tab-drivers" hidden>
    <article class="panel"><div class="panel-head"><div><h2>From base cost to current cost</h2><p class="sub">Four-factor Shapley allocation, plus cohort entry, exit and adjustments</p></div><span class="basis-tag" data-basis-tag></span></div><div id="waterfall-chart" class="chart"></div><p class="sub">Positive contributions increase cost; negative contributions reduce cost. Entry and exit refer to the observed comparison cohort, not confirmed market launches or withdrawals.</p></article>
    <article class="panel"><div class="panel-head"><h2>Interpret the components</h2><button class="btn" id="export-drivers">Download driver table</button></div><div class="table-wrap"><table class="driver-table"><thead><tr><th>Component</th><th class="num">Contribution (GBP)</th><th>Interpretation</th></tr></thead><tbody id="driver-values"></tbody><tfoot id="driver-total"></tfoot></table></div><div class="note-box" style="margin-top:18px"><p><strong>Why four factors?</strong> Cost per prescription item can change because the quantity on each item changes. The decomposition separates this from a change in effective cost per unit, while holding the presentation's own unit definition.</p><p>Factor interactions are averaged over all 24 possible replacement orders. Common presentations need usable values in both periods; observed entry, exit and non-attributable adjustments are shown separately.</p></div></article>
  </section>
  <section id="detail" role="tabpanel" aria-labelledby="tab-detail" hidden>
    <article class="panel"><div class="panel-head"><div><h2>Product investigation</h2><p class="sub">Comparison-period totals · sorted by absolute cost change</p></div><button class="btn" id="export-products">Download filtered products</button></div><div class="table-tools"><label><span class="small-label">Search within the selected medicine scope</span><br><input class="search" id="product-search" type="search" placeholder="Presentation, ingredient or code" aria-label="Search medicine presentations"></label></div><div class="table-wrap"><table><thead><tr><th>Medicine presentation</th><th class="num">Base items</th><th class="num">Current items</th><th class="num">Base cost</th><th class="num">Current cost</th><th class="num">Change</th></tr></thead><tbody id="product-values"></tbody></table></div><p id="product-count" class="table-count"></p></article>
    <article class="panel"><div class="panel-head"><div><h2>Practice investigation</h2><p class="sub">Cost changes identify where to investigate; practices differ in population and clinical need</p></div><button class="btn" id="export-practices">Download filtered practices</button></div><div class="table-tools"><label><span class="small-label">Search practices within the selected medicine scope</span><br><input class="search" id="practice-search" type="search" placeholder="Practice name or code" aria-label="Search practices"></label></div><div class="table-wrap"><table><thead><tr><th>Practice</th><th class="num">Base items</th><th class="num">Current items</th><th class="num">Base cost</th><th class="num">Current cost</th><th class="num">Change</th></tr></thead><tbody id="practice-values"></tbody></table></div><p id="practice-count" class="table-count"></p><p class="sub">These are descriptive totals without patient case-mix adjustment. A high cost or an increase is not evidence of waste or poor care.</p></article>
  </section>
  <section id="quality" role="tabpanel" aria-labelledby="tab-quality" hidden>
    <article class="panel"><div class="panel-head"><div><h2>Source reconciliation and validation</h2><p class="sub">Project-wide checks; this view is not filtered by the medicine scope selector</p></div></div><div id="quality-summary" class="quality-top"></div><div class="table-wrap"><table><thead><tr><th>Check</th><th>Result</th><th>Evidence</th></tr></thead><tbody id="quality-values"></tbody></table></div></article>
    <article class="panel"><h2>Definitions and interpretation</h2><ul id="report-notes" class="note-list"></ul><div class="rule"></div><div class="note-box"><p><strong>NIC:</strong> basic net ingredient cost. <strong>Adjusted actual cost:</strong> the source's cost measure after average discounts and other adjustments; it is not an invoice ledger. A cost-per-unit comparison on this basis should not be interpreted as a pure medicine-price comparison.</p><p>This is retrospective public-data analysis. No patient-level records, clinical appropriateness assessment or measured savings from an intervention are present.</p></div></article>
  </section>
  <footer class="footer"><p id="source-line"></p><p>Data attribution: NHSBSA Copyright 2021–2026. Public-sector data are used under the applicable Open Government Licence. Full source and methodology details accompany this report.</p></footer>
</main>
<script id="report-data" type="application/json">__DATA__</script>
<script>
'use strict';
const DATA = JSON.parse(document.getElementById('report-data').textContent);
const state = {scope:0,basis:'actual_cost',productQuery:'',practiceQuery:''};
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number = v => v !== null && v !== undefined && v !== '' && Number.isFinite(Number(v)) ? Number(v) : null;
const displayMoneyNumber = v => {const n=number(v);return n===null?null:Math.abs(n)<.005?0:n;};
const money = v => displayMoneyNumber(v) === null ? 'Unavailable' : new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP',minimumFractionDigits:2,maximumFractionDigits:2}).format(displayMoneyNumber(v));
const integer = v => number(v) === null ? 'Unavailable' : new Intl.NumberFormat('en-GB',{maximumFractionDigits:0}).format(Number(v));
const shortMoney = v => {const n=displayMoneyNumber(v);if(n===null)return 'Unavailable';const a=Math.abs(n),sign=n<0?'−':'';if(a>=1e6)return sign+'£'+(a/1e6).toFixed(2)+'m';if(a>=1e3)return sign+'£'+(a/1e3).toFixed(1)+'k';return money(n);};
const signedMoney = v => displayMoneyNumber(v)===null?'Unavailable':(displayMoneyNumber(v)>0?'+':'')+money(v);
const pct = v => number(v)===null?'Unavailable':(Number(v)>0?'+':'')+(100*Number(v)).toFixed(1)+'%';
const changeClass = v => number(v)===null?'':(Number(v)>0?'direction-up':(Number(v)<0?'direction-down':''));
const scope = () => DATA.scopes[state.scope];
const summary = () => scope().summary[state.basis];
const basisLabel = () => state.basis==='nic'?'Net ingredient cost':'Adjusted actual cost';
const descriptions={volume:['Prescription-item volume','Change in the number of items within the comparable presentation cohort.'],mix:['Product mix','Change in presentation shares of prescription items within that cohort.'],quantity:['Quantity per item','Change in the number of presentation-specific units on each item.'],unit_cost:['Effective unit cost','Change in cost per unit within the same presentation and cost basis.'],entered:['Observed cohort entry','Current-period cost for presentations without base-period items.'],exited:['Observed cohort exit','Negative base-period cost for presentations without current-period items.'],unallocated:['Unallocated adjustments','Known cost changes that cannot be attributed to usable factor values.']};
const componentKeys = Object.keys(descriptions);
function componentValue(key){return number(summary().components?.[key]);}
function periodText(value){if(typeof value==='string')return value;if(value&&typeof value==='object')return value.label||[value.start,value.end].filter(Boolean).join(' – ');return '';}
function rowsFor(kind){const q=(kind==='products'?state.productQuery:state.practiceQuery).trim().toLowerCase();return (scope()[kind]||[]).filter(r=>!q||[r.name,r.code,r.chemical].some(v=>String(v||'').toLowerCase().includes(q))).slice().sort((a,b)=>Math.abs((number(b['current_'+state.basis])||0)-(number(b['base_'+state.basis])||0))-Math.abs((number(a['current_'+state.basis])||0)-(number(a['base_'+state.basis])||0))||String(a.name).localeCompare(String(b.name)));}
function drawMonthly(){
 const rows=(scope().monthly||[]).slice().sort((a,b)=>String(a.month).localeCompare(String(b.month)));
 $('monthly-values').innerHTML=rows.map(r=>`<tr><td>${esc(r.month)}</td><td class="num">${integer(r.items)}</td><td class="num">${money(r[state.basis])}</td></tr>`).join('');
 const points=rows.map((r,i)=>({i,value:number(r[state.basis]),month:r.month}));
 const valid=points.filter(p=>p.value!==null);
 if(!valid.length){$('monthly-chart').innerHTML='<p class="empty">No monthly cost observations are available.</p>';return;}
 const W=820,H=310,L=71,R=22,T=18,B=46,pw=W-L-R,ph=H-T-B;
 let lo=Math.min(0,...valid.map(p=>p.value)),hi=Math.max(0,...valid.map(p=>p.value));if(hi===lo)hi=lo+1;
 const pad=(hi-lo)*.08;hi+=pad;if(lo<0)lo-=pad;
 const x=i=>L+(rows.length===1?pw/2:i*pw/(rows.length-1));const y=v=>T+(hi-v)/(hi-lo)*ph;
 let svg=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly ${esc(basisLabel())} in pounds for ${esc(scope().label)}"><title>Monthly prescribing cost</title><desc>Monthly values are also available in the table below this chart.</desc>`;
 for(let t=0;t<=4;t++){let v=lo+(hi-lo)*t/4;svg+=`<line class="gridline" x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L-12}" y="${y(v)+4}" text-anchor="end">${esc(shortMoney(v))}</text>`;}
 const labelStep=Math.max(1,Math.ceil(rows.length/7));points.forEach(p=>{if(p.i%labelStep===0||p.i===rows.length-1)svg+=`<text x="${x(p.i)}" y="${H-15}" text-anchor="middle">${esc(String(p.month).slice(0,7))}</text>`;});
 let segment=[];function emitSegment(){if(segment.length){svg+=`<polyline points="${segment.join(' ')}" fill="none" stroke="#007f81" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>`;segment=[];}}
 points.forEach(p=>{if(p.value===null)emitSegment();else segment.push(`${x(p.i)},${y(p.value)}`);});emitSegment();
 valid.forEach(p=>{svg+=`<circle cx="${x(p.i)}" cy="${y(p.value)}" r="4" fill="#fff" stroke="#007f81" stroke-width="2" tabindex="0"><title>${esc(p.month)}: ${esc(money(p.value))}</title></circle>`;});
 svg+='</svg>';$('monthly-chart').innerHTML=svg;
}
function drawWaterfall(){
 const s=summary(),base=number(s.base_cost),current=number(s.current_cost);
 if(base===null||current===null){$('waterfall-chart').innerHTML='<p class="empty">A complete cost bridge is unavailable.</p>';return;}
 const bars=[{label:['Base','cost'],start:0,end:base,total:true,value:base}];let running=base;
 const labels={volume:['Item','volume'],mix:['Product','mix'],quantity:['Quantity','per item'],unit_cost:['Effective','unit cost'],entered:['Cohort','entry'],exited:['Cohort','exit'],unallocated:['Unallocated','adjustments']};
 for(const k of componentKeys){const value=componentValue(k);if(value===null)continue;bars.push({label:labels[k],start:running,end:running+value,total:false,value});running+=value;}
 bars.push({label:['Current','cost'],start:0,end:current,total:true,value:current});
 const W=1140,H=365,L=86,R=20,T=41,B=65,pw=W-L-R,ph=H-T-B;
 let lo=Math.min(0,...bars.flatMap(b=>[b.start,b.end])),hi=Math.max(0,...bars.flatMap(b=>[b.start,b.end]));if(lo===hi)hi=lo+1;
 const pad=(hi-lo)*.13;hi+=pad;if(lo<0)lo-=pad;
 const y=v=>T+(hi-v)/(hi-lo)*ph,step=pw/bars.length,bw=Math.min(67,step*.65);
 let svg=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Cost bridge from ${esc(money(base))} to ${esc(money(current))}"><title>Cost-driver accounting bridge</title><desc>The component table below provides every value and interpretation.</desc>`;
 for(let t=0;t<=4;t++){let v=lo+(hi-lo)*t/4;svg+=`<line class="gridline" x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L-12}" y="${y(v)+4}" text-anchor="end">${esc(shortMoney(v))}</text>`;}
 bars.forEach((b,i)=>{const cx=L+step*(i+.5),top=Math.min(y(b.start),y(b.end)),height=Math.abs(y(b.start)-y(b.end)),color=b.total?'#173c56':(b.value>=0?'#bd6c23':'#007f81');
  svg+=`<rect x="${cx-bw/2}" y="${top}" width="${bw}" height="${Math.max(.9,height)}" fill="${color}" rx="2" tabindex="0"><title>${esc(b.label.join(' '))}: ${esc(b.total?money(b.value):signedMoney(b.value))}</title></rect>`;
  if(i<bars.length-2)svg+=`<line x1="${cx+bw/2}" x2="${cx+step-bw/2}" y1="${y(b.end)}" y2="${y(b.end)}" stroke="#9fb0bb" stroke-dasharray="3 3"/>`;
  svg+=`<text x="${cx}" y="${top-9}" text-anchor="middle" style="fill:#142b40;font-weight:600">${esc(b.total?shortMoney(b.value):(b.value>0?'+':'')+shortMoney(b.value))}</text>`;
  b.label.forEach((line,j)=>{svg+=`<text x="${cx}" y="${H-B+25+j*15}" text-anchor="middle">${esc(line)}</text>`;});
 });svg+='</svg>';$('waterfall-chart').innerHTML=svg;
}
function drawDrivers(){
 $('driver-values').innerHTML=componentKeys.map(k=>`<tr><td>${esc(descriptions[k][0])}</td><td class="num ${changeClass(componentValue(k))}">${signedMoney(componentValue(k))}</td><td>${esc(descriptions[k][1])}</td></tr>`).join('');
 const values=componentKeys.map(componentValue),sum=values.every(v=>v!==null)?values.reduce((a,b)=>a+b,0):null,delta=number(summary().delta),res=sum===null||delta===null?null:delta-sum;
 $('driver-total').innerHTML=`<tr><td>Allocated change</td><td class="num">${signedMoney(sum)}</td><td>Sum of the displayed components.</td></tr><tr><td>Reconciliation residual</td><td class="num">${money(res)}</td><td>Observed change less allocated change, before display rounding.</td></tr>`;
 drawWaterfall();
}
function detailRow(r,withItems=true){const a=number(r['base_'+state.basis]),b=number(r['current_'+state.basis]),d=a===null||b===null?null:b-a;return `<tr><td class="name">${esc(r.name||r.code)}<small>${esc(r.code)}${r.chemical?' · '+esc(r.chemical):''}</small></td>${withItems?`<td class="num">${integer(r.base_items)}</td><td class="num">${integer(r.current_items)}</td>`:''}<td class="num">${money(a)}</td><td class="num">${money(b)}</td><td class="num ${changeClass(d)}">${signedMoney(d)}</td></tr>`;}
function drawDetails(){
 const products=rowsFor('products'),practices=rowsFor('practices');
 $('product-values').innerHTML=products.length?products.map(r=>detailRow(r)).join(''):'<tr><td colspan="6" class="empty">No presentations match this search.</td></tr>';
 $('practice-values').innerHTML=practices.length?practices.map(r=>detailRow(r)).join(''):'<tr><td colspan="6" class="empty">No practices match this search.</td></tr>';
 $('product-count').textContent=`${products.length} of ${(scope().products||[]).length} presentations shown. Search affects this table only.`;
 $('practice-count').textContent=`${practices.length} of ${(scope().practices||[]).length} practices shown. Search affects this table only.`;
 const top=(scope().products||[]).slice().sort((a,b)=>Math.abs((number(b['current_'+state.basis])||0)-(number(b['base_'+state.basis])||0))-Math.abs((number(a['current_'+state.basis])||0)-(number(a['base_'+state.basis])||0))).slice(0,8);
 $('top-products').innerHTML=top.length?top.map(r=>detailRow(r,false)).join(''):'<tr><td colspan="4" class="empty">No product comparisons available.</td></tr>';
}
function drawQuality(){
 const qs=DATA.quality||[],passed=qs.filter(q=>q.passed===true).length,failed=qs.filter(q=>q.passed===false).length;
 $('quality-summary').innerHTML=`<strong>${passed} / ${qs.length}</strong><span>checks passed${failed?` · ${failed} require attention`:''}</span>`;
 $('quality-values').innerHTML=qs.length?qs.map(q=>`<tr><td>${esc(q.check)}</td><td class="check-result ${q.passed===false?'check-fail':''}">${q.passed===true?'Passed':q.passed===false?'Review':'Not assessed'}</td><td>${esc(typeof q.detail==='object'?JSON.stringify(q.detail):q.detail)}</td></tr>`).join(''):'<tr><td colspan="3" class="empty">Validation results were not supplied.</td></tr>';
 $('report-notes').innerHTML=(DATA.notes||[]).map(n=>`<li>${esc(n)}</li>`).join('');
}
function render(){
 const s=summary(),a=number(s.base_cost),b=number(s.current_cost),d=number(s.delta);
 $('base-cost').textContent=shortMoney(a);$('current-cost').textContent=shortMoney(b);$('delta-cost').textContent=d===null?'Unavailable':(d>0?'+':'')+shortMoney(d);
 $('base-caption').textContent=money(a);$('current-caption').textContent=money(b);$('delta-caption').textContent=d===null?'Incomplete comparison':signedMoney(d)+' · '+(d>0?'increase':d<0?'decrease':'no net change');
 $('delta-pct').textContent=a===null||a===0||d===null?'n.a.':pct(d/a);
 $('basis-note').textContent=state.basis==='nic'?'NIC measures the basic ingredient cost. Cost per unit is compared within the same medicine presentation.':'Adjusted actual cost includes source discounts and other adjustments. Effective unit-cost effects are not pure price effects.';
 document.querySelectorAll('[data-basis-tag]').forEach(e=>e.textContent=basisLabel());
 const incomplete=s.base_cost_complete===false||s.current_cost_complete===false;
 $('completeness-note').style.display=incomplete?'block':'none';$('completeness-note').textContent='Some cost values are unavailable. Displayed amounts cover finite observed values only; do not interpret them as complete cohort totals.';
 const four=['volume','mix','quantity','unit_cost'].map(k=>({key:k,value:componentValue(k)})).filter(x=>x.value!==null).sort((x,y)=>Math.abs(y.value)-Math.abs(x.value));
 $('main-insight').textContent=four.length?`${descriptions[four[0].key][0]} is the largest of the four common-cohort drivers (${signedMoney(four[0].value)}).`:'The four-factor explanation is unavailable for this selection.';
 const ps=scope().products||[],pr=scope().practices||[],ms=scope().monthly||[];
 $('scope-facts').innerHTML=`<div class="fact"><span>Selected scope</span><strong>${esc(scope().label)}</strong></div><div class="fact"><span>Monthly observations</span><strong>${ms.length}</strong></div><div class="fact"><span>Presentations in comparison</span><strong>${ps.length}</strong></div><div class="fact"><span>Practices in comparison</span><strong>${pr.length}</strong></div>`;
 drawMonthly();drawDrivers();drawDetails();
}
function csvCell(value){if(value===null||value===undefined)return '';let s=String(value);if(typeof value==='string'&&/^[=+\-@\t\r]/.test(s))s="'"+s;return /[",\n\r]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;}
function downloadCSV(name,rows){const csv=rows.map(row=>row.map(csvCell).join(',')).join('\r\n');const blob=new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8;'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);}
function exportDetail(kind,filtered=true){const rows=filtered?rowsFor(kind):(scope()[kind]||[]);downloadCSV(`prescribing_${kind}_${scope().id}_${state.basis}.csv`,[['Code','Name','Chemical','Base items','Current items','Base cost GBP','Current cost GBP','Cost change GBP','Cost basis','Scope','Base period','Current period'],...rows.map(r=>{const a=number(r['base_'+state.basis]),b=number(r['current_'+state.basis]);return[r.code,r.name,r.chemical||'',r.base_items,r.current_items,a,b,a===null||b===null?null:b-a,basisLabel(),scope().label,periodText(DATA.meta.base_period),periodText(DATA.meta.current_period)];})]);}
function initialize(){
 if(!Array.isArray(DATA.scopes)||!DATA.scopes.length){document.querySelector('main').innerHTML='<p class="empty">No analytical scopes were supplied. Rebuild the report after completing the analysis.</p>';return;}
 const m=DATA.meta||{};$('author').textContent=m.author||'';$('geography').textContent=m.icb||'Regional prescribing analysis';
 $('period-label').textContent=periodText(m.base_period)+' → '+periodText(m.current_period);
 $('snapshot-label').textContent=m.extracted_at?'Data retrieved '+String(m.extracted_at).slice(0,10):'Data retrieval date not supplied';
 $('scope-select').innerHTML=DATA.scopes.map((s,i)=>`<option value="${i}">${esc(s.label)}</option>`).join('');
 $('scope-select').value=String(state.scope);$('basis-select').value=state.basis;
 const source=String(m.source_url||'');if(/^https?:\/\//.test(source))$('source-line').innerHTML=`Source: <a href="${esc(source)}" target="_blank" rel="noopener noreferrer">NHSBSA prescribing data</a> · Built for reproducible budget investigation.`;else $('source-line').textContent='Source: NHSBSA prescribing data. See project source documentation.';
 $('scope-select').addEventListener('change',e=>{state.scope=Number(e.target.value);render();});$('basis-select').addEventListener('change',e=>{state.basis=e.target.value;render();});
 $('product-search').addEventListener('input',e=>{state.productQuery=e.target.value;drawDetails();});$('practice-search').addEventListener('input',e=>{state.practiceQuery=e.target.value;drawDetails();});
 const tabs=[...document.querySelectorAll('[data-tab]')];function activate(tab){tabs.forEach(b=>{const active=b===tab;b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1;$(b.dataset.tab).hidden=!active;});}
 tabs.forEach((b,i)=>{b.tabIndex=i===0?0:-1;b.addEventListener('click',()=>activate(b));b.addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();const next=tabs[(i+(e.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length];activate(next);next.focus();}});});
 $('export-products').addEventListener('click',()=>exportDetail('products'));$('export-top-products').addEventListener('click',()=>exportDetail('products',false));$('export-practices').addEventListener('click',()=>exportDetail('practices'));
 $('export-drivers').addEventListener('click',()=>downloadCSV(`prescribing_drivers_${scope().id}_${state.basis}.csv`,[['Component','Contribution GBP','Definition','Cost basis','Scope','Base period','Current period'],...componentKeys.map(k=>[descriptions[k][0],componentValue(k),descriptions[k][1],basisLabel(),scope().label,periodText(DATA.meta.base_period),periodText(DATA.meta.current_period)])]));
 drawQuality();render();
}
initialize();
</script>
</body>
</html>
'''


def build_dashboard(project_dir: str | Path) -> Path:
    """Render the reviewed analytical JSON into a standalone HTML document."""
    project_dir = Path(project_dir).resolve()
    source = project_dir / "reports" / "report_data.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data.get("scopes"), list) or not data["scopes"]:
        raise ValueError("report_data.json must contain at least one analytical scope")
    for scope in data["scopes"]:
        for basis in ("nic", "actual_cost"):
            if basis not in scope.get("summary", {}):
                raise ValueError(f"Scope {scope.get('id')!r} lacks {basis!r} summary")
    title = html.escape(str(data.get("meta", {}).get("title", "Prescribing budget analysis")))
    # JSON lives in an inert script tag; escape HTML delimiters so source labels
    # cannot terminate that tag, even when a medicine name contains HTML text.
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    payload = payload.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    document = TEMPLATE.replace("__TITLE__", title).replace("__DATA__", payload)
    output = project_dir / "reports" / "dashboard.html"
    output.write_text(document, encoding="utf-8")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(build_dashboard(args.project_dir))


if __name__ == "__main__":
    main()

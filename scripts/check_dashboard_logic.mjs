/** Network-free event/calculation checks in a minimal DOM harness, not a browser render. */
import fs from 'node:fs/promises';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..');
const html=await fs.readFile(path.join(root,'reports/dashboard.html'),'utf8');
const data=JSON.parse(html.match(/<script id="report-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const js=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].at(-1)[1];
class Element{
 constructor(id){this.id=id;this.textContent='';this.innerHTML='';this.style={};this.dataset={};this.events={};this.attributes={};this.hidden=false;}
 addEventListener(name,fn){this.events[name]=fn;}
 setAttribute(k,v){this.attributes[k]=v;}
 focus(){}
 click(){if(this.events.click)this.events.click({target:this});}
 emit(name,value){this.value=value;this.events[name]({target:this});}
}
const nodes=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element(m[1])]));
nodes.get('report-data').textContent=JSON.stringify(data);
const tabs=['overview','drivers','detail','quality'].map(k=>{const e=nodes.get('tab-'+k);e.dataset.tab=k;return e;});
let lastBlob;
const context=vm.createContext({console,Intl,Number,String,Array,Math,JSON,Blob,
 setTimeout:()=>0,URL:{createObjectURL:b=>{lastBlob=b;return 'in-memory-export';},revokeObjectURL:()=>{}},
 document:{getElementById:id=>{assert.ok(nodes.has(id),`Unknown element ${id}`);return nodes.get(id);},
 querySelectorAll:s=>s==='[data-tab]'?tabs:[new Element('basis1'),new Element('basis2')],
 querySelector:()=>new Element('main'),createElement:()=>new Element('download')}});
vm.runInContext(js,context,{timeout:5000});
const money=t=>Number(t.replace(/[^0-9.−-]/g,'').replace('−','-'));
assert.equal(nodes.get('basis-select').value,'actual_cost');
assert.ok(Math.abs(money(nodes.get('current-caption').textContent)-data.scopes[0].summary.actual_cost.current_cost)<1,'Default dashboard must match the adjusted-actual-cost headline');
assert.equal(vm.runInContext('signedMoney(0.17391)',context),'+£0.17');
assert.equal(vm.runInContext('signedMoney(-0.000000001)',context),'£0.00');
assert.equal(vm.runInContext('money(null)',context),'Unavailable');
assert.ok(html.includes('[role=tabpanel][hidden]{display:block!important}'),'Print CSS must expose inactive report views');
const periods=vm.runInContext('[periodText(DATA.meta.base_period),periodText(DATA.meta.current_period)]',context);
async function checkExportPeriods(){const csv=await lastBlob.text();assert.ok(csv.includes('Base period,Current period'));for(const period of periods)assert.ok(csv.includes(period));return csv;}
let comparisons=0;
for(let i=0;i<data.scopes.length;i++){
 nodes.get('scope-select').emit('change',String(i));
 for(const basis of ['nic','actual_cost']){
  nodes.get('basis-select').emit('change',basis);
  assert.ok(Math.abs(money(nodes.get('current-caption').textContent)-data.scopes[i].summary[basis].current_cost)<1);
  assert.ok(Math.abs(money(nodes.get('base-caption').textContent)-data.scopes[i].summary[basis].base_cost)<1);
  assert.ok(!/NaN|Infinity/.test(nodes.get('monthly-chart').innerHTML+nodes.get('waterfall-chart').innerHTML));
  comparisons++;
 }
}
nodes.get('scope-select').emit('change','0');
nodes.get('product-search').emit('input',data.scopes[0].products[0].code);
assert.equal((nodes.get('product-values').innerHTML.match(/<tr>/g)||[]).length,1);
nodes.get('export-products').click();
const productsCSV=await checkExportPeriods();
assert.ok(productsCSV.includes(data.scopes[0].products[0].name));
assert.ok(productsCSV.includes(String(data.scopes[0].products[0].current_actual_cost)),'CSV must retain the unrounded analytical cost');
nodes.get('practice-search').emit('input',data.scopes[0].practices[0].code);
assert.equal((nodes.get('practice-values').innerHTML.match(/<tr>/g)||[]).length,1);
nodes.get('export-practices').click();await checkExportPeriods();
nodes.get('export-drivers').click();await checkExportPeriods();
nodes.get('export-top-products').click();await checkExportPeriods();
for(const tab of tabs){tab.click();assert.equal(nodes.get(tab.dataset.tab).hidden,false);}
assert.equal((nodes.get('quality-values').innerHTML.match(/<tr>/g)||[]).length,data.quality.length);
const result={engine:'Node.js VM with minimal in-memory DOM; no network/browser',
 default_cost_basis:'actual_cost',
 scope_cost_comparisons:comparisons,svg_coordinates_finite:true,search_and_csv_logic:true,
 csv_period_labels:true,csv_unrounded_costs:true,currency_precision_and_zero:true,
 print_hidden_views_selector:true,
 tab_selection:true,quality_rows:data.quality.length,
 browser_layout_review:'Not performed; calculation/event checks do not verify browser layout.',
 responsive_layout:'CSS inspected; geometry not tested in a browser.'};
await fs.writeFile(path.join(root,'reports/dashboard_validation.json'),JSON.stringify(result,null,2)+'\n');
console.log(result);

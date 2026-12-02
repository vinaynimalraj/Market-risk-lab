/* Optional Node.js smoke checks for generated dashboard logic.
   This uses a small DOM stub, not a real browser or a layout test.
   Run: node test_dashboard.cjs
   Optional live API check: node test_dashboard.cjs http://127.0.0.1:8765
*/
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');

function harness(html,override,baseUrl){
 const dataMatch=html.match(/<script id="report-data" type="application\/json">([\s\S]*?)<\/script>/);
 const script=html.match(/<script>\s*('use strict';[\s\S]*?)<\/script>/)[1];
 const report=override||JSON.parse(dataMatch[1]);
 const elements=new Map(),downloads=[],blobs=new Map();
 function element(id){if(!elements.has(id))elements.set(id,{id,innerHTML:'',textContent:'',value:'',files:[],hidden:false,
   addEventListener(name,fn){this[name]=fn},remove(){this.removed=true},
   click(){if(this.download)downloads.push({name:this.download,blob:blobs.get(this.href)})}});return elements.get(id)}
 element('report-data').textContent=JSON.stringify(report);
 element('model').value='Historical';element('range').value='252';
 const document={getElementById:element,createElement:()=>element('download-'+downloads.length)};
 const request=baseUrl?((address,options)=>fetch(new URL(address,baseUrl),options)):fetch;
 const context={document,console,Blob,setTimeout:()=>0,URL:{createObjectURL(blob){const url='blob:'+blobs.size;blobs.set(url,blob);return url},revokeObjectURL(){}},fetch:request};
 vm.runInNewContext(script,context,{timeout:5000});
 return {element,downloads,report};
}

(async()=>{
 const html=fs.readFileSync(path.join(__dirname,'example_output','risk_report.html'),'utf8');
 const h=harness(html);
 assert(h.element('kpis').innerHTML.includes('Historical'));
 assert(h.element('losschart').innerHTML.includes('<svg'));
 assert(h.element('configure').removed);
 assert.equal(h.element('sourcebadge').textContent,'SIMULATED DATA');
 assert(h.element('researchperiods').innerHTML.includes('Development'));
 assert(h.element('researchvalidation').innerHTML.includes('EWMA Gaussian'));
 assert(h.element('researchselected').textContent.includes(h.report.research.selected.model));
 assert(h.element('researchholdout').innerHTML.includes(h.report.research.selected.model));
 assert(h.element('researchwarnings').innerHTML.includes('expected breaches'));
 console.log('PASS: chronological research renders validation, selection and holdout');
 console.log('PASS: portable report renders model metrics and chart with no live form');
 h.element('model').value='EWMA Gaussian';h.element('model').change();
 assert(h.element('kpis').innerHTML.includes('EWMA Gaussian'));
 assert(h.element('kpis').innerHTML.includes(Math.round(h.report.current_models[2].var_amount).toLocaleString('en-GB')));
 console.log('PASS: model selector updates the risk metrics');
 h.element('range').value='100';h.element('range').change();
 assert(h.element('chartcaption').textContent.includes('100 displayed observations'));
 console.log('PASS: chart range selector changes the displayed sample');
 h.element('csvdownload').onclick();
 const csv=await h.downloads.at(-1).blob.text();
 assert.equal(csv.split('\r\n').length,h.report.backtest.length+1);
 h.element('jsondownload').onclick();
 const exported=JSON.parse(await h.downloads.at(-1).blob.text());
 assert.equal(exported.metadata.nav,h.report.metadata.nav);
 console.log('PASS: CSV and JSON download contents reconcile to the report');
 const malicious=structuredClone(h.report);malicious.contributions[0].asset='<img src=x onerror=alert(1)>';
 const m=harness(html,malicious);
 assert(!m.element('contributiontable').innerHTML.includes('<img'));
 assert(m.element('contributiontable').innerHTML.includes('&lt;img'));
 console.log('PASS: asset labels are escaped before HTML rendering');
 if(process.argv[2]){
   const url=process.argv[2];
   const liveHtml=await (await fetch(url)).text();
   const t=harness(liveHtml,undefined,url);
   for(const [id,value]of Object.entries({nav:'2000000',currency:'GBP',confidence:'.95',window:'252',decay:'.94',limitvar:'3',limites:'4',limitstress:'15',limitgross:'2',limitposition:'60'}))t.element(id).value=value;
   await t.element('analysisform').onsubmit({preventDefault(){}});
   assert.equal(t.element('formstatus').textContent,'Review updated.');
   assert(t.element('subtitle').textContent.includes('2,000,000'));
   assert(t.element('subtitle').textContent.includes('95.0%'));
   console.log('PASS: live dashboard submission updates NAV and confidence through the Python API');
 }
 console.log('Dashboard logic checks passed. Real-browser rendering and file-save interaction are not covered.');
})().catch(error=>{console.error(error);process.exit(1)});

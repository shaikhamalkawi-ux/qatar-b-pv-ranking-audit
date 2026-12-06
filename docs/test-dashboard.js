'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');const {Q,parseToy,toyAudit,prepareReal,gainAudit}=require('./app-engine');const {frontier,toyDetails,realDetails}=require('./dashboard-analysis');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8'),d=JSON.parse(html.match(/<script type="application\/json" id="real-data">(.*?)<\/script>/s)[1]);for(const p of ['dashboard-analysis.js','dashboard-ui.js','dashboard.css','app-engine.js'])assert(html.includes(fs.readFileSync(path.join(__dirname,p),'utf8')));
const s=`day,yA,yB,v1A,v1B,v2A,v2B
D1,100,90,102,100,94,100
D2,100,91,104,100,94,100
D3,90,100,106,100,98,100
D4,91,100,106,100,98,100
D5,100,90,98,100,94,100
D6,100,90,102,100,94,100`;
let a=toyDetails(s,2,2,5);assert.deepEqual(a.frontier.map(x=>x.lower),[3,4,5,5,5,5]);assert.equal(a.minChangesCertified,2);assert.equal(a.minChangesPossible,2);assert.equal(a.daily.filter(x=>x.pass).length,5);assert.equal(a.metrics[0].strictAccepted,3);
assert.equal(a.metrics[1].strictAccepted,2);assert.equal(a.metrics[0].mae,'6.666667');
assert.equal(a.metrics[1].mae,'6.500000');assert.equal(a.metrics[1].meanRegret,'6.500000');assert.equal(a.metrics[0].meanRegret,'4.833333');
let checked=0,seed=1729;const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
for(let j=0;j<80;j++){let N=1+rand(9),tol=[0,2,10,25][rand(4)];let text=Array.from({length:N},(_,i)=>['D'+(i+1),1+rand(20),1+rand(20),rand(12),rand(12),rand(12),rand(12)].join(',')).join('\n');const rows=parseToy(text),f=frontier(rows,tol);for(let k=0;k<N;k++){const t=toyAudit(rows,tol,k,N);assert.equal(f[k].lower,t.L.best);assert.equal(f[k].upper,t.U.best);assert(f[k].lower<=f[k].upper);if(k){assert(f[k].lower>=f[k-1].lower);assert(f[k].upper>=f[k-1].upper);}checked++;}assert.equal(f.at(-1).lower,toyAudit(rows,tol,0,N).L.daily);assert.equal(f.at(-1).upper,toyAudit(rows,tol,0,N).U.daily);}
const tie=toyDetails('D1,100,90,100,100,100,100',2,0,1);assert.equal(tie.verdict,'HOLD');assert.equal(tie.daily[0].regretExact,null);assert.equal(tie.metrics[0].meanRegret,null);
const p=prepareReal(d);let profiles=0,cells=0;for(const b of ['0','0.0001',p.b1,'0.0015',p.b2,'0.0016','.005','.01','.02','.05'])for(const k of [0,2,4,5]){const v=realDetails(p,b,k),base=gainAudit(p,b,k);assert.equal(v.best.min,base.best.min);assert.equal(v.daily,base.daily);assert.equal(v.dateLedger.length,111);assert.equal(v.always+v.sometimes+v.never,111);assert(v.always<=v.best.min);assert.equal(v.profile.length,v.cells);assert(v.profile.every(x=>x.witness<=x.dailyWeak));assert.equal(Math.max(...v.profile.map(x=>x.witness)),v.best.max);profiles++;cells+=v.cells;}
assert.throws(()=>toyDetails('D1,0,90,100,100,100,100',2,0,1));assert.throws(()=>realDetails(p,'1',0));
console.log(`PASS: ${checked} additional exact frontier comparisons; ${profiles} gain boxes/budgets; ${cells} exact cell rows; diagnostics, tie and validation checks`);

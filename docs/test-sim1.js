'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {auditSim1}=require('./dashboard-sim1');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const data=JSON.parse(html.match(/<script type="application\/json" id="sim1-data">(.*?)<\/script>/s)[1]);
assert(html.includes(fs.readFileSync(path.join(__dirname,'dashboard-sim1.js'),'utf8')));
assert.equal(data.scenarios.length,28);let attained=0,days=0;
for(const s of data.scenarios){const a=auditSim1(data,s.case);days+=a.detail.length;attained+=Number(a.verdict==='ATTAINED');assert.equal(a.metrics.length,6);assert.equal(a.labelCount,Number(s.daily_strict_lower));}
assert.equal(days,1344);assert.equal(attained,10);
for(const [id,n,p,f] of [['H0S0_b0_s+0+0',48,48,0],['H1S0_b0_s+0+0',38,38,0],['H0S1_b0_s+0+0',44,44,0],['H1S1_b0_s+0+0',34,34,0],['H0S0_b0.005_s-1+1',48,48,28],['H0S0_b0.02_s-1+1',20,48,28]]){let a=auditSim1(data,id);assert.equal(a.labelCount,n);assert.equal(a.physicalCount,p);assert.equal(a.flips,f);}
assert.equal(Object.values(data.curves).reduce((n,a)=>n+a.length,0),2715);
const bad=JSON.parse(JSON.stringify(data));bad.daily['H0S0_b0_s+0+0'][0][10]='0';assert.throws(()=>auditSim1(bad,'H0S0_b0_s+0+0'));
assert.throws(()=>auditSim1(data,'invalid'));
console.log('PASS: 28 frozen scenarios, 1344 daily rows, 6720 exact signs, 10 attained / 18 excluded; 2715 archived curve points; corruption guard');

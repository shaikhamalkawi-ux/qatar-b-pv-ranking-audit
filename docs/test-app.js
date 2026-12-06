'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {Q,parseToy,toyAudit,prepareReal,gainAudit}=require('./app-engine');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const realData=JSON.parse(html.match(/<script type="application\/json" id="real-data">(.*?)<\/script>/s)[1]);
assert(html.includes(fs.readFileSync(path.join(__dirname,'app-engine.js'),'utf8')));
const rows=parseToy(`day,yA,yB,v1A,v1B,v2A,v2B
D1,100,90,102,100,94,100
D2,100,91,104,100,94,100
D3,90,100,106,100,98,100
D4,91,100,106,100,98,100
D5,100,90,98,100,94,100
D6,100,90,102,100,94,100`);
for(let k=0;k<=2;k++){const a=toyAudit(rows,2,k,5);assert.equal(a.L.best,3+k);assert.equal(a.U.best,3+k);assert.equal(a.L.daily,5);assert.equal(a.verdict,k===2?'ATTAINED':'EXCLUDED');}
const tie=toyAudit(parseToy('D1,100,90,100,100,100,100'),2,0,1);assert.equal(tie.verdict,'HOLD');assert.equal(tie.L.best,0);assert.equal(tie.U.best,1);
const p=prepareReal(realData);assert.equal(p.rows.length,111);
for(const [b,exact,daily,best,cells] of [['0',4,109,109,1],[p.b1,4,109,109,41],['.0015',5,109,109,43],[p.b2,5,109,109,47],['.0016',null,108,108,53],['.01',null,104,104,203],['.02',null,78,67,323]]){const a=gainAudit(p,b,5);assert.equal(a.exact,exact);assert.equal(a.daily,daily);assert.equal(a.best.min,best);assert.equal(a.cells,cells);}
assert.equal(gainAudit(p,p.b1,3).verdict,'EXCLUDED');assert.equal(gainAudit(p,p.b1,4).verdict,'ATTAINED');assert.equal(gainAudit(p,p.b2,4).verdict,'EXCLUDED');assert.equal(gainAudit(p,p.b2,5).verdict,'ATTAINED');
console.log('PASS: synthetic bounds, tie HOLD, exact gain transitions, and archived witness counts');

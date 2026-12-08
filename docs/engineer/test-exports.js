'use strict';
const E=require('./engineer-core'),fs=require('fs'),path=require('path');const out=process.argv[2]||'/tmp/qatar_b_engineer_exports';fs.mkdirSync(out,{recursive:true});
const toy=fs.readFileSync(__dirname+'/example.csv','utf8'),geo=fs.readFileSync(__dirname+'/Georgia_frozen_nominal.csv','utf8');
const cases=[['retain',toy,'50',0],['budget0',toy,'80',0],['budget1',toy,'80',1],['correction',toy,'80',2],['family',toy,'100',2],['tie','date,candidate,observed,v1,v2\n2026-01-01,A,100,100,100\n2026-01-01,B,90,100,100\n','100',0],['georgia',geo,'95',0],['georgia98',geo,'98',0]];
for(let [label,inputCSV,target,budget] of cases){let results=E.audit(E.parse(inputCSV),'2',target,budget);fs.writeFileSync(path.join(out,label+'.json'),JSON.stringify({source:label,inputCSV,evidenceReadiness:{matchedSupport:true,comparableBasis:true,frozenScores:true,selfDeclared:true},results},null,2)+'\n')}
console.log('Exported '+cases.length+' cases to '+out);

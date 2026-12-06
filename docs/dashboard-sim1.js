'use strict';
// Read-only replay of the frozen SIM1 synthetic electrical experiment; no circuit solver.
const SimQ=typeof module!=='undefined'?require('./app-engine').Q:Q;
function auditSim1(data,caseId){
 const s=data.scenarios.find(x=>x.case===caseId),rows=data.daily[caseId];
 const ref=data.daily['H0S0_b0_s+0+0'];
 if(!s||!rows||rows.length!==48||ref?.length!==48)throw Error('Unknown or incomplete archived scenario');
 const threshold=SimQ.from('0.98'),asQ=SimQ.from;
 let labelCount=0,physicalCount=0,flips=0,physicalChanges=0,labelChanges=0,minMargin=null;
 const detail=rows.map((r,i)=>{
  if(Number(r[0])!==i+1)throw Error('Unexpected evaluation order');
  const scores=r.slice(1,5).map(asQ),signs=r.slice(10,15).map(x=>asQ(x).sign());
  if(!signs[0]||!signs.every(x=>x===signs[0]))throw Error('Frozen hull sign invariant failed');
  for(const v of r.slice(10,15)){let a=asQ(v);if(a.sign()<0)a=asQ(0).sub(a);if(minMargin===null||a.cmp(minMargin)<0)minMargin=a;}
  const choice=signs[0]>0?0:1,lp= scores[2].cmp(scores[3])>=0?0:1,pp=scores[0].cmp(scores[1])>=0?0:1;
  const accept=(a,b)=>a.cmp(b.mul(threshold))>=0;
  const l=accept(scores[2+choice],scores[2+lp]),p=accept(scores[choice],scores[pp]);
  if(lp!==Number(r[6])||pp!==Number(r[5])||Number(l)!==Number(r[7])||Number(l)!==Number(r[8])||Number(p)!==Number(r[9]))throw Error('Archived ledger mismatch');
  labelCount+=Number(l);physicalCount+=Number(p);flips+=Number(lp!==pp);physicalChanges+=Number(pp!==Number(ref[i][5]));labelChanges+=Number(lp!==Number(ref[i][5]));
  return {day:i+1,physicalA:r[1],physicalB:r[2],labelA:r[3],labelB:r[4],physicalLeader:pp===0?'A':'B',labelLeader:lp===0?'A':'B',chosen:choice===0?'A':'B',physicalPass:p,labelPass:l,margins:r.slice(10,15)};
 });
 const equal={B_accepted_label:labelCount,B_accepted_physical:physicalCount,daily_strict_lower:labelCount,daily_weak_upper:labelCount,common_vertex_lower:labelCount,common_daily_upper:labelCount,pair_common_strict:labelCount,pair_common_weak:labelCount,pair_4change_strict:labelCount,pair_4change_weak:labelCount,physical_leader_changes_vs_control:physicalChanges,label_leader_flips_vs_physical:flips,label_leader_changes_vs_control:labelChanges};
 for(const [k,v] of Object.entries(equal))if(Number(s[k])!==v)throw Error('Archived summary mismatch: '+k);
 const verdict=labelCount>=Number(s.target)?'ATTAINED':'EXCLUDED';if(verdict!==s.full_hull_verdict)throw Error('Archived verdict mismatch');
 return {caseId,N:48,target:Number(s.target),labelCount,physicalCount,flips,physicalChanges,labelChanges,verdict,minMargin:minMargin.key(),detail,metrics:data.metrics[caseId]};
}
if(typeof module!=='undefined')module.exports={auditSim1};

// Browser-only presentation and exports. All values originate in the embedded frozen ledger.
if(typeof document!=='undefined'){
 const simData=JSON.parse(document.getElementById('sim1-data').textContent);
 const simPhys={H0S0:'Normal',H1S0:'Heating only',H0S1:'Shading only',H1S1:'Heating + shading'};
 const gainText=s=>Number(s.gain_amp)===0?'No gain':`${(100*Number(s.gain_amp)).toFixed(1)}% · A ${Number(s.gain_A_direction)<0?'−':'+'}, B ${Number(s.gain_B_direction)<0?'−':'+'}`;
 function curveSVG(power){
  const W=480,Hh=240,L=53,Rr=14,Tt=12,Bb=42, xmax=180,ymax=power?1300:10;
  const x=v=>L+v/xmax*(W-L-Rr),y=v=>Tt+(ymax-v)/ymax*(Hh-Tt-Bb);
  let g='';for(const v of [0,60,120,180])g+=`<line x1="${x(v)}" x2="${x(v)}" y1="${Tt}" y2="${Hh-Bb}" stroke="#e0e8ed"/><text x="${x(v)}" y="${Hh-Bb+16}" text-anchor="middle" font-size="10" fill="#536771">${v}</text>`;
  for(const v of [0,ymax/2,ymax])g+=`<line x1="${L}" x2="${W-Rr}" y1="${y(v)}" y2="${y(v)}" stroke="#e0e8ed"/><text x="${L-6}" y="${y(v)+4}" text-anchor="end" font-size="10" fill="#536771">${v}</text>`;
  const colors={STC:'#087b73',heated:'#b36b1d',shaded:'#315e98'};
  const names={STC:'Reference (STC)',heated:'Heated',shaded:'Shaded'};
  const paths=Object.entries(simData.curves).map(([key,points])=>`<polyline stroke="${colors[key]}" stroke-width="2.2" fill="none" points="${points.map(r=>`${x(Number(r[1])).toFixed(2)},${y(Number(r[power?2:0])).toFixed(2)}`).join(' ')}"/>`).join('');
  return `<svg viewBox="0 0 ${W} ${Hh}" role="img" aria-label="Archived synthetic ${power?'power':'current'}-voltage curves">${g}${paths}<text x="${(L+W-Rr)/2}" y="${Hh-4}" text-anchor="middle" font-size="11" fill="#536771">Voltage (V)</text><text x="13" y="${(Tt+Hh-Bb)/2}" text-anchor="middle" font-size="11" fill="#536771" transform="rotate(-90 13 ${(Tt+Hh-Bb)/2})">${power?'Power (W)':'Current (A)'}</text></svg><div class="legend">${Object.keys(colors).map(k=>`<span><i class="dot" style="background:${colors[k]}"></i>${names[k]}</span>`).join('')}</div>`;
 }
 function renderSim1(){try{
  const s=simData.scenarios.find(x=>x.physical_case===$('sim1-physical').value&&x.gain_amp+'|'+x.gain_A_direction===$('sim1-gain').value);
  if(!s)throw Error('Select a valid archived scenario');const a=auditSim1(simData,s.case);
  $('sim1-error').textContent='';
  $('sim1-results').innerHTML=status(a.verdict,a.verdict==='ATTAINED'?'The fixed five-vertex family reaches the archived 39-date requirement.':'Even freely chosen daily convex weights cannot reach the archived 39-date requirement.')+
   `<div class="kpis">${KPI(a.labelCount+'/48','Accepted by perturbed labels')}${KPI(a.physicalCount+'/48','Accepted by modeled power')}${KPI(a.flips,'Label leader changes vs physical')}${KPI(a.physicalChanges,'Physical leader changes vs control')}</div>`+
   `<div class="two"><div class="chartbox"><h3>Exact label capacity</h3>${bars([['Point B',a.labelCount],['Common weights',a.labelCount],['Any schedule',a.labelCount],['Daily weights',a.labelCount]],48)}<p class="sub">Target 39/48; all five vertex margins have the same strict sign on every date. Changing weights cannot change a selected leader in this archived family.</p></div><div class="chartbox"><h3>Accepted decisions by date</h3><p class="sub">Physical modeled power</p>${tiles(a.detail.map(d=>({day:d.day,pass:d.physicalPass})))}<p class="sub">Hypothetical response labels</p>${tiles(a.detail.map(d=>({day:d.day,pass:d.labelPass})))}<div class="legend"><span>Green: accepted</span><span>Rose: outside tolerance</span></div></div></div>`+
   `<details><summary>Model comparison (archived metrics)</summary>${table(['Model','Label MAE (p.u.)','Mean label regret (%)','Label accepted','Physical accepted'],a.metrics.map(m=>[m.model,Number(m.daily_MAE_label_pu).toFixed(6),Number(m.mean_label_regret_percent).toFixed(4),m.accepted_label,m.accepted_physical]))}<p class="sub">A is a comparator outside the five-vertex B correction hull. Metrics are read from the archived simulation; the browser independently rechecks decision counts from the daily ledger.</p></details>`+
   `<details><summary>Inspect all 48 dates and leaders</summary>${table(['Day','Physical A (p.u.)','Physical B (p.u.)','Label A (p.u.)','Label B (p.u.)','Physical leader','Label leader','Hull choice','Physical pass','Label pass'],a.detail.map(d=>[d.day,...[d.physicalA,d.physicalB,d.labelA,d.labelB].map(v=>Number(v).toFixed(6)),d.physicalLeader,d.labelLeader,d.chosen,d.physicalPass?'Yes':'No',d.labelPass?'Yes':'No']))}<p class="sub">Export JSON to retain exact decimal scores and all five rational vertex margins.</p></details>`;
  $('sim1-csv').disabled=false;$('sim1-json').disabled=false;
  $('sim1-csv').onclick=()=>saveFile('sim1_'+a.caseId+'_daily.csv',csv(['day','physical_A_pu','physical_B_pu','label_A_pu','label_B_pu','physical_leader','label_leader','hull_choice','physical_pass','label_pass',...['B','ratio','mean','median','ls'].map(x=>'margin_'+x+'_exact')],a.detail.map(d=>[d.day,d.physicalA,d.physicalB,d.labelA,d.labelB,d.physicalLeader,d.labelLeader,d.chosen,d.physicalPass,d.labelPass,...d.margins])),'text/csv;charset=utf-8');
  $('sim1-json').onclick=()=>saveFile('sim1_'+a.caseId+'_audit.json',JSON.stringify({schema:'qatar-b-sim1-browser-replay-v1',scope:'Frozen synthetic data; not a new circuit simulation or field validation',sourceCommit:simData.sourceCommit,sourceHashes:simData.sourceHashes,scenario:s,results:a},null,2),'application/json');
 }catch(e){$('sim1-results').textContent='';$('sim1-error').textContent=e.message;$('sim1-csv').disabled=true;$('sim1-json').disabled=true;}}
 const gainOptions=simData.scenarios.filter(x=>x.physical_case==='H0S0');
 $('sim1-gain').innerHTML=gainOptions.map(s=>`<option value="${esc(s.gain_amp+'|'+s.gain_A_direction)}">${esc(gainText(s))}</option>`).join('');
 $('sim1-physical').innerHTML=Object.entries(simPhys).map(([k,v])=>`<option value="${k}">${v}</option>`).join('');
 $('sim1-physical').onchange=renderSim1;$('sim1-gain').onchange=renderSim1;
 $('sim1-reset').onclick=()=>{$('sim1-physical').selectedIndex=0;$('sim1-gain').selectedIndex=0;renderSim1();};
 $('sim1-print').onclick=()=>window.print();
 $('sim1-matrix').innerHTML=table(['Physical case',...gainOptions.map(gainText)],Object.entries(simPhys).map(([k,v])=>[v,...simData.scenarios.filter(s=>s.physical_case===k).map(s=>`${s.daily_strict_lower}/48 · ${s.full_hull_verdict}`)]));
 $('sim1-iv').innerHTML=curveSVG(false);$('sim1-pv').innerHTML=curveSVG(true);
 renderSim1();
}

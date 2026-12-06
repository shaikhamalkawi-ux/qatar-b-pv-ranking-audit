'use strict';
// Additional display diagnostics. The R30 exact certificate engine is unchanged.
const Core=typeof module!=='undefined' ? require('./app-engine') : {Q,parseToy,toyAudit,prepareReal,gainAudit};
const R=Core.Q, Z=R.from(0), O=R.from(1), T=R.from(2), H=R.from(100);
const qabs=x=>x.sign()<0?Z.sub(x):x;
function displayQ(x,n=6){const f=10n**BigInt(n),a=x.n<0n?-x.n:x.n,v=(a*f*2n+x.d)/(2n*x.d),digits=v.toString().padStart(n+1,'0');return (x.n<0n&&v!==0n?'-':'')+digits.slice(0,-n)+'.'+digits.slice(-n);}
const qmax=(a,b)=>a.cmp(b)>=0?a:b;
const exactUnique=a=>[...new Map(a.map(v=>[v.key(),v])).values()].sort((a,b)=>a.cmp(b));
const representatives=a=>a.flatMap((v,i)=>i===a.length-1?[v]:[v,v.add(a[i+1]).div(T)]);
const accept=(y,r,e)=>[y[0].mul(r).cmp(y[1].mul(O.sub(e)))>=0,y[1].cmp(y[0].mul(r).mul(O.sub(e)))>=0];
const success=(a,s,weak=false)=>(a[0]&&(weak?s>=0:s>0))||(a[1]&&(weak?s<=0:s<0));
const sumTrue=a=>a.reduce((n,v)=>n+Number(v),0);
function frontier(rows,tol){
 const N=rows.length,e=R.from(tol).div(H);if(e.sign()<0||e.cmp(O)>=0)throw Error('Tolerance must be in [0,100).');
 const masks=rows.map(x=>accept(x.y,O,e));let breaks=[Z,O];for(const r of rows){const d=r.m[1].sub(r.m[0]);if(d.sign()){const v=Z.sub(r.m[0]).div(d);if(v.cmp(Z)>0&&v.cmp(O)<0)breaks.push(v);}}
 const w=representatives(exactUnique(breaks));const signs=w.map(t=>rows.map(r=>r.m[0].mul(O.sub(t)).add(r.m[1].mul(t)).sign()));
 const build=weak=>{const P=signs.map(ss=>ss.reduce((p,s,i)=>(p.push(p.at(-1)+Number(success(masks[i],s,weak))),p),[0]));let U=Array.from({length:N},()=>Array(N+1).fill(0));for(let l=0;l<N;l++)for(let h=l+1;h<=N;h++)for(const p of P)U[l][h]=Math.max(U[l][h],p[h]-p[l]);let dp=Array(N+1).fill(-Infinity);dp[0]=0;let ans=[];for(let k=1;k<=N;k++){const next=Array(N+1).fill(-Infinity);for(let h=k;h<=N;h++)for(let l=k-1;l<h;l++)next[h]=Math.max(next[h],dp[l]+U[l][h]);ans.push(Math.max(next[N],ans.at(-1)??0));dp=next;}return ans;};
 const L=build(false),U=build(true);return L.map((l,k)=>({changes:k,lower:l,upper:U[k]}));
}
function toyDetails(text,tol,budget,target){const rows=Core.parseToy(text);const a=Core.toyAudit(rows,tol,budget,target);const f=frontier(rows,tol);if(f[budget].lower!==a.L.best||f[budget].upper!==a.U.best)throw Error('Internal frontier/witness mismatch');let ls=text.trim().split(/\r?\n/).filter(l=>l.trim());if(ls[0]?.startsWith('day,'))ls.shift();const values=ls.map(l=>l.split(',').slice(1).map(R.from));
 const metrics=[];for(let v=0;v<2;v++){let err=Z,rg=Z,n=0,ties=0,passes=0;for(let i=0;i<rows.length;i++){const y=values[i].slice(0,2),p=values[i].slice(2+2*v,4+2*v);err=err.add(qabs(p[0].sub(y[0]))).add(qabs(p[1].sub(y[1])));const s=p[0].cmp(p[1]);if(!s){ties++;continue;}let r=qmax(...y).sub(y[s>0?0:1]).div(qmax(...y)).mul(H);rg=rg.add(r);n++;if(r.cmp(R.from(tol))<=0)passes++;}metrics.push({model:'V'+(v+1),mae:displayQ(err.div(R.from(2*rows.length))),meanRegret:n?displayQ(rg.div(R.from(n))):null,strictAccepted:passes,ties,decisions:n});}
 const daily=a.daily.map((d,i)=>{const y=rows[i].y;const b=a.L.sched.find(b=>b.l<=i&&i<b.h);const r=d.choice==='Tie'?null:qmax(...y).sub(y[d.choice==='A'?0:1]).div(qmax(...y)).mul(H);return{...d,weight:b.w,regretPercent:r?displayQ(r):null,regretExact:r?.key()??null};});
 const min=f.find(x=>x.lower>=target)?.changes??null,possible=f.find(x=>x.upper>=target)?.changes??null;
 return{...a,frontier:f,minChangesCertified:min,minChangesPossible:possible,metrics,daily};
}
function realDetails(p,b,budget){b=R.from(b);const a=Core.gainAudit(p,b,budget),eps=R.from('.02'),lo=O.sub(b).div(O.add(b)),hi=O.add(b).div(O.sub(b));let cut=[lo,hi,O];for(const x of p.rows){let t=x.y[1].div(x.y[0]);for(const r of [t.mul(O.sub(eps)),t.div(O.sub(eps))])if(r.cmp(lo)>=0&&r.cmp(hi)<=0)cut.push(r);}const reps=representatives(exactUnique(cut));const witness=p.schedules.find(s=>s.changes===a.best.changes);if(!witness)throw Error('Missing witness');let winsByDay=Array(p.rows.length).fill(0);let profile=reps.map(r=>{let masks=p.rows.map(x=>accept(x.y,r,eps));let w=masks.map((m,i)=>success(m,witness.sign[i]));w.forEach((v,i)=>winsByDay[i]+=Number(v));return{ratio:r.key(),ratioDisplay:r.decimal(8),base:sumTrue(masks.map((m,i)=>success(m,p.rows[i].base))),witness:sumTrue(w),dailyWeak:sumTrue(masks.map((m,i)=>p.rows[i].m.some(s=>success(m,s.sign(),true))))};});
 if(profile.length!==a.cells||Math.min(...profile.map(x=>x.base))!==a.base||Math.min(...profile.map(x=>x.witness))!==a.best.min||Math.min(...profile.map(x=>x.dailyWeak))!==a.daily)throw Error('Internal gain-cell mismatch');
 const daily=p.rows.map((x,i)=>({date:x.date,choice:witness.sign[i]>0?'A':witness.sign[i]<0?'B':'Tie',robustness:winsByDay[i]===reps.length?'All cells':winsByDay[i]===0?'No cells':'Some cells'}));
 return{...a,amplitude:b.key(),amplitudePercent:b.mul(H).decimal(10),profile,dateLedger:daily,always:daily.filter(x=>x.robustness==='All cells').length,sometimes:daily.filter(x=>x.robustness==='Some cells').length,never:daily.filter(x=>x.robustness==='No cells').length,worstRatio:profile.find(x=>x.witness===a.best.min).ratio};
}
if(typeof module!=='undefined')module.exports={frontier,toyDetails,realDetails};

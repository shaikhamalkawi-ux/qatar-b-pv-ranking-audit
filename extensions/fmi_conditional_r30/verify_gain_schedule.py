"""Independent integer audit; no imports from builder. Usage: verifier inputs results_dir."""
import csv, hashlib, io, json, sys, zipfile
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from math import lcm
from pathlib import Path
F=Fraction
from public_inputs import PublicInputs
parent=Path(sys.argv[1]);out=Path(sys.argv[2]);s=PublicInputs(parent);c=json.loads((Path(__file__).resolve().parent/'expected'/'schedule_certificates.json').read_text());cert=json.loads((out/'transition_certificate.json').read_text())
levels=[F(0),F(1,1000),F(1,400),F(1,200),F(1,100),F(1,50),F(1,20)]
# Use integer-scaled measured responses and predictions, not builder's fraction multiplication.
def ints(values):
 rr=[Decimal(v).as_integer_ratio() for v in values];den=lcm(*(d for n,d in rr));return [n*(den//d) for n,d in rr],den
def rbox(b):return F(b.denominator-b.numerator,b.denominator+b.numerator),F(b.denominator+b.numerator,b.denominator-b.numerator)
def cell_partition(Y,b):
 L,H=rbox(b);nodes={L,H,F(1)}
 for a,b in Y:
  for p,q in [(49*b,50*a),(50*b,49*a)]:
   t=F(p,q)
   if L<=t<=H:nodes.add(t)
 nodes=sorted(nodes);return {(v,v) for v in nodes}|set(zip(nodes,nodes[1:]))
def mask(Y,r):
 n,d=r.numerator,r.denominator
 return [(int(50*n*a>=49*d*b),int(50*d*b>=49*n*a)) for a,b in Y]
def signed(D,w):
 rr=[F(x) for x in w];den=lcm(*(x.denominator for x in rr));a=[x.numerator*(den//x.denominator) for x in rr];assert min(a)>=0 and sum(a)==den
 return [(sum(x*y for x,y in zip(d,a))>0,sum(x*y for x,y in zip(d,a))<0) for d in D]
def schedule(D,dates,blocks):
 result=[];prior=None;changes=0
 for b in blocks:
  i,j=dates.index(b['start']),dates.index(b['end'])+1;assert i==len(result) and j>i
  w=tuple(map(F,b['weights']));changes+=int(prior is not None and prior!=w);prior=w;result.extend(signed(D[i:j],w))
 assert len(result)==len(D);return result,changes
def count(O,A):return sum(int(bool(o[0]*a[0]+o[1]*a[1])) for o,a in zip(O,A))
allrows=list(csv.DictReader((out/'gain_cells.csv').open()));groups=defaultdict(list)
for r in allrows:groups[(r['site'],r['mode'],r['family'],F(r['amplitude']),r['metric'])].append(r)
summary=list(csv.DictReader((out/'gain_summary.csv').open()));srows={(r['site'],r['mode'],r['family'],F(r['amplitude']),r['metric']):r for r in summary};assert len(summary)==len(srows)
checks=defaultdict(int);consumed=set();consumed_s=set()
for case in c['cases']:
 site,mode=case['site'],case['mode'];rows=[r for r in csv.DictReader(io.StringIO(s.read('results/'+site+'_'+mode+'_daily_arrays.csv').decode())) if r['year']=='2021']; dates=[r['date'] for r in rows];N=len(rows);Y=[ints([r['y1'],r['y2']])[0] for r in rows];assert all(min(a)>0 for a in Y)
 B=[ints([r['B1'],r['B2']])[0] for r in rows]
 for fam,fc in case['families'].items():
  K=5 if fam=='original' else 10;D=[];ds=[]
  for r in rows:
   ar,den=ints([r[f'V{i}_candidate{j}'] for i in range(1,K+1) for j in (1,2)]);D.append([ar[i]-ar[i+1] for i in range(0,2*K,2)]);ds.append(den)
  W=[(max(d)>=0,min(d)<=0) for d in D];R=[(max(d)>0,min(d)<0) for d in D];A={'B':[(a>b,a<b) for a,b in B],'daily_strict':R,'daily_weak':W}
  special=(site=='Kuopio' and mode=='as_recorded' and fam=='expanded');sc=c['nontrivial_certificate']['schedules'] if special else [{'allowed_changes':0,'blocks':fc['one_block_witness']}]
  for x in sc:
   ac,k=schedule(D,dates,x['blocks']);assert k<=x['allowed_changes'];A['R29_fixed_'+str(x['allowed_changes'])]=ac
  if special:
   A['R28_fixed_0']=signed(D,['0','0','0','0','9/25','0','16/25','0','0','0']);A['new_fixed_5'],k=schedule(D,dates,cert['six_block_strict_witness']);assert k==5
  cases=[(b,k) for b in levels for k in A]
  if special:cases.extend([(F(cert['b1']),'R29_fixed_4'),(F(cert['b2']),'new_fixed_5')])
  cache={}
  for b,k in cases:
   key=site,mode,fam,b,k;rr=groups[key];consumed.add(key);bounds=cell_partition(Y,b);seen=set();vals=[];Ocache=cache.setdefault(b,{})
   for r in rr:
    L,H,g=F(r['left']),F(r['right']),F(r['representative']);assert (L,H) in bounds and (L,H) not in seen;seen.add((L,H));assert (L==H==g and r['kind']=='point') or (L<g<H and r['kind']=='open');
    if g not in Ocache:Ocache[g]=mask(Y,g);checks['acceptance_integer_comparisons']+=2*N
    v=count(Ocache[g],A[k]);assert v==int(r['count']);checks['metric_cells']+=1;vals.append((v,g))
   assert seen==bounds;checks['complete_partitions']+=1
   if b in levels:
    sr=srows[key];consumed_s.add(key);assert min(v for v,g in vals)==int(sr['minimum']) and max(v for v,g in vals)==int(sr['maximum']);assert (int(sr['minimum']),F(sr['minimum_ratio'])) in vals and (int(sr['maximum']),F(sr['maximum_ratio'])) in vals and len(vals)==int(sr['states']) and int(sr['target'])==case['illustrative_target'];checks['summary_extrema']+=1
   else:
    assert min(v for v,g in vals)==109
    for v,g in vals:assert v==count(Ocache[g],W);checks['uniform_saturation_cells']+=1
  if not special:continue
  t1,t2=F(cert['t1']),F(cert['t2']);b1,b2=F(cert['b1']),F(cert['b2']);
  assert t1==F(50*Y[dates.index(cert['transition_date1'])][1],49*Y[dates.index(cert['transition_date1'])][0]);assert t2==F(50*Y[dates.index(cert['transition_date2'])][1],49*Y[dates.index(cert['transition_date2'])][0]);assert b1==(t1-1)/(t1+1) and b2==(t2-1)/(t2+1) and 0<b1<b2<1
  transitions=sorted({F(49*d,50*a) for a,d in Y}|{F(50*d,49*a) for a,d in Y});n1=next(t for t in transitions if t>t1);n2=next(t for t in transitions if t>t2);assert n1==F(cert['next_after_t1']) and n2==F(cert['next_after_t2'])
  def forces(g,i,j):
   O=mask(Y,g);reachable=[(x*u,y*v) for (x,y),(u,v) in zip(O,W)];assert sum(bool(x or y) for x,y in reachable)==109;assert reachable[i]==((1,0) if j==1 else (0,1));checks['forced_label_scenarios']+=1
  for field,n in [('nominal_four_required_cuts',4),('five_required_cuts',5)]:
   prior=-1;assert len(cert[field])==n
   for q in cert[field]:
    i,j=q['i'],q['j'];a,b=q['candidate_i'],q['candidate_j'];gi,gj=F(q['ratio_i']),F(q['ratio_j']);assert prior<=i<j and q['date_i']==dates[i] and q['date_j']==dates[j];prior=j
    forces(gi,i,a);forces(gj,j,b)
    if field.startswith('nominal'):assert gi==gj==1
    else:
     assert rbox(b1)[0]<=gi<=rbox(b1)[1]
     if q['ratio_j_scope']=='point':assert rbox(b1)[0]<=gj<=rbox(b1)[1]
     else:assert t1<gj<n1 and not any(t1<t<n1 for t in transitions)
    lam=F(q['lambda']);assert 0<lam<1
    si=1 if a==1 else -1;sj=1 if b==1 else -1
    vv=[F(lam.numerator*si*x*ds[j]+(lam.denominator-lam.numerator)*sj*y*ds[i],lam.denominator*ds[i]*ds[j]) for x,y in zip(D[i],D[j])];assert max(vv)<0 and max(vv)==F(q['max_combined_vertex_margin']);checks['pair_vertex_inequalities']+=len(vv);checks['disjoint_windows']+=1
  # Equality at second breakpoint stays feasible, and immediate open cell is insufficient.
  assert count(mask(Y,t2),W)==109
  g=F(cert['adverse_ratio_representative']);assert t2<g<n2 and count(mask(Y,g),W)==108 and not any(t2<t<n2 for t in transitions)
  assert count(mask(Y,t1),A['R29_fixed_4'])==109 and count(mask(Y,(t1+n1)/2),A['R29_fixed_4'])==108
  checks['transition_boundary_checks']+=4
assert consumed==set(groups) and consumed_s==set(srows)
qa={'status':'PASS','scope':'Independent integer-scaled exact verification from public FMI-derived arrays, supplied rational schedules/pairs and complete cell coverage; no raw fitting. Proof combines monotonic nested gain boxes, strict uniform witnesses and disjoint cut windows, including weak favorable-tie upper bounds.','checks':dict(checks),'exact_minimum_changes':['4 for [0,b1]','5 for (b1,b2]','uniform 109 target impossible for b>b2 (b<1)']}
(out/'independent_verification.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))

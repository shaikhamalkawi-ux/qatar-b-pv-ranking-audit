"""Rebuild R30 coherent-gain audit from public FMI-derived archived arrays. Stdlib only."""
import csv,hashlib,io,itertools,json,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
PARENT='7612128e9c3434a0cddd767cd9df1bd20691abd25887fbc9b2ac6d72609b124d'
SC3A='2dcde4ab3ba6e1d84bd6531e223ee11a48a9966b31bf184a9c2e97aff3d66c12'
SC3='f9493815eae74086aed6f039c14d446e597b53fea76cfa53a431d322ad55c19d'
BMAX=F(1,20); LEVELS=list(map(F,['0','1/1000','1/400','1/200','1/100','1/50','1/20']))
B1=F(5196715853398661,3533100738210755639);B2=F(2906992708801803,1831499613416554297)
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest(z,n):
 assert z.testzip() is None
 m=json.loads(z.read(n));assert set(z.namelist())==set(m)|{n}
 for k,v in m.items():
  b=z.read(k);assert len(b)==v['size'] and sha(b)==v['sha256']
 return len(m)
def read(parent):
 from public_inputs import PublicInputs
 src=PublicInputs(parent); c=json.loads((Path(__file__).resolve().parent/'expected'/'schedule_certificates.json').read_text());return src,c,len(src.manifest)
def ratio(b):return (1+b)/(1-b)
def amp(r):return abs((r-1)/(r+1))
def acceptance(y,r):return [(50*r*a>=49*b,50*b>=49*r*a) for a,b in y]
def states(y,b):
 lo,hi=1/ratio(b),ratio(b);q=sorted({lo,hi,F(1)}|{x for a,d in y for x in [F(49,50)*d/a,F(50,49)*d/a] if lo<x<hi});return [(a,a,a) for a in q]+[(a,b,(a+b)/2) for a,b in zip(q,q[1:])]
def score(O,A):return sum((x and u) or (y and v) for (x,y),(u,v) in zip(O,A))
def margins(D,w):return [sum(x*y for x,y in zip(d,w)) for d in D]
def acts(m,weak=False):return [(x>=0,x<=0) if weak else (x>0,x<0) for x in m]
def block_acts(D,blocks,dates):
 out=[];end=0
 for x in blocks:
  lo=dates.index(x['start']);hi=dates.index(x['end'])+1;assert lo==end;w=list(map(F,x['weights']));assert len(w)==len(D[0]) and min(w)>=0 and sum(w)==1
  out.extend(acts(margins(D[lo:hi],w)));end=hi
 assert end==len(D);return out
def get_pair(A,B):
 lo,hi=F(0),F(1)
 for x,y in zip(A,B):
  d=x-y
  if d>0:hi=min(hi,-y/d)
  elif d<0:lo=max(lo,-y/d)
  elif y>=0:raise AssertionError('no negative convex combination')
 assert lo<hi;t=(lo+hi)/2;assert 0<t<1 and max(t*x+(1-t)*y for x,y in zip(A,B))<0;return t
def writecsv(p,rows):
 with p.open('w',newline='') as f:wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
def build(parent,out):
 src,c,nman=read(parent);summary=[];cells=[];proof={};checks=0
 for case in c['cases']:
  stem=case['site']+'_'+case['mode'];rows=[r for r in csv.DictReader(io.StringIO(src.read('results/'+stem+'_daily_arrays.csv').decode())) if r['year']=='2021'];dates=[r['date'] for r in rows];Y=[(F(r['y1']),F(r['y2'])) for r in rows];N=len(Y);assert N==case['N'] and all(min(y)>0 for y in Y) and sorted(set(dates))==dates
  bacts=acts([F(r['B1'])-F(r['B2']) for r in rows]);assert all(any(a) for a in bacts)
  for fam,fc in case['families'].items():
   K=5 if fam=='original' else 10;D=[[F(r[f'V{i}_candidate1'])-F(r[f'V{i}_candidate2']) for i in range(1,K+1)] for r in rows];R=[(max(d)>0,min(d)<0) for d in D];W=[(max(d)>=0,min(d)<=0) for d in D]
   sp=(stem=='Kuopio_as_recorded' and fam=='expanded');schedules=c['nontrivial_certificate']['schedules'] if sp else [{'allowed_changes':0,'blocks':fc['one_block_witness']}];A={'B':bacts,'daily_strict':R,'daily_weak':W}
   for sc in schedules:A['R29_fixed_'+str(sc['allowed_changes'])]=block_acts(D,sc['blocks'],dates)
   if sp:
    # Keep the prior four-cut witness; new six-block witness was found post-exposure from the R29 pool.
    cuts=[0,1,16,20,34,93,N];pool=[list(map(F,w)) for w in c['nontrivial_certificate']['pool']];ws=[['0','1','0','0','0','0','0','0','0','0'],['0','0','0','0','0','1','0','0','0','0'],['1','0','0','0','0','0','0','0','0','0'],['0','0','0','0','0','0','1','0','0','0'],['0','31/50','0','0','0','19/50','0','0','0','0'],['0','0','0','0','0','1','0','0','0','0']];assert all(list(map(F,w)) in pool for w in ws)
    blocks=[dict(start_index=l,end_exclusive=h,start=dates[l],end=dates[h-1],weights=w) for l,h,w in zip(cuts,cuts[1:],ws)];A['new_fixed_5']=block_acts(D,blocks,dates);A['R28_fixed_0']=acts(margins(D,[F(9,25) if i==4 else F(16,25) if i==6 else F(0) for i in range(10)]))
   O0=acceptance(Y,F(1));assert score(O0,A['B'])==case['B'] and score(O0,R)==score(O0,W)==fc['daily']
   for b in LEVELS:
    v={k:[] for k in A}
    for l,h,r in states(Y,b):
     O=acceptance(Y,r);checks+=2*N;row={'site':case['site'],'mode':case['mode'],'family':fam,'amplitude':str(b),'left':str(l),'right':str(h),'representative':str(r),'kind':'point' if l==h else 'open'}
     for k,a in A.items():z=score(O,a);v[k].append((z,r));cells.append(row|{'metric':k,'count':z})
    for k,zz in v.items():mn=min(zz);mx=max(zz);summary.append({'site':case['site'],'mode':case['mode'],'family':fam,'amplitude':str(b),'metric':k,'minimum':mn[0],'maximum':mx[0],'minimum_ratio':str(mn[1]),'maximum_ratio':str(mx[1]),'target':case['illustrative_target'],'states':len(zz)})
   if not sp:continue
   # Exact transition proof: first critical point is 27 September, second 28 September.
   t1=F(50,49)*Y[109][1]/Y[109][0];t2=F(50,49)*Y[110][1]/Y[110][0];assert amp(t1)==B1 and amp(t2)==B2 and F(1)<t1<t2
   bounds=[]
   for b,k in [(B1,'R29_fixed_4'),(B2,'new_fixed_5')]:
    ss=states(Y,b);counts=[]
    for l,h,r in ss:
     O=acceptance(Y,r);fixed=score(O,A[k]);daily=score(O,W);assert fixed>=109 and daily>=fixed;counts.append((fixed,daily));cells.append({'site':case['site'],'mode':case['mode'],'family':fam,'amplitude':str(b),'left':str(l),'right':str(h),'representative':str(r),'kind':'point' if l==h else 'open','metric':k,'count':fixed})
    bounds.append({'amplitude':str(b),'metric':k,'states':len(ss),'minimum':min(x[0] for x in counts),'daily_minimum':min(x[1] for x in counts),'daily_maximum':max(x[1] for x in counts),'pointwise_daily_saturated':all(x==y for x,y in counts)})
   # Forced labels may come from different coherent scenarios, since one schedule must work across all.
   bp=sorted({x for a,d in Y for x in (F(49,50)*d/a,F(50,49)*d/a)}|{F(1),t1,t2});next1=next(x for x in bp if x>t1);next2=next(x for x in bp if x>t2);mid1=(t1+next1)/2;mid2=(t2+next2)/2
   def feasible(r):return [(a and u,b and v) for (a,b),(u,v) in zip(acceptance(Y,r),W)]
   def forced(i,r):q=feasible(r);assert sum(any(x) for x in q)==109 and sum(q[i])==1;return 0 if q[i][0] else 1
   q0=feasible(F(1));assert sum(any(x) for x in q0)==109
   # Find an already included critical scenario below b1 forcing date 37; all other early dates use nominal.
   r37=next(r for l,h,r in states(Y,B1) if sum(any(x) for x in feasible(r))==109 and feasible(r)[37]==(False,True));assert amp(r37)<=B1
   def certificate(i,j,ri,rj,kind_j='point'):
    si=forced(i,ri);sj=forced(j,rj);a=D[i] if si==0 else [-x for x in D[i]];b=D[j] if sj==0 else [-x for x in D[j]];t=get_pair(a,b);mx=max(t*x+(1-t)*y for x,y in zip(a,b));return {'i':i,'j':j,'date_i':dates[i],'date_j':dates[j],'candidate_i':si+1,'candidate_j':sj+1,'ratio_i':str(ri),'ratio_j':str(rj),'ratio_j_scope':kind_j,'lambda':str(t),'max_combined_vertex_margin':str(mx),'cut_window':f'({i},{j}]'}
   nominal=[certificate(i,j,F(1),F(1)) for i,j in [(0,15),(15,19),(19,21),(33,92)]]
   five=[certificate(i,j,F(1),F(1)) for i,j in [(0,15),(15,19),(19,21)]]+[certificate(33,37,F(1),r37),certificate(92,109,F(1),mid1,'any ratio strictly inside first open cell right of t1')]
   for certs in [nominal,five]:assert all(a['j']<=b['i'] for a,b in zip(certs,certs[1:]))
   assert sum(any(x) for x in feasible(t2))==109 and sum(any(x) for x in feasible(mid2))==108
   assert score(acceptance(Y,t1),A['R29_fixed_4'])>=109 and score(acceptance(Y,mid1),A['R29_fixed_4'])<109
   proof={'site':'Kuopio','mode':'as_recorded','family':'expanded','target':109,'N':111,'b1':str(B1),'b2':str(B2),'b1_percent':float(100*B1),'b2_percent':float(100*B2),'transition_date1':dates[109],'transition_date2':dates[110],'t1':str(t1),'t2':str(t2),'next_after_t1':str(next1),'next_after_t2':str(next2),'nominal_four_required_cuts':nominal,'five_required_cuts':five,'six_block_strict_witness':blocks,'uniform_witness_checks':bounds,'first_open_cell_above_b2_weak_daily':108,'adverse_ratio_representative':str(mid2),'regimes':[{'amplitude':'[0,b1]','minimum_changes':4},{'amplitude':'(b1,b2]','minimum_changes':5},{'amplitude':'(b2,1)','minimum_changes':'UNIFORM_TARGET_EXCLUDED_EVEN_GAIN_ADAPTIVE_DAILY'}]}
 assert proof
 writecsv(out/'gain_summary.csv',summary);writecsv(out/'gain_cells.csv',cells);(out/'transition_certificate.json').write_text(json.dumps(proof,indent=2)+'\n');result={'status':'PASS','original_private_parent_provenance_sha256':PARENT,'public_input_manifest_checks':nman,'summary_rows':len(summary),'cell_metric_rows':len(cells),'acceptance_comparisons':checks,'scope':'Frozen retrospective schedules and daily reachability, exact rational coherent gain cells; hypothetical label gains only. No raw retraining or measurement uncertainty interpretation.','transition':{k:proof[k] for k in ['b1','b2','b1_percent','b2_percent','uniform_witness_checks','regimes']}};(out/'build_QA.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
 out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);build(Path(sys.argv[1]),out)

"""Independent certificate verifier: integer-scaled decimals, direct partition enumeration.
Does not import the builder, use its interval DP, or require the numerical discovery grid.
CLI: python verify_schedule.py inputs EVIDENCE_DIR
"""
from pathlib import Path
import csv, json, zipfile, io, hashlib, itertools, sys
from decimal import Decimal
from fractions import Fraction
from math import lcm
from functools import lru_cache

def sha(x): return hashlib.sha256(x).hexdigest()
def csvrows(s):return list(csv.DictReader(io.StringIO(s)))
def ratio(q):
 t=Fraction(q);return t.numerator,t.denominator

def verify(src,root):
 from public_inputs import PublicInputs
 data=json.loads((root/'schedule_certificates.json').read_text());z=PublicInputs(src)
 run=json.loads(z.read('results/SC3_results.json'));assert len(run['results'])==4 and not run['issues'];stats={'exact_weight_day_checks':0,'pair_vertex_checks':0,'interval_matching_checks':0,'partition_checks':0,'frontier_checks':0,'target_checks':0,'daily_reachability_checks':0,'interval_witness_checks':0};answers={};upper_by_changes={};non=data['nontrivial_certificate'];dates=non['dates']
 for result,case in zip(run['results'],data['cases']):
  site,mode=result['site'],result['mode'];stem=site+'_'+mode;assert (case['site'],case['mode'])==(site,mode);ev=[x for x in csvrows(z.read('results/'+stem+'_daily_arrays.csv').decode()) if x['year']=='2021'];N=len(ev);assert N==case['N']==result['eval_days'];assert case['illustrative_target']==result['target'] and case['B']==result['B_success']
  # Read all stored decimal strings as exact scaled integers, independently of builder's Fraction differences.
  fields=['y1','y2']+[f'V{i}_candidate{j}' for j in (1,2) for i in range(1,11)]
  vals=[[Decimal(x[k]) for k in fields] for x in ev];scale=max(-v.as_tuple().exponent for row in vals for v in row);factor=10**scale
  def exactint(v):
   s,d,e=v.as_tuple();n=int(''.join(map(str,d)));return (-1 if s else 1)*n*10**(e+scale)
  vals=[[exactint(v) for v in row] for row in vals];ok=[(50*v[0]>=49*max(v[:2]),50*v[1]>=49*max(v[:2])) for v in vals]
  for fam,k in [('original',5),('expanded',10)]:
   M=[[v[2+i]-v[12+i] for i in range(k)] for v in vals]
   strict=[any((x>0 and a) or (x<0 and b) for x in m) for (a,b),m in zip(ok,M)];weak=[any((x>=0 and a) or (x<=0 and b) for x in m) for (a,b),m in zip(ok,M)];stats['daily_reachability_checks']+=2*N
   assert sum(strict)==sum(weak)==case['families'][fam]['daily']==result[fam+'_weak_daily']
   prefix=[0]
   for x in weak:prefix.append(prefix[-1]+int(x))
   def intweights(ws):
    fr=[ratio(w) for w in ws];assert len(fr)==k;den=lcm(*(d for n,d in fr));v=[n*(den//d) for n,d in fr];assert min(v)>=0 and sum(v)==den;return v
   def count(ws,start,end):
    v=intweights(ws);score=0
    for i in range(start,end):
     a,b=ok[i];m=sum(x*y for x,y in zip(v,M[i]));score+=int((a and m>0) or (b and m<0));stats['exact_weight_day_checks']+=1
    return score
   c=case['families'][fam]
   if stem!=non['stem'] or fam!='expanded':
    w=c['one_block_witness'][0];s=count(w['weights'],0,N);assert w['start']==ev[0]['date'] and w['end']==ev[-1]['date'];assert s==w['strict_count']==c['common']==c['all_budgets_capacity']==sum(weak);seq=[s]*N
   else:
    assert dates==[x['date'] for x in ev];assert non['daily_unreachable_dates']==[d for d,w in zip(dates,weak) if not w]
    E=[]
    for p in non['pairs']:
     i,j=p['i'],p['j'];assert 0<=i<j<N and dates[i]==p['date1'] and dates[j]==p['date2'] and sum(ok[i])==sum(ok[j])==1 and strict[i] and strict[j];u,v=ratio(p['lambda']);assert 0<u<v;A=M[i] if ok[i][0] else [-m for m in M[i]];B=M[j] if ok[j][0] else [-m for m in M[j]];combined=[u*x+(v-u)*y for x,y in zip(A,B)];assert max(combined)<0 and Fraction(max(combined),v*factor)==Fraction(p['max_combined_vertex_margin']);stats['pair_vertex_checks']+=k;E.append((i,j))
    assert len(E)==len(set(E))==9
    # Independent graph matching recursion (remove vertex or match it to a neighbor).
    @lru_cache(None)
    def matching(edges):
     if not edges:return 0
     v=edges[0][0];without=tuple(e for e in edges if v not in e);best=matching(without)
     for a,b in edges:
      if v in (a,b):best=max(best,1+matching(tuple(e for e in without if a not in e and b not in e)))
     return best
    U={};pools=non['pool'];cp=[]
    for w in pools:
     v=intweights(w);p=[0]
     for a,m in zip(ok,M):
      s=sum(x*y for x,y in zip(v,m));p.append(p[-1]+int((a[0] and s>0) or (a[1] and s<0)))
     cp.append(p)
    seen=set()
    for row in csvrows((root/'interval_bounds.csv').read_text()):
     lo,hi=int(row['start_index']),int(row['end_exclusive']);assert 0<=lo<hi<=N and (lo,hi) not in seen;seen.add((lo,hi));n=prefix[hi]-prefix[lo];e=tuple(x for x in E if lo<=x[0]<x[1]<hi);mat=matching(e);ms=[tuple(v) for v in json.loads(row['matching'])];assert len(ms)==mat and all(v in e for v in ms) and len(set(q for v in ms for q in v))==2*mat;U[lo,hi]=n-mat;assert int(row['daily_weak'])==n and int(row['weak_upper'])==U[lo,hi];stats['interval_matching_checks']+=1
     i=int(row['witness_pool_index']);L=int(row['strict_lower']);assert L==cp[i][hi]-cp[i][lo]==max(p[hi]-p[lo] for p in cp) and L<=U[lo,hi];stats['interval_witness_checks']+=1
    assert len(seen)==N*(N+1)//2
    # Enumerate each cut tuple explicitly (no partition DP) for budgets 0..3.
    upp=[]
    for h in range(4):
     m=-1
     for cuts in itertools.combinations(range(1,N),h):
      p=(0,)+cuts+(N,);m=max(m,sum(U[x,y] for x,y in zip(p,p[1:])));stats['partition_checks']+=1
     upp.append(m)
    upp.append(sum(weak));assert upp==[106,107,108,108,109];upper_by_changes=dict(enumerate(upp));seq=[]
    for h,s in enumerate(non['schedules']):
     assert s['allowed_changes']==h and len(s['blocks'])==h+1;pos=0;total=0;last=None
     for block in s['blocks']:
      lo,hi=block['start_index'],block['end_exclusive'];assert lo==pos and lo<hi<=N and block['start']==dates[lo] and block['end']==dates[hi-1];w=intweights(block['weights']);assert last is None or [Fraction(x,sum(w)) for x in w]!=last;last=[Fraction(x,sum(w)) for x in w];t=count(block['weights'],lo,hi);assert t==block['strict_count'];total+=t;pos=hi
     assert pos==N and total==s['strict_lower']==s['weak_upper']==upp[h];seq.append(total)
    assert seq==c['first_five_capacities'];seq.extend([sum(weak)]*(N-5))
    # A second simple proof of the saturation budget: four pair-conflict cut
    # windows are disjoint, so any 109-date schedule must hit each one.
    four=[(0,15),(15,19),(19,21),(33,92)];assert all(p in E for p in four);windows=[set(range(i+1,j+1)) for i,j in four];assert all(w for w in windows) and all(not (a&b) for a,b in itertools.combinations(windows,2))
   answers[site,mode,fam]=seq
 frontier=csvrows((root/'schedule_frontier.csv').read_text());targets=csvrows((root/'minimum_changes_by_target.csv').read_text());seen=set()
 for x in frontier:
  key=x['site'],x['mode'],x['family'];h=int(x['allowed_changes']);assert (key,h) not in seen and 0<=h<len(answers[key]);seen.add((key,h));assert int(x['strict_lower'])==int(x['weak_upper'])==answers[key][h];stats['frontier_checks']+=1
 assert len(seen)==sum(map(len,answers.values()))==data['frontier_rows']
 seen=set()
 for x in targets:
  key=x['site'],x['mode'],x['family'];t=int(x['required_dates']);seq=answers[key];assert 1<=t<=len(seq) and (key,t) not in seen;seen.add((key,t));assert x['minimum_changes']==str(next((i for i,n in enumerate(seq) if n>=t),'EXCLUDED_EVEN_DAILY'));stats['target_checks']+=1
 assert len(seen)==data['target_rows']==sum(map(len,answers.values()))
 return {'status':'PASS','checks':stats,'Kuopio_expanded_exact_upper_lower':upper_by_changes,'saturation_four_disjoint_cut_windows':'PASS','scope':'Independent exact integer arithmetic on frozen daily arrays; supplied pair proofs and exhaustive cuts up to three changes, not an independent raw-data replay or prospective test.'}
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))

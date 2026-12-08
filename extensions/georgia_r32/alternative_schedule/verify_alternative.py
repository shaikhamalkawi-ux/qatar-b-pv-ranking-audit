#!/usr/bin/env python3
"""Verify the alternative fixed-weight schedule using public frozen inputs only.
No optimizer, network or private project files. Exhaustive finite-scenario upper
screen is restricted to the four inherited weights in their original order.
"""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from bisect import bisect_right
import hashlib, json, zipfile, tempfile, importlib.util, math
P=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError('Assertions must be enabled')
parent=P/'Georgia_R32_Public_FrozenProof.zip'
if not parent.is_file(): parent=P.parent/'Georgia_R32_Public_FrozenProof.zip'
assert hashlib.sha256(parent.read_bytes()).hexdigest()=='4d59bf21ae23839f255d2cc53fb41b597e20a8049364b947d6ff8427ed3e522d'
result=json.loads((P/'dwell_reuse_results.json').read_text())
with zipfile.ZipFile(parent) as z:
 assert z.testzip() is None
 raw=json.loads(z.read('evidence/inputs/Georgia_frozen.json'))
 old=json.loads(z.read('three_cut_search_results.json'))[-1]
 G=[tuple(map(F,g)) for g in json.loads(z.read('scenarios.json'))]
 Y=[tuple(map(F,d)) for d in raw['Y']];V=[[[F(a) for a in r] for r in d] for d in raw['V']]
 N=len(Y);assert N==132 and len(G)==len(set(G))==34
 b=F(1,200);L,U=1-b,1+b
 assert all(len(g)==5 and all(L<=a<=U for a in g) for g in G)
 W=[tuple(map(F,w)) for w in old['weights']];assert len(W)==4 and all(len(w)==10 and min(w)>=0 and sum(w)==1 for w in W)
 # Independently compute maxima as integer dot products; no float or optimizer.
 scale=math.lcm(*(a.denominator for d in V for r in d for a in r))
 Vi=[[[int(a*scale) for a in r] for r in d] for d in V]
 actions=[]
 for w in W:
  ws=math.lcm(*(a.denominator for a in w));wi=[int(a*ws) for a in w];aa=[]
  for d in Vi:
   p=[sum(a*c for a,c in zip(r,wi)) for r in d];top=[i for i,x in enumerate(p) if x==max(p)];aa.append(top[0] if len(top)==1 else -1)
  actions.append(aa)
 prefix=[];checks=0
 for g in G:
  arr=[]
  for aa in actions:
   row=[0]
   for y,i in zip(Y,aa):
    ok=i>=0
    if ok:
     for j in range(5):
      a,c=g[i],y[i];d,e=g[j],y[j]
      ok &= 50*a.numerator*c.numerator*d.denominator*e.denominator>=49*d.numerator*e.numerator*a.denominator*c.denominator;checks+=1
    row.append(row[-1]+int(ok))
   arr.append(row)
  prefix.append(arr)
 # Independent enumeration, early prune a cut when any scenario count is <121.
 passes=[];total=0;screen_checks=0
 for c1,c2,c3 in combinations(range(1,N),3):
  total+=1
  for p in prefix:
   value=p[0][c1]+p[1][c2]-p[1][c1]+p[2][c3]-p[2][c2]+p[3][N]-p[3][c3];screen_checks+=1
   if value<121:break
  else:
   c=(c1,c2,c3);a=[actions[bisect_right(c,t)][t] for t in range(N)]
   if -1 not in a: passes.append(c)
 assert total==result['total_cut_triples']==366145
 assert len(passes)==result['finite_screen_passers_unique_leaders']==12
 def lengths(c):return [v-u for u,v in zip((0,*c),(*c,N))]
 assert max(min(lengths(c)) for c in passes)==result['best_finite_min_block']==6
 r=result['continuous_tests'][-1];c=tuple(r['cuts']);assert c in passes and lengths(c)==[18,6,41,67]
 assert r['weights']==old['weights'];assert r['min_block']==6
 A=[actions[bisect_right(c,t)][t] for t in range(N)];assert A==r['actions'] and -1 not in A
 assert r['proof']['worst_count']==121 and r['proof']['complete']
 with tempfile.TemporaryDirectory() as tmp:
  v=Path(tmp)/'verifier.py';v.write_bytes(z.read('evidence/code/s1_path_verifier.py'))
  spec=importlib.util.spec_from_file_location('independent_path_verifier',v);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  m.check_tree(Y,A,b,r['proof'])
  tree_checks=dict(m.checks)
 # The inherited full daily oracle upper is 121; this verifier checks new lower.
 oracle=next(o for o in json.loads(z.read('evidence/results/Georgia_oracle_proofs.json')) if o['family']=='expanded' and F(o['b'])==b);assert oracle['exact_min']==121
 out={'status':'PASS','parent_sha256':hashlib.sha256(parent.read_bytes()).hexdigest(),'cut_triples':total,'finite_scenarios':len(G),'finite_screen_passers':len(passes),'finite_screen_count_checks':screen_checks,'integer_acceptance_comparisons':checks,'maximum_minimum_block_with_same_ordered_weights':6,'cuts':list(c),'block_sizes':lengths(c),'first_and_last_dates':[[raw['dates'][u],raw['dates'][v-1]] for u,v in zip((0,*c),(*c,N))],'strict_actions':len(A),'exact_worst_count':r['proof']['worst_count'],'proof_replay':tree_checks,'scope':'Same four archived weights, fixed order only. Not globally optimal dwell length or actual calendar-time operating requirement. Inherited daily oracle cap 121.'}
 print(json.dumps(out,indent=2))

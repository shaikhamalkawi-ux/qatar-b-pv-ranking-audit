#!/usr/bin/env python3
"""Independent standard-library verification of a nominal engineer-audit JSON export.
Verifies each lower schedule, each disjoint conflict, and the upper DP.
This is numerical certificate verification, not validation of field input.
"""
import csv,io,json,sys
from fractions import Fraction as F
from collections import defaultdict

def need(ok,msg):
    if not ok: raise ValueError(msg)
def verify(doc):
    a=doc['results'];t=F(str(a['tolerancePercent']))/100;q=F(str(a['targetPercent']))/100;h=a['budget']
    need(0<=t<1 and 0<q<=1,'requirement outside domain')
    need(all(doc['evidenceReadiness'].get(k) is True for k in ('matchedSupport','comparableBasis','frozenScores')),'readiness declarations missing')
    r=csv.reader(io.StringIO(doc['inputCSV'].lstrip('\ufeff')));header=next(r);K=len(header)-3;need(header==['date','candidate','observed']+[f'v{i}' for i in range(1,K+1)],'invalid header')
    g=defaultdict(dict)
    for row in r:
        if not any(x.strip() for x in row):continue
        need(len(row)==K+3,'row length');d,c,*v=[x.strip() for x in row];need(c not in g[d],'duplicate');v=list(map(F,v));need(v[0]>0,'nonpositive observation');g[d][c]=v
    dates=sorted(g);N=len(dates);C=sorted(g[dates[0]]);n=len(C);need(all(set(x)==set(C) for x in g.values()),'changing roster');need((N,n,K)==(a['N'],a['C'],a['K']) and 0<=h<=min(N-1,7),'dimensions or budget')
    Y=[[g[d][c][0] for c in C] for d in dates];V=[[g[d][c][1:] for c in C] for d in dates];ok=[{j for j,y in enumerate(v) if y>=(1-t)*max(v)} for v in Y];target=-(-N*q.numerator//q.denominator);need(target==a['target'],'target mismatch')
    def leaders(i,w):
        scores=[sum(x*y for x,y in zip(v,w)) for v in V[i]];return {j for j,x in enumerate(scores) if x==max(scores)}
    def score(i,w,weak=False):
        p=leaders(i,w);return bool(p&ok[i]) and (weak or len(p)==1)
    base=sum(score(i,[1]+[0]*(K-1)) for i in range(N));need(base==a['baseline'],'baseline mismatch')
    # Full proof for the exact small special case; otherwise conservative dominance.
    exact=a['mode']=='exact_weight_cells';need(exact==(n==K==2 and N<=60),'incorrect exact mode')
    U=[[0]*(N+1) for _ in range(N)]
    if exact:
        b={F(0),F(1)}
        for v in V:
            x,y=(v[0][j]-v[1][j] for j in range(2))
            if x!=y and 0<x/(x-y)<1:b.add(x/(x-y))
        z=sorted(b);b.update((x+y)/2 for x,y in zip(z,z[1:]));weak=[[score(i,[1-w,w],True) for i in range(N)] for w in b]
        daily=sum(any(p[i] for p in weak) for i in range(N));need(not a['conflictPairs'],'unexpected conflict')
        for p in weak:
            for l in range(N):
                s=0
                for e in range(l+1,N+1):s+=p[e-1];U[l][e]=max(U[l][e],s)
    else:
        possible=[{j for j in ok[i] if not any(all(x>y for x,y in zip(v,V[i][j])) for v in V[i])} for i in range(N)];daily=sum(bool(x) for x in possible);partner={}
        for p in a['conflictPairs']:
            i,j,c,d,r,s=[p[k] for k in ('i','j','candidateI','candidateJ','rivalI','rivalJ')];w=F(p['lambda']);need(0<=i<j<N and i not in partner and j not in partner,'overlapping or invalid pair');need(possible[i]=={c} and possible[j]=={d} and r!=c and s!=d and 0<=r<n and 0<=s<n and 0<=w<=1,'invalid forced labels')
            # Browser conflict rows use a positive per-date integer scale; its lambda applies to scaled rows.
            # Recompute that scale as the LCM of all denominators in the date's prediction matrix.
            from math import lcm
            si=lcm(*(x.denominator for v in V[i] for x in v));sj=lcm(*(x.denominator for v in V[j] for x in v))
            need(all(w*si*(x-y)+(1-w)*sj*(z-u)<0 for x,y,z,u in zip(V[i][c],V[i][r],V[j][d],V[j][s])),'invalid conflict inequality');partner[i]=j;partner[j]=i
        for l in range(N):
            s=0
            for e in range(l+1,N+1):
                j=e-1;s+=bool(possible[j]);s-=int(l<=partner.get(j,-1)<j);U[l][e]=s
    need(daily==a['dailyUpper'],'daily upper mismatch')
    # Independently recompute dynamic-programming upper endpoints and witness counts.
    prev=[0]+[-N-1]*N;ub=[];best=-1
    for k in range(1,h+2):
        cur=[-N-1]*(N+1)
        for e in range(k,N+1):cur[e]=max(prev[l]+U[l][e] for l in range(k-1,e))
        best=max(best,cur[N]);ub.append(best);prev=cur
    f=a['frontier'];wits=a['frontierWitnesses'];need(len(f)==len(wits)==h+1,'missing frontier')
    for k,(row,wit) in enumerate(zip(f,wits)):
        need(row['changes']==wit['changes']==k and row['upper']==ub[k],'frontier mismatch');pos=0;ct=0;need(1<=len(wit['blocks'])<=k+1,'block budget')
        for b in wit['blocks']:
            end=b['end'];need(b['start']==pos and pos<end<=N and b['from']==dates[pos] and b['to']==dates[end-1],'block coverage');w=list(map(F,b['weights']));need(len(w)==K and min(w)>=0 and sum(w)==1,'invalid weight');npass=sum(score(i,w) for i in range(pos,end));need(npass==b['count'],'block count mismatch');ct+=npass;pos=end
        need(pos==N and ct==row['lower']<=row['upper'],'lower witness mismatch')
    need(a['blocks']==wits[-1]['blocks'] and a['lower']==f[-1]['lower'] and a['upper']==f[-1]['upper'],'selected witness mismatch')
    L,H=a['lower'],a['upper'];decision='RETAIN' if base>=target else 'CORRECTION_ATTAINED' if L>=target else 'FAMILY_EXCLUDED' if daily<target else 'BUDGET_EXCLUDED' if H<target else 'UNRESOLVED';need(a['verdict']==decision,'decision mismatch')
    for i,b in enumerate(a['blocks']):
        w=list(map(F,b['weights']))
        for d in range(b['start'],b['end']):
            p=leaders(d,w);rec=a['ledger'][d];need(rec['date']==dates[d] and rec['choice']==(C[next(iter(p))] if len(p)==1 else 'Tie') and rec['accepted']==score(d,w) and rec['baseAccepted']==score(d,[1]+[0]*(K-1)),'daily ledger mismatch')
    need(len(a['ledger'])==N,'daily ledger length')
    return {'status':'PASS','dates':N,'channels':n,'models':K,'budgets_verified':h+1,'conflicts_verified':len(a['conflictPairs']),'decision':decision,'lower':L,'upper':H,'scope':'Exact arithmetic on supplied nominal arrays; source admission and optimality beyond the certified bounds are not inferred.'}
if __name__=='__main__':print(json.dumps(verify(json.load(open(sys.argv[1],encoding='utf-8'))),indent=2))

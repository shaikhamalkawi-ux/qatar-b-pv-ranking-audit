"""Independent frozen-array audit; no raw retraining. Run with SC3 ZIP as argument."""
import csv, hashlib, io, json, sys, zipfile, itertools
from fractions import Fraction as F
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def fstr(x): return str(x)
def read_csv(z,n): return list(csv.DictReader(io.StringIO(z.read(n).decode())))
def audit(path):
    from public_inputs import PublicInputs
    z=PublicInputs(path);m=z.manifest
    run=json.loads(z.read('results/SC3_results.json')); out={'stage':'SC3A frozen-array review, research only','input_manifest_sha256':sha((path/'INPUT_SHA256.json').read_bytes()),'manifest_rows':len(m),'cases':[],'checks':{'acceptance':0,'day_reachability':0,'fixed_witness':0,'metric':0,'correction_values':0,'support':0},'raw_retraining':False,'scope':'exact rational arithmetic on archived decimal arrays; no new raw cohort, no receipt-time evidence, no voltage admission, no manuscript promotion'}
    assert not run['issues'] and run['conditional_models_completed']==4
    for r in run['results']:
        stem=r['site']+'_'+r['mode']; base='results/'+stem
        allrows=read_csv(z,base+'_daily_arrays.csv'); ev=[a for a in allrows if a['year']=='2021']; cal=[a for a in allrows if a['year']=='2020']; support=read_csv(z,base+'_support.csv'); ledger=read_csv(z,base+'_evaluation_ledger.csv'); N=len(ev)
        assert len(allrows)==len(support) and [a['date'] for a in allrows]==[a['date'] for a in support]
        assert [sum(a['year']==str(y) for a in allrows) for y in (2019,2020,2021)]==[r['dev_days'],r['cal_days'],r['eval_days']]
        assert sum(int(a['minutes']) for a in support if a['year']=='2021')==r['eval_minutes'] and all(int(a['hours'])>=8 and int(a['minutes'])>=30*int(a['hours']) for a in support)
        for a,b in zip(allrows,support):
            assert a['y1']==b['y1'] and a['y2']==b['y2']
            out['checks']['support']+=1
        y=lambda a:[F(a['y1']),F(a['y2'])]
        ok=lambda a:[50*x>=49*max(y(a)) for x in y(a)]
        ds=lambda a,k:[F(a[f'V{i}_candidate1'])-F(a[f'V{i}_candidate2']) for i in range(1,k+1)]
        accepts=[ok(a) for a in ev]; assert len(ledger)==N
        for a,l,o in zip(ev,ledger,accepts):
            assert a['date']==l['date'] and o==[bool(int(l['acceptable_1'])),bool(int(l['acceptable_2']))];out['checks']['acceptance']+=2
        def leader(a,label): return int(F(a[label+'2'])>F(a[label+'1']))
        fixed=int(sum(y(a)[1] for a in cal)>sum(y(a)[0] for a in cal)); from datetime import date
        prior=[fixed]+[leader(ev[i-1],'y') if (date.fromisoformat(ev[i]['date'])-date.fromisoformat(ev[i-1]['date'])).days<=7 else fixed for i in range(1,N)]
        assert [int(l['prior7'])-1 for l in ledger]==prior
        for label,actions in [(p,[leader(a,p) for a in ev]) for p in ('A','B','HGB')]+[('fixed',[fixed]*N),('prior7',prior)]:
            suc=sum(o[i] for o,i in zip(accepts,actions)); wrong=sum(i!=leader(a,'y') for a,i in zip(ev,actions)); regret=sum(100*(1-y(a)[i]/max(y(a))) for a,i in zip(ev,actions))/N
            assert suc==r[label+'_success'] and wrong==r[label+'_wrong'] and abs(float(regret)-r[label+'_regret_pct'])<1e-12
            out['checks']['metric']+=3
        for label in ('A','B','HGB'):
            mae=sum(abs(F(a[label+str(j+1)])-y(a)[j]) for a in ev for j in range(2))/(2*N);assert abs(float(mae)-r['daily_MAE_'+label])<1e-12;out['checks']['metric']+=1
        # Check all exported calibration transforms from frozen daily predictions, not training.
        for base_model,start in [('B',1),('HGB',6)]:
            for j in (1,2):
                p=[F(a[base_model+str(j)]) for a in cal];q=[F(a['y'+str(j)]) for a in cal];res=sorted(b-a for a,b in zip(p,q));n=len(p); med=(res[(n-1)//2]+res[n//2])/2
                ratio=sum(q)/sum(p); offset=sum(res)/n; ls=sum(a*b for a,b in zip(p,q))/sum(a*a for a in p)
                for a in allrows:
                    v=F(a[base_model+str(j)]); expected=[v,v*ratio,v+offset,v+med,v*ls]
                    for i,e in enumerate(expected,start):assert abs(float(F(a[f'V{i}_candidate{j}'])-e))<1e-12;out['checks']['correction_values']+=1
        case={'site':r['site'],'mode':r['mode'],'eval_days':N,'target':(4*N+4)//5,'families':{}}
        assert case['target']==r['target']
        for label,k in [('original',5),('expanded',10)]:
            D=[ds(a,k) for a in ev]; strict=[(o[0] and max(d)>0) or (o[1] and min(d)<0) for o,d in zip(accepts,D)]; weak=[(o[0] and max(d)>=0) or (o[1] and min(d)<=0) for o,d in zip(accepts,D)]
            assert sum(strict)==r[label+'_strict_daily'] and sum(weak)==r[label+'_weak_daily']
            for l,s,w in zip(ledger,strict,weak):assert int(l[label+'_strict'])==s and int(l[label+'_weak'])==w;out['checks']['day_reachability']+=2
            W=read_csv(z,base+'_'+label+'_common_witnesses.csv'); expected_pairs=[(i,i) for i in range(k)]+list(itertools.combinations(range(k),2)); assert len(W)==len(expected_pairs)
            vals=[]
            for rec,(i,j) in zip(W,expected_pairs):
                assert json.loads(rec['vertices'])==[i+1,j+1]; s=w=0
                for o,d in zip(accepts,D):
                    m=d[i]+d[j];s+=int(o[0] and m>0 or o[1] and m<0);w+=int(o[0] and m>=0 or o[1] and m<=0);out['checks']['fixed_witness']+=1
                assert (s,w)==(int(rec['strict']),int(rec['weak']));vals.append(s)
            assert max(vals)==r[label+'_common_lower'] and sum(weak)==r[label+'_common_upper']
            case['families'][label]={'strict_daily':sum(strict),'weak_daily':sum(weak),'common_lower':max(vals),'common_upper':sum(weak)}
        if stem=='Kuopio_as_recorded':
            D={a['date']:ds(a,10) for a in ev}; O={a['date']:ok(a) for a in ev};w=[F(0)]*10;w[4]=F(9,25);w[6]=F(16,25);assert sum(w)==1 and min(w)>=0
            margins={n:sum(a*b for a,b in zip(w,d)) for n,d in D.items()};passed=[n for n,q in margins.items() if O[n][0] and q>0 or O[n][1] and q<0];assert len(passed)==106
            pairs=[('2021-08-04','2021-05-29',F(27,125)),('2021-05-30','2021-03-30',F(139,200)),('2021-05-09','2021-05-05',F(331,500))];assert len({n for a,b,t in pairs for n in (a,b)})==6; witnesses=[]
            for a,b,t in pairs:
                assert sum(O[a])==sum(O[b])==1 and 0<t<1
                A=[x if O[a][0] else -x for x in D[a]];B=[x if O[b][0] else -x for x in D[b]];assert max(A)>0 and max(B)>0
                C=[t*x+(1-t)*y for x,y in zip(A,B)];assert max(C)<0
                witnesses.append({'date1':a,'date2':b,'lambda':str(t),'max_combined_vertex_margin':str(max(C)),'all_10_negative':True})
            upper=case['families']['expanded']['weak_daily']-len(pairs);assert upper==len(passed)==106
            case['refined_expanded_common']={'strict_lower':106,'weak_upper':106,'weights_V1_to_V10':list(map(str,w)),'failed_dates':sorted(set(D)-set(passed)),'minimum_absolute_strict_success_margin':str(min(abs(margins[n]) for n in passed)),'disjoint_conflict_certificates':witnesses,'interpretation':'post-exposure common feasibility certificate, not a deployable selector or validation of a new model; each pair cannot both weakly succeed because a positive convex combination of signed margins is strictly negative at every vertex'}
        out['cases'].append(case)
    out['status']='PASS';return out
if __name__=='__main__': print(json.dumps(audit(Path(sys.argv[1])),indent=2))

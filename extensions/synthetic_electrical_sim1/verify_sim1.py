"""Independent ledger verifier: no imports from the simulation builder."""
import argparse,csv,json,hashlib,math
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

def verify(out,protocol):
    out=Path(out);p=json.loads(Path(protocol).read_text());r=json.loads((out/'SIM1_RESULT.json').read_text());assert r['protocol_sha256']==hashlib.sha256(Path(protocol).read_bytes()).hexdigest()
    def read(n):
        with (out/n).open() as f:return list(csv.DictReader(f))
    rows=read('daily_certificate_inputs.csv');summary={x['case']:x for x in read('scenario_summary.csv')};sched=read('two_vertex_schedule.csv');elect=read('electrical_states.csv');fit=json.loads((out/'frozen_fit.json').read_text());witness=json.loads((out/'schedule_witnesses.json').read_text());D=defaultdict(list)
    for row in rows:D[row['case']].append(row)
    assert len(D)==len(summary)==28 and len(rows)==1344 and len(sched)==140 and len(elect)==7680
    eps=F(str(p['audit']['tolerance_percent']))/100; mv=['margin_B','margin_ratio','margin_mean','margin_median','margin_ls'];stats={'exact_acceptance_inequalities':0,'margin_checks':0,'uniform_vertex_sign_days':0,'exact_schedule_witness_day_checks':0,'electrical_balance_checks':0,'gain_invariance_days':0,'field_measurements':0};maxbal=0.
    for e in elect:
        v,i,pw=map(float,[e['Vmp_V'],e['Imp_A'],e['Pmp_W']]);assert v>0 and i>0 and pw>0;err=abs(v*i-pw);assert err<1e-8;maxbal=max(maxbal,err);stats['electrical_balance_checks']+=1
    for tag,z in D.items():
        z=sorted(z,key=lambda x:int(x['evaluation_day']));assert [int(x['evaluation_day']) for x in z]==list(range(1,49));s=summary[tag];physical=s['physical_case'];nom=D[physical+'_b0_s+0+0'];ctrl=D['H0S0_b0_s+0+0'];ctrl=sorted(ctrl,key=lambda x:int(x['evaluation_day']));nom=sorted(nom,key=lambda x:int(x['evaluation_day']));strict=weak=flips=changes=0;accepted=[];margins=[]
        for j,x in enumerate(z):
            yy=[F(x['label_A']),F(x['label_B'])];true=[F(x['physical_A']),F(x['physical_B'])];assert all(v>0 for v in yy+true) and yy[0]!=yy[1]
            assert x['physical_A']==nom[j]['physical_A'] and x['physical_B']==nom[j]['physical_B'];stats['gain_invariance_days']+=1
            assert int(x['physical_leader_index'])==int(true[1]>true[0]) and int(x['label_leader_index'])==int(yy[1]>yy[0]);flips+=int(x['label_leader_index']!=x['physical_leader_index']);changes+=int(x['physical_leader_index']!=ctrl[j]['physical_leader_index'])
            acc=[100*(max(yy)-v)<=100*eps*max(yy) for v in yy];stats['exact_acceptance_inequalities']+=2
            mar=list(map(F,[x[a] for a in mv]));pred=[fit['predictions_evaluation_daily'][k][j] for k in ['B','ratio','mean','median','ls']];assert all(v==F(pr[0])-F(pr[1]) for v,pr in zip(mar,pred));stats['margin_checks']+=5
            # Independent key proof: same strict sign at every vertex on this record.
            signs=[(v>0)-(v<0) for v in mar];assert len(set(signs))==1 and signs[0]!=0;stats['uniform_vertex_sign_days']+=1
            attainable=int(acc[0] if signs[0]>0 else acc[1]);assert attainable==int(x['label_daily_strict'])==int(x['label_daily_weak']);strict+=attainable;weak+=attainable;accepted.append(acc);margins.append(mar)
        assert strict==weak==int(s['daily_strict_lower'])==int(s['daily_weak_upper'])==int(s['common_vertex_lower'])==int(s['common_daily_upper'])==int(s['B_accepted_label'])
        assert flips==int(s['label_leader_flips_vs_physical']) and changes==int(s['physical_leader_changes_vs_control'])
        assert s['full_hull_verdict']==('ATTAINED' if strict>=int(s['target']) else 'EXCLUDED')
        ss=sorted([x for x in sched if x['case']==tag],key=lambda x:int(x['max_changes']));assert len(ss)==5
        for j,a in enumerate(ss):
            assert int(a['strict_lower'])==int(a['weak_upper'])==strict
            for mode in ['strict','weak']:
                pos=1;total=0
                for b in witness[tag][mode][j]:
                    assert b['start_evaluation_day']==pos;w=F(b['ratio_weight']);assert 0<=w<=1;cnt=0
                    for t in range(pos-1,b['end_evaluation_day']):
                        m=(1-w)*margins[t][0]+w*margins[t][1];assert m!=0;cnt+=int(accepted[t][0] if m>0 else accepted[t][1]);stats['exact_schedule_witness_day_checks']+=1
                    assert cnt==b['success'];total+=cnt;pos=b['end_evaluation_day']+1
                assert pos==49 and total==strict and len(witness[tag][mode][j])<=j+1
    result={'status':'PASS','scope':'stored synthetic decimal ledger only; all five vertex margins have the same nonzero sign on every date; the full-hull common and scheduled capacity therefore equals the daily count, even without optimizing additional weights','stats':stats,'max_power_balance_abs_W':maxbal,'scenario_count':28,'protocol_sha256':r['protocol_sha256'],'external_library_gate':r['status'],'no_physical_field_validation':True}
    (out/'INDEPENDENT_VERIFY.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');return result
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--protocol',required=True);a=ap.parse_args();print(json.dumps(verify(a.out,a.protocol),indent=2))

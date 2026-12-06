"""Independent bridge from frozen electrical ledger to daily audit. No simulation builder imports."""
from pathlib import Path
import sys,json,hashlib,math,csv
from fractions import Fraction as F
import numpy as np
import pandas as pd
r=Path(sys.argv[1]); p=json.loads((r/'protocol.json').read_text()); a=r/'results'; s=json.loads((a/'SIM1_RESULT.json').read_text());
assert s['status']=='PASS_PVLIB_NUMERICAL_GATE' and s['pvlib']=='0.13.1'
assert hashlib.sha256((r/'protocol.json').read_bytes()).hexdigest()==s['protocol_sha256']
d=pd.read_csv(a/'electrical_states.csv',float_precision='round_trip'); u=pd.read_csv(a/'daily_certificate_inputs.csv',dtype=str); sm=pd.read_csv(a/'scenario_summary.csv'); met=pd.read_csv(a/'model_metrics.csv'); fit=json.loads((a/'frozen_fit.json').read_text());
assert len(d)==7680 and not d.duplicated(['physical_case','day','sample','string']).any(); assert len(sm)==28 and len(met)==168 and len(u)==1344
assert (d[['Vmp_V','Imp_A','Pmp_W','Pmp_pu']]>0).all().all(); assert np.isfinite(d.select_dtypes('number')).all().all()
ref=s['reference_string_W']; assert ref==fit['reference_string_W']; assert np.max(np.abs(d.Pmp_W/ref-d.Pmp_pu))<1e-14
assert (d.split==np.where(d.day<=48,'dev',np.where(d.day<=72,'cal','eval'))).all()
cols=['day','sample','string']; base=d[d.physical_case=='H0S0'].sort_values(cols).reset_index(drop=True)
checks=0
for case,grp in d.groupby('physical_case'):
 x=grp.sort_values(cols).reset_index(drop=True); assert len(x)==1920 and x[cols].equals(base[cols]); assert np.array_equal(x[['G_W_m2','Tamb_C']],base[['G_W_m2','Tamb_C']]);
 heat=(case[1]=='1')&(x.day>=73)&((x.day-73)%3==0)&(x.string=='A'); shade=(case[3]=='1')&(x.day>=73)&((x.day-73)%4==0)&(x.string=='A');
 assert np.array_equal(x.heated,heat.astype(int)) and np.array_equal(x.shaded_substrings,shade.astype(int)); assert np.max(np.abs(x.Tcell_C-np.where(x.string=='A',x.Tamb_C+.028*x.G_W_m2+10*heat,x.Tamb_C+.036*x.G_W_m2-5)))<1e-11
 same=~(heat|shade); assert np.array_equal(x.loc[same,['Vmp_V','Imp_A','Pmp_W']],base.loc[same,['Vmp_V','Imp_A','Pmp_W']]); assert (x.Pmp_W<=base.Pmp_W+1e-8).all(); checks+=len(x)
# Independently recover OLS with QR, then calibration corrections. Use original unrounded electrical ledger.
b=base.pivot(index=['day','sample'],columns='string',values='Pmp_pu').to_numpy(); a0=base[base.string=='A']; G=a0.G_W_m2.to_numpy()/1000; T=a0.Tamb_C.to_numpy()-25
X={'A':G[:,None],'B':np.column_stack((G,G*T,G*(G-1)))}; pred={}; maxcoef=0.; maxfit=0.
for name,x in X.items():
 q,R=np.linalg.qr(x[:384],mode='reduced'); co=np.linalg.solve(R,q.T@b[:384]); maxcoef=max(maxcoef,float(np.max(np.abs(co-np.array(fit['coefficients'][name]))))); pred[name]=(x@co).reshape(120,8,2).mean(1)
assert maxcoef<1e-12
true=b.reshape(120,8,2).mean(1); pc=pred['B'][48:72]; yc=true[48:72]; e=yc-pc; cc={'ratio':yc.mean(0)/pc.mean(0),'mean':e.mean(0),'median':np.median(e,axis=0),'ls':(yc*pc).sum(0)/(pc**2).sum(0)}; assert all(np.max(np.abs(v-np.array(fit['calibration_corrections'][k])))<1e-12 for k,v in cc.items()); P=pred['B'][72:]; pv={'A':pred['A'][72:],'B':P,'ratio':P*cc['ratio'],'mean':P+cc['mean'],'median':P+cc['median'],'ls':P*cc['ls']}
for k,v in pv.items():maxfit=max(maxfit,float(np.max(np.abs(v-np.asarray(fit['predictions_evaluation_daily'][k],float)))))
assert maxfit<6e-13
physical=d[d.split=='eval'].groupby(['physical_case','day','string']).Pmp_pu.mean().unstack('string'); allv=[]; metrics=0; maxdaily=0.; minmargin=float('inf'); maxmetric=0.
for row in sm.itertuples():
 z=u[u.case==row.case].sort_values('evaluation_day',key=lambda c:c.astype(int)); truth=physical.loc[row.physical_case].to_numpy(); labels=truth*(1+row.gain_amp*np.array([row.gain_A_direction,row.gain_B_direction]));
 for col,expected in [(('physical_A','physical_B'),truth),(('label_A','label_B'),labels)]: maxdaily=max(maxdaily,float(np.max(np.abs(z[list(col)].astype(float).to_numpy()-expected))))
 assert maxdaily<6e-13
 mar=np.array([[float(F(v)) for v in z[c]] for c in ['margin_B','margin_ratio','margin_mean','margin_median','margin_ls']]); assert np.all(mar>0,axis=0).sum()+np.all(mar<0,axis=0).sum()==48; minmargin=min(minmargin,float(abs(mar).min()));
 for k,v in pv.items():
  m=met[(met.case==row.case)&(met.model==k)].iloc[0]; ix=v.argmax(1); t=np.arange(48); rg=100*(1-labels[t,ix]/labels.max(1)); rr=100*(1-truth[t,ix]/truth.max(1)); errors=[abs(float(np.abs(v-labels).mean())-m.daily_MAE_label_pu),abs(rg.mean()-m.mean_label_regret_percent),abs(rr.mean()-m.mean_physical_regret_percent)]; maxmetric=max(maxmetric,*errors); assert np.count_nonzero(rg<=2+1e-12)==m.accepted_label and np.count_nonzero(rr<=2+1e-12)==m.accepted_physical and np.count_nonzero(ix!=labels.argmax(1))==m.wrong_label; metrics+=1
 allv.append(row.full_hull_verdict)
assert maxmetric<1e-10
out={'status':'PASS','scope':'independent electrical-ledger to frozen daily audit; numerical cross-check of model, not field validation','electrical_rows':checks,'daily_rows':len(u),'model_metric_rows':metrics,'max_ols_coefficient_abs_difference':maxcoef,'max_daily_prediction_abs_difference_pu':maxfit,'max_physical_or_label_abs_difference_pu':maxdaily,'max_metric_abs_difference':maxmetric,'min_abs_vertex_margin_pu':minmargin,'scenario_verdict_counts':{k:allv.count(k) for k in sorted(set(allv))},'uniform_sign_distinct_days':48,'no_gain_scenarios':sm[sm.gain_amp==0][['physical_case','physical_leader_changes_vs_control','daily_strict_lower','full_hull_verdict']].to_dict('records')}
print(json.dumps(out,indent=2)); Path(sys.argv[2]).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')

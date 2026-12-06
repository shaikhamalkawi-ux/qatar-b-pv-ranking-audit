"""SIM1 research-only numerical PV experiment; protocol is frozen before outcome inspection."""
import argparse, csv, hashlib, json, math, platform, sys
from pathlib import Path
from fractions import Fraction as F
import numpy as np
import pandas as pd
import scipy
from scipy.constants import value
from scipy.special import wrightomega
from scipy.optimize import brentq, minimize_scalar
from functools import lru_cache

ROOT=Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
def dump(path,obj): Path(path).write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n')
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise AssertionError(msg)

def simulate(protocol,out,require_pvlib=False):
    c=json.loads(Path(protocol).read_text()); m=c['module']; d=c['design']; q=c['audit']; a=c['verification']; out=Path(out);out.mkdir(parents=True,exist_ok=True)
    require(c['protocol']=='Qatar_B_R31_SIM1_v1','wrong protocol')
    ns=m['modules_per_string']*m['substrings_per_module']; drop=m['bypass_drop_V']; k=value('Boltzmann constant in eV/K'); T0=298.15
    try:
        import pvlib
        if pvlib.__version__!=a['pvlib_version']: raise RuntimeError(f'Expected pvlib {a["pvlib_version"]}, got {pvlib.__version__}')
    except Exception as e:
        if require_pvlib: raise RuntimeError('External-library gate not available') from e
        pvlib=None; pvlib_error=str(e)
    else: pvlib_error=None
    checks={'mpp_states':0,'dense_max_relative_gap':0.,'max_direct_root_voltage_error_V':0.,'direct_root_voltage_checks':0,'max_power_balance_abs_W':0.,'pvlib_voltage_checks':0,'pvlib_mpp_checks':0,'pvlib_max_voltage_abs_error_V':0.,'pvlib_max_mpp_relative_error':0.,'pvlib_parameter_checks':0,'pvlib_max_parameter_relative_error':0.}
    def params(G,T):
        tk=T+273.15; eg=m['Eg_ref_eV']*(1+m['dEgdT_per_K']*(T-25))
        p=np.array([G/1000*(m['IL_ref_A']+m['alpha_sc_A_per_K']*(T-25)),m['I0_ref_A']*(tk/T0)**3*np.exp(m['Eg_ref_eV']/(k*T0)-eg/(k*tk)),m['Rs_ohm'],m['Rsh_ref_ohm']*1000/G,m['a_ref_V']*tk/T0])
        require(np.isfinite(p).all() and (p>0).all(),'parameter domain')
        if pvlib is not None:
            pp=np.array(pvlib.pvsystem.calcparams_desoto(G,T,m['alpha_sc_A_per_K'],m['a_ref_V'],m['IL_ref_A'],m['I0_ref_A'],m['Rsh_ref_ohm'],m['Rs_ohm'],EgRef=m['Eg_ref_eV'],dEgdT=m['dEgdT_per_K']))
            rel=float(np.max(np.abs((p-pp)/p))); checks['pvlib_parameter_checks']+=5;checks['pvlib_max_parameter_relative_error']=max(checks['pvlib_max_parameter_relative_error'],rel);require(rel<1e-6,'pvlib parameter disagreement')
        return tuple(p)
    def raw_v(I,p):
        il,i0,rs,rsh,aa=p; D=il+i0-np.asarray(I); z=np.log(i0*rsh/aa)+rsh*D/aa
        return rsh*D-aa*wrightomega(z)-np.asarray(I)*rs
    def direct_root_v(I,p):
        il,i0,rs,rsh,aa=p;D=il+i0-I
        f=lambda vd: i0*np.exp(np.clip(vd/aa,-745,700))+vd/rsh-D
        lo=min(-1.,rsh*D-1.); hi=max(1.,aa*np.log(max(D,0.)/i0+1)+1.)
        return brentq(f,lo,hi,xtol=1e-12)-I*rs
    def raw_dv(I,p):
        il,i0,rs,rsh,aa=p;vd=raw_v(I,p)+I*rs
        return -1/(i0/aa*np.exp(vd/aa)+1/rsh)-rs
    def lib_v(I,p): return np.asarray(pvlib.pvsystem.v_from_i(I,*p,method='lambertw'))
    def build_groups(G,T,shade):
        return [(ns-shade,params(G,T))]+([(shade,params(G*d['shade_G_factor'],T))] if shade else [])
    def solve(groups,backend='local'):
        raw=raw_v if backend=='local' else lib_v
        upper=max(p[0] for n,p in groups)+1.
        def voltage(I): return sum(n*np.maximum(raw(I,p),-drop) for n,p in groups)
        def power(I): return I*voltage(I)
        require(float(voltage(0))>0 and float(voltage(upper))<0,'MPP current bracket')
        cuts=sorted(set([0.,upper]+[brentq(lambda I:float(raw(I,p))+drop,0.,upper,xtol=1e-12) for n,p in groups]))
        candidates=list(cuts)
        for lo,hi in zip(cuts[:-1],cuts[1:]):
            if hi-lo<1e-12:continue
            if backend=='local':
                active=[(n,p) for n,p in groups if raw_v((lo+hi)/2,p)>-drop]
                deriv=lambda I:float(voltage(I)+I*sum(n*raw_dv(I,p) for n,p in active))
                if deriv(lo)>0 and deriv(hi)<0: candidates.append(brentq(deriv,lo,hi,xtol=1e-12))
            else:
                fit=minimize_scalar(lambda I:-float(power(I)),bounds=(lo,hi),method='bounded',options={'xatol':1e-11});require(fit.success,'pvlib interval optimization');candidates.append(float(fit.x))
        i=max(candidates,key=power);v=float(voltage(i));p=float(i*v)
        require(np.isfinite([i,v,p]).all() and i>0 and v>0 and p>0,'invalid MPP')
        return i,v,p,upper,voltage
    @lru_cache(maxsize=None)
    def state(G,T,shade):
        groups=build_groups(G,T,shade); i,v,p,hi,voltage=solve(groups);checks['mpp_states']+=1
        cur=np.linspace(0,hi,a['dense_current_points']);vg=voltage(cur);dg=float(np.max(cur*vg));gap=max(0.,(p-dg)/p);checks['dense_max_relative_gap']=max(checks['dense_max_relative_gap'],gap);require(dg<=p*(1+1e-9) and gap<=a['dense_relative_mpp_gap_max'],'dense-grid MPP gate')
        for n,par in groups:
            pts=[0.,i,par[0]*.8,par[0]*1.05,hi]
            for x in pts:
                err=abs(float(raw_v(x,par))-direct_root_v(x,par));checks['direct_root_voltage_checks']+=1;checks['max_direct_root_voltage_error_V']=max(checks['max_direct_root_voltage_error_V'],err);require(err<=a['direct_root_voltage_atol_V'],'diode equation cross-check')
            if pvlib is not None:
                x=np.array(pts);err=float(np.max(np.abs(raw_v(x,par)-lib_v(x,par))));checks['pvlib_voltage_checks']+=len(x);checks['pvlib_max_voltage_abs_error_V']=max(checks['pvlib_max_voltage_abs_error_V'],err);require(err<=a['pvlib_voltage_atol_V'],'pvlib IV cross-check')
        if pvlib is not None:
            il,vl,pl,*_=solve(groups,'pvlib');err=abs(pl-p)/p;checks['pvlib_mpp_checks']+=1;checks['pvlib_max_mpp_relative_error']=max(checks['pvlib_max_mpp_relative_error'],err);require(err<=a['pvlib_mpp_relative_tolerance'],'pvlib MPP cross-check')
        return i,v,p
    ref=state(1000.,25.,0)[2]
    require(state(1000.,25.,1)[2]<ref,'shading sanity check')
    require(state(1000.,45.,0)[2]<ref,'temperature sanity check')
    require(state(600.,25.,0)[2]<ref,'irradiance sanity check')
    rng=np.random.default_rng(d['seed']); ndev=d['development_days'];ncal=d['calibration_days'];nev=d['evaluation_days'];n=ndev+ncal+nev;hours=d['samples_per_day']; start=ndev+ncal
    G=np.clip(rng.uniform(*d['daily_G_scale_uniform'],size=(n,1))*np.array(d['G_profile_W_m2'])[None,:],200.,1200.)
    T=d['ambient_base_C']+d['ambient_day_wave_C']*np.sin(np.arange(n)*2*np.pi/40)+rng.normal(0,d['ambient_noise_sd_C'],n);T=T[:,None]+np.array(d['ambient_hour_offsets_C'])[None,:]
    # Predeclared deterministic scenarios: common weather; no field observations.
    physical={}; electrical=[]
    for heat,shade in [(0,0),(1,0),(0,1),(1,1)]:
        key=f'H{heat}S{shade}'; yy=np.empty((n,hours,2))
        for day in range(n):
            for hour in range(hours):
                g=float(G[day,hour]);ta=float(T[day,hour]);tA=ta+.028*g;tB=ta+.036*g-5
                hd=bool(heat and day>=start and (day-start)%d['heat_every_evaluation_day_modulo']==0);sd=bool(shade and day>=start and (day-start)%d['shade_every_evaluation_day_modulo']==0)
                if hd:tA+=d['heat_A_delta_C']
                for j,t,sh in [(0,tA,int(sd)),(1,tB,0)]:
                    i,v,p=state(g,t,sh); yy[day,hour,j]=p/ref
                    checks['max_power_balance_abs_W']=max(checks['max_power_balance_abs_W'],abs(p-v*i));electrical.append([key,day+1,'dev' if day<ndev else 'cal' if day<start else 'eval',hour+1,'AB'[j],g,ta,t,sh,int(hd and j==0),v,i,p,p/ref])
        physical[key]=yy
    base=physical['H0S0'];require(all(np.array_equal(y[:start],base[:start]) for y in physical.values()),'scenario development/calibration contamination')
    for ky,yy in physical.items():
        require(np.all(yy[:,:,0]<=base[:,:,0]+1e-10),'heat/shade cannot improve A in declared model');require(np.array_equal(yy[:,:,1],base[:,:,1]),'unaffected B changed')
    # R30 public A/B response equations: fit once on baseline development only.
    g=G/1000.;theta=T-25.;XA=g[...,None];XB=np.stack([g,g*theta,g*(g-1)],axis=-1)
    pred={}; coeff={}
    for name,X in [('A',XA),('B',XB)]:
        xx=X[:ndev].reshape(-1,X.shape[-1]);yy=base[:ndev].reshape(-1,2);b,_,rank,_=np.linalg.lstsq(xx,yy,rcond=None);require(rank==X.shape[-1],'design rank');pred[name]=X@b;coeff[name]=b.tolist()
    pcal=pred['B'][ndev:start].mean(axis=1);ycal=base[ndev:start].mean(axis=1);res=ycal-pcal
    cal={'ratio':(ycal.mean(0)/pcal.mean(0)).tolist(),'mean':res.mean(0).tolist(),'median':np.median(res,axis=0).tolist(),'ls':((ycal*pcal).sum(0)/(pcal*pcal).sum(0)).tolist()}
    B=pred['B'][start:].mean(axis=1);V={'B':B,'ratio':B*np.array(cal['ratio']),'mean':B+np.array(cal['mean']),'median':B+np.array(cal['median']),'ls':B*np.array(cal['ls'])};require(all((x>0).all() for x in V.values()),'positive score gate');points={'A':pred['A'][start:].mean(axis=1),**V}
    target=math.ceil(nev*q['target_fraction']);eps=F(str(q['tolerance_percent']))/100;dp=q['decimal_places'];quant=lambda arr:[[F(f'{v:.{dp}f}') for v in row] for row in arr]
    vq={name:quant(x) for name,x in V.items()};margin=[[vq[name][i][0]-vq[name][i][1] for name in q['daily_hull_vertices']] for i in range(nev)]
    def ok(y):return [v>=(1-eps)*max(y) for v in y]
    def success(o,s,weak=False):return (o[0] and (s>=0 if weak else s>0)) or (o[1] and (s<=0 if weak else s<0))
    # Enumerate exact rational boundary and open-cell representatives for the B/ratio slice, then interval DP.
    cuts=sorted(set([F(0),F(1)]+[-r[0]/(r[1]-r[0]) for r in margin if r[1]!=r[0] and 0<-r[0]/(r[1]-r[0])<1]));w=sorted(cuts+[(a+b)/2 for a,b in zip(cuts[:-1],cuts[1:])]);sm=[[r[0]*(1-t)+r[1]*t for r in margin] for t in w]
    def schedule(oks,weak):
        P=np.cumsum(np.array([[0]+[int(success(o,s,weak)) for o,s in zip(oks,sv)] for sv in sm]),axis=1); U=np.zeros((nev,nev+1),int);W=np.zeros_like(U)
        for l in range(nev):
            for h in range(l+1,nev+1):
                z=P[:,h]-P[:,l];W[l,h]=int(z.argmax());U[l,h]=int(z.max())
        K=max(q['change_budgets'])+1;D=np.full((K+1,nev+1),-10000,int);D[0,0]=0;pre=np.full_like(D,-1)
        for k2 in range(1,K+1):
            for h in range(k2,nev+1):
                l=max(range(k2-1,h),key=lambda l:D[k2-1,l]+U[l,h]);D[k2,h]=D[k2-1,l]+U[l,h];pre[k2,h]=l
        vals=[];wit=[]
        for budget in q['change_budgets']:
            j=max(range(1,budget+2),key=lambda j:D[j,nev]);vals.append(int(D[j,nev]));h=nev;blocks=[]
            while j:
                l=int(pre[j,h]);wi=w[W[l,h]];cnt=sum(success(oks[i],margin[i][0]*(1-wi)+margin[i][1]*wi,weak) for i in range(l,h));require(cnt==U[l,h],'exact witness count');blocks.insert(0,{'start_evaluation_day':l+1,'end_evaluation_day':h,'ratio_weight':str(wi),'success':int(cnt)});h=l;j-=1
            require(sum(b['success'] for b in blocks)==vals[-1],'schedule witness');wit.append(blocks)
        return vals,wit
    def point_metrics(y,p,truth):
        idx=p.argmax(1);maxy=y.max(1);rg=100*(1-y[np.arange(nev),idx]/maxy);true_r=100*(1-truth[np.arange(nev),idx]/truth.max(1));return float(np.abs(p-y).mean()),float(rg.mean()),int(np.count_nonzero(rg<=q['tolerance_percent']+1e-12)),int(np.count_nonzero(idx!=y.argmax(1))),float(true_r.mean()),int(np.count_nonzero(true_r<=q['tolerance_percent']+1e-12))
    summaries=[]; metrics=[]; schedules=[]; daily=[]; witnesses={}; gainrows=[]
    # Four physical cases at no gain, plus both directions at every predeclared amplitude.
    for phy,yy in physical.items():
        truth=yy[start:].mean(1);gcases=[(0.,(0,0))]+[(b,tuple(s)) for b in d['label_gain_amplitudes'] for s in d['gain_directions']]
        for amp,di in gcases:
            lab=truth*(1+amp*np.array(di)); tag=f'{phy}_b{amp:g}_s{di[0]:+d}{di[1]:+d}'; yq=quant(lab);oks=[ok(y) for y in yq];trueok=[ok(y) for y in quant(truth)]
            lo=sum(any(success(o,z) for z in r) for o,r in zip(oks,margin));hi=sum(any(success(o,z,True) for z in r) for o,r in zip(oks,margin));clo=max(sum(success(o,r[j]) for o,r in zip(oks,margin)) for j in range(5));L,wl=schedule(oks,False);U,wu=schedule(oks,True);require(L==sorted(L) and U==sorted(U) and all(l<=u<=hi for l,u in zip(L,U)) and L[-1]<=lo,'reachability/schedule bounds')
            f=lambda x: 'ATTAINED' if x>=target else 'EXCLUDED' if hi<target else 'HOLD'
            nom=base[start:].mean(1);changes=int(np.count_nonzero(truth.argmax(1)!=nom.argmax(1)));flip=int(np.count_nonzero(lab.argmax(1)!=truth.argmax(1)));numtie=int(sum(y[0]==y[1] for y in yq));require(not numtie,'observed tie requires new declared policy')
            bmetrics=point_metrics(lab,B,truth)
            summaries.append([tag,phy,amp,di[0],di[1],nev,target,changes,flip,int(np.count_nonzero(lab.argmax(1)!=nom.argmax(1))),bmetrics[2],bmetrics[5],lo,hi,clo,hi,f(clo),L[0],U[0],L[-1],U[-1]])
            for name,p in points.items():metrics.append([tag,name,*point_metrics(lab,p,truth)])
            for j,b in enumerate(q['change_budgets']):schedules.append([tag,b,L[j],U[j],target,'ATTAINED' if L[j]>=target else 'EXCLUDED' if U[j]<target else 'HOLD'])
            witnesses[tag]={'strict':wl,'weak':wu}
            for i,(yt,yl,rr,oo,tt) in enumerate(zip(truth,lab,margin,oks,trueok)):
                daily.append([tag,i+1,*[f'{x:.{dp}f}' for x in yt],*[f'{x:.{dp}f}' for x in yl],int(yt.argmax()),int(yl.argmax()),int(any(success(oo,s) for s in rr)),int(any(success(oo,s,True) for s in rr)),int(any(success(tt,s) for s in rr)),*[str(x) for x in rr]])
    def csvout(name,header,rows):
        with (out/name).open('w',newline='') as f:wr=csv.writer(f,lineterminator='\n');wr.writerow(header);wr.writerows(rows)
    csvout('electrical_states.csv',['physical_case','day','split','sample','string','G_W_m2','Tamb_C','Tcell_C','shaded_substrings','heated','Vmp_V','Imp_A','Pmp_W','Pmp_pu'],electrical)
    csvout('scenario_summary.csv',['case','physical_case','gain_amp','gain_A_direction','gain_B_direction','N','target','physical_leader_changes_vs_control','label_leader_flips_vs_physical','label_leader_changes_vs_control','B_accepted_label','B_accepted_physical','daily_strict_lower','daily_weak_upper','common_vertex_lower','common_daily_upper','full_hull_verdict','pair_common_strict','pair_common_weak','pair_4change_strict','pair_4change_weak'],summaries)
    csvout('model_metrics.csv',['case','model','daily_MAE_label_pu','mean_label_regret_percent','accepted_label','wrong_label','mean_physical_regret_percent','accepted_physical'],metrics)
    csvout('two_vertex_schedule.csv',['case','max_changes','strict_lower','weak_upper','target','verdict'],schedules)
    csvout('daily_certificate_inputs.csv',['case','evaluation_day','physical_A','physical_B','label_A','label_B','physical_leader_index','label_leader_index','label_daily_strict','label_daily_weak','physical_daily_strict','margin_B','margin_ratio','margin_mean','margin_median','margin_ls'],daily)
    dump(out/'schedule_witnesses.json',witnesses);dump(out/'frozen_fit.json',{'coefficients':coeff,'calibration_corrections':cal,'reference_string_W':ref,'design_rank_A':1,'design_rank_B':3,'pair_weight_cell_representatives':len(w),'predictions_evaluation_daily':{k:[[f'{x:.{dp}f}' for x in r] for r in v] for k,v in points.items()}})
    # Curves for representative engineering conditions; sample the full positive-voltage quadrant, no energy claim.
    curves=[]
    for name,g0,t0,sh in [('STC',1000.,25.,0),('heated',1000.,45.,0),('shaded',1000.,25.,1)]:
        gr=build_groups(g0,t0,sh); ii,vv,pp,hi,fn=solve(gr);grid=np.linspace(0,hi,1001);vv2=fn(grid)
        curves += [[name,float(i),float(v),float(i*v)] for i,v in zip(grid,vv2) if v>=0]
    csvout('iv_pv_curves.csv',['condition','I_A','V_V','P_W'],curves)
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,2,figsize=(10,4));cur=pd.DataFrame(curves,columns=['condition','I_A','V_V','P_W'])
    for name,z in cur.groupby('condition',sort=False):ax[0].plot(z.V_V,z.I_A,label=name);ax[1].plot(z.V_V,z.P_W,label=name)
    for x,y in zip(ax,['Current (A)','Power (W)']):x.set(xlabel='String voltage (V)',ylabel=y);x.legend();x.grid(alpha=.2)
    fig.suptitle('Synthetic string I–V and P–V curves (ideal bypass)');fig.tight_layout();fig.savefig(out/'iv_pv_curves.png',dpi=180);plt.close(fig)
    report={'protocol_sha256':sha(protocol),'status':'PASS_PVLIB_NUMERICAL_GATE' if pvlib is not None else 'LOCAL_MODEL_PILOT_PASS_EXTERNAL_LIBRARY_PENDING','python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'pandas':pd.__version__,'pvlib':None if pvlib is None else pvlib.__version__,'pvlib_unavailable_reason':pvlib_error,'scenario_count':len(summaries),'evaluation_days_per_scenario':nev,'shared_weather_not_independent':True,'development_days':ndev,'calibration_days':ncal,'samples_per_day':hours,'reference_string_W':ref,'physical_cases':len(physical),'electrical_state_rows':len(electrical),'checks':checks,'limits':c['limits'],'new_manuscript_result_admitted':False}
    dump(out/'SIM1_RESULT.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--protocol',default=str(ROOT/'protocol.json'));p.add_argument('--out',required=True);p.add_argument('--require-pvlib',action='store_true');args=p.parse_args();print(json.dumps(simulate(args.protocol,args.out,args.require_pvlib),indent=2))

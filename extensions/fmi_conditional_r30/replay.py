import os
os.environ.setdefault('OMP_NUM_THREADS','2')
from pathlib import Path
import csv, json, hashlib, math, itertools, traceback, sys
from collections import defaultdict
from fractions import Fraction as F
from decimal import Decimal, localcontext
from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn import __version__ as sklearn_version
COLS=['pv_str_1','pv_str_2','pv_inv_in','GLOBA_PT1M_AVG(:31)','TA_PT1M_AVG(:31)','TTECH_PT1M_AVG(:32)','TTECH_PT1M_AVG(:33)','dataQC','vis_SnoP']
RATINGS={'Helsinki':np.array([10500,10500]),'Kuopio':np.array([9880,10400])}
SPLITS=[2019,2020,2021]; MODES=['as_recorded','source_qc']
HGB=dict(max_iter=100,max_leaf_nodes=7,min_samples_leaf=5,learning_rate=.05,l2_regularization=1,early_stopping=False,random_state=0)

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()
def header_row(p):
    with open(p,encoding='utf-8-sig',newline='') as f:
        for i,l in enumerate(f):
            if l.startswith('utctime;'):return i
            if i>200:break
    raise ValueError('Source header not found')
def canon(t):return t.strftime('%Y%m%dT%H%M%S')
def digest(t):return hashlib.sha256('\n'.join(t).encode()).hexdigest()
def load(p):
    n=header_row(p);a=pd.read_csv(p,sep=';',header=n,usecols=['utctime']+COLS,encoding='utf-8-sig',dtype={'utctime':str},float_precision='round_trip',low_memory=False)
    t=pd.DatetimeIndex(pd.to_datetime(a.pop('utctime'),format='mixed',utc=True,errors='raise'));assert not t.hasnans and t.is_unique and t.is_monotonic_increasing and (t.asi8%60_000_000_000==0).all(),'invalid/nonminute/repeated/unordered source time'
    a.index=t
    for c in COLS:a[c]=pd.to_numeric(a[c],errors='coerce')
    return a.loc[a.index.year.isin(SPLITS)],len(a)
def mask_frames(a,site,mode):
    p0=RATINGS[site];z=a;funnel=[]
    def mark(name,q):
        for yr in SPLITS:
            r=q[q.index.year==yr];funnel.append(dict(site=site,mode=mode,stage=name,year=yr,minutes=len(r),dates=r.index.normalize().nunique()))
        return q
    mark('clock',z);z=mark('finite',z[np.isfinite(z[COLS[:7]]).all(axis=1)]);z=mark('measured_POA',z[z[COLS[3]].between(200,1200,inclusive='both')]);z=mark('positive_activity',z[(z[COLS[:2]].to_numpy()>p0*.01).all(axis=1)&(z[COLS[2]]>0)])
    if mode=='source_qc':
        z=mark('source_QC_snow',z[(z.dataQC==1)&(z.vis_SnoP==0)])
        if site=='Kuopio':z=mark('documented_fault_excluded',z[z.index<pd.Timestamp('2021-10-22',tz='UTC')])
    z=mark('hour_30',z[z.groupby(z.index.floor('h'))[COLS[0]].transform('size')>=30]);z=mark('day_8h',z[pd.Series(z.index.floor('h'),index=z.index).groupby(z.index.normalize()).transform('nunique')>=8])
    return z,funnel

def daily_support(z,site,mode):
    d=z.index.normalize();p0=RATINGS[site];p=z[COLS[:2]].to_numpy()/p0;Y=pd.DataFrame(p,index=d).groupby(level=0).mean();rows=[]
    for t,q in z.groupby(d,sort=True):
        rows.append(dict(site=site,mode=mode,date=str(t.date()),year=t.year,minutes=len(q),hours=q.index.floor('h').nunique(),sha256=digest([canon(x) for x in q.index]),y1=float(Y.loc[t,0]),y2=float(Y.loc[t,1])))
    return Y,rows

def independent_support(p,site):
    # Separate CSV parsing and dict-based hour/day construction, no pandas masks.
    n=header_row(p);p0=RATINGS[site];h={m:defaultdict(list) for m in MODES};counts=0
    with open(p,encoding='utf-8-sig',newline='') as f:
        for _ in range(n):next(f)
        reader=csv.reader(f,delimiter=';');head=next(reader);idx=[head.index(c) for c in ['utctime']+COLS]
        for row in reader:
            counts+=1;ts=row[idx[0]]
            if ts[:4] not in ('2019','2020','2021'):continue
            try:
                t=datetime.strptime(ts,'%Y%m%dT%H%M%S')
            except ValueError:
                t=datetime.fromisoformat(ts.replace('Z','+00:00'))
                if t.utcoffset() is not None:assert t.utcoffset().total_seconds()==0
            k=canon(t)
            try:a=[float(row[i]) for i in idx[1:8]]
            except (ValueError,IndexError):continue
            if not all(map(math.isfinite,a)):continue
            if not (200<=a[3]<=1200 and a[0]>p0[0]*.01 and a[1]>p0[1]*.01 and a[2]>0):continue
            v=(k,a[0]/p0[0],a[1]/p0[1]);h['as_recorded'][k[:11]].append(v)
            try: qc,snow=(float(row[i]) for i in idx[8:10])
            except (ValueError,IndexError):continue
            if qc==1 and snow==0 and not(site=='Kuopio' and k[:8]>='20211022'):h['source_qc'][k[:11]].append(v)
    out={}
    for mode in MODES:
        days=defaultdict(list)
        for k,vals in h[mode].items():
            if len(vals)>=30:days[k[:8]].append(vals)
        ans={}
        for k,hs in days.items():
            if len(hs)<8:continue
            r=sorted(itertools.chain.from_iterable(hs));key=f'{k[:4]}-{k[4:6]}-{k[6:8]}'
            ans[key]=(len(r),len(hs),digest([v[0] for v in r]),math.fsum(v[1] for v in r)/len(r),math.fsum(v[2] for v in r)/len(r))
        out[mode]=ans
    return out,counts

def verify_support(rows,ind):
    assert set(ind)=={r['date'] for r in rows},'independent day-set mismatch'
    for r in rows:
        a=ind[r['date']];assert a[:3]==(r['minutes'],r['hours'],r['sha256']),'independent key mismatch';assert abs(a[3]-r['y1'])<1e-12 and abs(a[4]-r['y2'])<1e-12,'daily mean mismatch'

def corr(p,y,c):
    a=p[c];b=y[c];r=b-a
    assert np.isfinite(a).all() and (a.mean(0)!=0).all() and ((a*a).sum(0)>0).all()
    return np.stack([p,p*b.mean(0)/a.mean(0),p+r.mean(0),p+np.median(r,axis=0),p*(a*b).sum(0)/(a*a).sum(0)],axis=2)
def fmt(x):return format(float(x),'.17g')
def cert(y,v):
    # One row per date, two candidates, k correction vertices. Exact on serialized decimals.
    k=v.shape[2];witnesses=[(i,i) for i in range(k)]+list(itertools.combinations(range(k),2));lower=[0]*len(witnesses);weak_w=[0]*len(witnesses);strict=[];weak=[];accept=[];records=[];zero=0
    for yi,vi in zip(y,v):
        yy=[F(fmt(x)) for x in yi];ok=[50*a>=49*max(yy) for a in yy];m=[F(fmt(a))-F(fmt(b)) for a,b in zip(vi[0],vi[1])];zero+=int(max(m)==0)+int(min(m)==0)
        s=bool(ok[0] and max(m)>0 or ok[1] and min(m)<0);w=bool(ok[0] and max(m)>=0 or ok[1] and min(m)<=0)
        strict.append(s);weak.append(w);accept.append(ok)
        for j,(a,b) in enumerate(witnesses):
            q=m[a]+m[b];lower[j]+=int(ok[0] and q>0 or ok[1] and q<0);weak_w[j]+=int(ok[0] and q>=0 or ok[1] and q<=0)
        # Decimal independent arithmetic: strict/weak, acceptance, each witness.
        with localcontext() as ctx:
            ctx.prec=400;yd=[Decimal(fmt(a)) for a in yi];d=[Decimal(fmt(a))-Decimal(fmt(b)) for a,b in zip(vi[0],vi[1])];o=[100*a>=98*max(yd) for a in yd]
            assert o==ok and s==any(o[j] and max(d if j==0 else [-x for x in d])>0 for j in (0,1)) and w==any(o[j] and max(d if j==0 else [-x for x in d])>=0 for j in (0,1))
            records.append([int(o[0] and (d[a]+d[b])>0 or o[1] and (d[a]+d[b])<0) for a,b in witnesses])
    assert np.array(records).sum(0).tolist()==lower
    best=int(np.argmax(lower));return dict(strict_daily=sum(strict),weak_daily=sum(weak),common_lower=lower[best],common_upper=sum(weak),witness_vertices=[int(i+1) for i in witnesses[best]],zero_margin_candidates=zero,witness_checks=len(y)*len(witnesses),witnesses=[dict(vertices=[int(i+1) for i in pair],strict=n,weak=m) for pair,n,m in zip(witnesses,lower,weak_w)],daily_strict=list(map(int,strict)),daily_weak=list(map(int,weak)),acceptable=np.array(accept,dtype=bool))
def fit(z,Y,rows,site,mode,out):
    days=Y.index;y=Y.to_numpy();dev=days.year==2019;cal=days.year==2020;ev=days.year==2021;counts=[int(x.sum()) for x in [dev,cal,ev]]
    r=dict(site=site,mode=mode,dev_days=counts[0],cal_days=counts[1],eval_days=counts[2],status='HOLD_SPLIT',original_voltage_gate='HOLD_NOT_AVAILABLE')
    if min(counts)<20:return r
    p=z[COLS[:2]].to_numpy()/RATINGS[site];d=z.index.normalize();ds=z.index.year==2019;es=z.index.year==2021;g=z[COLS[3]].to_numpy()/1000;th=z[COLS[4]].to_numpy()-25;Xa=g[:,None];Xb=np.column_stack([g,g*th,g*(g-1)])
    if np.linalg.matrix_rank(Xb[ds])!=3:r['status']='HOLD_DESIGN_RANK';return r
    ca=np.linalg.lstsq(Xa[ds],p[ds],rcond=None)[0];cb=np.linalg.lstsq(Xb[ds],p[ds],rcond=None)[0];A=Xa@ca;B=Xb@cb;ad=pd.DataFrame(A,index=d).groupby(level=0).mean().to_numpy();bd=pd.DataFrame(B,index=d).groupby(level=0).mean().to_numpy();H=np.zeros_like(y)
    # Check independently that OLS training normal equations hold within numeric tolerance.
    for X,C in [(Xa,ca),(Xb,cb)]:
        R=X[ds]@C-p[ds];assert np.linalg.norm(X[ds].T@R) <= 1e-8*max(1,np.linalg.norm(X[ds].T@p[ds]))
    for j in range(2):
        x=np.column_stack([ad[:,j],bd[:,j]]);h=HistGradientBoostingRegressor(**HGB);h.fit(x[dev],y[dev,j]);H[:,j]=h.predict(x)
    if not all(np.isfinite(x).all() and (x.max(1)>0).all() for x in [ad,bd,H]):r['status']='HOLD_NONPOSITIVE_MODEL_MAX';return r
    V=corr(bd,y,cal);U=np.concatenate([V,corr(H,y,cal)],axis=2)
    if not np.isfinite(U).all():r['status']='HOLD_CORRECTIONS';return r
    ey=y[ev];ed=days[ev];n=len(ed);target=(4*n+4)//5;fixed=int(y[cal].mean(0).argmax());ref7=np.full(n,fixed,dtype=int)
    for i in range(1,n):
        if (ed[i]-ed[i-1]).days<=7:ref7[i]=ey[i-1].argmax()
    c1=cert(ey,V[ev]);c2=cert(ey,U[ev]);assert (c1['acceptable']==c2['acceptable']).all();ok=c1['acceptable'];r.update(status='CONDITIONAL_DC_CONTEXT_REPLAY_NOT_MANUSCRIPT_ADMISSION',target=target,eval_minutes=int(es.sum()),observed_ties=int((ey[:,0]==ey[:,1]).sum()),sample_MAE_A=float(np.abs(A[es]-p[es]).mean()),sample_MAE_B=float(np.abs(B[es]-p[es]).mean()),daily_MAE_A=float(np.abs(ad[ev]-ey).mean()),daily_MAE_B=float(np.abs(bd[ev]-ey).mean()),daily_MAE_HGB=float(np.abs(H[ev]-ey).mean()),normal_equations_check='PASS',independent_support_check='PASS',independent_decimal_certificates='PASS')
    for label,acts in [('A',ad[ev].argmax(1)),('B',bd[ev].argmax(1)),('HGB',H[ev].argmax(1)),('fixed',np.full(n,fixed)),('prior7',ref7)]:
        r[label+'_success']=int(ok[np.arange(n),acts].sum());r[label+'_regret_pct']=float(np.mean(100*(1-ey[np.arange(n),acts]/ey.max(1))));r[label+'_wrong']=int((acts!=ey.argmax(1)).sum())
    stem=f'{site}_{mode}'
    for label,cr in [('original',c1),('expanded',c2)]:
        for key in ['strict_daily','weak_daily','common_lower','common_upper','witness_vertices','zero_margin_candidates','witness_checks']:r[label+'_'+key]=cr[key]
        r[label+'_verdict']='ATTAINED' if cr['common_lower']>=target else 'EXCLUDED' if cr['common_upper']<target else 'HOLD'
        pd.DataFrame(cr['witnesses']).to_csv(out/f'{stem}_{label}_common_witnesses.csv',index=False)
    # Preserve arrays with complete row-level exact decimal representation and chronological split.
    df=pd.DataFrame(dict(date=[str(t.date()) for t in days],year=days.year,y1=y[:,0],y2=y[:,1],A1=ad[:,0],A2=ad[:,1],B1=bd[:,0],B2=bd[:,1],HGB1=H[:,0],HGB2=H[:,1]));
    for j in range(2):
        for k in range(U.shape[2]):df[f'V{k+1}_candidate{j+1}']=U[:,j,k]
    df.to_csv(out/f'{stem}_daily_arrays.csv',index=False,float_format='%.17g')
    pd.DataFrame(dict(date=[str(t.date()) for t in ed],acceptable_1=ok[:,0].astype(int),acceptable_2=ok[:,1].astype(int),prior7=ref7+1,original_strict=c1['daily_strict'],original_weak=c1['daily_weak'],expanded_strict=c2['daily_strict'],expanded_weak=c2['daily_weak'])).to_csv(out/f'{stem}_evaluation_ledger.csv',index=False)
    (out/f'{stem}_coefficients.json').write_text(json.dumps(dict(A=ca.tolist(),B=cb.tolist(),HGB=HGB),indent=2))
    return r

def run_site(p,site,out):
    out.mkdir(parents=True,exist_ok=True);a,n=load(p);ind,n2=independent_support(p,site);assert n==n2;res=[]
    for mode in MODES:
        z,funnel=mask_frames(a,site,mode);Y,rows=daily_support(z,site,mode);verify_support(rows,ind[mode]);stem=f'{site}_{mode}'
        pd.DataFrame(funnel).to_csv(out/f'{stem}_support_funnel.csv',index=False);pd.DataFrame(rows,columns=['site','mode','date','year','minutes','hours','sha256','y1','y2']).to_csv(out/f'{stem}_support.csv',index=False,float_format='%.17g')
        try:r=fit(z,Y,rows,site,mode,out)
        except Exception as e:r=dict(site=site,mode=mode,status='HOLD_COMPUTATION_ERROR',error=str(e),traceback=traceback.format_exc())
        r.update(source_rows=n,source_sha256=sha(p),independent_support_check='PASS');res.append(r)
    return res

if __name__=='__main__':
    import argparse
    q=argparse.ArgumentParser();q.add_argument('--raw-dir',required=True,type=Path);q.add_argument('--out',required=True,type=Path);args=q.parse_args();ans=[]
    for site in RATINGS:
        try:ans.extend(run_site(args.raw_dir/f'FMI_{site}_PV.csv',site,args.out))
        except Exception as e:ans.append(dict(site=site,status='HOLD_SOURCE_OR_SUPPORT_ERROR',error=str(e),traceback=traceback.format_exc()))
    (args.out/'SC3_results.json').write_text(json.dumps(ans,indent=2));print(json.dumps(ans,indent=2))

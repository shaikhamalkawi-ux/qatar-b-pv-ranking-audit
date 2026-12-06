import tempfile,sys
from pathlib import Path
import pandas as pd,numpy as np
from replay import *

def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'sample.csv';out=Path(td)/'out';rng=np.random.default_rng(314159);chunks=[]
        for year in SPLITS:
            for day in range(1,25):
                # 8 hours x 30 measured minutes, with varying irradiance and ambient.
                times=pd.date_range(f'{year}-06-{day:02} 08:00',periods=8*60,freq='min',tz='UTC');times=times[times.minute<30];i=np.arange(len(times));g=500+200*np.sin(i/31)+day*3;ambient=10+day/3+3*np.cos(i/17);x=(g/1000)*(0.8-.002*(ambient-25))
                a=pd.DataFrame({'utctime':times.strftime('%Y%m%dT%H%M%S'),COLS[0]:10500*x*(1+0.01*np.sin(day)),COLS[1]:10500*x*(1-0.01*np.sin(day)),COLS[2]:21000*x,COLS[3]:g,COLS[4]:ambient,COLS[5]:ambient+10,COLS[6]:ambient+12,'dataQC':1,'vis_SnoP':0});chunks.append(a)
        df=pd.concat(chunks,ignore_index=True)
        # One failed qualifying hour: one out-of-range POA sample, day drops below eight qualifying hours.
        df.loc[0,COLS[3]]=199
        # One date fails QC only, not as-recorded.
        df.loc[(df.utctime.str.startswith('20200602')),'dataQC']=2
        with p.open('w') as f:f.write('# synthetic test; not scientific data\n');df.to_csv(f,sep=';',index=False)
        r=run_site(p,'Helsinki',out);assert len(r)==2 and all(x['status'].startswith('CONDITIONAL') for x in r);assert r[0]['dev_days']==23 and r[0]['cal_days']==24 and r[1]['cal_days']==23 and r[0]['eval_days']==24
        # Exact 2% threshold and equality strict/weak separation.
        q=cert(np.array([[1.,.98],[1.,.8],[1.,.8]]),np.array([[[1.,1.],[1.,1.]],[[1.,1.],[.5,.6]],[[.5,.5],[1.,1.]]]))
        assert q['strict_daily']==1 and q['weak_daily']==2 and q['common_lower']==1
        # No data fabrication on empty gate.
        a,_=load(p);a[COLS[3]]=0.;z,f=mask_frames(a,'Helsinki','as_recorded');Y,rows=daily_support(z,'Helsinki','as_recorded');assert not rows;assert fit(z,Y,rows,'Helsinki','as_recorded',out)['status']=='HOLD_SPLIT'
        print('SYNTHETIC_SELFTEST_PASS',[(x['mode'],x['dev_days'],x['cal_days'],x['eval_days']) for x in r])
if __name__=='__main__':main()

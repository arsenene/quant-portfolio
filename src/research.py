"""Reconstruct benchmark-relative tests from monthly, point-in-time signal records."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
raw=ROOT/'data/raw/krx_20261221'
data=json.loads((ROOT/'frontend/app/results.json').read_text('utf8'))
codes=data['codes']
runs=data['runs']
days=pd.DatetimeIndex([d[0] for d in runs['base']['days']])
prices={c:pd.read_parquet(raw/'ohlcv'/(c+'.parquet')) for c in codes}
panel=lambda key:pd.DataFrame({c:p[key] for c,p in prices.items()},index=days).fillna(0).to_numpy(float)
opens,closes=panel('open'),panel('close')
official={}
for idx in ('1001','1028'):
    df=pd.read_csv(raw/f'index_{idx}.csv',index_col=0,parse_dates=True).loc[days]
    assert df.index.equals(days) and df['종가'].gt(0).all()
    official[idx]=df['종가'].to_numpy()/df['시가'].iloc[0]
div=np.zeros_like(closes)
coverage=0
unknown=[]
for j,c in enumerate(codes):
    file=raw/'income'/(c+'.json')
    if not file.exists():
        unknown.append(c)
        continue
    obj=json.loads(file.read_text())
    coverage+=1
    for event in obj['div'].values():
        day=pd.Timestamp(event['date'],unit='s',tz='UTC').tz_convert('Asia/Seoul').tz_localize(None).normalize()
        if day<days[0] or day>days[-1]:continue
        price=obj['close'].get(str(day.date()))
        if day not in days or not price or not 0<event['amount']/price<.3:
            raise ValueError((c,day,event['amount'],price))
            continue
        i=days.get_loc(day)
        div[i,j]+=closes[i,j]*event['amount']/price
print('coverage',coverage,unknown,'events',np.count_nonzero(div))
assert coverage==len(codes)
def constrained(target,benchmark,bound):
    # Project onto the long-only simplex with benchmark-relative box constraints.
    low=np.maximum(0,benchmark-bound)
    high=benchmark+bound
    lo,hi=-1.,1.
    for _ in range(60):
        midpoint=(lo+hi)/2
        out=np.clip(target+midpoint,low,high)
        if out.sum()>1:hi=midpoint
        else:lo=midpoint
    assert np.isclose(out.sum(),1) and max(abs(out-benchmark))<=bound+1e-10
    return out
def simulate(kind,exclude=(),limit=None,income=False):
    orders={}
    for tr in runs['base']['months']:
        z=[row for row in tr['rows'] if row[3]>0 and row[0] not in exclude]
        ids=[codes.index(row[0]) for row in z]
        benchmark=np.array([row[3] for row in z])
        benchmark/=benchmark.sum()
        def score(j,sign):
            s=pd.Series([r[j]*sign for r in z])
            return (s.rank().to_numpy()-1)/(len(z)-1)
        momentum,stable=score(4,1),score(5,-1)
        factor={'base':.5,'blend':(momentum+stable)/2,'momentum':momentum,'stable':stable}[kind]
        target=benchmark*(.5+factor)
        target/=target.sum()
        if limit:target=constrained(target,benchmark,limit)
        orders[days.get_loc(tr['date'])]=(ids,target)
    shares=np.zeros(len(codes))
    values=[]
    for i,day in enumerate(days):
        credit=shares@div[i] if income else 0.
        if i in orders:
            ids,target=orders[i]
            price=opens[i]
            assert (price[ids]>0).all()
            frozen=(shares>0)&(price<=0)
            before=shares*np.where(frozen,closes[i-1],price)
            free=before[~frozen].sum() if i else 1.
            after=np.where(frozen,before,0.)
            fee=0.
            for _ in range(12):
                after[ids]=(free-fee)*target
                fee=.001*abs(after-before).sum()
            shares[~frozen]=0
            shares[ids]=after[ids]/price[ids]
        value=shares@closes[i]
        if credit:shares*=1+credit/value
        values.append(value+credit)
    return np.array(values)
def yearly(values):
    ends=[values[days.year==y][-1] for y in sorted(set(days.year))]
    return (np.array(ends)/np.array([1]+ends[:-1])-1).tolist()
output={'index':{id:dict(total=v[-1]-1,annual=yearly(v),draw=v[days.get_loc('2026-11-25')]/v[days.get_loc('2026-06-22')]-1) for id,v in official.items()},'events':int(np.count_nonzero(div)),'coverage':coverage,'runs':{}}
for key,r in runs.items():
    baseline=simulate(key)
    assert np.allclose(baseline,[d[1] for d in r['days']],atol=1e-10,rtol=0)
    tests={}
    for k,args in [('full',{}),('common',dict(exclude=['005930'])),('both',dict(exclude=['005930','005935'])),('cap',dict(limit=.02)),('income',dict(income=True))]:
        v=simulate(key,**args)
        tests[k]=float(v[-1]-1)
    output['runs'][key]=dict(annual=yearly(baseline),tests=tests)
    print(key,tests)
out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'frontend/app/research.json'
out.write_text(json.dumps(output,indent=2),encoding='utf8')

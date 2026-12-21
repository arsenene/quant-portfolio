from pathlib import Path
import pandas as pd
import sys, json, math
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'frontend/app/results.json').read_text('utf8'))
snapshot=root/'data/raw'/sys.argv[1]
m=pd.read_csv(snapshot/'universe.csv',dtype={'code':str},parse_dates=['date'])
prices={c:pd.read_parquet(snapshot/'ohlcv'/(c+'.parquet')) for c in data['codes']}
dates=prices['005930'].index
assert set(m.code)==set(prices)
print('universe',len(m),len(prices),m.date.nunique(),m.date.min(),m.date.max())
assert m.groupby('date').code.nunique().eq(50).all()
for code,p in prices.items():
    assert p.index.is_unique and p.index.is_monotonic_increasing
    assert not p.index.difference(dates).size,code
for key,run in data['runs'].items():
    assert pd.DatetimeIndex([d[0] for d in run['days']]).equals(dates[dates>m.date.min()])
    assert len(run['months'])==m.date.nunique()
    assert len(run['weights'])==len(prices)
    old=1.
    for dt,v,fee,pnl in run['days']:
        assert math.isclose(old+sum(pnl)-fee,v,abs_tol=1e-10)
        assert len(pnl)==len(prices)
        old=v
    for tr in run['months']:
        day=pd.Timestamp(tr['signal'])
        assert dates[dates.get_loc(day)+1]==pd.Timestamp(tr['date'])
        pool=m.loc[m.date==day].set_index('code')
        eligible={c for c in pool.index if prices[c].close.reindex(dates[dates<=day][-127:]).gt(0).all() and prices[c].open.get(day,0)>0}
        assert eligible=={r[0] for r in tr['rows'] if r[3]>0}
        assert abs(sum(r[2] for r in tr['rows'])-1)<1e-9
        assert abs(sum(r[3] for r in tr['rows'])-1)<1e-9
        assert abs(tr['cost']-tr['turnover']*.001)<1e-9
    print(key,len(run['days']),round((old-1)*100,4))
for c,p in prices.items():
    moves=p.close.pct_change(fill_method=None)
    for dt,r in moves[moves.abs()>.305].items():
        held=[tr for tr in data['runs']['base']['months'] if tr['date']<=str(dt.date())]
        if held and any(z[0]==c and z[2]>0 for z in held[-1]['rows']):
            print('Check corporate action',c,str(dt.date()),round(r,4))

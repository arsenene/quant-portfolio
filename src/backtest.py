from pathlib import Path
import json,sys
import numpy as np
import pandas as pd
from inputs import read
ROOT=Path(__file__).resolve().parents[1]
m,raw=read(sys.argv[1] if len(sys.argv)>1 else 'krx_20261221')
names=m.groupby('code').name.last().to_dict()
dates=raw['005930'].index
def panel(k):
    return pd.DataFrame({c:v[k] for c,v in sorted(raw.items())},index=dates).where(lambda t:t>0)
op=panel('open')
cl=panel('close')
assert dates.is_unique and dates.is_monotonic_increasing
signals={}
for day,z in m.groupby('date'):
    i=dates.get_loc(day)
    z=z.set_index('code')
    history=cl.loc[:day,z.index].tail(127)
    assert len(history)==127 and len(z)==50 and z.index.is_unique
    good=history.notna().all() & op.loc[day,z.index].notna()
    h=history.loc[:,good]
    mom=h.iloc[-22]/h.iloc[0]-1
    vol=h.tail(64).pct_change(fill_method=None).iloc[1:].std()*np.sqrt(252)
    score=lambda x:(x.rank()-1)/(len(x)-1)
    b=z.loc[h.columns,'marcap']
    b=b/b.sum()
    if i+1==len(dates):raise ValueError('Last signal requires another trading day')
    signals[dates[i+1]]=(day,b,mom,vol,score(mom),score(-vol))
def run(method):
    pos=pd.Series(0.,index=cl.columns)
    nav=1.
    out=[]
    trades=[]
    for date in dates[dates>=min(signals)]:
        prior=pos.copy()
        cost=0.
        if date in signals:
            d,b,mom,vol,a,l=signals[date]
            factor={'blend':(a+l)/2,'momentum':a,'stable':l,'base':a*0+.5}[method]
            target=b*(.5+factor)
            target=target/target.sum()
            price=op.loc[date]
            locked=(pos>0)&price.isna()
            assert not price[target.index].isna().any(), ('Open unavailable',date)
            at_open=pos*price.fillna(cl.loc[d]).fillna(0)
            total=at_open.sum() if pos.sum() else 1.
            free=total-at_open[locked].sum()
            old=at_open/total
            for _ in range(12):
                new=target.reindex(pos.index,fill_value=0)*(free-cost)
                new[locked]=at_open[locked]
                cost=(new-at_open).abs().sum()*.001
            pos=new.div(price).fillna(0.)
            pos[locked]=prior[locked]
            assert abs(new.sum()+cost-total)<1e-9
            def val(x,c):return float(x[c]) if c in x else None
            trades.append(dict(signal=str(d.date()),date=str(date.date()),cost=cost/total,
                turnover=(new-at_open).abs().sum()/total,rows=[
                [c,old[c],new[c]/new.sum(),b.get(c,0),val(mom,c),val(vol,c),val(factor,c),bool(locked[c])]
                for c in pos.index if old[c]>0 or new[c]>0]))
            change=prior*(price-cl.loc[d])+pos*(cl.loc[date]-price)
            change[locked]=prior[locked]*(cl.loc[date]-cl.loc[d])[locked]
        else:
            change=pos*(cl.loc[date]-last)
        last=cl.loc[date]
        assert last[pos>0].notna().all(), (date, last[(pos>0)&last.isna()].index.tolist())
        holdings=(pos*last).fillna(0)
        value=holdings.sum()
        assert abs(value-nav-change.sum()+cost)<1e-8 and value>0
        out.append([str(date.date()),float(value),float(cost),[float(change.get(c,0)) if pd.notna(change.get(c)) else 0 for c in names]])
        nav=value
    print(method,nav,len(out),len(trades))
    return dict(days=out,months=trades,weights=(holdings/nav).reindex(list(names)).tolist())
data=dict(names=list(names.values()),codes=list(names),runs={k:run(k) for k in ['blend','momentum','stable','base']})
dest=ROOT/'frontend/app/results.json'
tmp=dest.with_suffix('.tmp')
tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')

tmp.replace(dest)

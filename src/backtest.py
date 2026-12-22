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
open_prices=panel('open')
close_prices=panel('close')
assert dates.is_unique and dates.is_monotonic_increasing
signals={}
for day,universe in m.groupby('date'):
    i=dates.get_loc(day)
    universe=universe.set_index('code')
    history=close_prices.loc[:day,universe.index].tail(127)
    assert len(history)==127 and len(universe)==50 and universe.index.is_unique
    good=history.notna().all() & open_prices.loc[day,universe.index].notna()
    h=history.loc[:,good]
    momentum_return=h.iloc[-22]/h.iloc[0]-1
    volatility=h.tail(64).pct_change(fill_method=None).iloc[1:].std()*np.sqrt(252)
    score=lambda x:(x.rank()-1)/(len(x)-1)
    benchmark=universe.loc[h.columns,'marcap']
    benchmark=benchmark/benchmark.sum()
    if i+1==len(dates):raise ValueError('Last signal requires another trading day')
    signals[dates[i+1]]=(day,benchmark,momentum_return,volatility,score(momentum_return),score(-volatility))
def run(method):
    pos=pd.Series(0.,index=close_prices.columns)
    nav=1.
    out=[]
    trades=[]
    for date in dates[dates>=min(signals)]:
        prior=pos.copy()
        cost=0.
        if date in signals:
            signal_day,benchmark,momentum_return,volatility,momentum_rank,low_vol_rank=signals[date]
            factor={'blend':(momentum_rank+low_vol_rank)/2,'momentum':momentum_rank,'stable':low_vol_rank,'base':momentum_rank*0+.5}[method]
            target=benchmark*(.5+factor)
            target=target/target.sum()
            price=open_prices.loc[date]
            locked=(pos>0)&price.isna()
            assert not price[target.index].isna().any(), ('Open unavailable',date)
            at_open=pos*price.fillna(close_prices.loc[signal_day]).fillna(0)
            total=at_open.sum() if pos.sum() else 1.
            free=total-at_open[locked].sum()
            old=at_open/total
            # Costs reduce investable capital, which changes turnover. Solve for both.
            for _ in range(12):
                new=target.reindex(pos.index,fill_value=0)*(free-cost)
                new[locked]=at_open[locked]
                cost=(new-at_open).abs().sum()*.001
            pos=new.div(price).fillna(0.)
            pos[locked]=prior[locked]
            assert abs(new.sum()+cost-total)<1e-9
            def val(x,c):return float(x[c]) if c in x else None
            trades.append(dict(signal=str(signal_day.date()),date=str(date.date()),cost=cost/total,
                turnover=(new-at_open).abs().sum()/total,rows=[
                [c,old[c],new[c]/new.sum(),benchmark.get(c,0),val(momentum_return,c),val(volatility,c),val(factor,c),bool(locked[c])]
                for c in pos.index if old[c]>0 or new[c]>0]))
            change=prior*(price-close_prices.loc[signal_day])+pos*(close_prices.loc[date]-price)
            change[locked]=prior[locked]*(close_prices.loc[date]-close_prices.loc[signal_day])[locked]
        else:
            change=pos*(close_prices.loc[date]-last)
        last=close_prices.loc[date]
        assert last[pos>0].notna().all(), (date, last[(pos>0)&last.isna()].index.tolist())
        holdings=(pos*last).fillna(0)
        value=holdings.sum()
        assert abs(value-nav-change.sum()+cost)<1e-8 and value>0
        out.append([str(date.date()),float(value),float(cost),[float(change.get(c,0)) if pd.notna(change.get(c)) else 0 for c in names]])
        nav=value
    print(method,nav,len(out),len(trades))
    return dict(days=out,months=trades,weights=(holdings/nav).reindex(list(names)).tolist())
data=dict(names=list(names.values()),codes=list(names),runs={k:run(k) for k in ['blend','momentum','stable','base']})
# A separate historical replay must never overwrite the deployed snapshot.
if len(sys.argv)>2:
    if sys.argv[2:]!=['--local-replay'] or sys.argv[1]!='history_replay':
        raise ValueError('Unsupported replay arguments')
    dest=ROOT/'data/raw'/sys.argv[1]/'replay.json'
else:
    dest=ROOT/'frontend/app/results.json'
tmp=dest.with_suffix('.tmp')
tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')

tmp.replace(dest)

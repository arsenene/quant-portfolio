"""Compare all portfolios with identical entry and valuation dates.
Reads the KRX-corrected snapshot in data/raw/krx_20261221 and writes frontend/app/enhanced.json."""
from audit_prices import ROOT,RAW,SRC,CACHE,correct,get_krx
OUT=RAW/'matched'
from enhanced import targets,MODES,stats,total
import pandas as pd
import numpy as np
import json

def prices():
    kr=get_krx()
    frames={}
    events=[]
    existing=set()
    for f in (RAW/'replication/prices').glob('*.parquet'):
        existing.add(f.stem)
    for f in sorted(CACHE.glob('full_*.parquet')):
        c=f.stem[5:]
        s=pd.read_parquet(f)
        s.columns=['open','close','volume']
        if c in kr.index.levels[0]:
            s,_,e=correct(c,s,kr)
            events+=e
        frames[c]=s
    assert not (existing-set(frames)),existing-set(frames)
    print('adjustments',len(events),events[:6])
    for f in (SRC/'ohlcv').glob('*.parquet'):
        c=f.stem
        df=pd.read_parquet(f)
        if c not in frames:raise ValueError(c)
        if not np.allclose(df.close.reindex(frames[c].index),frames[c].close,equal_nan=True):
            print('snapshot discrepancy',c)
        frames[c]=df.assign(volume=frames[c].volume)
    cal=frames['005930'].index
    # Value the exchange claim from the effective date. Sell at the next monthly
    # open after new shares list, without assuming liquidity while suspended.
    for code, start, sale, ratio in [('000060','2023-02-01','2023-03-03',1.2657378),
                                     ('008560','2023-04-05','2023-05-03',.1607327),
                                     ('010620','2025-12-01','2026-01-05',.4059146),
                                     ('042670','2026-01-01','2026-02-03',.1621707)]:
        claim=frames[code].reindex(cal).astype(float)
        successor=frames[{'010620':'329180','042670':'267270'}.get(code,'138040')].loc[start:sale]
        claim.loc[successor.index,'close']=successor.close*ratio
        claim.loc[successor.index,'open']=0.
        claim.loc[successor.index,'volume']=0.
        claim.loc[sale,'open']=successor.loc[sale,'open']*ratio
        claim.loc[sale,'volume']=successor.loc[sale,'volume']
        frames[code]=claim
    cash=frames['003410'].reindex(cal).astype(float)
    cash.loc['2024-06-21':'2024-08-02','close']=7000.
    cash.loc['2024-08-02',['open','volume']]=[7000.,1.]
    frames['003410']=cash
    return [pd.DataFrame({c:x[k] for c,x in frames.items()},index=cal) for k in ['open','close','volume']]

def simulate(code,op,cl,volume,universe,index,fee=.001):
    calendar=index.index
    signals=calendar.to_series().groupby(calendar.to_period('M')).first().tolist()
    previous=None
    turns=[]
    paths=[]
    locks=[]
    incomplete=[]
    for day in signals:
        entry=calendar[calendar.get_loc(day)+1]
        last=signals[signals.index(day)+1] if day!=signals[-1] else calendar[-1]
        if code=='top50':
            weights=universe.loc[universe.date==day].set_index('code').marcap
            good=cl.loc[:day,weights.index].tail(127).gt(0).all() & op.loc[day,weights.index].gt(0)
            weights=weights[good]
        else:
            frame=pd.read_csv(RAW/f'replication/{day:%Y%m%d}_{code}.csv',dtype=str).set_index('티커')
            weights=frame.loc[~frame.구성종목명.isin(['원화현금','원화예금']),'시가총액'].astype(float)
            weights=weights[weights>0]
        history=cl.loc[:day,weights.index].tail(127).where(lambda x:x>0)
        assert len(history)==127
        incomplete.append(float(weights[history.isna().any()].sum()/weights.sum()))
        order=targets(history,weights/weights.sum())
        names=order.columns if previous is None else order.columns.union(previous.columns)
        order=order.reindex(columns=names,fill_value=0)
        overnight=op.loc[entry,names]
        frozen=~(overnight.gt(0)&volume.loc[entry,names].gt(0))
        if frozen.any():
            locks.append((str(entry.date()),names[frozen].tolist()))
        actual=overnight.where(~frozen,cl.loc[day,names])
        assert actual.gt(0).all(),(day,names[~actual.gt(0)])
        if previous is None:
            held=order*0
            initial=np.ones(len(order))
        else:
            held=previous.reindex(columns=names,fill_value=0).mul(actual)
            initial=held.sum(axis=1).values
        before=held.values
        available=initial-before[:,frozen].sum(axis=1)
        order.loc[:,frozen]=0
        target=order.div(order.sum(axis=1),axis=0).values
        cost=np.zeros(len(order))
        for _ in range(12):
            after=target*(available-cost)[:,None]
            after[:,frozen]=before[:,frozen]
            traded=np.abs(after-before).sum(axis=1)
            cost=fee*traded
        assert np.allclose(after.sum(axis=1)+cost,initial)
        turns.append(traded/initial)
        shares=pd.DataFrame(after/actual.values,columns=names,index=order.index)
        shares=shares.loc[:,shares.sum()>0]
        marks=cl.loc[entry:last,shares.columns]
        assert marks.gt(0).all().all(),(day,marks.columns[~marks.gt(0).all()])
        paths.append(pd.DataFrame(marks.values@shares.values.T,index=marks.index,columns=order.index))
        previous=shares.loc[:,shares.sum()>0]
    nav=pd.concat(paths)
    assert nav.index.equals(calendar[1:])
    return nav, np.mean(turns[1:],axis=0),locks,max(incomplete)

def main():
    op,cl,vol=prices()
    u=pd.read_csv(SRC/'universe.csv',dtype={'code':str},parse_dates=['date'])
    index=pd.read_csv(SRC/'index_1028.csv',index_col=0,parse_dates=True)
    ref=index.종가.iloc[1:]/index.시가.iloc[1]
    ret=lambda s:s/s.shift().fillna(1)-1
    results={}
    saved=json.loads((ROOT/'frontend/app/results.json').read_text(encoding='utf8'))['runs']
    for code in ['top50','069500','102110']:
        nav,turn,locks,neutral=simulate(code,op,cl,vol,u,index)
        if code=='top50':
            legacy=nav
            for k in saved:
                np.testing.assert_allclose(legacy[k],[d[1] for d in saved[k]['days']],atol=1e-9,rtol=0)
        annual=nav.assign(index=ref).groupby(nav.index.year).last()
        scores={k:dict(**stats(ret(nav[k]),ret(ref)),trade=turn[j]) for j,k in enumerate(MODES)}
        monthly=nav.assign(index=ref).groupby(nav.index.to_period('M')).last()
        monthly_return=ret(monthly)
        active=(monthly_return.blend-monthly_return['index']).to_numpy()
        n=len(active)
        start=np.random.default_rng(42).integers(n,size=(10000,(n+2)//3,1))
        sample=((start+np.arange(3))%n).reshape(10000,-1)[:,:n]
        ci=np.quantile(active[sample].mean(axis=1)*12,[.025,.975])
        costs={'10':scores['blend']['excess']}
        for bp in (0,20,30):
            alt=simulate(code,op,cl,vol,u,index,fee=bp/10000)[0]
            costs[str(bp)]=alt.blend.iloc[-1]-ref.iloc[-1]
        results[code]=dict(rows=scores,annual=ret(annual).to_dict('index'),locks=locks,
            neutral=neutral,interval=ci.tolist(),costs=costs,benchmark=ref.iloc[-1]-1,
            dates=[str(m) for m in monthly.index],n=len(nav),months=n,
            lines=(monthly-1).round(7).to_dict('list'))
        print(code,locks,neutral,{k:np.round([100*v['total'],100*v['te']],3).tolist() for k,v in scores.items()})
        OUT.mkdir(exist_ok=True)
        nav.to_csv(OUT/f'{code}_matched.csv')
    (ROOT/'frontend/app/enhanced.json').write_text(json.dumps(results,allow_nan=False),encoding='utf8')
if __name__=='__main__':main()

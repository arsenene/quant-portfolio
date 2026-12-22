"""Monthly close execution, independent of the published top-50 run."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw/krx_20261221'
REP = ROOT / 'data/raw/replication'
CUT = pd.Timestamp('2026-09-10')
MODES = ['base', 'blend', 'momentum', 'stable', 'limited']


def load():
    index = pd.read_csv(RAW/'index_1028.csv',index_col=0,parse_dates=True)['종가']
    universe = pd.read_csv(RAW/'universe.csv',dtype={'code':str},parse_dates=['date'])
    files = {p.stem:p for p in (RAW/'ohlcv').glob('*.parquet')}
    files.update({p.stem:p for p in (REP/'prices').glob('*.parquet')})
    panel = pd.DataFrame({c:pd.read_parquet(p).close for c,p in files.items()}).reindex(index.index).astype(float)
    krx = {}
    for date in index.loc[CUT:].index:
        df = pd.read_csv(REP/f'check_{date:%Y%m%d}.csv',dtype=str).set_index('ISU_SRT_CD')
        close = df.TDD_CLSPRC.str.replace(',','').astype(float)
        diff = df.STR_CMP_PRC.str.replace(',','').astype(float)
        krx[date] = diff/(close-diff)
    daily = pd.DataFrame(krx).T
    assert daily.index.equals(index.loc[CUT:].index)
    for f in (REP/'primary').glob('*.parquet'):
        x = pd.read_parquet(f)
        if f.stem not in daily:
            daily[f.stem] = np.nan
        daily[f.stem] = daily[f.stem].fillna(x.등락률/100)
    original = panel.pct_change(fill_method=None)
    merged = daily.combine_first(original).reindex_like(panel)
    start = index.index.get_loc(CUT)
    linked = (1+merged.iloc[start:]).cumprod()*panel.iloc[start-1]
    panel.iloc[start:] = linked.combine_first(panel.iloc[start:])
    return index, universe, panel, daily


def targets(history, weights):
    h = history.dropna(axis=1)
    rank = lambda s: (s.rank()-1)/(len(s)-1)
    mom = rank(h.iloc[-22]/h.iloc[0]-1)
    low = rank(-h.tail(64).pct_change(fill_method=None).iloc[1:].std())
    result = {'base':weights}
    for key, score in [('blend',(mom+low)/2),('momentum',mom),('stable',low)]:
        tilted = weights*(.5+score.reindex(weights.index).fillna(.5))
        result[key] = tilted/tilted.sum()
    # Scale the entire active allocation to preserve a fully invested portfolio.
    gap = result['blend']-weights
    result['limited'] = weights+gap*min(1,.02/max(1e-12,gap.abs().max()))
    assert (result['limited']-weights).abs().max()<=.02000001
    return pd.DataFrame(result).T


def periods(source,index,universe,panel,daily):
    signals = index.groupby(index.index.to_period('M')).head(1).index
    for k,day in enumerate(signals):
        i = index.index.get_loc(day)
        if i<126:
            continue
        entry = index.index[i+1]
        end = index.index[index.index.get_loc(signals[k+1])+1] if k+1<len(signals) else index.index[-1]
        if source=='top50':
            w = universe[universe.date==day].set_index('code').marcap
            w = w[panel.loc[:day,w.index].tail(127).notna().all()]
        else:
            pdf = pd.read_csv(REP/f'{day:%Y%m%d}_{source}.csv',dtype=str).set_index('티커')
            w = pdf.loc[~pdf.구성종목명.isin(['원화현금','원화예금']),'시가총액'].astype(float)
        assert w.index.is_unique and (w>=0).all() and w.sum()>0
        history = panel.loc[:day,w.index].tail(127)
        target = targets(history,w/w.sum())
        marks = panel.loc[entry:end,w.index]
        assert marks.gt(0).all().all() and day<entry
        uncovered = daily.reindex(index=marks.index[1:].intersection(daily.index),columns=w.index).isna()
        missing = float((uncovered @ target.loc['base']).max()) if len(uncovered) else 0
        yield marks.index, marks.to_numpy()/marks.iloc[0].to_numpy(), target, missing


def simulate(blocks,cost):
    prev = None
    returns, trades = [], []
    for dates, relative, target, missing in blocks:
        before = np.zeros(target.shape) if prev is None else prev.reindex(columns=target.columns,fill_value=0).to_numpy()
        sold = 1-before.sum(axis=1) if prev is not None else np.zeros(len(target))
        weight = target.to_numpy()
        fee = np.zeros(len(target))
        for _ in range(10):
            turnover = np.abs(weight*(1-fee[:,None])-before).sum(axis=1)+sold
            fee = cost*turnover
        assert np.allclose(weight.sum(axis=1),1) and weight.min()>=0
        wealth = relative @ weight.T
        gross = wealth[1:]/wealth[:-1]
        gross[0] *= 1-fee
        returns.append(pd.DataFrame(gross-1,index=dates[1:],columns=target.index))
        trades.append(turnover)
        prev = target.mul(relative[-1]).div(wealth[-1],axis=0)
    result = pd.concat(returns)
    assert result.index.is_unique and np.isfinite(result).all().all()
    return result, np.mean(trades[1:],axis=0)


def total(r):
    return float((1+r).prod()-1)


def stats(r,ref):
    gap = r-ref
    te = float(gap.std()*np.sqrt(252))
    return dict(total=total(r),excess=total(r)-total(ref),te=te,ir=float(gap.mean()*252/te) if te else None)


def run():
    index, universe, panel, daily = load()
    output = {}
    for source in ('069500','102110','top50'):
        blocks = list(periods(source,index,universe,panel,daily))
        result, turnover = simulate(blocks,.001)
        ref = index.pct_change().loc[result.index]
        assert result.index.equals(index.loc[blocks[0][0][0]:].index[1:])
        result['index'] = ref
        rows = {m:dict(**stats(result[m],ref),trade=float(turnover[i])) for i,m in enumerate(MODES)}
        annual = {str(y):{m:total(group[m]) for m in result} for y,group in result.groupby(result.index.year)}
        costs = {str(bp):total(simulate(blocks,bp/10000)[0].blend)-total(ref) for bp in (0,10,20,30)}
        monthly = (1+result).cumprod().groupby(result.index.to_period('M')).last()-1
        monthly_ret = (monthly+1).pct_change().fillna(monthly.iloc[0])
        active = (monthly_ret.blend-monthly_ret['index']).to_numpy()
        n = len(active)
        starts = np.random.default_rng(42).integers(n,size=(10000,(n+2)//3,1))
        samples = ((starts+np.arange(3))%n).reshape(10000,-1)[:,:n]
        interval = np.quantile(active[samples].mean(axis=1)*12,[.025,.975])
        output[source] = dict(interval=interval.tolist(),rows=rows,annual=annual,costs=costs,benchmark=total(ref),
            dates=[str(x) for x in monthly.index],lines=monthly.round(6).to_dict('list'),
            fallback=max(b[-1] for b in blocks),n=len(ref),months=len(blocks),
            before=stats(result.blend.loc[:'2025'],ref.loc[:'2025']),
            after=stats(result.blend.loc['2026':],ref.loc['2026':]))
        print(source, rows['blend'],costs,output[source]['fallback'])
    (ROOT/'frontend/app/enhanced.json').write_text(json.dumps(output,allow_nan=False,separators=(',',':')),encoding='utf8')


if __name__=='__main__':
    run()

"""Close-to-close KOSPI 200 proxy test. No raw files are distributed."""
from pathlib import Path
import pandas as pd
import numpy as np

root = Path(__file__).resolve().parents[1]
data = root/'data/raw/replication'
idx = pd.read_csv(root/'data/raw/krx_20261221/index_1028.csv', index_col=0,
                  parse_dates=True)['종가']
sources = ('1028', '069500', '102110')
signals = idx.groupby(idx.index.to_period('M')).head(1).index
prices = {}
for path in (data/'prices').glob('*.parquet'):
    prices[path.stem] = pd.read_parquet(path)['close']
px = pd.DataFrame(prices).reindex(idx.index)
daily = []
for i, day in enumerate(signals):
    end = signals[i+1] if i+1<len(signals) else idx.index[-1]
    block = px.loc[day:end]
    def snapshot(source):
        path = data/f'{day:%Y%m%d}_{source}.csv'
        if not path.exists():
            return pd.Series(dtype=float)
        raw = pd.read_csv(path,dtype=str)
        raw = raw.set_index(raw.columns[0])
        if source!='1028':
            raw = raw[~raw['구성종목명'].isin(['원화현금','원화예금'])]
        col = 'MKTCAP' if source=='1028' else '시가총액'
        return raw[col].str.replace(',', '', regex=False).astype(float).groupby(level=0).sum()
    cap = snapshot('1028')
    if cap.empty:
        continue
    if not cap.index.isin(px.columns).all():
        print('Missing price files:', cap.index.difference(px.columns).tolist())
    for source in sources:
        raw = cap if source=='1028' else snapshot(source)
        if raw.empty:
            continue
        # Equity sleeve only. Unpriced positions earn 0 from the last valid close.
        stocks = raw[raw.index.str.fullmatch('[0-9A-Z]{6}') & (raw>0)]
        weights = stocks/stocks.sum()
        marks = block.reindex(columns=stocks.index)
        valid = marks.iloc[0].gt(0)
        rel = marks.where(marks>0).ffill().div(marks.iloc[0]).fillna(1.)
        wealth = rel.dot(weights)
        gap = wealth.pct_change()-idx.loc[day:end].pct_change()
        missed = (~marks.gt(0) | ~valid).dot(weights)
        for date, value in gap.iloc[1:].items():
            daily.append((date,source,value,missed[date],weights[~stocks.index.isin(cap.index)].sum()))
frame = pd.DataFrame(daily,columns=['date','source','gap','missing','outside'])
if not all((frame.source==k).sum()==len(idx)-1 for k in sources):
    raise ValueError('Incomplete monthly coverage')
for source, f in frame.groupby('source'):
    print(source, len(f), 'TE %',round(f.gap.std()*np.sqrt(252)*100,4),
          'mean/max unpriced %',round(f.missing.mean()*100,4),round(f.missing.max()*100,4),
          'max off-index %',round(f.outside.max()*100,4))
    print('yearly TE %', (f.groupby(f.date.dt.year).gap.std()*np.sqrt(252)*100).round(3).to_dict())
    print('largest gaps bp',[(str(r.date.date()),round(r.gap*10000,1)) for r in f.loc[f.gap.abs().nlargest(3).index].itertuples()])

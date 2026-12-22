"""Build rounded KOSPI 200 chart returns and block intervals without publishing raw prices."""
import json
import numpy as np
import pandas as pd
from validation import ROOT, Study, MIX, bootstrap

app = ROOT / 'frontend/app'
runs = json.loads((app / 'results.json').read_text(encoding='utf8'))['runs']
idx = pd.read_csv(ROOT / 'data/raw/krx_20261221/index_1028.csv', index_col=0, parse_dates=True)
dates = pd.to_datetime([d[0] for d in runs['base']['days']])
prices = idx.loc[dates, '종가'].to_numpy()
assert dates.is_unique and dates.is_monotonic_increasing and np.all(prices > 0)
periods = []
for months in (1, 3, 6, 12, 100):
    start = dates.searchsorted(dates[-1] - pd.DateOffset(months=months), side='right')
    anchor = prices[start-1] if start else idx.loc[dates[0], '시가']
    levels = np.r_[anchor, prices[start:]]
    daily = np.diff(levels) / levels[:-1]
    tracking = {}
    for name in MIX:
        assert [d[0] for d in runs[name]['days']] == dates.strftime('%Y-%m-%d').tolist()
        wealth = np.r_[1., [d[1] for d in runs[name]['days']]][start:]
        tracking[name] = np.std(np.diff(wealth)/wealth[:-1]-daily, ddof=1)*np.sqrt(252)
    # Scale the chart series to basis points. Statistics use unrounded daily data.
    periods.append(dict(start=int(start), total=levels[-1]/anchor-1, te=tracking,
                        bp=np.rint((levels/anchor-1)*10000).astype(int).tolist()))
old = ROOT / 'data/raw/history_replay'
past = Study(old, old / 'replay.json')
recent = Study()
ci = {name: [bootstrap(np.asarray(s.factors(mix)['ic']), 3) for s in (past, recent)]
      for name, mix in MIX.items()}
result = dict(periods=periods, ci=ci, end=str(dates[-1].date()))
(app/'benchmarks.json').write_text(json.dumps(result, separators=(',', ':'), allow_nan=False), encoding='utf8')
print(periods[-1]['total'], periods[-1]['te'], ci['blend'])

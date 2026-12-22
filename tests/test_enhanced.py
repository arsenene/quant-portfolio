"""Consistency checks for frontend/app/enhanced.json (built by src/matched.py).

Recomputes totals, tracking error and excess returns from the saved daily NAV
files and the KOSPI 200 price index, independently of the simulation code.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
raw = root/'data/raw'
results = json.loads((root/'frontend/app/enhanced.json').read_text(encoding='utf8'))
index = pd.read_csv(raw/'krx_20261221/index_1028.csv', index_col=0, parse_dates=True)
open_, close = index.iloc[:, 0], index.iloc[:, 3]
legacy = json.loads((root/'frontend/app/results.json').read_text(encoding='utf8'))['runs']

for source in ('top50', '069500', '102110'):
    saved = results[source]
    nav = pd.read_csv(raw/f'matched/{source}_matched.csv', index_col=0, parse_dates=True)
    assert len(nav) == saved['n'] == 1214 and saved['months'] == 60
    assert nav.index[0] == pd.Timestamp('2022-01-04') and nav.index[-1] == pd.Timestamp('2026-12-21')
    ref = close.reindex(nav.index)/open_.loc['2022-01-04']
    assert abs(ref.iloc[-1]-1-saved['benchmark']) < 1e-10
    for mode, v in saved['rows'].items():
        s = nav[mode]
        assert abs(s.iloc[-1]-1-v['total']) < 1e-10
        assert abs(v['excess']+saved['benchmark']-v['total']) < 1e-10
        assert abs(np.prod([1+x[mode] for x in saved['annual'].values()])-1-v['total']) < 1e-9
        active = (s/s.shift().fillna(1)-1)-(ref/ref.shift().fillna(1)-1)
        te = active.std()*np.sqrt(252)
        assert abs(te-v['te']) < 2e-4, (source, mode, te, v['te'])
    assert np.all(np.diff([saved['costs'][k] for k in ('0', '10', '20', '30')]) < 0)
    lo, hi = saved['interval']
    assert lo < hi
    if source == 'top50':
        # The matched top-50 replay must equal the published simulation.
        for k in ('blend', 'momentum', 'stable', 'base'):
            np.testing.assert_allclose(nav[k].to_numpy(), [d[1] for d in legacy[k]['days']], atol=1e-9, rtol=0)
    print(source, 'OK', {k: round(100*v['excess'], 2) for k, v in saved['rows'].items()})

kodex = results['069500']['rows']
assert round(100*kodex['blend']['excess'], 2) == 8.66 and round(100*kodex['blend']['te'], 2) == 1.45
assert round(100*kodex['base']['te'], 2) == 0.39
print('Headline enhanced figures OK')

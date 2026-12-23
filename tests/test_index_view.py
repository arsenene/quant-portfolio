"""Consistency of frontend/app/index.view.json (built by src/index_view.py).

For every strategy and display range, stock contributions minus costs must equal
the range return; NAV paths must equal enhanced.json; monthly weights must sum to 1.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
view = json.loads((root/'frontend/app/index.view.json').read_text(encoding='utf8'))
view['months'] = json.loads((root/'frontend/app/index.months.json').read_text(encoding='utf8'))
assert view['calendar'] == [[m['signal'], m['date']] for m in view['months']]
summary = json.loads((root/'frontend/app/enhanced.json').read_text(encoding='utf8'))['069500']
days = [d[0] for d in view['runs']['base']['days']]
end = pd.Timestamp(days[-1])
assert len(days) == 1214 and len(view['index']) == 1214 and len(view['months']) == 60
assert len(view['codes']) == len(view['names']) == len(set(view['codes']))
assert abs(view['index'][-1]-1-summary['benchmark']) < 1e-9
for key, run in view['runs'].items():
    nav = np.array([d[1] for d in run['days']])
    assert abs(nav[-1]-1-summary['rows'][key]['total']) < 1e-9
    assert abs(sum(run['weights'])-1) < 1e-6
    for r, n in enumerate(view['ranges']):
        limit = (end-pd.DateOffset(months=n)).strftime('%Y-%m-%d')
        s = next(i for i, d in enumerate(days) if d > limit)
        initial = nav[s-1] if s > 0 else 1.
        assert abs(sum(run['effects'][r])-run['fees'][r]-(nav[-1]/initial-1)) < 1e-6, (key, n)
    for m in view['months']:
        t = m['runs'][key]
        assert abs(sum(t['after'])+t['cost']-1) < 1e-6, (key, m['date'])
        assert len(t['before']) == len(t['after']) == len(m['ids'])
print('index.view.json OK', {k: round(100*(v['days'][-1][1]-1), 2) for k, v in view['runs'].items()})

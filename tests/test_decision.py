"""Check the shipped dashboard using public data only."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

app = Path(__file__).resolve().parents[1]/'frontend/app'
def load(name):
    return json.loads((app/(name+'.json')).read_text(encoding='utf8'))

data,view = load('decision'),load('index.view')
assert np.allclose(load('enhanced')['069500']['interval'],load('index.validation')['runs']['blend']['ci'][0],atol=1e-10)
def levels(key):
    return np.array([x[1] for x in view['runs'][key]['days']])
dates=pd.to_datetime([x[0] for x in view['runs']['base']['days']])
assert str(dates[-1].date())==data['asof']
base=levels('base')
assert len(data['runs'])==4
for mode,result in data['runs'].items():
    nav=levels(mode)
    assert len(result['ranges'])==len(view['ranges'])==5
    for months,row in zip(view['ranges'],result['ranges']):
        start=dates.searchsorted(dates[-1]-pd.DateOffset(months=months),side='right')
        gap=nav[-1]/(nav[start-1] if start else 1)-base[-1]/(base[start-1] if start else 1)
        i=view['ranges'].index(months)
        a,b=[view['runs'][k]['effects'][i] for k in [mode,'base']]
        assert abs(row['fees']-view['runs']['base']['fees'][i]+view['runs'][mode]['fees'][i])<1e-8
        assert len(row['parts'])==4
        assert len(a)==len(b)==len(view['codes'])
        for gross in [sum(a)-sum(b),np.sum(row['parts'])]:
            assert abs(gross+row['fees']-gap)<1e-8
    active=np.diff(nav)/nav[:-1]-np.diff(base)/base[:-1]
    for row in result['windows']:
        assert abs(np.std(active[-row['days']:],ddof=1)*np.sqrt(252)-row['realized'])<1e-10
    for total in [sum(result['parts']),sum(result['sectorRisk']),result['windows'][1]['forecast']]:
        assert abs(total-result['te'])<1e-8
e=data['experiment']
assert max(e['triggers'])<=e['bound']<=min(sum(e['triggers']),e['months'])
print('20 arithmetic attributions, 12 realized risk windows, Euler sums and CI OK')

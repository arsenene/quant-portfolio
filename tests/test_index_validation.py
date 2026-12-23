"""Consistency checks for frontend/app/index.validation.json (KODEX 200 basis, vs KOSPI 200)."""
import json
from pathlib import Path
import numpy as np

app = Path(__file__).resolve().parents[1]/'frontend/app'
d = json.loads((app/'index.validation.json').read_text(encoding='utf-8'))
e = json.loads((app/'enhanced.json').read_text(encoding='utf-8'))['069500']
assert d['source'] == '069500' and len(d['dates']) == len(d['months']) == 60

for k, r in d['runs'].items():
    row = e['rows'][k]
    assert abs(r['total']-row['total']) < 1e-12, k
    assert abs(r['base']-e['benchmark']) < 1e-12, k
    assert abs(r['gap']-(r['total']-r['base'])) < 1e-12, k
    assert abs(r['te']-row['te']) < 1e-9 and abs(r['ir']-row['ir']) < 1e-9, k
    assert len(r['ic']) == 59 and len(r['rollingGap']) == len(r['rollingTE']) == 48
    assert r['icci'][0] < np.mean(r['ic']) < r['icci'][1], k
    assert r['ci'][0][0] < r['mean'] < r['ci'][0][1], k
    assert r['equal'] is None
    costs = {c['bp']: c for c in r['costs']}
    assert abs(costs[10]['total']-r['total']) < 1e-12
    gaps = [c['gap'] for c in r['costs']]
    assert all(a > b for a, b in zip(gaps, gaps[1:])), k

mix = {m['weight']: m for m in d['mix']}
for w, k in [(0, 'stable'), (.5, 'blend'), (1, 'momentum')]:
    assert abs(mix[w]['gap']-d['runs'][k]['gap']) < 1e-12 and abs(mix[w]['ir']-d['runs'][k]['ir']) < 1e-12
assert abs(d['grid'][d['mom'].index(126)][d['vol'].index(63)]-d['runs']['blend']['ir']) < 1e-12

f = d['forward']
assert len(f['folds']) == 6 and len(f['series'][0]) == 37
for i, key in enumerate(['dynamic', 'fixed']):
    assert abs(f['series'][i][-1]-1-f[key]['total']) < 1e-12
    assert abs(f[key]['gap']-(f[key]['total']-f[key]['base'])) < 1e-12
assert abs(f['series'][2][-1]-1-f['fixed']['base']) < 1e-12
L = np.array(f['series'])
for j, fold in enumerate(f['folds']):
    a, b, c = L[:, 6*j+6]/L[:, 6*j]-1
    assert abs(fold['gap']-(a-c)) < 1e-12 and abs(fold['fixed']-(b-c)) < 1e-12

s = d['split']
assert s['weight'] in [r['weight'] for r in s['rows']]
assert max(s['rows'], key=lambda r: r['train']['ir'])['weight'] == s['weight']
print('index.validation OK',
      'IC %.3f' % np.mean(d['runs']['blend']['ic']),
      'roll %d/48' % sum(x > 0 for x in d['runs']['blend']['rollingGap']),
      'WF %.2f%% vs %.2f%%' % (100*f['dynamic']['total'], 100*f['fixed']['total']))

h = json.loads((app/'history.index.json').read_text(encoding='utf-8'))
assert h['months'] == 72 and h['start'].startswith('2016-01') and h['end'] == '2021-12-30'
for k, r in h['runs'].items():
    assert abs(r['base']-h['index']) < 1e-12 and abs(r['gap']-(r['total']-r['base'])) < 1e-12, k
    assert len(r['annual']) == 6
    if 'ic' in r:
        assert r['icci'][0] < r['ic'] < r['icci'][1], k
assert h['runs']['base']['te'] < .005  # the replica tracks the index closely in the earlier period too
print('history.index OK', 'blend %+.2f%%p IR %.2f IC %.3f' % (100*h['runs']['blend']['gap'], h['runs']['blend']['ir'], h['runs']['blend']['ic']))

rb = json.loads((app/'index.robust.json').read_text(encoding='utf-8'))
for k in ['base', 'blend', 'momentum', 'stable', 'limited']:
    assert abs(rb['2022–2026']['full'][k]-e['rows'][k]['total']) < 1e-12, k
    assert abs(rb['2016–2021']['full'][k]-h['runs'][k]['total']) < 1e-12, k
for v in rb.values():
    assert len(v['weight']) in (60, 72) and min(v['weight']) > .15
print('index.robust OK', {p: round(100*(v['samsung']['blend']-v['samsung']['base']), 2) for p, v in rb.items()})

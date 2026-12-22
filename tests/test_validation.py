"""Regression checks for the published snapshot and locally available raw data."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'src'))
from validation import Study, MIX, bootstrap, summary

app = root/'frontend/app'
out = json.loads((app/'validation.json').read_text('utf8'))
raw = json.loads((app/'results.json').read_text('utf8'))['runs']
def close(x,y):
    np.testing.assert_allclose(x,y,rtol=0,atol=1e-9)

nav = pd.DataFrame({k:[x[1] for x in r['days']] for k,r in raw.items()},
                   index=pd.to_datetime([d[0] for d in raw['base']['days']]))
daily = nav/nav.shift().fillna(1)-1
monthly = nav.groupby(nav.index.to_period('M')).last().iloc[:-1]
monthly.loc[monthly.index[0]-1] = 1.
trailing = monthly.sort_index().pct_change(12).dropna()
for key in MIX:
    r=out['runs'][key]
    active=daily[key]-daily.base
    close(r['te'],active.std()*np.sqrt(252))
    close(r['ir'],active.mean()/active.std()*np.sqrt(252))
    close(r['rollingGap'],trailing[key]-trailing.base)
    close(r['gap'],r['costs'][2]['gap'])
    assert len(r['ic'])==59 and len(r['rollingGap'])==len(r['rollingTE'])==48
    assert len(r['quintiles'])==5
    assert all(x['total']>=y['total'] for x,y in zip(r['costs'],r['costs'][1:]))
    assert all(-1<=x<=1 for x in r['ic'])
close(out['grid'][3][2],out['runs']['blend']['ir'])
for j,key in [(0,'stable'),(2,'blend'),(4,'momentum')]:
    close(out['mix'][j]['gap'],out['runs'][key]['gap'])
close(bootstrap(np.full(59,.002),6),[.002,.002])
f=out['forward']
assert len(f['folds'])==6
for i,fold in enumerate(f['folds']):
    assert fold['train']<fold['cut']<fold['start']<=fold['end']
    assert fold['cut']==out['months'][23+6*i]
    assert fold['start']==out['dates'][24+6*i]
    assert fold['weight'] in [0,.25,.5,.75,1.]
    vals=np.array(f['series'])
    ret=vals[:,6*i+6]/vals[:,6*i]-1
    close(ret[:2]-ret[2],[fold['gap'],fold['fixed']])
for i,k in enumerate(['dynamic','fixed']):
    close(f[k]['total'],f['series'][i][-1]-1)
print('Summary, rolling windows, costs, folds and baseline cells OK')
split=out['split']
assert split['cut']<split['start'] and len(split['rows'])==5
assert max(split['rows'],key=lambda x:x['train']['ir'])['weight']==split['weight']
history=json.loads((app/'history.json').read_text('utf8'))
assert history['months']==72 and history['end']<out['dates'][0]
for past in history['runs'].values():
    assert len(past['annual'])==6 and past['n']==71
    close(past['total']-past['base'],past['gap'])
print('History checks and single split OK')
if not (root/'data/raw/krx_20261221/universe.csv').exists():
    print('Raw snapshot unavailable. Skipping price-dependent checks.')
    raise SystemExit()
study=Study()
for key in MIX:
    # Independently rank the stored scores and the following tradable opens.
    values=[]
    for a,b in zip(raw[key]['months'],raw[key]['months'][1:]):
        scores={x[0]:x[6] for x in a['rows'] if x[3]>0}
        op=pd.DataFrame(study.open,index=study.days,columns=study.codes)
        gain=op.loc[b['date'],list(scores)]/op.loc[a['date'],list(scores)]-1
        good=gain[gain>-1].index
        values.append(pd.Series(scores)[good].rank().corr(gain[good].rank()))
    close(values,out['runs'][key]['ic'])
# A shock after the first training cutoff must not alter that selection.
i=study.indices[24]
j=study.codes.index("005930")
study.close[i+1:,j]*=1.4
study.open[i+1:,j]*=1.4
shocked=study.forward()['folds'][0]
assert shocked['weight']==f['folds'][0]['weight']
close(shocked['trainIR'],f['folds'][0]['trainIR'])
assert not np.isclose(shocked['gap'], f['folds'][0]['gap'])
print('Independent IC and training cutoff shock OK')

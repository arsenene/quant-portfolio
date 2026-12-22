"""Historical replication on a separate local snapshot. Write aggregates separately from the main backtest."""
from pathlib import Path
import json
import subprocess
import shutil
import sys
import numpy as np
import pandas as pd
from validation import Study, MIX, summary, ROOT

raw = ROOT/'data/raw/history_2015_2021'
universe = pd.read_csv(raw/'universe.csv',dtype={'code':str},parse_dates=['date'])
cal = pd.read_parquet(raw/'ohlcv/005930.parquet').index
missing, jumps, holes = [], [], []
for code in universe.code.unique():
    file = raw/'ohlcv'/(code+'.parquet')
    if not file.exists():
        missing.append(code)
        continue
    prices = pd.read_parquet(file)
    expected = cal[(cal>=prices.index.min()) & (cal<=prices.index.max())]
    if len(expected.difference(prices.index)):
        holes.append((code,len(expected.difference(prices.index))))
    for date,r in prices.close.pct_change(fill_method=None).items():
        if abs(r)>.305 and date.year>=2016:
            jumps.append((code,str(date.date()),round(r,3)))
print('unavailable',missing,'gaps',holes,'corporate actions to review',jumps,flush=True)
if holes: raise SystemExit("Review missing trading dates before replay")
if missing: raise SystemExit('Unresolved price histories. Do not backfill with surviving names.')
# 1:1 share transfer, 2019-02-13 listing. Extend only the value of the
# locked old holding to the next rebalance. Do not backfill new-code signals.
# Source: Woori Financial Group 2019 consolidated statements note 1.
derived = raw.parent/'history_replay'
(derived/'ohlcv').mkdir(exist_ok=True,parents=True)
shutil.copyfile(raw/'universe.csv',derived/'universe.csv')
old = pd.read_parquet(raw/'ohlcv/000030.parquet')
new = pd.read_parquet(raw/'ohlcv/316140.parquet')
assert old.index.max()==pd.Timestamp('2019-02-12') and new.index.min()==pd.Timestamp('2019-02-13')
assert (old.loc['2019-02-01':,'open']==0).all()
next_signal = universe.loc[universe.date>'2019-02-13','date'].min()
next_trade = cal[cal.get_loc(next_signal)+1]
assert next_trade==pd.Timestamp('2019-03-05') and new.loc[next_trade,'open']>0
for code in universe.code.unique():
    if code!='000030':
        shutil.copyfile(raw/'ohlcv'/(code+'.parquet'),derived/'ohlcv'/(code+'.parquet'))
pd.concat([old,new.loc[:next_trade]]).to_parquet(derived/'ohlcv/000030.parquet')
dest=derived/'replay.json'
subprocess.run([sys.executable,'-B',str(ROOT/'src/backtest.py'),derived.name,'--local-replay'],check=True)
study=Study(derived,dest)
assert len(study.orders)==72 and study.days[0].year==2016 and study.days[-1].year==2021
nav={k:study.simulate(w) for k,w in {**MIX,'base':None}.items()}
for k,v in nav.items():
    np.testing.assert_allclose(v,[d[1] for d in study.runs[k]['days']],rtol=0,atol=1e-10)
    print(k,'MDD',min(v/np.maximum.accumulate(v)-1))
deferred=[]
for i,(code,date,move) in enumerate(jumps):
    if date<str(study.days[0].date()):continue
    day=study.days.get_loc(date)
    j=study.codes.index(code)
    if any(abs(row['days'][day][3][j])>1e-12 for row in study.runs.values()):
        deferred.append((code,date,move))
print('held on outlier date',deferred)
if deferred: raise SystemExit('Review corporate actions before presenting results.')
def annual(x):
    ends = np.r_[1.,[x[study.days.year==y][-1] for y in range(2016,2022)]]
    return ends[1:]/ends[:-1]-1
# The original code was locked, marked at the successor price, then closed.
for replay in study.runs.values():
    feb = next(t for t in replay['months'] if t['date']=='2019-02-07')
    mar = next(t for t in replay['months'] if t['date']=='2019-03-05')
    assert any(r[0]=='000030' and r[-1] and r[2]>0 for r in feb['rows'])
    assert any(r[0]=='000030' and not r[-1] and r[2]==0 for r in mar['rows'])
    assert not any(r[0]=='316140' and r[2]>0 for r in mar['rows'])
report={'start':str(study.days[0].date()),'end':str(study.days[-1].date()),
        'months':len(study.orders),'days':len(study.days),'stocks':len(study.codes),
        'counts':[len(x[0]) for x in study.orders],'runs':{}}
for k,w in MIX.items():
    result=summary(nav[k],nav['base'])
    signal=study.factors(w)
    result.update(ic=np.mean(signal['ic']),n=len(signal['ic']),skip=len(signal['missing']),
                  annual=(annual(nav[k])-annual(nav['base'])).tolist())
    report['runs'][k]=result
    print(k,result)
(raw/'history_summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),'utf8')

# Only aggregate statistics are used by the app.
(ROOT/'frontend/app/history.json').write_text(json.dumps(report,indent=2,allow_nan=False),'utf8')

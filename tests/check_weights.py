from pathlib import Path
import sys,json,math
import pandas as pd
root=Path(__file__).resolve().parents[1]
snapshot=root/'data/raw'/(sys.argv[1] if len(sys.argv)>1 else 'krx_20261221')
data=json.loads((root/'frontend/app/results.json').read_text(encoding='utf8'))
prices={c:pd.read_parquet(snapshot/'ohlcv'/(c+'.parquet')) for c in data['codes']}
for key,run in data['runs'].items():
    last=run['months'][-1]
    assert not any(row[-1] for row in last['rows']), 'Manual check needed for frozen position in final month'
    amounts={c:w*prices[c].loc[run['days'][-1][0],'close']/prices[c].loc[last['date'],'open'] for c,_,w,*_ in last['rows'] if w>0}
    for c,w in zip(data['codes'],run['weights'],strict=True):
        assert math.isclose(w,amounts.get(c,0)/sum(amounts.values()),abs_tol=1e-10),(key,c)
    print(key,'end weights OK')

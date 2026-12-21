import json
from pathlib import Path
from math import isclose
data=json.loads((Path(__file__).resolve().parents[1]/'frontend/app/results.json').read_text(encoding='utf8'))
for key,x in data['runs'].items():
    prev=1
    for day,nav,cost,pnl in x['days']:
        assert isclose(prev+sum(pnl)-cost,nav,abs_tol=1e-9)
        prev=nav
    assert abs(sum(x['weights'])-1)<1e-9
    for m in x['months']:
        assert m['signal']<m['date']
        assert abs(sum(r[2] for r in m['rows'])-1)<1e-9
        assert abs(m['cost']-m['turnover']*.001)<1e-9
    print(key,round((prev-1)*100,4),len(x['days']),len(x['months']))

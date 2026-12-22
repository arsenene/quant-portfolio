import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from enhanced import load,periods,simulate,targets
results=json.loads((root/'frontend/app/enhanced.json').read_text(encoding='utf8'))
idx,u,px,kr=load()
for source in ('069500','102110','top50'):
    blocks=list(periods(source,idx,u,px,kr))
    saved=results[source]
    assert len(blocks)==53
    r,t=simulate(blocks,.001)
    assert len(r)==1071
    for mode in r:
        v=saved['rows'][mode]
        assert abs(np.prod(1+r[mode])-1-v['total'])<1e-10
        assert abs(np.prod([1+x[mode] for x in saved['annual'].values()])-1-v['total'])<1e-10
        assert abs(v['excess']+saved['benchmark']-v['total'])<1e-10
    assert all((b[2].loc['limited']-b[2].loc['base']).abs().max()<=.02000001 for b in blocks)
    assert np.all(np.diff(list(saved['costs'].values()))<0)
    # Perturb the future. The first signal must not change.
    later=px.copy()
    later.loc[blocks[0][0][0]:,'005930']*=2
    altered=next(periods(source,idx,u,later,kr))
    pd.testing.assert_frame_equal(blocks[0][2],altered[2])
    print(source,'OK')
assert abs(kr.loc['2026-10-02','207940']+64000/1418000)<1e-10

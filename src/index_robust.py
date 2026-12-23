"""Samsung Electronics exclusion test for the KOSPI 200 enhancement (KODEX 200 basis).

Samsung Electronics common stock (005930) is removed from the KODEX 200 holdings every month before
scores are ranked, in both the strategy and the basic replica, and the remaining weights are rescaled.
The question is whether the factor tilt still beats the replica without its largest holding.
KOSPI 200 has no preferred shares, so there is no preferred-share variant.
Writes frontend/app/index.robust.json.
"""
import json
from audit_prices import ROOT
from index_validation import IndexStudy
from history_index import HistoryStudy
from validation import MIX

MODES = {**MIX, 'base': None}


def run(study):
    out = {k: float(study.simulate(w)[-1]-1) for k, w in MODES.items()}
    out['limited'] = float(study.simulate(.5, limit=True)[-1]-1)
    return out


result = {}
for label, make in [('2022–2026', lambda e: IndexStudy(exclude=e)), ('2016–2021', lambda e: HistoryStudy(exclude=e))]:
    full, ex = make(()), make(('005930',))
    result[label] = dict(full=run(full), samsung=run(ex), index=float(full.ref()[-1]-1),
                         weight=[float(m['base'][list(full.codes[i] for i in m['ids']).index('005930')]) for m in full.months])
    for k in ('blend', 'momentum', 'stable', 'limited'):
        f, s = result[label]['full'], result[label]['samsung']
        print(label, k, 'full %+.2f%%p  ex-Samsung %+.2f%%p' % (100*(f[k]-f['base']), 100*(s[k]-s['base'])))
    print(label, 'replica ex-Samsung %.2f%% vs index %.2f%%' % (100*result[label]['samsung']['base'], 100*result[label]['index']),
          'Samsung weight %.1f~%.1f%%' % (100*min(result[label]['weight']), 100*max(result[label]['weight'])))
(ROOT/'frontend/app/index.robust.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf8')

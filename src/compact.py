"""Write a lighter copy of results.json for the browser bundle.

frontend/app/results.json keeps full precision for audits and tests. The page
imports frontend/app/results.view.json, which rounds values well below the
two-decimal precision shown on screen:
  NAV 12 decimals (the page matches it to research.json within 1e-9),
  daily cost and stock P&L 9 decimals (summed error < 0.0001%p over 1,214 days),
  monthly table values 8 decimals.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'frontend/app/results.json'
DEST = ROOT/'frontend/app/results.view.json'


def r(x, nd):
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return x
    if isinstance(x, (int, float)):
        v = round(float(x), nd)
        return 0 if v == 0 else (int(v) if v.is_integer() else v)
    if isinstance(x, list):
        return [r(v, nd) for v in x]
    if isinstance(x, dict):
        return {k: r(v, nd) for k, v in x.items()}
    raise TypeError(type(x))


def main():
    data = json.loads(SRC.read_text(encoding='utf8'))
    for run in data['runs'].values():
        run['days'] = [[d, r(nav, 12), r(cost, 9), r(pnl, 9)] for d, nav, cost, pnl in run['days']]
        run['months'] = r(run['months'], 8)
        run['weights'] = r(run['weights'], 10)
    DEST.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')), encoding='utf8')
    print(SRC.stat().st_size, '->', DEST.stat().st_size)


if __name__ == '__main__':
    main()

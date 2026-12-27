"""Detailed KOSPI 200 enhancement run for the main dashboard.

Replays src/matched.py's simulation for the KODEX 200 weight basis and records
what the page needs: monthly factor ranks and trades, final weights, daily NAV
and cost, and stock-level P&L aggregated over the page's five display ranges.
Every NAV path is checked against data/raw/matched/069500_matched.csv.
Writes frontend/app/index.view.json.
"""
import json
import numpy as np
import pandas as pd
from audit_prices import ROOT, RAW, SRC
from matched import prices
from enhanced import targets, MODES

SOURCE = '069500'
FEE = .001
RANGES = [1, 3, 6, 12, 100]


def factors(history):
    """Raw momentum and annualised volatility behind targets()' ranks."""
    h = history.dropna(axis=1)
    mom = h.iloc[-22]/h.iloc[0]-1
    vol = h.tail(64).pct_change(fill_method=None).iloc[1:].std()*np.sqrt(252)
    return mom, vol


def run(op, cl, volume, index):
    calendar = index.index
    signals = calendar.to_series().groupby(calendar.to_period('M')).first().tolist()
    previous = None
    months, paths, pnls, costs = [], [], [], {m: pd.Series(0., index=calendar) for m in MODES}
    codes = set()
    for day in signals:
        entry = calendar[calendar.get_loc(day)+1]
        last = signals[signals.index(day)+1] if day != signals[-1] else calendar[-1]
        frame = pd.read_csv(RAW/f'replication/{day:%Y%m%d}_{SOURCE}.csv', dtype=str).set_index('티커')
        weights = frame.loc[~frame.구성종목명.isin(['원화현금', '원화예금']), '시가총액'].astype(float)
        weights = weights[weights > 0]
        history = cl.loc[:day, weights.index].tail(127).where(lambda x: x > 0)
        base = weights/weights.sum()
        order = targets(history, base)
        mom, vol = factors(history)
        names = order.columns if previous is None else order.columns.union(previous.columns)
        order = order.reindex(columns=names, fill_value=0)
        overnight = op.loc[entry, names]
        frozen = ~(overnight.gt(0) & volume.loc[entry, names].gt(0))
        actual = overnight.where(~frozen, cl.loc[day, names])
        if previous is None:
            held = order*0
            initial = np.ones(len(order))
            gap = pd.DataFrame(0., index=order.index, columns=names)
        else:
            old = previous.reindex(columns=names, fill_value=0)
            held = old.mul(actual)
            initial = held.sum(axis=1).values
            # Overnight move of the old holdings from the signal-day close to the entry price.
            gap = old.mul(actual-cl.loc[day, names].where(cl.loc[day, names] > 0, actual)).fillna(0)
        before = held.values
        available = initial-before[:, frozen].sum(axis=1)
        order.loc[:, frozen] = 0
        target = order.div(order.sum(axis=1), axis=0).values
        cost = np.zeros(len(order))
        for _ in range(12):
            after = target*(available-cost)[:, None]
            after[:, frozen] = before[:, frozen]
            traded = np.abs(after-before).sum(axis=1)
            cost = FEE*traded
        assert np.allclose(after.sum(axis=1)+cost, initial)
        shares = pd.DataFrame(after/actual.values, columns=names, index=order.index)
        marks = cl.loc[entry:last, names]
        held_marks = marks.loc[:, shares.sum() > 0]
        assert held_marks.gt(0).all().all()
        value = pd.DataFrame(held_marks.values@shares.loc[:, held_marks.columns].values.T,
                             index=marks.index, columns=order.index)
        paths.append(value)
        # Stock P&L: entry day = overnight gap on old shares + close vs entry price on new shares.
        steps = marks.fillna(0).diff()
        steps.iloc[0] = marks.iloc[0].fillna(0)-actual
        for j, m in enumerate(MODES):
            p = steps.mul(shares.loc[m], axis=1)
            p.iloc[0] += gap.loc[m]
            pnls.append((m, p))
            costs[m].loc[entry] += cost[j]
        h = history.dropna(axis=1)
        rank = lambda s: (s.rank()-1)/(len(s)-1)
        r_mom, r_low = rank(h.iloc[-22]/h.iloc[0]-1), rank(-h.tail(64).pct_change(fill_method=None).iloc[1:].std())
        ranks = {'blend': (r_mom+r_low)/2, 'momentum': r_mom, 'stable': r_low, 'limited': (r_mom+r_low)/2, 'base': r_mom*0+.5}
        rows = {}
        for j, m in enumerate(MODES):
            rows[m] = [[c, before[j, k]/initial[j], (after[j, k])/initial[j], float(base.get(c, 0)),
                        None if c not in mom.index else float(mom[c]), None if c not in vol.index else float(vol[c]),
                        None if c not in ranks[m].index else float(ranks[m][c]), bool(frozen[c])]
                       for k, c in enumerate(names) if before[j, k] > 0 or after[j, k] > 0 or c in base.index]
        months.append(dict(signal=str(day.date()), date=str(entry.date()), cost=(cost/initial).tolist(),
                           turnover=(traded/initial).tolist(), rows=rows))
        codes.update(names)
        previous = shares.loc[:, shares.sum() > 0]
    nav = pd.concat(paths)
    nav = nav[~nav.index.duplicated(keep='last')]
    return nav, months, pnls, costs, sorted(codes), previous


def compact_months(months, codes):
    """One record per month; factor values are shared, each strategy keeps its trades.
    Code positions refer to the top-level codes list. Rows match the page's Row tuple:
    [code, before, after, base weight, momentum, volatility, score, frozen]."""
    pos = {c: i for i, c in enumerate(codes)}
    out = []
    for x in months:
        blend = x['rows']['blend']
        ids = [r[0] for r in blend]
        for m in MODES:
            assert [r[0] for r in x['rows'][m]] == ids
        q = lambda v, nd: None if v is None else round(v, nd)
        out.append(dict(signal=x['signal'], date=x['date'], ids=[pos[c] for c in ids],
                        base=[round(r[3], 8) for r in blend], mom=[q(r[4], 5) for r in blend],
                        vol=[q(r[5], 5) for r in blend], frozen=[i for i, r in enumerate(blend) if r[7]],
                        score={m: [q(r[6], 5) for r in x['rows'][m]] for m in ('blend', 'momentum', 'stable')},
                        runs={m: dict(cost=x['cost'][MODES.index(m)], turnover=x['turnover'][MODES.index(m)],
                                      before=[round(r[1], 8) for r in x['rows'][m]],
                                      after=[round(r[2], 8) for r in x['rows'][m]]) for m in MODES}))
    return out


def main():
    op, cl, vol = prices()
    index = pd.read_csv(SRC/'index_1028.csv', index_col=0, parse_dates=True)
    nav, months, pnls, costs, codes, last_shares = run(op, cl, vol, index)
    saved = pd.read_csv(RAW/f'matched/{SOURCE}_matched.csv', index_col=0, parse_dates=True)
    np.testing.assert_allclose(nav[MODES].values, saved[MODES].values, atol=1e-10, rtol=0)
    days = nav.index
    pos = {c: i for i, c in enumerate(codes)}
    stock = {m: np.zeros((len(days), len(codes))) for m in MODES}
    for m, p in pnls:
        p = p.reindex(columns=[c for c in p.columns if c in pos])
        rows = days.get_indexer(p.index)
        assert (rows >= 0).all()
        stock[m][np.ix_(rows, [pos[c] for c in p.columns])] += p.fillna(0).values
    fee = {m: costs[m].reindex(days).fillna(0).values for m in MODES}
    end = days[-1]
    ref = index.종가.reindex(days)/index.시가.loc[days[0]]
    runs = {}
    for m in MODES:
        v = nav[m].values
        prev = np.r_[1., v[:-1]]
        # Daily identity: previous NAV + stock P&L - cost = NAV.
        np.testing.assert_allclose(prev+stock[m].sum(axis=1)-fee[m], v, atol=1e-9, rtol=0)
        effects, fees = [], []
        for n in RANGES:
            limit = (end-pd.DateOffset(months=n)).strftime('%Y-%m-%d')
            start = int(np.argmax(days.strftime('%Y-%m-%d') > limit))
            initial = v[start-1] if start > 0 else 1.
            effects.append((stock[m][start:].sum(axis=0)/initial).tolist())
            fees.append(float(fee[m][start:].sum()/initial))
        held = last_shares.loc[m]*cl.loc[end, last_shares.columns]
        assert abs(held.sum()-v[-1]) < 1e-9
        final = (held/held.sum()).reindex(codes).fillna(0)
        runs[m] = dict(days=[[str(d.date()), float(x), float(f)] for d, x, f in zip(days, v, fee[m])],
                       months=[dict(signal=x['signal'], date=x['date'], cost=x['cost'][MODES.index(m)],
                                    turnover=x['turnover'][MODES.index(m)], rows=x['rows'][m]) for x in months],
                       effects=effects, fees=fees, weights=final.tolist())
    # Final weights from the last month's shares valued at the last close.
    names = {}
    for f in (RAW/'replication').glob(f'*_{SOURCE}.csv'):
        df = pd.read_csv(f, dtype=str)
        names.update(dict(zip(df.티커, df.구성종목명)))
    out = dict(source=SOURCE, codes=codes, names=[names.get(c, c) for c in codes],
               index=[round(float(x), 10) for x in ref.values], ranges=RANGES,
               calendar=[[x['signal'], x['date']] for x in months],
               runs={m: dict(days=[[d, round(x, 12), round(f, 10)] for d, x, f in r['days']],
                             effects=[[round(x, 12) for x in e] for e in r['effects']],
                             fees=r['fees'], weights=[round(x, 9) for x in r['weights']]) for m, r in runs.items()})
    dump = lambda x: json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    (ROOT/'frontend/app/index.view.json').write_text(dump(out), encoding='utf8')
    # Monthly stock detail is only used by the strategy and portfolio tabs; the page loads it on demand.
    (ROOT/'frontend/app/index.months.json').write_text(dump(compact_months(months, codes)), encoding='utf8')
    print('days', len(days), 'codes', len(codes), {m: round(100*(nav[m].iloc[-1]-1), 2) for m in MODES})


if __name__ == '__main__':
    main()

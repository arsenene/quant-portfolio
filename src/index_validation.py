"""Strategy diagnostics for the KOSPI 200 enhancement (KODEX 200 weight basis).

Same questions and definitions as src/validation.py, but every comparison is
against the KOSPI 200 price index and the starting weights are KODEX 200's
monthly equity holdings. The default run must reproduce src/matched.py's NAV.
Writes frontend/app/index.validation.json.
"""
import json
import numpy as np
import pandas as pd
from audit_prices import ROOT, RAW, SRC
from matched import prices
from validation import summary, bootstrap, select, LOOKBACKS, VOL_WINDOWS, CANDIDATES, MIX

SOURCE = '069500'


def default_inputs():
    op, cl, vol = prices()
    index = pd.read_csv(SRC/'index_1028.csv', index_col=0, parse_dates=True)
    return op, cl, vol, index, lambda day: RAW/f'replication/{day:%Y%m%d}_{SOURCE}.csv'


class IndexStudy:
    def __init__(self, inputs=None, exclude=()):
        op, cl, vol, index, holdings = inputs or default_inputs()
        # Price arrays run on the longer price calendar so the first signal has 126 days of history.
        full_cal = cl.index
        assert full_cal[-1] == index.index[-1] and index.index.isin(full_cal).all()
        self.calendar = full_cal
        self.codes = list(cl.columns)
        self.op, self.cl, self.vol = (x.reindex(full_cal).fillna(0).to_numpy() for x in (op, cl, vol))
        self.index_open = index.시가.reindex(full_cal).to_numpy()
        self.index_close = index.종가.reindex(full_cal).to_numpy()
        cal = index.index
        signals = cal.to_series().groupby(cal.to_period('M')).first().tolist()
        self.months = []
        pos = {c: i for i, c in enumerate(self.codes)}
        for k, day in enumerate(signals):
            s = full_cal.get_loc(day)
            frame = pd.read_csv(holdings(day), dtype=str).set_index('티커')
            w = frame.loc[~frame.구성종목명.isin(['원화현금', '원화예금']), '시가총액'].astype(float)
            w = w[(w > 0) & ~w.index.isin(exclude)]
            ids = np.array([pos[c] for c in w.index])
            hist = self.cl[s-126:s+1, ids]
            full = (hist > 0).all(axis=0)
            h = hist[:, full]
            rank = lambda x: (pd.Series(x).rank().to_numpy()-1)/(len(x)-1)
            daily = h[1:]/h[:-1]-1
            mom = {n: rank(h[-22]/h[-n-1]-1) for n in LOOKBACKS}
            low = {n: rank(-daily[-n:].std(axis=0, ddof=1)) for n in VOL_WINDOWS}
            last = full_cal.get_loc(signals[k+1]) if k+1 < len(signals) else len(full_cal)-1
            assert full_cal[s+1] == cal[cal.get_loc(day)+1]
            self.months.append(dict(signal=s, entry=s+1, last=last, ids=ids, base=(w/w.sum()).to_numpy(),
                                    full=full, mom=mom, low=low, date=str(full_cal[s+1].date())))
        self.days = full_cal[self.months[0]['entry']:]
        self.ends = np.flatnonzero(np.r_[self.days.month[1:] != self.days.month[:-1], True])

    def weights(self, k, mix, m=126, v=63, limit=False):
        x = self.months[k]
        w = x['base'].copy()
        if mix is None:
            return w
        alpha = mix[k] if isinstance(mix, dict) else mix
        score = np.full(len(w), .5)
        score[x['full']] = alpha*x['mom'][m]+(1-alpha)*x['low'][v]
        t = w*(.5+score)
        t /= t.sum()
        if limit:
            gap = t-w
            t = w+gap*min(1, .02/max(1e-12, np.abs(gap).max()))
        return t

    def simulate(self, mix, m=126, v=63, fee=.001, start=0, stop=None, limit=False):
        """Mirror of matched.simulate for one portfolio. Starts from cash at month `start`."""
        stop = stop or len(self.months)
        shares = np.zeros(len(self.codes))
        path = []
        for k in range(start, stop):
            x = self.months[k]
            e, s = x['entry'], x['signal']
            target = np.zeros(len(self.codes))
            target[x['ids']] = self.weights(k, mix, m, v, limit)
            frozen = ~((self.op[e] > 0) & (self.vol[e] > 0)) & ((target > 0) | (shares > 0))
            actual = np.where(frozen, self.cl[s], self.op[e])
            held = shares*np.where(shares > 0, actual, 0)
            initial = 1. if k == start else held.sum()
            available = initial-held[frozen].sum()
            target[frozen] = 0
            target /= target.sum()
            cost = 0.
            for _ in range(12):
                after = target*(available-cost)
                after[frozen] = held[frozen]
                cost = fee*np.abs(after-held).sum()
            assert abs(after.sum()+cost-initial) < 1e-9
            live = after > 0
            shares = np.zeros(len(self.codes))
            shares[live] = after[live]/actual[live]
            end = self.months[k+1]['signal'] if k+1 < stop else (x['last'] if k+1 < len(self.months) else len(self.calendar)-1)
            marks = self.cl[e:end+1][:, live]
            assert (marks > 0).all()
            path.extend(marks @ shares[live])
        return np.array(path)

    def ref(self, start=0, stop=None):
        stop = stop or len(self.months)
        e = self.months[start]['entry']
        end = self.months[stop]['signal'] if stop < len(self.months) else len(self.calendar)-1
        return self.index_close[e:end+1]/self.index_open[e]

    def factors(self, mix):
        ic, groups, missing = [], [], []
        for k, x in enumerate(self.months[:-1]):
            ids = x['ids'][x['full']]
            score = mix*x['mom'][126]+(1-mix)*x['low'][63]
            entry, exit_ = self.op[x['entry'], ids], self.op[self.months[k+1]['entry'], ids]
            ok = (entry > 0) & (exit_ > 0)
            missing.extend((self.months[k+1]['date'], self.codes[j]) for j in ids[~ok])
            ret = exit_[ok]/entry[ok]-1
            rank = lambda y: (pd.Series(y).rank().to_numpy()-1)/(len(y)-1)
            r = rank(score[ok])
            ic.append(float(np.corrcoef(r, rank(ret))[0, 1]))
            bins = np.minimum(4, (r*5).astype(int))
            groups.append([ret[bins == j].mean() for j in range(5)])
        return dict(ic=ic, quintiles=np.mean(groups, axis=0).tolist(), missing=missing)

    def rolling(self, path, ref):
        out = []
        for y in (path, ref):
            level = np.r_[1., y[self.ends[:-1]]]
            out.append(level[12:]/level[:-12]-1)
        r = lambda y: np.diff(np.r_[1., y])/np.r_[1., y[:-1]]
        active = r(path)-r(ref)
        cuts = np.r_[-1, self.ends[:-1]]
        te = [active[i+1:j+1].std(ddof=1)*np.sqrt(252) for i, j in zip(cuts, cuts[12:])]
        monthly = lambda y: np.diff(np.r_[1., y[self.ends[:-1]]])/np.r_[1., y[self.ends[:-1]]][:-1]
        excess = monthly(path)-monthly(ref)
        return dict(rollingGap=(out[0]-out[1]).tolist(), rollingTE=te, mean=float(excess.mean()),
                    ci=[bootstrap(excess, b) for b in (3, 6)])

    def offset(self, k):
        return self.months[k]['entry']-self.months[0]['entry']

    def forward(self):
        choices, folds = {}, []
        for k in range(24, 60, 6):
            ref = self.ref(k-24, k)
            train = {w: self.simulate(w, start=k-24, stop=k) for w in CANDIDATES}
            chosen = select(train, ref)
            choices.update({j: chosen for j in range(k, k+6)})
            folds.append(dict(train=self.months[k-24]['date'], cut=str(self.days[self.ends[k-1]].date()),
                              start=self.months[k]['date'], end=str(self.days[self.ends[k+5]].date()),
                              weight=chosen, trainIR=summary(train[chosen], ref)['ir']))
        paths = [self.simulate(choices, start=24), self.simulate(.5, start=24), self.ref(24)]
        cut = self.ends[24:]-self.offset(24)
        levels = np.array([np.r_[1., y[cut]] for y in paths])
        for j, fold in enumerate(folds):
            a, b, c = levels[:, 6*j+6]/levels[:, 6*j]-1
            fold.update(gap=float(a-c), fixed=float(b-c))
        return dict(folds=folds, series=levels.tolist(), dynamic=summary(paths[0], paths[2]),
                    fixed=summary(paths[1], paths[2]))

    def split(self):
        pre_ref, post_ref = self.ref(0, 36), self.ref(36)
        pre = {w: self.simulate(w, stop=36) for w in CANDIDATES}
        winner = select(pre, pre_ref)
        return dict(weight=winner, cut=str(self.days[self.ends[35]].date()), start=self.months[36]['date'],
                    rows=[dict(weight=w, train=summary(pre[w], pre_ref), test=summary(self.simulate(w, start=36), post_ref))
                          for w in sorted(CANDIDATES)])

    def compute(self):
        assert len(self.months) == 60 and str(self.calendar[-1].date()) == '2026-12-21'
        saved = pd.read_csv(RAW/f'matched/{SOURCE}_matched.csv', index_col=0, parse_dates=True)
        ref = self.ref()
        paths = {k: self.simulate(w) for k, w in MIX.items()}
        paths['base'] = self.simulate(None)
        paths['limited'] = self.simulate(.5, limit=True)
        for k, p in paths.items():
            np.testing.assert_allclose(p, saved[k].to_numpy(), atol=1e-9, rtol=0)
        assert len(ref) == len(saved) and abs(ref[-1]-1-1.0553773894598621) < 1e-12
        result = dict(source=SOURCE, dates=[x['date'] for x in self.months], months=[str(x.date()) for x in self.days[self.ends]],
                      runs={}, forward=self.forward(), split=self.split(), mom=LOOKBACKS, vol=VOL_WINDOWS)
        for k, w in MIX.items():
            f = self.factors(w)
            result['runs'][k] = dict(**f, **self.rolling(paths[k], ref), **summary(paths[k], ref), equal=None,
                                     icci=bootstrap(np.asarray(f['ic']), 3),
                                     costs=[dict(bp=b, **summary(self.simulate(w, fee=b/10000), ref)) for b in (0, 5, 10, 20, 30, 50)])
        result['grid'] = [[summary(self.simulate(.5, m, v), ref)['ir'] for v in VOL_WINDOWS] for m in LOOKBACKS]
        result['mix'] = [dict(weight=w, **summary(self.simulate(w), ref)) for w in sorted(CANDIDATES)]
        return result


if __name__ == '__main__':
    result = IndexStudy().compute()
    path = ROOT/'frontend/app/index.validation.json'
    path.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=1), encoding='utf8')
    for k, r in result['runs'].items():
        print(k, 'IC %.3f' % np.mean(r['ic']), 'pos %d/%d' % (sum(x > 0 for x in r['ic']), len(r['ic'])), 'icci', np.round(r['icci'], 3),
              'gap %.2f te %.2f ir %.2f' % (100*r['gap'], 100*r['te'], r['ir']), 'roll wins', sum(x > 0 for x in r['rollingGap']), len(r['rollingGap']))
    print('grid', np.round(result['grid'], 2).tolist())
    print('mix', [(m['weight'], round(100*m['gap'], 2), round(100*m['te'], 2), round(m['ir'], 2)) for m in result['mix']])
    print('split', result['split']['weight'], [(r['weight'], round(100*r['test']['gap'], 2), round(r['test']['ir'], 2)) for r in result['split']['rows']])
    f = result['forward']
    print('forward', {k: round(v, 4) for k, v in f['dynamic'].items()}, {k: round(v, 4) for k, v in f['fixed'].items()})
    print([(x['start'], x['weight'], round(100*x['gap'], 2), round(100*x['fixed'], 2)) for x in f['folds']])

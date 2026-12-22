"""Fixed-snapshot diagnostics. No network, no optimization of the baseline."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'frontend/app'
RAW = ROOT / 'data/raw/krx_20261221'
MIX = {'blend': .5, 'momentum': 1., 'stable': 0.}
LOOKBACKS = [63, 84, 105, 126]
VOL_WINDOWS = [21, 42, 63, 126]
CANDIDATES = [.5, .25, .75, 0., 1.]


def rank(x):
    return (pd.Series(x).rank().to_numpy() - 1) / (len(x) - 1)


def summary(v, ref):
    def returns(x):
        return np.diff(np.r_[1., x]) / np.r_[1., x[:-1]]
    active = returns(v) - returns(ref)
    te = active.std(ddof=1) * np.sqrt(252)
    return dict(total=v[-1]-1, base=ref[-1]-1, gap=v[-1]-ref[-1],
                te=te, ir=active.mean()*252/te if te > 1e-12 else 0.)


def bootstrap(x, block):
    # Circular blocks of consecutive monthly active returns, with replacement.
    rng = np.random.default_rng(20261221)
    start = rng.integers(len(x), size=(5000, int(np.ceil(len(x)/block))))
    idx = (start[:, :, None] + np.arange(block)) % len(x)
    means = x[idx.reshape(len(start), -1)[:, :len(x)]].mean(axis=1)
    return np.quantile(means, [.025, .975]).tolist()


def select(train, ref):
    # Ties prefer the fixed blend. Inputs stop before the first test month.
    return max(CANDIDATES, key=lambda k: summary(train[k], ref)['ir'])


class Study:
    def __init__(self, raw=RAW, results=APP/'results.json'):
        data = json.loads(results.read_text('utf8'))
        self.runs = data['runs']
        rows = self.runs['base']['months']
        self.codes = data['codes']
        prices = {c: pd.read_parquet(raw/'ohlcv'/(c+'.parquet')) for c in self.codes}
        def panel(key):
            return pd.DataFrame({c: p[key] for c,p in prices.items()}, index=prices['005930'].index)
        close = panel('close')
        self.days = pd.DatetimeIndex([d[0] for d in self.runs['base']['days']])
        self.close = close.loc[self.days].fillna(0).to_numpy()
        self.open = panel('open').loc[self.days].fillna(0).to_numpy()
        self.orders = []
        self.dates = []
        self.indices = []
        for tr in rows:
            j = close.index.get_loc(tr['signal'])
            assert close.index[j+1] == pd.Timestamp(tr['date'])
            self.indices.append(self.days.get_loc(tr['date']))
            self.dates.append(tr['date'])
            eligible = [r for r in tr['rows'] if r[3] > 0]
            ids = np.array([self.codes.index(r[0]) for r in eligible])
            hist = close.iloc[j-126:j+1, ids].to_numpy()
            assert hist.shape[0] == 127 and (hist > 0).all()
            momentum = {n: rank(hist[-22]/hist[-n-1]-1) for n in LOOKBACKS}
            daily = hist[1:]/hist[:-1]-1
            vol = {n: rank(-daily[-n:].std(axis=0,ddof=1)) for n in VOL_WINDOWS}
            self.orders.append((ids, np.array([r[3] for r in eligible]), momentum, vol))
        self.ends = np.flatnonzero(np.r_[self.days.month[1:] != self.days.month[:-1],True])
        assert len(self.ends) == len(rows) and self.indices[0] == 0

    def simulate(self, mix, m=126, v=63, cost=.001, equal=False, start=0, stop=None):
        # Orders use only data through signal close. Frozen holdings cannot fund trades.
        stop = stop or len(self.orders)
        pos = np.zeros(len(self.codes))
        path = []
        for k in range(start, stop):
            ids, weights, mom, stable = self.orders[k]
            w = np.ones(len(ids)) if equal else weights.copy()
            if mix is not None:
                alpha = mix[k] if isinstance(mix, dict) else mix
                w *= .5 + alpha*mom[m] + (1-alpha)*stable[v]
            w /= w.sum()
            i = self.indices[k]
            end = self.indices[k+1] if k+1 < stop else self.ends[stop-1]+1
            price = self.open[i]
            assert (price[ids] > 0).all()
            locked = (price <= 0) & (pos > 0)
            old = pos * np.where(locked, self.close[max(0,i-1)], price)
            cash = 1. if k == start else old[~locked].sum()
            new = np.where(locked,old,0.)
            fee = 0.
            for _ in range(12):
                new[ids] = w*(cash-fee)
                fee = np.abs(new-old).sum()*cost
            assert abs(new[ids].sum()+fee-cash) < 1e-9
            pos[~locked] = 0
            pos[ids] = new[ids]/price[ids]
            assert (self.close[i:end, pos>0] > 0).all()
            path.extend(self.close[i:end] @ pos)
        return np.array(path)

    def factors(self, mix):
        ic, groups, missing = [], [], []
        for k,(ids,_,mom,stable) in enumerate(self.orders[:-1]):
            score = mix*mom[126]+(1-mix)*stable[63]
            entry,exit_price = self.open[self.indices[k],ids],self.open[self.indices[k+1],ids]
            ok = exit_price > 0
            missing.extend((self.dates[k+1], self.codes[j]) for j in ids[~ok])
            ret = exit_price[ok]/entry[ok]-1
            ranks = rank(score[ok])
            ic.append(np.corrcoef(ranks,rank(ret))[0,1])
            # Midranks preserve ties at bin boundaries.
            bins = np.minimum(4,(ranks*5).astype(int))
            groups.append([ret[bins==j].mean() for j in range(5)])
        return dict(ic=ic,quintiles=np.mean(groups,axis=0).tolist(),missing=missing)

    def rolling(self, path, ref):
        # Start at first open and then each month-end. Exclude incomplete December.
        out = []
        for x in (path,ref):
            level = np.r_[1., x[self.ends[:-1]]]
            out.append(level[12:]/level[:-12]-1)
        active = np.diff(np.r_[1.,path])/np.r_[1.,path[:-1]] - np.diff(np.r_[1.,ref])/np.r_[1.,ref[:-1]]
        cuts = np.r_[-1,self.ends[:-1]]
        te = [active[i+1:j+1].std(ddof=1)*np.sqrt(252) for i,j in zip(cuts,cuts[12:])]
        def monthly(x):
            val = np.r_[1.,x[self.ends[:-1]]]
            return np.diff(val)/val[:-1]
        excess = monthly(path)-monthly(ref)
        return dict(rollingGap=(out[0]-out[1]).tolist(), rollingTE=te, mean=excess.mean(),
                    ci=[bootstrap(excess,b) for b in (3,6)])

    def forward(self):
        # Fit each 24-month candidate from cash; continuous test holdings at switches.
        choices, folds = {}, []
        for k in range(24,60,6):
            ref = self.simulate(None,start=k-24,stop=k)
            train = {w:self.simulate(w,start=k-24,stop=k) for w in CANDIDATES}
            chosen = select(train,ref)
            choices.update({j:chosen for j in range(k,k+6)})
            folds.append(dict(train=self.dates[k-24],cut=str(self.days[self.ends[k-1]].date()),
                              start=self.dates[k],end=str(self.days[self.ends[k+5]].date()),
                              weight=chosen,trainIR=summary(train[chosen],ref)['ir']))
        paths = [self.simulate(w,start=24) for w in (choices,.5,None)]
        levels = np.array([np.r_[1.,x[self.ends[24:]-self.indices[24]]] for x in paths])
        for j,fold in enumerate(folds):
            a,b,c = levels[:,6*j+6]/levels[:,6*j]-1
            fold.update(gap=a-c,fixed=b-c)
        return dict(folds=folds, series=levels.tolist(),dynamic=summary(paths[0],paths[2]),
                    fixed=summary(paths[1],paths[2]))

    def split(self):
        # Single retrospective split. Both samples start from cash.
        pre_ref = self.simulate(None,stop=36)
        pre = {w:self.simulate(w,stop=36) for w in CANDIDATES}
        winner = select(pre,pre_ref)
        post_ref = self.simulate(None,start=36)
        return dict(weight=winner, cut=str(self.days[self.ends[35]].date()),
                    start=self.dates[36], rows=[
                        dict(weight=w,train=summary(pre[w],pre_ref),
                             test=summary(self.simulate(w,start=36),post_ref))
                        for w in sorted(CANDIDATES)])

    def compute(self):
        assert len(self.orders)==60 and str(self.days[-1].date())=='2026-12-21'
        paths = {k:self.simulate(w) for k,w in {**MIX,'base':None}.items()}
        for k,path in paths.items():
            np.testing.assert_allclose(path,[d[1] for d in self.runs[k]['days']],rtol=0,atol=1e-10)
        ref = paths['base']
        result = dict(dates=self.dates,months=[str(x.date()) for x in self.days[self.ends]],
                      runs={},forward=self.forward(),split=self.split(),mom=LOOKBACKS,vol=VOL_WINDOWS)
        for k,w in MIX.items():
            a = paths[k]
            result['runs'][k] = dict(**self.factors(w),**self.rolling(a,ref),**summary(a,ref),
                equal=summary(self.simulate(w,equal=True),self.simulate(None,equal=True)),
                costs=[dict(bp=b,**summary(self.simulate(w,cost=b/10000),self.simulate(None,cost=b/10000)))
                       for b in (0,5,10,20,30,50)])
        result['grid'] = [[summary(self.simulate(.5,m,v),ref)['ir'] for v in VOL_WINDOWS] for m in LOOKBACKS]
        result['mix'] = [dict(weight=w,**summary(self.simulate(w),ref)) for w in sorted(CANDIDATES)]
        return result


if __name__ == '__main__':
    result = Study().compute()
    text = json.dumps(result,ensure_ascii=False,allow_nan=False,indent=1)
    path = APP/'validation.json'
    path.with_suffix('.tmp').write_text(text,encoding='utf8')
    path.with_suffix('.tmp').replace(path)
    for key,r in result['runs'].items():
        print(key,np.mean(r['ic']),r['quintiles'],r['equal']['gap'],r['ci'],r['missing'])
    print(result['grid'],result['forward']['dynamic'],result['forward']['fixed'])

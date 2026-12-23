"""2016-2021 replay of the KOSPI 200 enhancement (KODEX 200 weight basis) against the KOSPI 200 index.

Inputs come from src/history_index_inputs.py (ignored data/raw/history_index). Same rules as the
2022-2026 study: KODEX 200 monthly equity holdings, neutral score without 126 days of history,
next-open execution, 10bp each way, no trade when the open or volume is zero.
Writes frontend/app/history.index.json.
"""
import json
import numpy as np
import pandas as pd
from audit_prices import ROOT, RAW
from index_validation import IndexStudy, SOURCE
from validation import summary, bootstrap, MIX

DATA = RAW/'history_index'
START, END = '2016-01-01', '2021-12-30'
# Exchange claims, as in src/matched.py: from the effective date the old holding is valued at
# successor close x ratio with no trading; it is sold at the first monthly open after the new
# shares list. Ratios and dates from the companies' disclosures; checked against prices below.
#   Hyundai Securities -> KB Financial share exchange, 2016-10-19, new shares listed 2016-11-01
#   Mirae Asset Securities -> Mirae Asset Daewoo merger, 2016-12-30, listed 2017-01-20
#   LG Life Sciences -> LG Chem merger, 2017-01-01 (first trading day 01-02), listed 2017-01-17
#   Woori Bank -> Woori Financial Group 1:1 transfer; the new company first trades on 2019-02-13,
#   so the old holding keeps its last price until then.
EXCHANGES = [('003450', '105560', 0.1907312, '2016-10-19', '2016-11-02'),
             ('037620', '006800', 2.9716317, '2016-12-30', '2017-02-02'),
             ('068870', '051910', 0.2525458, '2017-01-02', '2017-02-02'),
             ('000030', '316140', 1.0, '2019-02-13', '2019-03-05')]


def holdings(day):
    """KODEX 200 holdings file. On 2018-05-02 Samsung Electronics was suspended for its 50:1 split and the
    fund file shows its value inside the KRW deposit line (27.9%). Restore it: keep the deposit at the
    previous month's cash share and give the rest back to 005930."""
    path = DATA/f'pdf/{day:%Y%m%d}_{SOURCE}.csv'
    if f'{day:%Y%m%d}' != '20180502':
        return path
    fixed = DATA/'pdf_fixed'/path.name
    if not fixed.exists():
        frame = pd.read_csv(path, dtype=str)
        prev = pd.read_csv(DATA/f'pdf/20180402_{SOURCE}.csv', dtype=str)
        cap = frame.시가총액.astype(float)
        cash = frame.구성종목명.isin(['원화예금', '원화현금'])
        assert '005930' not in set(frame.티커) and cap[cash].sum()/cap.sum() > .25
        prev_cap = prev.시가총액.astype(float)
        share = prev_cap[prev.구성종목명.isin(['원화예금', '원화현금'])].sum()/prev_cap.sum()
        keep = share*cap.sum()
        row = frame[cash].iloc[[0]].copy()
        row[['티커', '구성종목명', '계약수', '금액', '시가총액', '비중']] = ['005930', '삼성전자', '0', '0', str(cap[cash].sum()-keep), '']
        frame.loc[cash, '시가총액'] = str(keep)
        fixed.parent.mkdir(exist_ok=True)
        pd.concat([frame, row]).to_csv(fixed, index=False)
    return fixed


def inputs():
    frames = {f.stem: pd.read_parquet(f) for f in (DATA/'ohlcv').glob('*.parquet')}
    cal = frames['005930'].index
    events = []
    for old, new, ratio, start, sale in EXCHANGES:
        claim = frames[old].reindex(cal).astype(float)
        successor = frames[new].loc[start:sale]
        assert pd.Timestamp(sale) in successor.index and claim.loc[start:, 'volume'].fillna(0).eq(0).all()
        before = float(claim.close[claim.index < start].dropna().iloc[-1])
        claim.loc[successor.index, 'close'] = successor.close*ratio
        claim.loc[successor.index, ['open', 'volume']] = 0.
        claim.loc[sale, 'open'] = successor.loc[sale, 'open']*ratio
        claim.loc[sale, 'volume'] = successor.loc[sale, 'volume']
        frames[old] = claim.loc[:sale]
        events.append((old, new, start, sale, before, round(float(successor.close.iloc[0]*ratio), 1)))
    op, cl, vol = (pd.DataFrame({c: x[k] for c, x in frames.items()}).reindex(cal) for k in ('open', 'close', 'volume'))
    # A suspended stock keeps its last close; a delisted holding would show up as a missing mark (asserted in simulate).
    index = pd.read_csv(DATA/'index_1028.csv', index_col=0, parse_dates=True).loc[:cal[-1]]
    index.columns = ['시가', '고가', '저가', '종가', '거래량', '거래대금', '상장시가총액'][:len(index.columns)]
    # Signals come from the index calendar, so start it at the first replay month.
    return (op, cl, vol, index.loc[START:], holdings), events


class HistoryStudy(IndexStudy):
    def __init__(self, exclude=()):
        data, self.events = inputs()
        super().__init__(data, exclude)
        assert len(self.months) == 72 and self.months[0]['date'].startswith('2016-01')


if __name__ == '__main__':
    s = HistoryStudy()
    print('exchanges', s.events)
    ref = s.ref()
    out = dict(start=s.months[0]['date'], end=str(s.calendar[-1].date()), months=len(s.months),
               stocks=len({s.codes[i] for m in s.months for i in m['ids']}), index=float(ref[-1]-1), runs={})
    paths = {k: s.simulate(w) for k, w in MIX.items()}
    paths['base'] = s.simulate(None)
    paths['limited'] = s.simulate(.5, limit=True)
    years = s.days.year
    for k, p in paths.items():
        r = dict(**summary(p, ref))
        prev, annual = 1., []
        prev_ref = 1.
        for y in sorted(set(years)):
            j = np.flatnonzero(years == y)[-1]
            annual.append(float(p[j]/prev - ref[j]/prev_ref))
            prev, prev_ref = p[j], ref[j]
        r['annual'] = annual
        if k in MIX:
            f = s.factors(MIX[k])
            r.update(ic=float(np.mean(f['ic'])), icci=bootstrap(np.asarray(f['ic']), 3), skip=len(f['missing']))
        out['runs'][k] = r
        print(k, 'total %.2f%% gap %+.2f%%p te %.2f%% ir %.2f' % (100*r['total'], 100*r['gap'], 100*r['te'], r['ir']),
              'ic %.3f %s' % (r['ic'], np.round(r['icci'], 3)) if 'ic' in r else '', [round(100*x, 2) for x in annual])
    print('index %.2f%%' % (100*out['index']), out['start'], out['end'], out['stocks'])
    (ROOT/'frontend/app/history.index.json').write_text(json.dumps(out, ensure_ascii=False, allow_nan=False, indent=1), encoding='utf8')

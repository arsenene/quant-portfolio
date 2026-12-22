"""Collect the pre-2022 robustness sample without replacing the main snapshot."""
from pathlib import Path
import time
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT/'data/raw/history_2015_2021'


def fetch():
    import contextlib
    import os
    # Avoid printing the account identifier during pykrx initialization.
    with open(os.devnull, 'w') as stream, contextlib.redirect_stdout(stream):
        from pykrx import stock
    caps = DEST/'caps'
    quotes = DEST/'ohlcv'
    for folder in [caps, quotes]:
        folder.mkdir(exist_ok=True, parents=True)
    def prices(code):
        target = quotes/(code+'.parquet')
        if not target.exists():
            time.sleep(1)
            q = stock.get_market_ohlcv('20150501','20211230',code,adjusted=True)
            if q.empty:
                raise ValueError(code)
            q[['시가','종가']].set_axis(['open','close'],axis=1).to_parquet(target)
        return pd.read_parquet(target)
    dates = prices('005930').index
    assert dates.min() < pd.Timestamp('2015-06-01') and dates.max() == pd.Timestamp('2021-12-30')
    days = pd.Series(dates[dates.year>=2016])
    samples = []
    for dt in days.groupby(days.dt.to_period('M')).min():
        file = caps/(str(dt.date())+'.csv')
        if not file.exists():
            time.sleep(1)
            x = stock.get_market_cap_by_ticker(dt.strftime('%Y%m%d'),market='KOSPI')
            if len(x)<100 or x['거래량'].sum()==0:
                raise RuntimeError(str(dt))
            x = x.nlargest(50,'시가총액')
            frame = pd.DataFrame(dict(date=dt, code=x.index, marcap=x['시가총액'].values))
            frame.to_csv(file,index=False)
        samples.append(pd.read_csv(file,dtype={'code':str}))
        if len(samples)%12==0: print('months',len(samples),flush=True)
    m = pd.concat(samples,ignore_index=True)
    assert len(m)==3600 and not m.duplicated(['date','code']).any()
    m['name'] = m.code
    m.to_csv(DEST/'universe.csv',index=False)
    failures = []
    for i,c in enumerate(m.code.unique()):
        try:
            prices(c)
        except Exception as e:
            failures.append(c)
            print('missing',c,type(e).__name__,flush=True)
            if len(failures)>=5: break
        if i%20==0: print('tickers',i+1,'/',m.code.nunique(),flush=True)
    if failures: raise RuntimeError(failures)


if __name__=='__main__':
    fetch()

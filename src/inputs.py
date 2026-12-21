"""Local snapshots and optional KRX refresh. Credentials come from process environment."""
from pathlib import Path
import re,time,sys
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
def location(key):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',key):raise ValueError('Invalid snapshot name')
    return ROOT/'data/raw'/key

def read(key):
    path=location(key)
    m=pd.read_csv(path/'universe.csv',dtype={'code':str},parse_dates=['date'])
    groups=m.groupby('date')
    if m.empty or m.isna().any().any() or not groups.size().eq(50).all() or not groups.code.nunique().eq(50).all() or (m.marcap<=0).any():
        raise ValueError('Incomplete monthly universe')
    if not m.code.str.fullmatch('[A-Z0-9]{6}').all():raise ValueError('Invalid code')
    raw={c:pd.read_parquet(path/'ohlcv'/(c+'.parquet')) for c in m.code.unique()}
    dates=raw['005930'].index
    if not dates.is_unique or not dates.is_monotonic_increasing:raise ValueError('Invalid calendar')
    expected=pd.period_range(m.date.min(),dates.max(),freq='M')
    if not groups.size().index.to_period('M').equals(expected):raise ValueError('Missing month')
    for date in groups.groups:
        if dates[dates.to_period('M')==date.to_period('M')][0]!=date:raise ValueError('Not month start')
    return m,raw

def fetch(key,start,end):
    import os
    if not os.getenv('KRX_ID') or not os.getenv('KRX_PW'):
        raise RuntimeError('Set KRX_ID and KRX_PW in the current shell')
    from pykrx import stock
    path=location(key)
    if path.exists():raise FileExistsError('Choose a new snapshot name')
    start=pd.Period(start,freq='M').start_time
    end=pd.Timestamp(end)
    if end<=start or end>pd.Timestamp.today():raise ValueError('Invalid dates')
    first=(start-pd.DateOffset(months=8)).strftime('%Y%m%d')
    last=end.strftime('%Y%m%d')
    def prices(c):
        time.sleep(.6)
        x=stock.get_market_ohlcv(first,last,c,adjusted=True)
        if x.empty:raise ValueError('Missing prices '+c)
        return x[['시가','종가']].set_axis(['open','close'],axis=1)
    raw={'005930':prices('005930')}
    idx=raw['005930'].index
    days=pd.Series(idx[idx>=start])
    if days.empty or (end-days.max()).days>7:raise ValueError('Incomplete calendar')
    monthly=[]
    for dt in days.groupby(days.dt.to_period('M')).min():
        time.sleep(.6)
        x=stock.get_market_cap_by_ticker(dt.strftime('%Y%m%d'),market='KOSPI')
        if len(x)<50 or x['거래량'].sum()==0:raise ValueError('Incomplete market cap '+str(dt))
        x=x.nlargest(50,'시가총액')
        monthly.append(pd.DataFrame(dict(date=dt,code=x.index,marcap=x['시가총액'].values)))
    m=pd.concat(monthly,ignore_index=True)
    names={}
    for c in m.code.unique():
        if c not in raw:raw[c]=prices(c)
        time.sleep(.5)
        names[c]=stock.get_market_ticker_name(c) or c
    m['name']=m.code.map(names)
    (path/'ohlcv').mkdir(parents=True,exist_ok=False)
    for c,x in raw.items():x.to_parquet(path/'ohlcv'/(c+'.parquet'))
    m.to_csv(path/'universe.csv',index=False)
    read(key)

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('python src/inputs.py NAME YYYY-MM YYYY-MM-DD')
    fetch(*sys.argv[1:])

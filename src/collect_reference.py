from pathlib import Path
import requests,time,json,pandas as pd
from pykrx import stock

root=Path(__file__).resolve().parents[1]/'data/raw/krx_20261221'
for code in ['1001','1028']:
    frame=stock.get_index_ohlcv_by_date('20220103','20261221',code)
    assert len(frame)>1100
    frame.to_csv(root/('index_'+code+'.csv'))
out=root/'income'
out.mkdir(exist_ok=True)
m=pd.read_csv(root/'universe.csv',dtype={'code':str})
for i,c in enumerate(m.code.unique()):
 p=out/(c+'.json')
 if p.exists():continue
 try:
    time.sleep(1)
    r=requests.get('https://query1.finance.yahoo.com/v8/finance/chart/'+c+'.KS',params=dict(period1=1640995200,period2=1797897600,interval='1d',events='div,splits'),headers={'User-Agent':'Mozilla/5.0'},timeout=10)
    if r.status_code==429:print('rate limited');break
    x=r.json()['chart']['result'][0]
    assert x['meta']['symbol']==c+'.KS' and x['meta']['currency']=='KRW'
    d=pd.to_datetime(x['timestamp'],unit='s',utc=True).tz_convert('Asia/Seoul').strftime('%Y-%m-%d')
    obj=dict(close=dict(zip(d,x['indicators']['quote'][0]['close'])),div=x.get('events',{}).get('dividends',{}))
    p.write_text(json.dumps(obj))
    if i%10==0:print(i,c,len(d),len(obj['div']),flush=True)
 except Exception as e: print(c,type(e).__name__,flush=True)

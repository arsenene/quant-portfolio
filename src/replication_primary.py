from pathlib import Path
import time
from pykrx import stock
from pykrx.website.krx.market.wrap import 지수구성종목
import pandas as pd
d=(Path(__file__).resolve().parents[1]/'data/raw')
m=pd.read_csv(d/'krx_20261221/universe.csv',dtype={'code':str})
o=d/'replication/primary'
o.mkdir(exist_ok=True)
for c in m[m.date>='2026-08-01'].code.unique():
 f=o/(c+'.parquet')
 if f.exists():continue
 time.sleep(.85)
 x=stock.get_market_ohlcv('20260910','20261221',c,adjusted=False)
 if len(x):x.to_parquet(f)
print(len(list(o.glob('*'))))
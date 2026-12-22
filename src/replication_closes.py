from pathlib import Path
import time
from pykrx import stock
from pykrx.website.krx.market.wrap import 지수구성종목
import pandas as pd
d=(Path(__file__).resolve().parents[1]/'data/raw/replication')
for date in pd.read_csv(d.parent/'krx_20261221/index_1028.csv',index_col=0).loc['2026-09-10':].index:
 day=date.replace('-','')
 file=d/f'check_{day}.csv'
 if file.exists():continue
 time.sleep(.8)
 x=지수구성종목().fetch(day,'028','1').set_index('ISU_SRT_CD')
 assert len(x)>=198
 x.to_csv(file)
print(len(list(d.glob('check_*.csv'))))
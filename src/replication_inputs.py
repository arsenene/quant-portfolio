"""Collect monthly research inputs to ignored data/ only. Requires an authenticated pykrx session."""
from pathlib import Path
import json
import time
from pykrx import stock
from pykrx.website.krx.market.wrap import 지수구성종목
import pandas as pd

root = Path(__file__).resolve().parents[1]
folder = root/'data/raw/replication'
prices = folder/'prices'
prices.mkdir(parents=True, exist_ok=True)
months = json.loads((root/'frontend/app/results.json').read_text(encoding='utf8'))['runs']['base']['months']
tickers = set()
for month in months:
    day = month['signal'].replace('-', '')
    for code in ('1028','069500','102110'):
        path = folder/f'{day}_{code}.csv'
        if not path.exists():
            time.sleep(1)
            frame = (지수구성종목().fetch(day, '028', '1').set_index('ISU_SRT_CD')
                     if code=='1028' else stock.get_etf_portfolio_deposit_file(code, day))
            if len(frame)<160:
                raise ValueError(f'Incomplete snapshot {day} {code}')
            frame.to_csv(path)
        if code=='1028':
            tickers.update(pd.read_csv(path, dtype=str).iloc[:,0])

for code in sorted(tickers):
    path = prices/f'{code}.parquet'
    if path.exists():
        continue
    time.sleep(1)
    frame = stock.get_market_ohlcv('20220103','20261221',code,adjusted=True)
    if frame.empty:
        print('No prices:',code)
    else:
        frame['종가'].to_frame('close').to_parquet(path)

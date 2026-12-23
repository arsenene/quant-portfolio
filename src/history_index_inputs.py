"""Collect 2016-2021 inputs for the KODEX 200 enhancement replay into ignored data/raw/history_index.

Monthly KODEX 200 (069500) holdings on the same signal days as the top-50 history replay,
adjusted daily open/close/volume for every held stock, and the KOSPI 200 price index.
Requires KRX_ID / KRX_PW in the environment (authenticated pykrx session).
"""
from pathlib import Path
import time
import pandas as pd
from pykrx import stock

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'data/raw/history_index'
FIRST, LAST = '20150601', '20211230'
(OUT/'pdf').mkdir(parents=True, exist_ok=True)
(OUT/'ohlcv').mkdir(exist_ok=True)

signals = sorted(pd.read_csv(ROOT/'data/raw/history_2015_2021/universe.csv', parse_dates=['date']).date.unique())
assert len(signals) == 72
tickers = set()
for day in signals:
    key = pd.Timestamp(day).strftime('%Y%m%d')
    path = OUT/'pdf'/f'{key}_069500.csv'
    if not path.exists():
        time.sleep(1)
        frame = stock.get_etf_portfolio_deposit_file('069500', key)
        if len(frame) < 160:
            raise ValueError(f'Incomplete holdings {key}: {len(frame)}')
        frame.to_csv(path)
    frame = pd.read_csv(path, dtype={0: str}, index_col=0)
    tickers.update(c for c in frame.index if str(c).isdigit() and len(str(c)) == 6)
print('months', len(signals), 'tickers', len(tickers), flush=True)

empty = []
for code in sorted(tickers):
    path = OUT/'ohlcv'/f'{code}.parquet'
    if path.exists():
        continue
    time.sleep(1)
    x = stock.get_market_ohlcv(FIRST, LAST, code, adjusted=True)
    if x.empty:
        empty.append(code)
        continue
    x = x.iloc[:, [0, 3, 4]]
    x.columns = ['open', 'close', 'volume']
    x.to_parquet(path)
print('no prices', empty, flush=True)

path = OUT/'index_1028.csv'
if not path.exists():
    stock.get_index_ohlcv(FIRST, '20220110', '1028').to_csv(path)
print('done', flush=True)

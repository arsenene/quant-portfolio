"""Run after index_view.py with pykrx credentials set via the environment."""
import json
import time
from pykrx import stock
from audit_prices import RAW, ROOT


def collect():
    folder = RAW/'sectors'
    folder.mkdir(parents=True, exist_ok=True)
    view = json.loads((ROOT/'frontend/app/index.view.json').read_text(encoding='utf8'))
    for day, _ in view['calendar']:
        target = folder/(day+'.parquet')
        if target.exists():
            continue
        data = stock.get_market_sector_classifications(day.replace('-', ''), 'KOSPI')
        if len(data)<500 or '업종명' not in data or not data.index.is_unique:
            raise ValueError(f'Invalid KRX sector response {day}')
        data.to_parquet(target)
        time.sleep(1)


if __name__ == '__main__':
    collect()

import sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8791/'
data=json.loads(Path('frontend/app/benchmarks.json').read_text(encoding='utf8'))
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':390,'height':850})
 p.goto(url,wait_until='networkidle')
 p.set_default_timeout(5000)
 for key in ['blend','momentum','stable']:
    p.locator('select').first.select_option(key)
    for i,label in enumerate(['1개월','3개월','6개월','1년','전체']):
        p.get_by_text(label,exact=True).first.click()
        te=data['periods'][i]['te'][key]
        p.get_by_text(f'KOSPI 200 대비 {te*100:.2f}%',exact=True).wait_for()
        assert p.locator('.plot polyline').count()==3
        assert not p.evaluate('document.documentElement.scrollWidth>innerWidth')
 p.locator('nav button').nth(3).click()
 assert p.locator('section').filter(has_text='종목별 초과수익 기여도').locator('tbody tr').count()==20
 p.get_by_text('종목 보기',exact=False).last.click()
 assert p.locator('section').filter(has_text='종목별 초과수익 기여도').locator('tbody tr').count()>20
 print('15 ranges, index line and expandable contributions OK',url)
 b.close()

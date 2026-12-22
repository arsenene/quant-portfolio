from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image
Path("qa").mkdir(exist_ok=True)
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 for width in [1440,390]:
    p=b.new_page(viewport={'width':width,'height':980})
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://127.0.0.1:8791/',wait_until='networkidle')
    p.set_default_timeout(4500)
    p.locator('h1').wait_for()
    def shot(n):
        file=f'qa/{n}{width}.png'
        p.screenshot(path=file)
        im=Image.open(file);im.thumbnail((850,620));im.save(file)
    shot('home')
    for label in ['1개월','3개월','6개월','1년','전체']:
        p.get_by_text(label,exact=True).first.click()
    for v in ['stable','momentum','blend']:
        p.locator('select').first.select_option(v)
    for i in range(5):
        p.locator('nav button').nth(i).click()
        if i==3:
            p.get_by_text('연도별 성과와 공식 가격지수 비교',exact=True).click()
            for strategy in ('stable','momentum','blend'):
                p.locator('select').first.select_option(strategy)
                p.get_by_text('비교 기준에 따른 성과 차이',exact=True).wait_for()
            body=p.locator('body').inner_text()
            assert '105.54%' in body and '125.13%' in body and '-1.29%p' in body
        if i in (1,2):
            p.locator('select').last.select_option('0')
            p.locator('input').fill('삼성전자')
            assert p.locator('tbody tr').count()>0
        assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        assert 'NaN' not in p.locator('body').inner_text()
    p.get_by_text('산출 기준 ↗').click()
    p.get_by_role('dialog').wait_for()
    assert not errors,errors
    print(width,'OK')
 b.close()

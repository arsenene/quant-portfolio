"""Main dashboard smoke test: every tab, strategy, range and table at 1440px and 390px."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8791/'
Path("qa").mkdir(exist_ok=True)
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 for width in [1440,390]:
    p=b.new_page(viewport={'width':width,'height':980})
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url,wait_until='networkidle')
    p.set_default_timeout(4500)
    p.locator('h1').wait_for()
    body=p.locator('body').inner_text()
    assert 'KOSPI 200 인핸스드 전략' in body and '114.20%' in body and '+8.66%p' in body and '1.45%' in body and '0.39%' in body
    file=f'qa/home{width}.png'; p.screenshot(path=file); im=Image.open(file); im.thumbnail((850,620)); im.save(file)
    for label in ['1개월','3개월','6개월','1년','전체']:
        p.get_by_text(label,exact=True).first.click()
    for v in ['stable','momentum','limited','blend']:
        p.locator('select').first.select_option(v)
    for i in range(5):
        p.locator('nav button').nth(i).click()
        if i==3:
            p.get_by_text('연도별 지수 대비 · 비용 민감도 · 신뢰구간',exact=True).click()
            body=p.locator('body').inner_text()
            assert '105.54%' in body and '+9.56%p' in body and '-0.12%p' in body
            assert 'KOSPI 200 대비 누적 초과수익' in body and '초과수익 기여\n' not in body
            p.locator('.plot').first.hover()
            assert '%p' in p.locator('.tip').inner_text()
        if i in (1,2):
            p.locator('tbody tr').first.wait_for()
            assert p.locator('tbody tr').count()>150 and p.get_by_text('종목 보기',exact=False).count()==0
            grid=p.locator('.tall')
            assert grid.evaluate('e=>e.scrollHeight>e.clientHeight+100')
            grid.evaluate('e=>e.scrollTop=e.scrollHeight')
            assert p.locator('.tall thead th').first.evaluate('e=>e.getBoundingClientRect().top>=e.closest(".tall").getBoundingClientRect().top-1')
            p.locator('input').fill('하이닉스')
            assert p.locator('tbody tr').count()==1
            p.locator('input').fill('')
            p.locator('select').last.select_option('0')
            p.locator('input').fill('삼성전자')
            assert p.locator('tbody tr').count()>0
        for v in ['stable','momentum','limited','blend']:
            p.locator('select').first.select_option(v)
            text=p.locator('body').inner_text()
            assert not any(s in text for s in ['NaN','undefined','Infinity'])
        assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),(width,i)
    p.get_by_text('산출 기준 ↗').click()
    p.get_by_role('dialog').wait_for()
    assert not errors,errors
    print(width,'OK')
 b.close()

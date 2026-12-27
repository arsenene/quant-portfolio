import sys
from playwright.sync_api import sync_playwright

with sync_playwright() as w:
    browser=w.chromium.launch(channel='msedge',headless=True)
    for width in (390,1440):
        p=browser.new_page(viewport=dict(width=width,height=950))
        p.set_default_timeout(4000)
        p.goto(sys.argv[1],wait_until='networkidle')
        p.get_by_role('button',name='지수 대비',exact=True).click()
        p.locator('.plot').first.hover()
        assert '%p' in p.locator('.tip').inner_text()
        for tab in (3,4,5):
            p.locator('nav button').nth(tab).click()
            for summary in p.locator('summary').all():
                if summary.is_visible(): summary.click()
            for key in ['blend','limited','stable','momentum'] if tab!=5 else ['blend']:
                if tab!=5:p.locator('select').first.select_option(key)
                for period in ['1개월','3개월','6개월','1년','전체'] if tab==3 else ['']:
                    if period:p.get_by_text(period,exact=True).first.click()
                    content=p.locator('body').inner_text()
                    if tab==3:assert '업종 배분' in content and '전략별 결과 · '+period in content
                    if tab==4:assert '111.45%' in content and '위험 기여 상위 업종' in content
                    assert not any(v in content for v in ['NaN','undefined','Infinity'])
                    assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),(width,tab,key)
        print(width,'decision OK')
    browser.close()

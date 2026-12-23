import sys
from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image
shots=Path(__file__).resolve().parents[1]/'qa'
shots.mkdir(exist_ok=True)
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 for width in [1440,390,320]:
    page=b.new_page(viewport={'width':width,'height':935})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8791/',wait_until='networkidle')
    page.set_default_timeout(4000)
    page.get_by_role('button',name='전략검증').click()
    body=page.locator('body').inner_text()
    assert '삼성전자를 빼도 초과수익이 남았을까?' in body and '+10.20%p' in body and '-0.34%p' in body and '12.66%p' not in body
    for i,phrase in enumerate(['0.050','41개','+8.66%p','134.72%']):
        page.locator('.vnav button').nth(i+1).click()
        page.get_by_text(phrase,exact=False).first.wait_for()
        if i==0:
            assert '0.007 ~ 0.093' in page.locator('body').inner_text()
        if i==1:
            assert '0.43 → 0.56' in page.locator('body').inner_text() and '73.39%' in page.locator('body').inner_text()
            page.get_by_text('이전 6년에도 같은 결과가 나왔을까?',exact=True).wait_for()
        if i==3:
            page.get_by_text('후보별 학습·시험 결과 비교',exact=True).click()
            body=page.locator('body').inner_text()
            assert '1.15' in body and '131.44%' not in body and '고정 50:50이 더 나았습니다' in body
        for key in ['stable','momentum','limited','blend']:
            page.locator('select').first.select_option(key)
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            body=page.locator('body').inner_text()
            assert not any(s in body for s in ['NaN','undefined','Infinity','다시 생성'])
        if width!=320:
            target=shots/f'validation-{width}-{i}.png'
            page.screenshot(path=target,full_page=True)
            im=Image.open(target); im.thumbnail((760,720)); im.save(target)
    page.locator('nav button').first.click()
    assert '114.20%' in page.locator('body').inner_text()
    assert not errors,errors
    print(width,'OK')
 b.close()

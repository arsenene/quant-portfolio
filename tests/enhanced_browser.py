"""Starting-point comparison inside the validation tab."""
import sys
from playwright.sync_api import sync_playwright
from PIL import Image
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8791/'
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 for width in [1440,820,390,320]:
    p=b.new_page(viewport={'width':width,'height':950})
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url,wait_until='networkidle')
    p.set_default_timeout(4500)
    p.get_by_role('button',name='전략검증').click()
    p.locator('.vnav button').first.click()
    details=p.get_by_text('전략별 상세 비교',exact=False).first
    assert not details.locator('..').evaluate('e=>e.open')
    details.click()
    for i,v in enumerate(['114.20%', '114.37%', '103.65%']):
        p.locator('.enhChoices button').nth(i).click()
        p.get_by_text(v,exact=True).first.wait_for()
        assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),width
        assert p.locator('.enhBars i').count()==(0 if i==0 else 60)
        assert not errors
    p.get_by_text('삼성전자를 빼도 초과수익이 남았을까?',exact=True).wait_for()
    assert '+10.20%p' in p.locator('body').inner_text() and '+12.66%p' not in p.locator('body').inner_text()
    p.locator('.enhChoices button').first.click()
    details.click()
    f=f'qa/etf{width}.png'
    p.screenshot(path=f)
    im=Image.open(f);im.thumbnail((760,620));im.save(f)
    print(width,'OK')
    p.close()
 b.close()

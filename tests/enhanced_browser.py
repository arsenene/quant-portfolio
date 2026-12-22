from playwright.sync_api import sync_playwright
from PIL import Image
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 for width in [1440,820,390,320]:
    p=b.new_page(viewport={'width':width,'height':950})
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://127.0.0.1:8791/',wait_until='networkidle')
    p.set_default_timeout(4500)
    p.get_by_role('button',name='지수 강화').click()
    for i,v in enumerate(['114.20%', '114.37%', '103.65%']):
        p.locator('.enhChoices button').nth(i).click()
        p.get_by_text(v,exact=True).first.wait_for()
        assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),width
        assert p.locator('.enhBars i').count()==60
        assert not errors
    p.locator('.enhChoices button').first.click()
    f=f'qa/etf{width}.png'
    p.screenshot(path=f)
    im=Image.open(f);im.thumbnail((760,620));im.save(f)
    print(width,'OK')
    p.close()
 b.close()

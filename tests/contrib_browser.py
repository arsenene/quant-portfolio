from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 for width in [1440,390,320]:
  p=b.new_page(viewport=dict(width=width,height=910),has_touch=width<500)
  p.set_default_timeout(4000)
  p.goto(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8791/',wait_until='networkidle')
  panel=p.locator('#contrib-detail')
  buttons=p.locator('.contribBars button')
  assert all(v in panel.inner_text() for v in ['삼성전자','+43.99%p','+37.04%p','+6.94%p'])
  if width>500:
   buttons.nth(1).hover()
   assert '카카오' in panel.inner_text()
   panel.hover()
   assert '삼성전자' in panel.inner_text()
  p.get_by_role('button',name='하위',exact=True).click()
  tap=lambda el:el.tap() if width<500 else el.click()
  tap(buttons.nth(2))
  assert 'SK하이닉스' not in panel.inner_text()
  tap(buttons.filter(has_text='SK하이닉스'))
  assert all(v in panel.inner_text() for v in ['SK하이닉스','+43.32%p','+44.73%p','-1.41%p'])
  assert panel.evaluate('e=>e.scrollWidth<=e.clientWidth')
  p.locator('.contribBars').screenshot(path=f'qa/contrib{width}.png')
  for key in ['blend','stable','limited','momentum']:
   p.locator('select').first.select_option(key)
   for label in ['1개월','3개월','6개월','1년','전체']:
    p.get_by_text(label,exact=True).first.click()
    tap(buttons.last)
    assert buttons.last.locator('b').inner_text()==panel.locator('b').last.inner_text()
  print(width,'OK')
 b.close()

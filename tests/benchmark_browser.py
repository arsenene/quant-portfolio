"""Index-relative figures on screen match an independent recomputation from index.view.json."""
import sys,json
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8791/'
view=json.loads(Path('frontend/app/index.view.json').read_text(encoding='utf8'))
days=[d[0] for d in view['runs']['base']['days']]
end=pd.Timestamp(days[-1])
def expected(key,n):
    limit=(end-pd.DateOffset(months=n)).strftime('%Y-%m-%d')
    s=next(i for i,d in enumerate(days) if d>limit)
    lv=lambda x:np.array(x)/(x[s-1] if s>0 else 1.)
    a=lv([d[1] for d in view['runs'][key]['days']]); c=lv(view['index'])
    ra=np.diff(np.r_[1.,a[s:]])/np.r_[1.,a[s:]][:-1]; rc=np.diff(np.r_[1.,c[s:]])/np.r_[1.,c[s:]][:-1]
    return a[-1]-c[-1], np.std(ra-rc,ddof=1)*np.sqrt(252)
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':390,'height':850})
 p.goto(url,wait_until='networkidle')
 p.set_default_timeout(5000)
 for key in ['blend','limited','momentum','stable']:
    p.locator('select').first.select_option(key)
    for i,(label,n) in enumerate(zip(['1개월','3개월','6개월','1년','전체'],[1,3,6,12,100])):
        p.get_by_text(label,exact=True).first.click()
        gap,te=expected(key,n)
        cards=p.locator('.metrics').inner_text()
        assert f'{te*100:.2f}%' in cards,(key,label,te,cards)
        assert (('+' if gap>=.00005 else '')+f'{gap*100:.2f}%p') in cards,(key,label,gap,cards)
        assert p.locator('.plot polyline').count()==3
        assert not p.evaluate('document.documentElement.scrollWidth>innerWidth')
 p.locator('nav button').nth(3).click()
 section=p.locator('section').filter(has_text='종목별 초과수익 기여도')
 assert section.locator('tbody tr').count()==20
 p.get_by_text('종목 보기',exact=False).last.click()
 assert section.locator('tbody tr').count()>20
 print('20 strategy-range cards, index line and expandable contributions OK',url)
 b.close()

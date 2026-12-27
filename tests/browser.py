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
    assert 'KOSPI 200 인핸스드 전략' in body and '일별 수익률 차이' in body and '114.20%' in body and '+8.66%p' in body and '1.45%' in body and '0.39%' in body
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
            assert '105.54%' in body and '+9.56%p' in body and '-0.01%p ~ +0.15%p' in body and '-0.33%p' in body and '+6.94%p' in body and '+9.88%p' in body
            assert 'KOSPI 200 대비 누적 초과수익' in body and '초과수익 기여' in body
            p.locator('.plot').first.hover()
            assert '%p' in p.locator('.tip').inner_text()
        if i==4:
            assert '가장 큰 종목 SK하이닉스 -4.78%p' in p.locator('body').inner_text()
        if i in (1,2):
            p.locator('tbody tr').first.wait_for()
            assert p.locator('tbody tr').count()>150 and p.get_by_text('종목 보기',exact=False).count()==0
            if i==1:
                assert '50점은 기준 비중의 1배' in p.locator('main').inner_text()
                assert '50 (자료 부족)' in p.locator('.tall').inner_text()
                p.locator('.scoreExample summary').click()
                for strategy in ('stable','momentum','limited','blend'):
                    p.locator('select').first.select_option(strategy)
                    example=p.locator('.scoreExample').inner_text()
                    assert ('62.5점' if strategy in ('blend','limited') else '1.25배') in example
                p.locator('.scoreExample summary').click()
                assert p.locator('.tall th').all_inner_texts()==['종목','KODEX 200 비중','모멘텀','변동성','종합 점수','조정 배수','최종 비중','비중 차이']
                first=p.locator('.tall tbody tr').filter(has_text='SK하이닉스').first
                assert first.locator('td').all_inner_texts()[1:]==['25.15%','-35.69%','81.46%','19.8','0.698배','20.26%','-4.88%p']
                left=first.locator('td').first.bounding_box()['x']
                p.locator('.tall').evaluate('e=>e.scrollLeft=e.scrollWidth')
                assert abs(first.locator('td').first.bounding_box()['x']-left)<2
                p.locator('.tall').evaluate('e=>e.scrollLeft=0')
            if i==2:
                p.locator('select').last.select_option(index=0)
                assert p.locator('.tall th').all_inner_texts()==['종목','매매 전 비중','매매 후 비중','매매 증감','KODEX 200 비중','KODEX 대비 차이']
                for label in ('매수 확대순','매도 축소순','보유 비중순'):
                    p.get_by_role('button',name=label).click()
                    col=3 if label=='보유 비중순' else 4
                    vals=[float(v.split('%')[0]) for v in p.locator(f'.tall tbody td:nth-child({col})').all_inner_texts()]
                    assert vals==sorted(vals, reverse=label!='매도 축소순')
                assert p.locator('.tall tr').filter(has_text='SK하이닉스').locator('td').all_inner_texts()[1:]==['26.00%','20.26%','-5.73%p','25.15%','-4.88%p']
                assert all(t in ['매매 보류','편입','편출'] for t in p.locator('.tradeEvent').all_inner_texts())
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

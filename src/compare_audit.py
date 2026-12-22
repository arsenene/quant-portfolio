from audit_prices import ROOT,WORK
import json,numpy as np,pandas as pd
def snapshot(root):
    def read(name):
        return json.loads((root/'frontend/app'/f'{name}.json').read_text(encoding='utf8'))
    run=read('results')
    research=read('research')
    v=read('validation')
    b=read('benchmarks')
    vals={}
    for code,label in [('base','자체 기준'),('blend','혼합'),('momentum','모멘텀'),('stable','저변동성')]:
        s=run['runs'][code]
        w=np.r_[1.,[t[1] for t in s['days']]]
        vals[label+' 누적수익률 (%)']=(w[-1]-1)*100
        vals[label+' 최대낙폭 (%)']=(w/np.maximum.accumulate(w)-1).min()*100
        if code=='base':continue
        a=v['runs'][code]
        vals[label+' 자체 기준 대비 (%p)']=a['gap']*100
        vals[label+' 자체 기준 추적오차 (%)']=a['te']*100
        vals[label+' 정보비율']=a['ir']
        vals[label+' KOSPI 200 대비 (%p)']=(w[-1]-1-research['index']['1028']['total'])*100
        vals[label+' KOSPI 200 추적오차 (%)']=b['periods'][-1]['te'][code]*100
        vals[label+' 평균 Rank IC']=np.mean(a['ic'])
    j=run['codes'].index('005930')
    vals['삼성전자 보통주 초과수익 기여 (%p)']=100*sum(x[3][j]-y[3][j] for x,y in zip(run['runs']['blend']['days'],run['runs']['base']['days']))
    for k,n in [('common','삼성전자 보통주 제외'),('both','삼성전자 보통주·우선주 제외'),('cap','비중 차이 제한'),('income','배당 재투자 추정')]:
        vals[n+' 혼합 초과수익 (%p)']=100*(research['runs']['blend']['tests'][k]-research['runs']['base']['tests'][k])
    vals['워크포워드 누적수익률 (%)']=100*v['forward']['dynamic']['total']
    vals['같은 기간 고정 혼합 (%)']=100*v['forward']['fixed']['total']
    return vals
df=pd.DataFrame({'기존':snapshot(ROOT),'KRX 대조 후':snapshot(WORK)})
df['차이']=df.iloc[:,1]-df.iloc[:,0]
df.to_csv(WORK/'comparison.csv',encoding='utf-8-sig')
print(df.round(4).to_string())
lines=['# 기존 상위 50종목 전략 시세 검증','', '2022.01.04 시가 ~ 2026.12.21 종가, 월 1회, 배당 제외(별도 추정 제외), 편도 10bp. 누적수익률과 추적오차 차이는 %p. 추적오차와 정보비율은 일별 수익률 차이로 연환산했다.','', '|항목|기존|KRX 대조 후|','|---|---:|---:|']
lines.extend(f'|{k}|{a:.4f}|{b:.4f}|' for k,(a,b,_) in df.iterrows())
lines+=['','## 시세 대조 범위','','87종목 × 69거래일. 9월 10~11일에는 종목별 일간 수익률 차이가 0.005%p 이내였다. 9월 14일 이후 67거래일 동안 매일 42~85종목에서 0.3%p를 넘었다. 기존 자료는 pykrx 수정주가(네이버 경로), 대조 자료는 KRX 일별 시세와 지수 구성자료다. 공급자별 시세 차이가 생긴 구체적인 사유는 미확인이다.','', '9월 11일 수정종가를 기준으로 이후 KRX 시가와 종가를 연결했다. 삼성바이오로직스 10월 2일은 직전 종가 1,429,000원 대신 당일 등락률 산출 기준가 1,418,000원을 적용했다. 기준가 조정 사유는 별도로 확인하지 못했다. 9월 10일 이전 전체 시세를 KRX와 전수 대조한 결과는 아니다.','', '백테스트·리서치·전략검증·벤치마크 파일을 모두 별도 재생성했다. 2016~2021년 파일은 해당 기간과 무관해 기존 자료를 유지했다. 배당은 기존 외부 자료를 이용한 추정치다.']
(WORK/'comparison.md').write_text('\n'.join(lines),encoding='utf8')

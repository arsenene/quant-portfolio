import {useState} from 'react'
import research from './enhanced.json'
import './enhanced.css'

const sources = ['069500','102110','top50'] as const
const labels = { '069500':'KODEX 200', '102110':'TIGER 200', top50:'시총 상위 50' }
const strategies = {base:'기준 비중',blend:'혼합',limited:'혼합 · ±2%p 제한',momentum:'모멘텀',stable:'저변동성'}
const pct=(n:number)=>(100*n).toFixed(2)+'%'
const pp=(n:number)=>(n>0?'+':'')+pct(n)+'p'
export default function Enhanced(){
 const [code,select]=useState<typeof sources[number]>('069500')
 const data=research[code], blend=data.rows.blend, base=data.rows.base
 const yearly=Object.entries(data.annual)
 const spread=data.lines.blend.map((v,i)=>100*(v-data.lines.index[i]))
 const lim=Math.max(...spread.map(Math.abs),1)
 return <div className="enh">
 <p>매월 같은 팩터로 비중을 조정했을 때, 투자 대상에 따라 지수 대비 성과와 추적오차가 어떻게 달라졌을까요? KODEX 200 기준 상세 결과는 성과분석 탭에 있습니다.</p>
 <div className="enhMeta">2022.01.04 – 2026.12.21　·　{data.n.toLocaleString('ko-KR')}거래일　·　다음 거래일 시가 체결　·　배당 제외</div>
 <section><h2>혼합 전략의 투자 대상별 비교</h2>
 <p>두 ETF의 주식 비중을 쓴 혼합 전략은 모두 KOSPI 200을 앞섰지만, 시가총액 상위 50종목을 쓴 전략은 뒤졌습니다. 카드의 수치는 전체 기간 지수 대비 초과수익과 추적오차입니다.</p>
 <div className="enhChoices">{sources.map(k=>{
 const v=research[k].rows.blend
 return <button key={k} aria-pressed={code===k} onClick={()=>select(k)}><b>{labels[k]}{k==='top50'?' · 초기 연구':''}</b><strong>{pp(v.excess)}</strong><span>추적오차 {pct(v.te)}</span></button>
 })}</div></section>
 {code!=='069500'&&<section><h2>{labels[code]} 기준 · 초과수익 분해</h2>
 <div className="enhMath">{[['기준 비중 − 지수',pp(base.excess)],['혼합 − 기준 비중',pp(blend.total-base.total)],['혼합 − 지수',pp(blend.excess)]].map(([label,v],i)=><div key={label}><small>{label}</small><b>{v}</b></div>)}</div>
 <p>기준 비중에 팩터를 적용한 효과에는 두 포트폴리오의 거래비용 차이도 포함됩니다.</p>
 <h3>누적수익률 차이 · 혼합 − 지수</h3>
 <div className="enhBars">{spread.map((v,i)=><i key={i} title={data.dates[i].replaceAll('-','.')+'  '+pp(v/100)} style={{height:Math.abs(v)/lim*48+'%',bottom:v>=0?'50%':(50+v/lim*48)+'%',background:v>=0?'#008775':'#b36131'}}/>)}</div>
 <div className="enhAxis"><span>2022.01</span><span>중앙 0 · 위아래 각 {lim.toFixed(1)}%p</span><span>2026.12</span></div>
 </section>}
 <section><details><summary>전략별 상세 비교 · {labels[code]} 기준</summary><div className="enhScroll"><table><thead><tr>{['전략','누적수익률','지수 대비','추적오차','월 매매 비중'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>
 <tr><td>KOSPI 200</td><td>{pct(data.benchmark)}</td><td>—</td><td>—</td><td>—</td></tr>
 {(Object.keys(strategies) as (keyof typeof strategies)[]).map(k=>{
 const v=data.rows[k]
 return <tr key={k} className={k==='blend'?'selectedRow':''}><td>{k==='base'?(code==='top50'?'자체 기준':'복제 포트폴리오'):strategies[k]}</td><td>{pct(v.total)}</td><td>{pp(v.excess)}</td><td>{pct(v.te)}</td><td>{pct(v.trade)}</td></tr>})}
 </tbody></table></div>
 <p>±2%p 제한은 목표 비중 기준입니다. 한 종목이라도 기준 비중과의 차이가 2%p를 넘으면 모든 비중 차이를 같은 비율로 줄입니다. 월 매매 비중은 최초 매수 후 매월 매수·매도 금액 합계의 평균 비율입니다.</p></details></section>
 <section>{code!=='069500'&&<><h2>연도별 결과와 비용 민감도</h2>
 <div className="enhYears">{yearly.map(([year,r])=><div key={year}><small>{year}</small><b>{pp(r.blend-r.index)}</b></div>)}</div>
 <p>혼합 전략의 해당 연도 지수 대비 수익률 차이입니다. 첫해와 마지막 해는 일부 기간만 포함합니다.</p>
 <p>매매 비용을 바꾸면 전체 기간의 지수 대비 차이는 {Object.entries(data.costs).map(([bp,n])=>bp+'bp에서 '+pp(n)).join(', ')}입니다.</p>
 <p>혼합 전략의 월평균 초과수익 95% 신뢰구간은 {pp(data.interval[0])} ~ {pp(data.interval[1])}입니다. 2026년 12월을 제외한 59개월을 3개월씩 묶어 5,000회 재표집했습니다.</p>
 </>}
 <details><summary>데이터와 검증 범위</summary>
 <p>월 첫 거래일 기준 126거래일 이력에서 최근 21거래일을 뺀 모멘텀 순위와 63거래일 저변동성 순위를 절반씩 적용했습니다. ETF 편입종목 중 이력이 부족한 종목은 중립 점수를 줍니다. 상위 50종목 기준은 가격 이력을 갖춘 종목만 사용했습니다.</p>
 <p>기본 비용은 매수·매도 각각 10bp입니다. 매매비용은 체결일에 반영하고 마지막 청산은 가정하지 않습니다. 추적오차는 일별 수익률 차이의 표본표준편차에 √252를 곱했습니다.</p>
 <p>2026년 9월 14일부터 KRX 시가와 종가를 연결했습니다. 거래량이 0이면 매매를 보류하고 보유분은 유지했습니다. 메리츠 등 주식교환과 합병은 공시 비율로 평가했고 단주와 정산비용은 생략했습니다.</p>
 <p>ETF 주식 비중은 공식 지수 비중의 근사치입니다. 월중 종목 교체와 현금·주식 교부의 실제 정산 일정은 근사했습니다. 이미 관찰한 기간의 사후 비교이며 독립적인 표본 외 검증은 아닙니다.</p></details></section>
 </div>
}

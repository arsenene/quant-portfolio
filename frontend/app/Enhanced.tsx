import {useState} from 'react'
import research from './enhanced.json'
import './enhanced.css'

const sources = ['069500','102110','top50'] as const
const labels = { '069500':'KODEX 200', '102110':'TIGER 200', top50:'시총 상위 50' }
const strategies = {base:'기본 비중',blend:'혼합',limited:'혼합 · ±2%p 제한',momentum:'모멘텀',stable:'저변동성'}
const pct=(n:number)=>(100*n).toFixed(2)+'%'
const pp=(n:number)=>(n>0?'+':'')+pct(n)+'p'
export default function Enhanced(){
 const [code,select]=useState<typeof sources[number]>('069500')
 const data=research[code], blend=data.rows.blend, base=data.rows.base
 const yearly=Object.entries(data.annual)
 const spread=data.lines.blend.map((v,i)=>100*(v-data.lines.index[i]))
 const lim=Math.max(...spread.map(Math.abs),1)
 return <div className="enh">
 <p>매월 같은 팩터로 비중을 조정했을 때, 출발점에 따라 지수 대비 성과와 추적오차가 어떻게 달라졌을까요?</p>
 <div className="enhMeta">2022.08.02 – 2026.12.21　·　{data.n.toLocaleString('ko-KR')}거래일　·　다음 거래일 종가 체결　·　배당 제외</div>
 <section><h2>혼합 전략의 출발점 비교</h2>
 <p>ETF 두 종목은 월초 주식 편입 비중을 이용했습니다. 표의 수익률은 모의운용 결과입니다. 기준은 KOSPI 200 가격지수입니다.</p>
 <div className="enhChoices">{sources.map(k=>{
 const v=research[k].rows.blend
 return <button key={k} aria-pressed={code===k} onClick={()=>select(k)}><b>{labels[k]}</b><strong>{pp(v.excess)}</strong><span>추적오차 {pct(v.te)}</span></button>
 })}</div></section>
 <section><h2>{labels[code]} 기준 · 초과수익 분해</h2>
 <div className="enhMath">{[['기본 비중 − 지수',pp(base.excess)],['혼합 − 기본 비중',pp(blend.total-base.total)],['혼합 − 지수',pp(blend.excess)]].map(([label,v],i)=><div key={label}><small>{label}</small><b>{v}</b></div>)}</div>
 <p>기본 비중에 팩터를 적용한 효과에는 두 포트폴리오의 거래비용 차이도 포함됩니다.</p>
 <h3>누적수익률 차이 · 혼합 − 지수</h3>
 <div className="enhBars">{spread.map((v,i)=><i key={i} title={data.dates[i]+'  '+pp(v/100)} style={{height:Math.abs(v)/lim*48+'%',bottom:v>=0?'50%':(50+v/lim*48)+'%',background:v>=0?'#008775':'#b36131'}}/>)}</div>
 <div className="enhAxis"><span>2022.08</span><span>중앙 0 · 위아래 각 {lim.toFixed(1)}%p</span><span>2026.12</span></div>
 </section>
 <section><h2>수익과 추적오차</h2><div className="enhScroll"><table><thead><tr>{['전략','누적수익률','지수 대비','추적오차','월 매매 비중'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>
 <tr><td>KOSPI 200</td><td>{pct(data.benchmark)}</td><td>—</td><td>—</td><td>—</td></tr>
 {(Object.keys(strategies) as (keyof typeof strategies)[]).map(k=>{
 const v=data.rows[k]
 return <tr key={k} className={k==='blend'?'selectedRow':''}><td>{strategies[k]}</td><td>{pct(v.total)}</td><td>{pp(v.excess)}</td><td>{pct(v.te)}</td><td>{pct(v.trade)}</td></tr>})}
 </tbody></table></div>
 <p>±2%p 제한은 한 종목이라도 기본 비중과의 차이가 2%p를 넘으면 모든 비중 차이를 같은 비율로 줄입니다. 월 매매 비중은 최초 매수 후 매월 매수·매도 금액 합계의 평균 비율입니다.</p></section>
 <section><h2>연도별 결과와 비용 민감도</h2>
 <div className="enhYears">{yearly.map(([year,r])=><div key={year}><small>{year}</small><b>{pp(r.blend-r.index)}</b></div>)}</div>
 <p>혼합 전략의 해당 연도 지수 대비 수익률 차이입니다. 첫해와 마지막 해는 일부 기간만 포함합니다.</p>
 <p>매매 비용을 바꾸면 전체 기간의 지수 대비 차이는 {Object.entries(data.costs).map(([bp,n])=>bp+'bp에서 '+pp(n)).join(', ')}입니다.</p>
 <p>월별 초과수익률 평균의 연환산 95% 신뢰구간은 {pp(data.interval[0])} ~ {pp(data.interval[1])}입니다. 0을 포함해 지속적인 우위는 확인되지 않았습니다. 월별 자료를 3개월 단위로 묶어 1만 회 재표집했습니다.</p>
 <details><summary>데이터와 검증 범위</summary>
 <p>월 첫 거래일 기준 126거래일 이력에서 최근 21거래일을 뺀 모멘텀 순위와 63거래일 저변동성 순위를 절반씩 적용했습니다. ETF 편입종목 중 이력이 부족한 종목은 중립 점수를 줍니다. 상위 50종목 기준은 가격 이력을 갖춘 종목만 사용했습니다.</p>
 <p>기본 비용은 매수·매도 각각 10bp입니다. 매매비용은 다음 보유일에 반영하고 마지막 청산은 가정하지 않습니다. 추적오차는 일별 수익률 차이의 표본표준편차에 √252를 곱했습니다.</p>
 <p>2026년 9월 10일부터 KRX 종가와 전일 대비 변동액으로 수익률을 연결했습니다. KRX 자료가 없어 기존 시세로 보완한 종목의 월초 비중 합계는 하루 최대 {pct(data.fallback)}입니다. 기존 운용 현황과 가격 기준, 체결 시점, 기간이 다릅니다.</p>
 <p>ETF 주식 비중은 공식 지수 비중의 근사치입니다. 월중 종목 교체와 거래정지 시 체결 제약은 완전히 반영하지 않았습니다. 이미 관찰한 기간의 사후 비교이며 독립적인 표본 외 검증은 아닙니다.</p></details></section>
 </div>
}

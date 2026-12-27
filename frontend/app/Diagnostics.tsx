import {useState,type ReactNode} from 'react'
import data from './index.validation.json'
import history from './history.index.json'
import './diagnostics.css'

const fmt=(x:number,n=2)=>x.toFixed(n)
const pct=(x:number)=>fmt(100*x)+'%'
const pp=(x:number)=>(x>=0?'+':'')+fmt(100*x)+'%p'
const avg=(a:number[])=>a.reduce((x,y)=>x+y,0)/a.length
const wins=(a:number[])=>a.filter(x=>x>0).length
const sections=['투자 대상 비교','종목 선정 능력','기간별 성과','투자 조건 변경','과거 성과로 전략 선택']
const month=(d:string)=>d.slice(2,7).replace('-','.')
const ir=(x:number)=>fmt(x,2)

function Chart({values,labels,unit,kind='line',title,compare}:{
 values:number[],labels:string[],unit:(n:number)=>string,kind?:string,title:string,compare?:number[]
}){
 const [at,set]=useState<number|null>(null)
 const j=at??values.length-1
 const all=values.concat(compare??[])
 const lo=Math.min(0,...all), hi=Math.max(0,...all)
 const y=(n:number)=>12+140*(hi-n)/(hi-lo||1)
 const step=600/values.length,x=(i:number)=>(i+.5)*step
 const path=(series:number[])=>series.map((n,i)=>x(i)+','+y(n)).join(' ')
 return <div className="vchart">
   <div><b>{title}</b><span>{labels[j].replaceAll('-','.')}　<strong>{unit(values[j])}</strong>{compare&&' / '+unit(compare[j])}</span></div>
   <svg viewBox="0 0 600 164" role="img" aria-label={title} preserveAspectRatio="none"
     onPointerMove={e=>{const rect=e.currentTarget.getBoundingClientRect();set(Math.min(values.length-1,Math.max(0,Math.floor((e.clientX-rect.left)*values.length/rect.width))))}}
     onPointerLeave={()=>set(null)}>
     {[lo,0,hi,(hi+lo)/2].map((n,i)=><line key={i} x1="0" x2="600" y1={y(n)} y2={y(n)} stroke={n===0?'#96aabd':'#e6ecf1'}/>)}
     {kind==='bar'?values.map((n,i)=><rect key={i} x={x(i)-step*.37} width={step*.74} y={Math.min(y(n),y(0))} height={Math.abs(y(n)-y(0))} fill={n<0?'#cc644a':'#078d7b'}/>):<>
     {compare&&<polyline points={path(compare)} fill="none" stroke="#637fbd" strokeWidth="2" strokeDasharray="5 3"/>}
     <polyline points={path(values)} fill="none" stroke="#038775" strokeWidth="2.8" strokeLinejoin="round"/></>}
     <line x1={x(j)} x2={x(j)} y1="4" y2="160" stroke="#91a5b6" strokeDasharray="3 3"/>
     <circle cx={x(j)} cy={y(values[j])} r="4" fill="#193854"/>
   </svg>
   <div className="vlabels">{[0,.25,.5,.75,1].map(f=><span key={f}>{month(labels[Math.round(f*(labels.length-1))])}</span>)}</div>
   <div className="vscale">최저 {unit(Math.min(...all))}　·　최고 {unit(Math.max(...all))}</div>
 </div>
}

function Matrix({head,rows}:{head:string[],rows:string[][]}){
 return <div className="scroll"><table><thead><tr>{head.map(x=><th key={x}>{x}</th>)}</tr></thead>
 <tbody>{rows.map((row,i)=><tr key={i}>{row.map((x,j)=><td key={j}>{x}</td>)}</tr>)}</tbody></table></div>
}

export default function Diagnostics({id,current,total,lead}:{id:string,current:boolean,total:number,lead:ReactNode}){
 const [tab,show]=useState(0)
 const r=data.runs[id as keyof typeof data.runs]
 const f=data.forward
 const highCostGap=r.costs.find(x=>x.bp===50)!.gap
 const past=history.runs[id as 'blend'|'momentum'|'stable']
 const split=data.split
 const picked=split.rows.find(x=>x.weight===split.weight)!
 const cells=data.grid.flat(),low=Math.min(...cells),high=Math.max(...cells)
 if(!current || Math.abs(r.total-total)>1e-9)
   return <section>현재 운용 결과와 검증 표본이 다릅니다. 검증 자료를 다시 생성해 주세요.</section>
 return <div className="diag">
  <div className="vnav">{sections.map((s,i)=><button key={s} aria-pressed={tab===i} onClick={()=>show(i)}>{s}</button>)}</div>
  {tab===0&&lead}
  {tab===1&&<>
   <h2>높은 점수를 받은 종목이 다음 달에도 앞섰을까?</h2>
   <p>평균 순위 상관계수(IC)는 <b>{fmt(avg(r.ic),3)}</b>입니다. {r.icci[0]>0?'95% 구간이 0보다 높았습니다.':r.icci[1]<0?'95% 구간이 0보다 낮았습니다.':'95% 구간에 0이 포함돼 방향을 단정하기 어렵습니다.'} {r.quintiles.some((v,i)=>i>0&&v<r.quintiles[i-1])?'점수 구간별 수익률은 순서대로 오르지 않았습니다.':''}</p>
   <div className="vgrid">
   <section><h2>월별 순위 상관계수</h2><p>평균 <b>{fmt(avg(r.ic),3)}</b>　·　양수 {wins(r.ic)} / {r.ic.length}개월　·　95% 구간 {r.icci.map(v=>fmt(v,3)).join(' ~ ')}</p>
   <Chart key={id} values={r.ic} labels={data.dates.slice(0,-1)} unit={x=>fmt(x,3)} kind="bar" title="진입일 기준"/>
   <p>초록은 양수, 주황은 음수입니다. 다음 체결일 시가가 없었던 {r.missing.length}건은 이 분석에서 제외했습니다. 신뢰구간은 월별 IC를 3개월씩 묶어 5,000회 재표집했으며, 0이 포함되면 예측력의 방향을 단정하기 어렵습니다. 126거래일 이력이 없는 신규 편입 종목은 제외했습니다.</p></section>
   <section><h2>점수별 월평균 수익률</h2><p>상위 − 하위 <b>{pp(r.quintiles[4]-r.quintiles[0])}</b></p>
   {r.quintiles.map((x,i)=><div className="vbar" key={i}><span>{['1 하위','2','3','4','5 상위'][i]}</span><i style={{width:Math.abs(x)/Math.max(...r.quintiles.map(Math.abs))*100+'%',background:x<0?'#cc644a':'#078d7b'}}/><b>{pct(x)}</b></div>)}
   <p>점수 구간별 동일가중 평균입니다. 거래비용·배당을 반영하지 않은 시가 간 수익률로, 실제 전략 손익과 다릅니다.</p></section></div>
  </>}
  {tab===2&&<>
   <h2>투자 시작 시점을 바꿔도 결과가 유지됐을까?</h2>
   <p>첫 투자일부터 시작해 한 달씩 옮긴 12개월 구간 중 {wins(r.rollingGap)}개가 KOSPI 200을 앞섰습니다. 총 {r.rollingGap.length}개 구간은 서로 겹치므로 독립적인 성공 확률로 해석할 수 없습니다.</p>
   <div className="vgrid">{[r.rollingGap,r.rollingTE].map((values,i)=><section key={i}><Chart values={values} labels={data.months.slice(11,-1)} unit={i?pct:pp} title={i?'12개월 추적오차 · 연율':'12개월 누적 초과수익률'} kind={i?'line':'bar'}/></section>)}</div>
   <section><h2>이전 6년에도 같은 결과가 나왔을까?</h2>
   <p>같은 규칙을 2016~2021년 KODEX 200 월초 구성 비중에 적용해 KOSPI 200과 비교했습니다. 정보비율은 <b>{ir(past.ir)} → {ir(r.ir)}</b>, 평균 순위 상관계수는 <b>{fmt(past.ic,3)} → {fmt(avg(r.ic),3)}</b>였습니다. 95% 구간은 2016~2021년 {past.icci.map(v=>fmt(v,3)).join(' ~ ')}, 2022~2026년 {r.icci.map(v=>fmt(v,3)).join(' ~ ')}입니다.</p>
   <Matrix head={['기간','전략','KOSPI 200','초과수익','추적오차','정보비율']} rows={[past,r].map((x,i)=>[i?'2022–2026':'2016–2021',pct(x.total),pct(x.base),pp(x.gap),pct(x.te),ir(x.ir)])}/>
   <p>각 기간은 현금에서 독립적으로 시작했습니다. 누적수익은 기간 길이의 영향을 받습니다. 이전 6년은 규칙을 정한 뒤 과거로 거슬러 확인한 구간입니다. 같은 기간 복제 포트폴리오는 지수 대비 {pp(history.runs.base.gap)}였습니다.</p>
   <details><summary>이전 기간의 연도별 초과수익과 자료 처리</summary>
   <Matrix head={['연도','KOSPI 200 대비']} rows={past.annual.map((x,i)=>[String(2016+i),pp(x)])}/>
   <p>{history.start.replaceAll('-','.')} ~ {history.end.replaceAll('-','.')} · {history.months}회 리밸런싱 · {history.stocks}종목. 다음 매매일 시가가 없는 {past.skip}건은 순위 분석에서 제외했습니다. 현대증권(KB금융 주식교환), 미래에셋증권(미래에셋대우 합병), LG생명과학(LG화학 합병) 보유분은 효력일부터 존속회사 가격에 교환비율을 곱해 평가하고, 신주 상장 후 첫 월간 매매일에 매도했습니다. 우리은행 보유분은 우리금융지주 상장일부터 같은 방식으로 평가했습니다. 거래가 정지된 종목은 매매를 보류하고 직전 종가로 평가했습니다.</p></details></section>
   <section><details><summary>월평균 초과수익의 불확실성 · 2022년 이후</summary><p>완결된 59개 월간 수익률 차이의 평균은 <b>{pp(r.mean)}</b>입니다. 연속된 월을 묶어 5,000회 재추출했습니다.</p>
   <Matrix head={['블록 길이','하위 2.5%','상위 2.5%']} rows={r.ci.map((x,i)=>[i?'6개월':'3개월',pp(x[0]),pp(x[1])])}/>
   <p>원형 블록 부트스트랩으로 얻은 표본 평균의 범위입니다. 미래 수익률의 예상 범위가 아닙니다. 이동 구간과 재추출에서는 미완결인 2026년 12월을 제외했습니다.</p></details></section>
  </>}
  {tab===3&&<>
   <h2>설정값이나 비용을 바꾸면 성과가 얼마나 달라질까?</h2>
   <p>혼합 전략의 정보비율은 모멘텀 84~126일에서 {fmt(Math.min(...data.grid.slice(1).flat()))}~{fmt(Math.max(...data.grid.slice(1).flat()))}, 63일에서 {fmt(Math.min(...data.grid[0]))}~{fmt(Math.max(...data.grid[0]))}였습니다. 매수·매도 비용을 각각 0.1%에서 0.5%로 {highCostGap>0?'높여도':'높이면'} {id==='blend'?'혼합':id==='stable'?'저변동성':'모멘텀'} 전략의 KOSPI 200 대비 누적 초과수익은 <b>{pp(highCostGap)}</b>였습니다.</p>
   <div className="vgrid"><section><h2>관측 기간별 정보비율 · 50:50 혼합</h2>
   <p>행은 모멘텀, 열은 변동성 관측 거래일입니다. 테두리는 기본 설정입니다.</p>
   <div className="vmap"><span>일</span>{data.vol.map(v=><b key={v}>{v}</b>)}</div>
   {data.grid.map((row,i)=><div key={i} className="vmap"><b>{data.mom[i]}</b>{row.map((x,j)=><span key={j} className={data.mom[i]===126&&data.vol[j]===63?'vbase':''} style={{background:'rgba(0,145,121,'+(.05+.46*(x-low)/(high-low||1))+')'}}>{ir(x)}</span>)}</div>)}
   <p>최근 21거래일은 모멘텀에서 제외했습니다. 정보비율은 일평균 초과수익을 일별 초과수익의 표준편차로 나눈 뒤 √252를 곱한 값입니다.</p></section>
   <section><h2>팩터 배합별 결과</h2><p>남은 비중은 저변동성 점수에 배분했습니다.</p>
   <Matrix head={['모멘텀','초과수익','추적오차','정보비율']} rows={data.mix.map(x=>[x.weight*100+'%',pp(x.gap),pct(x.te),ir(x.ir)])}/>
   <p>같은 표본에서 설정을 비교했습니다. 가장 높은 값이 향후에도 최적이라는 근거는 없습니다.</p></section></div>
   <section><h2>거래비용별 누적 성과</h2><Matrix head={['매수·매도 각각','전략','KOSPI 200','차이']} rows={r.costs.map(x=>[x.bp+'bp',pct(x.total),pct(x.base),pp(x.gap)])}/><p>기본값 10bp는 매매금액의 0.1%입니다. 요율마다 매월 체결 수량까지 다시 계산했습니다. 지수에는 비용이 없습니다.</p></section>
  </>}
  {tab===4&&<>
   <h2>과거 성과로 배합을 바꾸면 고정 배합보다 나았을까?</h2>
   <p>누적수익률은 6개월마다 배합을 바꾼 전략({pct(f.dynamic.total)})과 50:50 고정 전략({pct(f.fixed.total)})이 비슷했습니다. 배합을 바꾼 전략의 추적오차는 <b>{pct(f.dynamic.te)}</b>로 고정 전략({pct(f.fixed.te)})의 약 두 배였고, 정보비율도 더 낮았습니다({ir(f.dynamic.ir)} 대 {ir(f.fixed.ir)}). 이 실험은 상단 전략 선택과 무관합니다.</p>
   <section><h2>한 번 선택한 배합을 유지하면?</h2>
   <div className="splitline"><div>학습 · IS<b>2022–2024</b></div><div>시험 · OOS 모의<b>2025–2026</b></div></div>
   <p>학습 종료일 {split.cut.replaceAll('-','.')} 기준으로 모멘텀 {split.weight*100}%와 저변동성 {(1-split.weight)*100}%를 선택했습니다. {split.start.replaceAll('-','.')}부터 같은 배합을 적용했습니다.</p>
   <Matrix head={['기간','누적수익','초과수익','추적오차','정보비율']} rows={[picked.train,picked.test].map((x,i)=>[i?'시험':'학습',pct(x.total),pp(x.gap),pct(x.te),ir(x.ir)])}/>
   <details><summary>후보별 학습·시험 결과 비교</summary>
   <Matrix head={['모멘텀 비중','학습 정보비율','시험 정보비율','시험 초과수익']} rows={split.rows.map(x=>[x.weight*100+'%'+(x.weight===split.weight?' · 선택':''),ir(x.train.ir),ir(x.test.ir),pp(x.test.gap)])}/>
   <p>학습과 시험 모두 현금에서 시작했습니다. 기간 길이가 달라 누적수익률의 크기를 직접 비교하기 어렵습니다.</p></details></section>
   <h2>6개월마다 다시 선택하면? · 워크포워드</h2>
   <p>시험 구간이 {f.folds.length}개에 불과해 배합 변경의 우열을 일반화하기 어렵습니다. 직전 24개월의 정보비율로 배합을 고른 뒤 다음 6개월간 유지했습니다. 각 시점의 시험 결과를 이어 붙여 고정 배합과 비교했습니다.</p>
   <section><h2>시험 구간만 연결한 성과 · 2024.01~2026.12.21</h2>
   <p><b>초록 실선</b> 순차 선택　·　파란 점선 고정 50:50　·　월말 기준</p>
   <Chart values={f.series[0].map(x=>x-1)} compare={f.series[1].map(x=>x-1)} labels={[f.folds[0].start,...data.months.slice(24)]} unit={pct} title="누적 수익률"/>
   <Matrix head={['배합','누적수익','초과수익','추적오차','정보비율']} rows={[f.dynamic,f.fixed].map((x,i)=>[i?'고정 50:50':'순차 선택',pct(x.total),pp(x.gap),pct(x.te),ir(x.ir)])}/>
   <p>같은 기간 KOSPI 200 {pct(f.fixed.base)}. 시험 시작 시 모두 현금에서 출발하고, 이후 보유분을 이어받아 배합 변경 비용을 반영했습니다.</p>
   <p>{(()=>{const d=f.folds.map(x=>x.gap-x.fixed),k=d.indexOf(Math.max(...d)),top=f.folds[k],won=d.filter(x=>x>1e-9).length,lost=d.filter(x=>x<-1e-9).length,better=[f.dynamic.total>f.fixed.total,f.dynamic.te<f.fixed.te,f.dynamic.ir>f.fixed.ir],names=['누적수익','추적오차','정보비율'],fixedWins=names.filter((_,i)=>!better[i]);return <>순차 선택은 {d.length}개 시험 구간 중 {won}개에서 고정 배합보다 초과수익이 높았고 {lost}개에서 낮았습니다. 가장 큰 차이는 <b>{month(top.start)}–{month(top.end)}</b>({pp(d[k])})였습니다. 지수 변동이 큰 구간이 섞여 있어 구간별 차이를 더해 전체 우열을 판단할 수 없습니다. 이어 붙인 전체 성과는 {fixedWins.length?fixedWins.join('·')+(fixedWins.length===3?' 모두':'')+'에서 고정 50:50이 더 나았습니다.':'모든 지표에서 순차 선택이 더 나았습니다.'}</>})()}</p></section>
   <section><h2>시점별 선택 기록</h2><Matrix head={['학습 기간','시험 기간','모멘텀 비중','학습 정보비율','시험 초과수익','고정 초과수익']} rows={f.folds.map(x=>[month(x.train)+'–'+month(x.cut),month(x.start)+'–'+month(x.end),x.weight*100+'%',ir(x.trainIR),pp(x.gap),pp(x.fixed)])}/>
   <p>모멘텀 점수 비중 후보는 0·25·50·75·100%입니다. 마지막 시험은 12월 21일까지입니다. 전체 기간을 이미 살펴본 뒤 설계한 사후 워크포워드 검증이므로 완전히 미관측인 표본 외 성과로 볼 수 없습니다.</p></section>
  </>}
 </div>
}

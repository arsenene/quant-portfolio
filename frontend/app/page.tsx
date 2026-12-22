"use client"
import {useState} from 'react'
import Enhanced from './Enhanced'
import Diagnostics from './Diagnostics'
import benchmarks from './benchmarks.json'
import study from './research.json'
import source from './results.view.json'

type Day=[string,number,number,number[]]
type Row=[string,number,number,number,number|null,number|null,number|null,boolean]
type Run={days:Day[],months:{signal:string,date:string,cost:number,turnover:number,rows:Row[]}[],weights:number[]}
const runs=source.runs as unknown as Record<string,Run>, base=runs.base, codes=source.codes
const tabs=['운용 현황','투자전략','포트폴리오','성과분석','위험관리','전략검증','지수 강화']
const strategies={blend:'모멘텀 + 저변동성',momentum:'모멘텀',stable:'저변동성'}
const periods=['1개월','3개월','6개월','1년','전체']
const name=(code:string)=>source.names[codes.indexOf(code)]
const pct=(n:number,unit='%',sign=false)=>(sign&&n>=.00005?'+':'')+(Math.abs(n)<.00005?0:n*100).toFixed(2)+unit
const pp=(n:number)=>pct(n,'%p',true)
const tone=(n:number)=>Math.abs(n)<.00005?'':n>0?'up':'down'
const sum=(x:number[])=>x.reduce((a,b)=>a+b,0)
const sd=(x:number[])=>{const mean=sum(x)/x.length;return Math.sqrt(sum(x.map(v=>(v-mean)**2))/(x.length-1))}
function chartData(run:Run,start:number){
 const days=run.days.slice(start), initial=run.days[start-1]?.[1]??1
 const curve=[0,...days.map(x=>x[1]/initial-1)]
 const ret=curve.slice(1).map((x,i)=>(1+x)/(1+curve[i])-1)
 let peak=1
 const dd=curve.map(x=>{peak=Math.max(peak,x+1);return (x+1)/peak-1})
 const effects=codes.map((_,j)=>sum(days.map(d=>d[3][j]))/initial)
 return {curve,ret,dd,effects,fee:sum(days.map(d=>d[2]))/initial,total:curve[curve.length-1],mdd:Math.min(...dd),vol:sd(ret)*Math.sqrt(252)}
}
function Plot({a,b,dates,c}:{c?:number[],a:number[],b:number[],dates:string[]}){
 const [cursor,set]=useState<number|null>(null)
 const max=Math.max(...a,...b,...(c??[])),min=Math.min(...a,...b,...(c??[]))
 const step=[.01,.02,.025,.05,.1,.15,.2,.25,.5,1,2,5].find(s=>s>=(max-min)/5)??Math.ceil(max-min)/5
 const hi=Math.ceil(max/step)*step,lo=Math.floor(min/step)*step
 const x=(i:number)=>i*732/(a.length-1)+54,y=(v:number)=>12+221*(hi-v)/(hi-lo||1)
 const pts=(data:number[])=>data.map((v,i)=>x(i)+','+y(v)).join(' ')
 const j=cursor===null?null:Math.min(a.length-1,cursor)
 return <div className="plot" onPointerLeave={()=>set(null)} onPointerMove={e=>{const r=e.currentTarget.getBoundingClientRect();set(Math.max(0,Math.round(((e.clientX-r.left)*800/r.width-54)/732*(a.length-1))))}}>
 <svg viewBox="0 0 800 270" preserveAspectRatio="none" role="img" aria-label="전략, 자체 기준, KOSPI 200의 일별 추이">
 <defs><linearGradient id="fill" x2="0" y2="1"><stop stopColor="#00a58e" stopOpacity=".16"/><stop offset="1" stopColor="#00a58e" stopOpacity=".01"/></linearGradient></defs>
 {Array.from({length:Math.round((hi-lo)/step)+1},(_,k)=>{const v=lo+step*k;return <g key={k}><line x1="54" x2="786" y1={y(v)} y2={y(v)} stroke={Math.abs(v)<1e-7?'#b6c7ce':'#e6ecf0'} strokeDasharray="4 4"/><text x="44" y={y(v)+4} textAnchor="end">{+(v*100).toFixed(1)}%</text></g>})}
 {[0,1,2,3,4].map(k=>{const i=Math.round(k*(a.length-1)/4);return <text key={k} x={x(i)} y="260" textAnchor={k===0?'start':k===4?'end':'middle'}>{dates[i].slice(2).replaceAll('-','.')}</text>})}
 <polygon points={'54,233 '+pts(a)+' 786,233'} fill="url(#fill)"/>
 <polyline points={pts(b)} fill="none" stroke="#899cba" strokeWidth="2" strokeLinejoin="round"/>
 {c&&<polyline points={pts(c)} stroke="#ab601c" strokeWidth="2" strokeDasharray="6 4" fill="none"/>}
 <polyline points={pts(a)} fill="none" stroke="#008c78" strokeWidth="2.6" strokeLinejoin="round"/>
 {j!==null&&<g><line x1={x(j)} x2={x(j)} y1="8" y2="233" stroke="#62718a"/>{[a,b].map((v,i)=><circle key={i} cx={x(j)} cy={y(v[j])} r="4" fill={i?'#899cba':'#008c78'}/>)}{c&&<circle cx={x(j)} cy={y(c[j])} r="4" fill="#ab601c"/>}</g>}</svg>
 {j!==null&&<div className="tip" style={{left:Math.min(68,Math.max(0,x(j)/8-12))}}>{j===0?'시작 기준':dates[j]}<br/>전략　{pct(a[j])}<br/>자체 기준 {pct(b[j])}{c&&<><br/>KOSPI 200 {pct(c[j])}</>}</div>}</div>
}
function Validation({id}:{id:string}){
 const selected=study.runs[id as keyof typeof study.runs]
 const benchmark=study.runs.base
 const kospi=study.index['1001'], large=study.index['1028']
 const labels={full:'기본 전략',cap:'목표 비중 차이 ±2%p',common:'삼성전자 보통주 제외',both:'보통주·우선주 모두 제외',income:'배당 재투자 추정'}
 return <section>
   <h2>비교 기준에 따른 성과 차이</h2>
   <p>전체 기간 고정 · 2022.01.04 시가 ~ 2026.12.21 종가</p>
   <p>전략 {pct(selected.tests.full)}　·　자체 기준 대비 <b>{pp(selected.tests.full-benchmark.tests.full)}</b>　·　KOSPI 200 대비 <b>{pp(selected.tests.full-large.total)}</b></p>
   <details open><summary>종목 비중과 배당 가정 변경</summary>
   <Table head={['조건','전략','자체 기준','차이']} rows={(Object.keys(labels) as (keyof typeof labels)[]).map(k=>{
      const a=selected.tests[k], b=benchmark.tests[k]
      return [labels[k],pct(a),pct(b),pp(a-b)]
   })}/>
   <p>각 조건은 따로 적용했습니다. 비중 제한은 월별 목표 비중에 적용하고, 삼성전자 제외 시 양쪽 모두 대체 종목 없이 다시 계산했습니다.</p>
   <p>배당 추정은 Yahoo Finance {study.coverage}종목의 배당락일 자료로 세전 배당을 종가에 재투자한 경우입니다. 누락 가능성이 있으며 기본 성과는 가격 기준입니다.</p></details>
   <details><summary>연도별 성과와 공식 가격지수 비교</summary>
   <Table head={['연도','전략','자체 기준','KOSPI 200','KOSPI']} rows={[...selected.annual.map((v,i)=>[2022+i,pct(v),pct(benchmark.annual[i]),pct(large.annual[i]),pct(kospi.annual[i])]),['누적',pct(selected.tests.full),pct(benchmark.tests.full),pct(large.total),pct(kospi.total)]]}/>
   <p>KRX 가격지수에는 매매비용이 없습니다. 첫해와 마지막 해는 위 기간만 포함합니다. 같은 표본을 연도별로 나눈 결과입니다.</p></details>
 </section>
}
function Table({head,rows}:{head:string[],rows:React.ReactNode[][]}){
 return <div className="scroll"><table><thead><tr>{head.map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{r.map((v,k)=><td key={k}>{v}</td>)}</tr>)}</tbody></table>{!rows.length&&<p>조건에 맞는 종목이 없습니다.</p>}</div>
}
export default function App(){
 const [page,go]=useState(0),[id,choose]=useState('blend'),[range,period]=useState(4),[month,when]=useState(base.months.length-1),[search,find]=useState(''),[info,explain]=useState(false),[loss,flip]=useState(false)
 const run=runs[id],end=run.days[run.days.length-1][0],limit=new Date(end)
 limit.setUTCMonth(limit.getUTCMonth()-[1,3,6,12,100][range])
 const start=run.days.findIndex(d=>d[0]>limit.toISOString().slice(0,10))
 const a=chartData(run,start),b=chartData(base,start),te=sd(a.ret.map((v,i)=>v-b.ret[i]))*Math.sqrt(252)
 const dates=[run.days[start-1]?.[0]??run.months[0].signal,...run.days.slice(start).map(x=>x[0])]
 const trade=run.months[month]
 const ranked=[...trade.rows].filter(r=>r[6]!==null).sort((u,v)=>v[6]!-u[6]!)
 const positions=codes.map((code,i)=>({code,w:run.weights[i],gap:run.weights[i]-base.weights[i],con:a.effects[i]-b.effects[i]}))
 const holdings=positions.filter(r=>r.w>0).sort((a,b)=>b.w-a.w)
 const contrib=[...positions].sort((u,v)=>v.con-u.con)
 const rank=loss?[...contrib].reverse():contrib
 const quantile=[...a.ret].sort((x,y)=>x-y),n=Math.ceil(a.ret.length*.05)
 const [all,expand]=useState(false)
 const active=contrib.filter(r=>r.con!==0)
 const bench=benchmarks.periods[range]
 const showIndex=bench.start===start&&benchmarks.end===end&&bench.bp.length===dates.length
 const metrics=[
 ['누적 수익률',pct(a.total),'자체 기준 '+pct(b.total),a.total],
 ['초과수익 · 자체 기준',pp(a.total-b.total),showIndex?'KOSPI 200 대비 '+pp(a.total-bench.total):'전략 − 자체 기준',a.total-b.total],
 ['추적오차 · 자체 기준',pct(te),showIndex?'KOSPI 200 대비 '+pct(bench.te[id as keyof typeof bench.te]):'연율',0],
 ['최대 낙폭',pct(a.mdd),'자체 기준 '+pct(b.mdd),0]]
 function jump(p:number){go(p);find('');window.scrollTo(0,0)}
 function stock(c:string){return <span className="stock">{name(c)} <small>{c}</small></span>}
 const match=(r:Row)=>(name(r[0])+r[0]).toLowerCase().includes(search.trim().toLowerCase())
 const currentStudy=end==="2026-12-21" && Math.abs(run.days[run.days.length-1][1]-1-study.runs[id as keyof typeof study.runs].tests.full)<1e-9
 const perf=[0,3,4].includes(page)
 const picks=<div className="switch">{periods.map((l,i)=><button key={l} aria-pressed={range===i} onClick={()=>period(i)}>{l}</button>)}</div>
 const legend=<div className="legend"><span>전략</span><span>자체 기준</span>{page!==4&&showIndex&&<span className="indexKey">KOSPI 200</span>}</div>
 return <><header><div className="nav"><div className="brand"><i/><i/><i/>Forma</div><nav>{tabs.map((t,i)=><button key={t} aria-pressed={i===page} onClick={()=>jump(i)}>{t}</button>)}</nav><span className="badge">모의운용</span></div></header>
 <main><div className="heading"><div><div className="eyebrow">KOSPI LARGE CAP　 /　 FACTOR RESEARCH</div><h1>{page===6?'KOSPI 200 인핸스드 연구':'국내 대형주 팩터 전략'}</h1></div>
 {page!==6&&<div className="controls"><select aria-label="전략 선택" value={id} onChange={e=>choose(e.target.value)}>{Object.entries(strategies).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select><button className="outline" onClick={()=>explain(true)}>산출 기준 ↗</button></div>}</div>
 {page===0&&<div className="introLine">
 <span>자체 기준은 매월 코스피 시가총액 상위 50종목 중 적격 종목을 시총 비중대로 담습니다. 전략은 같은 종목의 비중을 {id==='blend'?'모멘텀과 저변동성':id==='stable'?'저변동성':'모멘텀'} 순위로 조정했습니다.</span>
 <button className="more" onClick={()=>jump(3)}>성과분석 →</button>
 </div>}
 {page===6?<Enhanced/>:page===5?<Diagnostics id={id} current={currentStudy} total={run.days[run.days.length-1][1]-1}/>:<div className="bar"><span>{perf?dates[1]+'  –  '+end+'　·　'+a.ret.length+'거래일':'신호일 '+trade.signal+'　→　체결일 '+trade.date}</span>{perf?picks:<select aria-label="리밸런싱 월" value={month} onChange={e=>when(+e.target.value)}>{run.months.map((m,i)=><option key={i} value={i}>{m.date.slice(0,7)} 리밸런싱</option>).reverse()}</select>}</div>}
 {perf&&<div className="metrics">{metrics.map(([l,v,d,c])=><div key={l}><span>{l}</span><strong className={tone(Number(c))}>{v}</strong><small>{d}</small></div>)}</div>}
 {perf&&<div className="grid"><section><div className="row"><h2>{page===4?'고점 대비 낙폭':'누적 수익률'}</h2>{legend}</div>
 <Plot a={page===4?a.dd:a.curve} b={page===4?b.dd:b.curve} dates={dates} c={page!==4&&showIndex?bench.bp.map(x=>x/10000):undefined}/>
 <div className="note">전략·자체 기준(상위 50 적격 종목 시총가중)은 매수·매도 각각 0.1% 비용 반영{page!==4&&showIndex&&<> · KOSPI 200은 비용 없는 가격지수</>} · 모두 배당 제외</div>{showIndex&&page!==4&&<div className="note">2026.09.14부터 KRX 시가·종가를 연결했습니다. 거래량이 0인 날에는 매매하지 않습니다.</div>}</section>
 <section><div className="row"><h2>{page===4?'위험 지표':'초과수익 기여'}</h2>{page!==4&&<div className="switch">{['상위','하위'].map((v,i)=><button key={v} aria-pressed={loss===!!i} onClick={()=>flip(!!i)}>{v}</button>)}</div>}</div>
 {page===4?<><Table head={['지표','전략','자체 기준']} rows={[['연 변동성',pct(a.vol),pct(b.vol)],['최대 낙폭',pct(a.mdd),pct(b.mdd)],['1일 VaR 95%',pct(-quantile[n-1]),pct(-[...b.ret].sort((x,y)=>x-y)[n-1])],['CVaR 95%',pct(-sum(quantile.slice(0,n))/n),pct(-sum([...b.ret].sort((x,y)=>x-y).slice(0,n))/n)]]}/><p>선택 구간의 일별 손실 기준입니다. CVaR는 손실이 가장 큰 {n}일의 평균입니다.</p></>:<>{rank.slice(0,5).map(r=><div key={r.code} className="effect"><span>{name(r.code)}</span><div><i style={{width:Math.abs(r.con/rank[0].con)*100+'%',background:loss?'#4c75c5':'#079780'}}/></div><b className={tone(r.con)}>{pp(r.con)}</b></div>)}<p>종목별 기여도에서 자체 기준 기여도를 뺀 값입니다. 거래비용 차이는 별도로 집계합니다.</p></>}
 </section></div>}
 {page===0&&<section><div className="row"><h2>보유 비중 상위 5종목 <small>{end} 종가 기준</small></h2><button className="more" onClick={()=>jump(2)}>리밸런싱 보기 →</button></div><Table head={['종목','전략 비중','자체 기준 비중','비중 차이','초과수익 기여']} rows={holdings.slice(0,5).map(r=>[stock(r.code),pct(r.w),pct(r.w-r.gap),pp(r.gap),<b className={tone(r.con)}>{pp(r.con)}</b>])}/></section>}
 {page===1&&<section><h2>종목 선정과 비중 결정</h2><p>월 첫 거래일에 시가총액 상위 50종목 중 127거래일 종가와 당일 시가와 거래량이 있는 종목을 선별합니다. {id==='blend'?'모멘텀과 저변동성의 순위 점수를 절반씩 합칩니다.':id==='stable'?'변동성이 작을수록 높은 점수를 부여합니다.':'모멘텀이 클수록 높은 점수를 부여합니다.'} 시총 비중에 0.5~1.5배를 곱하고 합계를 100%로 맞춥니다.</p>
 <div className="row"><h2>팩터 순위 <small>{ranked.length}종목</small></h2><input placeholder="종목명 또는 코드" aria-label="종목 검색" value={search} onChange={e=>find(e.target.value)}/></div>
 <Table head={['종목','모멘텀','변동성','점수 / 100','시총 비중','목표 비중']} rows={ranked.filter(match).map(r=>[stock(r[0]),pct(r[4]!),pct(r[5]!),(100*r[6]!).toFixed(1),pct(r[3]),pct(r[2])])}/></section>}
 {page===2&&<section><div className="row"><h2>체결 전후 비중</h2><input placeholder="종목명 또는 코드" aria-label="종목 검색" value={search} onChange={e=>find(e.target.value)}/></div><p>매수·매도 합계 {pct(trade.turnover)}　·　매매비용 {pct(trade.cost)}　·　시가 기준 자산 대비</p>
 <Table head={['종목','체결 전','체결 후','비중 변화','거래 구분']} rows={[...trade.rows].sort((a,b)=>b[2]-a[2]).filter(match).map(r=>[stock(r[0]),pct(r[1]),pct(r[2]),pp(r[2]-r[1]),r[7]?'거래정지 유지':!r[2]?'편출':!r[1]?'편입':r[2]>r[1]?'확대':'축소'])}/></section>}
 {page===3&&currentStudy&&<Validation id={id}/>}
 {page===3&&<section><h2>종목별 초과수익 기여도 <small>{!all&&active.length>20?"상위 10 · 하위 10":""}</small></h2><p>매매비용 차이 기여 {pp(b.fee-a.fee)} 포함 시 전체 초과수익률 {pp(a.total-b.total)}</p>
 <Table head={['종목','전략 기여','자체 기준 기여','차이']} rows={(all||active.length<=20?active:[...active.slice(0,10),...active.slice(-10)]).map(r=>{const i=codes.indexOf(r.code);return [stock(r.code),pp(a.effects[i]),pp(b.effects[i]),pp(r.con)]})}/>{active.length>20&&<button className="more" onClick={()=>expand(!all)}>{all?'상·하위 10개씩만 보기':'전체 '+active.length+'종목 보기'}</button>}</section>}
 {page===4&&<section><h2>보유 집중도 <small>{end} 종가 기준</small></h2><p>상위 5종목 비중 {pct(sum(holdings.slice(0,5).map(x=>x.w)))}　·　전체 {holdings.length}종목</p><Table head={['종목','비중','비중 차이']} rows={holdings.slice(0,10).map(r=>[stock(r.code),pct(r.w),pp(r.gap)])}/></section>}
 <footer>Forma　/　국내 주식 모의운용 연구　·　과거 시뮬레이션이며 실제 운용 실적이 아닙니다.</footer>
 </main>
 {info&&<div className="cover" onClick={()=>explain(false)}><section role="dialog" aria-modal="true" aria-label="산출 기준" onClick={e=>e.stopPropagation()}><div className="row"><h2>산출 기준</h2><button className="outline" onClick={()=>explain(false)}>닫기 ×</button></div>
 <h3>자체 기준</h3><p>월 첫 거래일 KOSPI 시가총액 상위 50종목(우선주 포함) 중 적격 종목을 시총가중으로 보유합니다. 공식 KOSPI200과 다릅니다. 첫 거래일 종가까지 관측하고 다음 거래일 시가에 매매합니다.</p>
 <h3>팩터와 체결</h3><p>모멘텀은 126거래일 전부터 21거래일 전까지의 수익률, 저변동성은 최근 63일 일별 변동성의 연율 환산값을 사용합니다. 매수·매도 각각 10bp의 비용을 가정하고 소수점 매매를 허용합니다. 시가가 없거나 거래량이 0인 기존 보유분은 유지합니다.</p>
 <h3>성과 해석</h3><p>배당 재투자 추정 행을 제외한 가격 수익률 기준으로 현금배당·세금은 별도로 반영하지 않았습니다. 초과수익은 동일 기간 누적수익률의 차이입니다. 변동성과 추적오차는 252거래일 기준입니다. 과거 모의운용 결과로 향후 성과를 보장할 수 없습니다.</p><p>자료　KRX 월초 시가총액 · pykrx 수정 일봉(2026.09.14부터 KRX 일별 시가·종가) · KRX KOSPI 200 가격지수<br/>기간　{run.days[0][0]} ~ {end}</p></section></div>}
 </>
}

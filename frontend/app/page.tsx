"use client"
import {useEffect,useState} from 'react'
import Enhanced from './Enhanced'
import Diagnostics from './Diagnostics'
import robust from './index.robust.json'
import summary from './enhanced.json'
import view from './index.view.json'

type Mode='base'|'blend'|'limited'|'momentum'|'stable'
type Row=[string,number,number,number,number|null,number|null,number|null,boolean]
type IRun={days:[string,number,number][],effects:number[][],fees:number[],weights:number[]}
type IMonth={signal:string,date:string,ids:number[],base:number[],mom:(number|null)[],vol:(number|null)[],frozen:number[],
 score:Record<'blend'|'momentum'|'stable',(number|null)[]>,runs:Record<Mode,{cost:number,turnover:number,before:number[],after:number[]}>}
const runs=view.runs as unknown as Record<Mode,IRun>, calendar=view.calendar as [string,string][], codes=view.codes, base=runs.base
const kodex=summary['069500']
const tabs=['운용 현황','투자전략','포트폴리오','성과분석','위험관리','전략검증']
const strategies={blend:'모멘텀 + 저변동성',limited:'혼합 · 비중 차이 ±2%p',momentum:'모멘텀',stable:'저변동성'}
const periods=['1개월','3개월','6개월','1년','전체']
const name=(code:string)=>view.names[codes.indexOf(code)]
const pct=(n:number,unit='%',sign=false)=>(sign&&n>=.00005?'+':'')+(Math.abs(n)<.00005?0:n*100).toFixed(2)+unit
const pp=(n:number)=>pct(n,'%p',true)
const tone=(n:number)=>Math.abs(n)<.00005?'':n>0?'up':'down'
const sum=(x:number[])=>x.reduce((a,b)=>a+b,0)
const sd=(x:number[])=>{const mean=sum(x)/x.length;return Math.sqrt(sum(x.map(v=>(v-mean)**2))/(x.length-1))}
const tail=(r:number[],n:number)=>[...r].sort((x,y)=>x-y).slice(0,n)
function stats(levels:number[],start:number){
 const initial=start>0?levels[start-1]:1
 const curve=[0,...levels.slice(start).map(x=>x/initial-1)]
 const ret=curve.slice(1).map((x,i)=>(1+x)/(1+curve[i])-1)
 let peak=1
 const dd=curve.map(x=>{peak=Math.max(peak,x+1);return (x+1)/peak-1})
 return {curve,ret,dd,total:curve[curve.length-1],mdd:Math.min(...dd),vol:sd(ret)*Math.sqrt(252)}
}
function rows(m:IMonth,id:Mode):Row[]{
 const run=m.runs[id], score=m.score[id==='limited'||id==='base'?'blend':id]
 return m.ids.map((c,k)=>[codes[c],run.before[k],run.after[k],m.base[k],m.mom[k],m.vol[k],score[k],m.frozen.includes(k)])
}
function Plot({a,b,c,dates,labels,gap=false}:{a:number[],b:number[],c:number[],dates:string[],labels:string[],gap?:boolean}){
 const [cursor,set]=useState<number|null>(null)
 const max=Math.max(...a,...b,...c),min=Math.min(...a,...b,...c)
 const step=[.01,.02,.025,.05,.1,.15,.2,.25,.5,1,2,5].find(s=>s>=(max-min)/5)??Math.ceil(max-min)/5
 const hi=Math.ceil(max/step)*step,lo=Math.floor(min/step)*step
 const x=(i:number)=>i*732/(a.length-1)+54,y=(v:number)=>12+221*(hi-v)/(hi-lo||1)
 const pts=(data:number[])=>data.map((v,i)=>x(i)+','+y(v)).join(' ')
 const j=cursor===null?null:Math.min(a.length-1,cursor)
 return <div className="plot" onPointerLeave={()=>set(null)} onPointerMove={e=>{const r=e.currentTarget.getBoundingClientRect();set(Math.max(0,Math.round(((e.clientX-r.left)*800/r.width-54)/732*(a.length-1))))}}>
 <svg viewBox="0 0 800 270" preserveAspectRatio="none" role="img" aria-label={labels.join(', ')+'의 일별 추이'}>
 <defs><linearGradient id="fill" x2="0" y2="1"><stop stopColor="#00a58e" stopOpacity=".16"/><stop offset="1" stopColor="#00a58e" stopOpacity=".01"/></linearGradient></defs>
 {Array.from({length:Math.round((hi-lo)/step)+1},(_,k)=>{const v=lo+step*k;return <g key={k}><line x1="54" x2="786" y1={y(v)} y2={y(v)} stroke={Math.abs(v)<1e-7?'#b6c7ce':'#e6ecf0'} strokeDasharray="4 4"/><text x="44" y={y(v)+4} textAnchor="end">{+(v*100).toFixed(1)}{gap?'%p':'%'}</text></g>})}
 {[0,1,2,3,4].map(k=>{const i=Math.round(k*(a.length-1)/4);return <text key={k} x={x(i)} y="260" textAnchor={k===0?'start':k===4?'end':'middle'}>{dates[i].slice(2).replaceAll('-','.')}</text>})}
 <polygon points={gap?'54,'+y(0)+' '+pts(a)+' 786,'+y(0):'54,233 '+pts(a)+' 786,233'} fill="url(#fill)"/>
 <polyline points={pts(b)} fill="none" stroke="#899cba" strokeWidth="2" strokeLinejoin="round"/>
 <polyline points={pts(c)} stroke="#ab601c" strokeWidth="2" strokeDasharray="6 4" fill="none"/>
 <polyline points={pts(a)} fill="none" stroke="#008c78" strokeWidth="2.6" strokeLinejoin="round"/>
 {j!==null&&<g><line x1={x(j)} x2={x(j)} y1="8" y2="233" stroke="#62718a"/>{[a,b,c].map((v,i)=><circle key={i} cx={x(j)} cy={y(v[j])} r="4" fill={['#008c78','#899cba','#ab601c'][i]}/>)}</g>}</svg>
 {j!==null&&<div className="tip" style={{left:Math.min(68,Math.max(0,x(j)/8-12))}}>{j===0?'시작 기준':dates[j]}{[a,b,c].map((v,i)=><span key={i}><br/>{labels[i]}　{gap?pp(v[j]):pct(v[j])}</span>)}</div>}</div>
}
function Table({head,rows}:{head:string[],rows:React.ReactNode[][]}){
 return <div className="scroll"><table><thead><tr>{head.map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{r.map((v,k)=><td key={k}>{v}</td>)}</tr>)}</tbody></table>{!rows.length&&<p>조건에 맞는 종목이 없습니다.</p>}</div>
}
function Robustness({id}:{id:Exclude<Mode,'base'>}){
 const periods=Object.entries(robust)
 return <section><h2>삼성전자를 빼도 초과수익이 남았을까?</h2>
 <p>매월 KODEX 200 구성 종목에서 삼성전자를 빼고 나머지 비중을 다시 100%로 맞춘 뒤, 전략과 기본 복제를 모두 다시 계산했습니다. 점수 순위도 삼성전자를 뺀 종목끼리 매겼습니다. 기간 중 삼성전자의 월초 비중은 {pct(Math.min(...periods.flatMap(([,v])=>v.weight)))}~{pct(Math.max(...periods.flatMap(([,v])=>v.weight)))}였습니다.</p>
 <Table head={['기간','조건','전략','기본 복제','차이']} rows={periods.flatMap(([label,v])=>(['full','samsung'] as const).map(k=>[label,k==='full'?'전체 종목':'삼성전자 제외',pct(v[k][id]),pct(v[k].base),<b key={k} className={tone(v[k][id]-v[k].base)}>{pp(v[k][id]-v[k].base)}</b>]))}/>
 <p>KOSPI 200에는 우선주가 없어 보통주만 제외했습니다. 삼성전자를 뺀 기본 복제는 지수와 다른 포트폴리오이므로 KOSPI 200이 아니라 기본 복제와 비교합니다. 종목별 기여도(성과분석 탭)는 실제 보유에서 어느 종목이 수익을 냈는지를, 제외 실험은 그 종목이 없었을 때도 같은 결과가 나왔는지를 봅니다.</p></section>
}
export default function App(){
 const [page,go]=useState(0),[id,choose]=useState<Exclude<Mode,'base'>>('blend'),[range,period]=useState(4),[month,when]=useState(calendar.length-1),[wide,widen]=useState(false),[detail,load]=useState<IMonth[]|null>(null),[search,find]=useState(''),[info,explain]=useState(false),[loss,flip]=useState(false),[all,expand]=useState(false)
 const run=runs[id],days=run.days,end=days[days.length-1][0],limit=new Date(end)
 limit.setUTCMonth(limit.getUTCMonth()-[1,3,6,12,100][range])
 const start=days.findIndex(d=>d[0]>limit.toISOString().slice(0,10))
 const a=stats(days.map(d=>d[1]),start),b=stats(base.days.map(d=>d[1]),start),c=stats(view.index,start)
 const te=(x:number[],y:number[])=>sd(x.map((v,i)=>v-y[i]))*Math.sqrt(252)
 const dates=[days[start-1]?.[0]??calendar[0][0],...days.slice(start).map(x=>x[0])]
 useEffect(()=>{if((page===1||page===2)&&!detail)import('./index.months.json').then(m=>load(m.default as unknown as IMonth[]))},[page,detail])
 const trade=detail?.[month],tradeRows=trade?rows(trade,id):[],tradeRun=trade?.runs[id]
 const ranked=tradeRows.filter(r=>r[6]!==null).sort((u,v)=>Math.abs(v[2]-v[3])-Math.abs(u[2]-u[3]))
 const ae=run.effects[range],be=base.effects[range]
 const positions=codes.map((code,i)=>({code,w:run.weights[i],gap:run.weights[i]-base.weights[i],con:ae[i]-be[i]}))
 const holdings=positions.filter(r=>r.w>0).sort((u,v)=>v.w-u.w)
 const contrib=[...positions].sort((u,v)=>v.con-u.con),active=contrib.filter(r=>Math.abs(r.con)>5e-7)
 const rank=loss?[...contrib].reverse():contrib
 const n=Math.ceil(a.ret.length*.05)
 const feeGap=base.fees[range]-run.fees[range]
 const metrics=[
 ['누적 수익률',pct(a.total),'KOSPI 200 '+pct(c.total),a.total],
 ['초과수익 · KOSPI 200',pp(a.total-c.total),'기본 복제 대비 '+pp(a.total-b.total),a.total-c.total],
 ['추적오차 · KOSPI 200',pct(te(a.ret,c.ret)),'기본 복제 '+pct(te(b.ret,c.ret)),0],
 ['최대 낙폭',pct(a.mdd),'KOSPI 200 '+pct(c.mdd),0]]
 function jump(p:number){go(p);find('');widen(false);window.scrollTo(0,0)}
 const cap=(list:Row[])=>search.trim()||wide?list:list.slice(0,20)
 const more=(list:Row[])=>!search.trim()&&list.length>20&&<button className="more" onClick={()=>widen(!wide)}>{wide?'상위 20종목만 보기':'전체 '+list.length+'종목 보기'}</button>
 const loading=<p>월별 종목 자료를 불러오는 중입니다.</p>
 function stock(code:string){return <span className="stock">{name(code)} <small>{code}</small></span>}
 const match=(r:Row)=>(name(r[0])+r[0]).toLowerCase().includes(search.trim().toLowerCase())
 const perf=[0,3,4].includes(page)
 const picks=<div className="switch">{periods.map((l,i)=><button key={l} aria-pressed={range===i} onClick={()=>period(i)}>{l}</button>)}</div>
 const legend=<div className="legend"><span>전략</span><span>기본 복제</span><span className="indexKey">KOSPI 200</span></div>
 const year=Object.entries(kodex.annual)
 const diagId=id==='limited'?'blend':id
 return <><header><div className="nav"><div className="brand"><i/><i/><i/>Forma</div><nav>{tabs.map((t,i)=><button key={t} aria-pressed={i===page} onClick={()=>jump(i)}>{t}</button>)}</nav><span className="badge">모의운용</span></div></header>
 <main><div className="heading"><div><div className="eyebrow">KOSPI 200 ENHANCED　 /　 FACTOR RESEARCH</div><h1>KOSPI 200 인핸스드 전략</h1></div>
 <div className="controls"><select aria-label="전략 선택" value={id} onChange={e=>choose(e.target.value as Exclude<Mode,'base'>)}>{Object.entries(strategies).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select><button className="outline" onClick={()=>explain(true)}>산출 기준 ↗</button></div></div>
 {page===0&&<div className="introLine">
 <span>KOSPI 200을 따라가는 기본 복제(KODEX 200 월초 편입 비중)에서 출발해, 같은 종목의 비중을 {id==='stable'?'저변동성':id==='momentum'?'모멘텀':'모멘텀과 저변동성'} 순위로 매월 0.5~1.5배 조정했습니다{id==='limited'?' · 종목별 비중 차이 최대 ±2%p':''}.</span>
 <button className="more" onClick={()=>jump(3)}>성과분석 →</button>
 </div>}
 {page===5?<>
  <p className="lead">모든 검증은 KODEX 200 기준 인핸스드 전략으로 계산했습니다. 출발점 비교 카드의 상위 50은 같은 신호를 코스피 시총 상위 50종목에 적용한 원 연구로, 출발점에 따른 차이를 보여 주기 위해 함께 둡니다.{id==='limited'?' 비중 제한형은 혼합 전략의 검증 결과를 함께 봅니다.':''}</p>
  <Diagnostics id={diagId} current={true} total={kodex.rows[diagId].total} lead={<><Enhanced/><Robustness id={id}/></>}/></>
 :<div className="bar"><span>{perf?dates[1]+'  –  '+end+'　·　'+a.ret.length+'거래일':'신호일 '+calendar[month][0]+'　→　체결일 '+calendar[month][1]}</span>{perf?picks:<select aria-label="리밸런싱 월" value={month} onChange={e=>when(+e.target.value)}>{calendar.map((m,i)=><option key={i} value={i}>{m[1].slice(0,7)} 리밸런싱</option>).reverse()}</select>}</div>}
 {perf&&<div className="metrics">{metrics.map(([l,v,d,t])=><div key={l as string}><span>{l}</span><strong className={tone(Number(t))}>{v}</strong><small>{d}</small></div>)}</div>}
 {page===3&&<section className="wide"><div className="row"><h2>KOSPI 200 대비 누적 초과수익</h2>{legend}</div>
 <Plot gap a={a.curve.map((v,i)=>v-c.curve[i])} b={b.curve.map((v,i)=>v-c.curve[i])} c={c.curve.map(()=>0)} dates={dates} labels={['전략','기본 복제','KOSPI 200']}/>
 <div className="note">각 시점까지의 누적 수익률에서 같은 기간 KOSPI 200 누적 수익률을 뺀 값입니다. 0선이 지수이며, 기본 복제 선과 전략 선의 간격이 팩터 조정 효과입니다. 전략·기본 복제는 매수·매도 각각 0.1% 비용 반영, 모두 배당 제외.</div></section>}
 {perf&&page!==3&&<div className="grid"><section><div className="row"><h2>{page===4?'고점 대비 낙폭':'누적 수익률'}</h2>{legend}</div>
 <Plot a={page===4?a.dd:a.curve} b={page===4?b.dd:b.curve} c={page===4?c.dd:c.curve} dates={dates} labels={['전략','기본 복제','KOSPI 200']}/>
 <div className="note">전략·기본 복제는 매수·매도 각각 0.1% 비용 반영 · KOSPI 200은 비용 없는 가격지수 · 모두 배당 제외. 기본 복제는 KODEX 200의 월초 주식 편입 비중을 그대로 담은 포트폴리오입니다.</div></section>
 <section><div className="row"><h2>{page===4?'위험 지표':'초과수익 기여'}</h2>{page!==4&&<div className="switch">{['상위','하위'].map((v,i)=><button key={v} aria-pressed={loss===!!i} onClick={()=>flip(!!i)}>{v}</button>)}</div>}</div>
 {page===4?<><Table head={['지표','전략','기본 복제','KOSPI 200']} rows={[['연 변동성',pct(a.vol),pct(b.vol),pct(c.vol)],['최대 낙폭',pct(a.mdd),pct(b.mdd),pct(c.mdd)],['1일 VaR 95%',...[a,b,c].map(s=>pct(-tail(s.ret,n)[n-1]))],['CVaR 95%',...[a,b,c].map(s=>pct(-sum(tail(s.ret,n))/n))]]}/><p>선택 구간의 일별 손실 기준입니다. CVaR는 손실이 가장 큰 {n}일의 평균입니다.</p></>
 :<>{rank.slice(0,5).map(r=><div key={r.code} className="effect"><span>{name(r.code)}</span><div><i style={{width:Math.abs(r.con/rank[0].con)*100+'%',background:loss?'#4c75c5':'#079780'}}/></div><b className={tone(r.con)}>{pp(r.con)}</b></div>)}<p>종목별 손익 기여에서 기본 복제의 기여를 뺀 값입니다. 매매비용 차이 {pp(feeGap)}, 기본 복제와 지수의 차이 {pp(b.total-c.total)}는 별도입니다.</p></>}
 </section></div>}
 {page===0&&<section><div className="row"><h2>보유 비중 상위 5종목 <small>{end} 종가 기준</small></h2><button className="more" onClick={()=>jump(2)}>리밸런싱 보기 →</button></div><Table head={['종목','전략 비중','기본 복제 비중','비중 차이','초과수익 기여']} rows={holdings.slice(0,5).map(r=>[stock(r.code),pct(r.w),pct(r.w-r.gap),pp(r.gap),<b key="b" className={tone(r.con)}>{pp(r.con)}</b>])}/></section>}
 {page===1&&<section><h2>종목 선정과 비중 결정</h2><p>월 첫 거래일 KODEX 200의 주식 편입 비중(원화예금·현금 제외)을 기본 비중으로 씁니다. {id==='stable'?'변동성이 작을수록 높은 점수를 부여합니다.':id==='momentum'?'모멘텀이 클수록 높은 점수를 부여합니다.':'모멘텀과 저변동성의 순위 점수를 절반씩 합칩니다.'} 기본 비중에 0.5~1.5배를 곱하고 합계를 100%로 맞춥니다.{id==='limited'?' 기본 비중과의 차이가 가장 큰 종목이 2%p가 되도록 모든 비중 차이를 같은 비율로 줄입니다.':''} 126거래일 이력이 없는 종목은 중립 점수(0.5)를 받습니다.</p>
 <div className="row"><h2>종목별 점수와 비중 조정 <small>조정 폭이 큰 순 · {ranked.length}종목 · 이력 부족 {tradeRows.length-ranked.length}종목 제외</small></h2><input placeholder="종목명 또는 코드" aria-label="종목 검색" value={search} onChange={e=>find(e.target.value)}/></div>
 {trade?<><Table head={['종목','모멘텀','변동성','점수 / 100','기본 비중','목표 비중','조정']} rows={cap(ranked.filter(match)).map(r=>[stock(r[0]),pct(r[4]!),pct(r[5]!),(100*r[6]!).toFixed(1),pct(r[3]),pct(r[2]),<b key="g" className={tone(r[2]-r[3])}>{pp(r[2]-r[3])}</b>])}/>{more(ranked.filter(match))}</>:loading}</section>}
 {page===2&&<section><div className="row"><h2>체결 전후 비중</h2><input placeholder="종목명 또는 코드" aria-label="종목 검색" value={search} onChange={e=>find(e.target.value)}/></div>{trade&&tradeRun?<><p>매수·매도 합계 {pct(tradeRun.turnover)}　·　매매비용 {pct(tradeRun.cost)}　·　시가 기준 자산 대비</p>
 <Table head={['종목','체결 전','체결 후','기본 비중','비중 차이','거래 구분']} rows={cap([...tradeRows].sort((u,v)=>v[2]-u[2]).filter(match)).map(r=>[stock(r[0]),pct(r[1]),pct(r[2]),pct(r[3]),pp(r[2]-r[3]),r[7]?'거래정지 유지':!r[2]?'편출':!r[1]?'편입':Math.abs(r[2]-r[1])<5e-7?'유지':r[2]>r[1]?'확대':'축소'])}/>{more(tradeRows)}</>:loading}</section>}
 {page===3&&<section><h2>초과수익 분해 <small>전체 기간 · 혼합 전략</small></h2>
 <div className="enhMath">{[['기본 복제 − 지수',pp(kodex.rows.base.excess),'비용·비중 근사 차이'],['혼합 − 기본 복제',pp(kodex.rows.blend.total-kodex.rows.base.total),'팩터 조정 효과(비용 차이 포함)'],['혼합 − 지수',pp(kodex.rows.blend.excess),'최종 초과수익']].map(([l,v,s])=><div key={l}><small>{l}</small><b>{v}</b><small>{s}</small></div>)}</div>
 <h3>전략별 결과</h3>
 <Table head={['전략','누적수익률','지수 대비','추적오차','정보비율','월 매매 비중']} rows={[['KOSPI 200',pct(kodex.benchmark),'—','—','—','—'],...(['base','blend','limited','momentum','stable'] as Mode[]).map(k=>{const v=kodex.rows[k];return [k==='base'?'기본 복제':strategies[k as Exclude<Mode,'base'>],pct(v.total),pp(v.excess),pct(v.te),v.ir.toFixed(2),pct(v.trade)]})]}/>
 <p>정보비율은 연환산 초과수익을 추적오차로 나눈 값입니다. 월 매매 비중은 최초 매수 이후 매월 매수·매도 금액 합계의 평균입니다. ±2%p 제한은 초과수익과 추적오차를 함께 줄이고 정보비율은 비슷하게 유지했습니다.</p>
 <details><summary>연도별 지수 대비 · 비용 민감도 · 신뢰구간</summary>
 <Table head={['연도','혼합','기본 복제','KOSPI 200','혼합 − 지수']} rows={year.map(([y,r])=>[y,pct(r.blend),pct(r.base),pct(r.index),pp(r.blend-r.index)])}/>
 <p>매매비용을 바꾸면 전체 기간 지수 대비 차이는 {Object.entries(kodex.costs).map(([bp,v])=>bp+'bp '+pp(v)).join(', ')}입니다.</p>
 <p>월별 초과수익 평균의 연환산 95% 구간은 {pp(kodex.interval[0])} ~ {pp(kodex.interval[1])}로 0을 포함합니다. 지속적인 초과수익을 입증한 결과는 아닙니다. 월별 자료를 3개월 단위로 묶어 1만 회 재표집했습니다.</p></details></section>}
 {page===3&&<section><h2>종목별 초과수익 기여도 <small>{!all&&active.length>20?'상위 10 · 하위 10':''}</small></h2><p>선택 구간 · 매매비용 차이 {pp(feeGap)} 포함 시 기본 복제 대비 {pp(a.total-b.total)}</p>
 <Table head={['종목','전략 기여','기본 복제 기여','차이']} rows={(all||active.length<=20?active:[...active.slice(0,10),...active.slice(-10)]).map(r=>{const i=codes.indexOf(r.code);return [stock(r.code),pp(ae[i]),pp(be[i]),pp(r.con)]})}/>{active.length>20&&<button className="more" onClick={()=>expand(!all)}>{all?'상·하위 10개씩만 보기':'전체 '+active.length+'종목 보기'}</button>}</section>}
 {page===4&&<section><h2>보유 집중도 <small>{end} 종가 기준</small></h2><p>상위 5종목 비중 {pct(sum(holdings.slice(0,5).map(x=>x.w)))}　·　전체 {holdings.length}종목　·　기본 복제와 비중 차이가 가장 큰 종목 {pp(Math.max(...positions.map(x=>Math.abs(x.gap))))}</p><Table head={['종목','비중','기본 복제 비중','비중 차이']} rows={holdings.slice(0,10).map(r=>[stock(r.code),pct(r.w),pct(r.w-r.gap),pp(r.gap)])}/></section>}
 <footer>Forma　/　국내 주식 모의운용 연구　·　과거 시뮬레이션이며 실제 운용 실적이 아닙니다.</footer>
 </main>
 {info&&<div className="cover" onClick={()=>explain(false)}><section role="dialog" aria-modal="true" aria-label="산출 기준" onClick={e=>e.stopPropagation()}><div className="row"><h2>산출 기준</h2><button className="outline" onClick={()=>explain(false)}>닫기 ×</button></div>
 <h3>기본 복제와 기준 지수</h3><p>월 첫 거래일 KODEX 200의 주식 편입 비중(원화예금·현금 제외)을 정규화해 기본 비중으로 씁니다. 공식 지수의 유동비율을 직접 확보하지 못해 ETF 비중으로 근사했습니다. 성과 기준은 KOSPI 200 가격지수(비용 없음)입니다.</p>
 <h3>팩터와 체결</h3><p>모멘텀은 126거래일 전부터 21거래일 전까지의 수익률, 저변동성은 최근 63거래일 일별 변동성의 연율 환산값입니다. 월 첫 거래일 종가까지 관찰하고 다음 거래일 시가에 매매합니다. 매수·매도 각각 10bp 비용, 소수점 매매를 가정합니다. 시가가 없거나 거래량이 0인 종목은 보유분을 유지합니다.</p>
 <h3>성과 해석</h3><p>가격 수익률 기준이며 현금배당·세금은 반영하지 않았습니다. 초과수익은 같은 기간 누적수익률의 차이, 추적오차는 일별 수익률 차이의 표준편차에 √252를 곱한 값입니다. 이미 관찰한 기간의 모의운용이며 향후 성과를 보장하지 않습니다.</p><p>자료　KRX 지수·ETF 구성종목(월초) · pykrx 수정 일봉(2026.09.14부터 KRX 일별 시가·종가) · KRX KOSPI 200 가격지수<br/>기간　{days[0][0]} ~ {end}</p></section></div>}
 </>
}

"use client"
import {useEffect,useState} from 'react'
import decision from './decision.json'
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
const strategies={blend:'혼합 · 모멘텀 + 저변동성',limited:'혼합 · ±2%p 제한',momentum:'모멘텀',stable:'저변동성'}
const dateLabel=(value:string)=>value.replaceAll('-','.')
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
 {j!==null&&<div className="tip" style={{left:Math.min(68,Math.max(0,x(j)/8-12))}}>{j===0?'시작 기준':dateLabel(dates[j])}{[a,b,c].map((v,i)=><span key={i}><br/>{labels[i]}　{gap?pp(v[j]):pct(v[j])}</span>)}</div>}</div>
}
function Table({head,rows,tall=false}:{head:string[],rows:React.ReactNode[][],tall?:boolean}){
 return <div className={tall?'scroll tall':'scroll'}><table><thead><tr>{head.map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{r.map((v,k)=><td key={k}>{v}</td>)}</tr>)}</tbody></table>{!rows.length&&<p>조건에 맞는 종목이 없습니다.</p>}</div>
}
function Robustness({id}:{id:Exclude<Mode,'base'>}){
 const periods=Object.entries(robust).sort(([a],[b])=>a.localeCompare(b)).map(([label,v])=>({
   label, before:v.full[id]-v.full.base, after:v.samsung[id]-v.samsung.base
 }))
 const [past,recent]=periods
 return <section><h2>삼성전자를 빼도 초과수익이 남았을까?</h2>
 <p><b>{past.before>0&&past.after<0&&recent.after>0&&recent.before>0
 ?'최근 구간에서는 초과수익이 남았지만, 이전 6년에는 복제 포트폴리오를 밑돌았습니다.'
 :'삼성전자 제외 후 '+past.label+'년은 '+pp(past.after)+', '+recent.label+'년은 '+pp(recent.after)+'였습니다.'}</b></p>
 <p>{strategies[id]} · 같은 종목으로 구성한 복제 포트폴리오 대비 누적 초과수익</p>
 <Table head={['기간','제외 전','제외 후']} rows={periods.map(r=>[r.label,pp(r.before),<b key={r.label} className={tone(r.after)}>{pp(r.after)}</b>])}/>
 <p>전략과 복제 포트폴리오 양쪽에서 삼성전자 보통주를 제외하고 나머지 종목의 비중을 100%로 맞췄습니다. 매월 점수 순위도 다시 계산해 삼성전자 한 종목의 손익만 뺀 결과와는 차이가 있습니다.</p>
 <details><summary>전략별 수익률</summary>
 <Table head={['기간','조건','전략','복제 포트폴리오']} rows={periods.flatMap(({label})=>{const v=robust[label as keyof typeof robust];return (['full','samsung'] as const).map(k=>[label,k==='full'?'전체 종목':'삼성전자 제외',pct(v[k][id]),pct(v[k].base)])})}/></details></section>
}
function ContributionBars({rows,strategy,replica}:{rows:{code:string,con:number}[],strategy:number[],replica:number[]}){
 const [selected,select]=useState(0)
 const [hover,preview]=useState<number|null>(null)
 const current=hover??selected
 const row=rows[current], idx=codes.indexOf(row.code)
 const scale=Math.max(1e-10,...rows.map(r=>Math.abs(r.con)))
 return <div className="contribBars">
  <p>KODEX 200 주식 비중대로 투자했을 때와 비교한 종목별 손익 차이입니다. 음수여도 해당 종목에서 이익이 났을 수 있습니다.</p>
  <div onPointerLeave={()=>preview(null)}>
   {rows.map((r,i)=><button type="button" className="effect" key={r.code} aria-pressed={i===selected} aria-controls="contrib-detail" data-current={i===current}
    onPointerEnter={e=>{if(e.pointerType==='mouse')preview(i)}} onClick={()=>{select(i);preview(null)}}
    onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))preview(i)}} onBlur={()=>preview(null)}>
    <span>{name(r.code)}</span><span className="barTrack"><i style={{width:Math.abs(r.con)/scale*100+'%',background:r.con<0?'#4c75c5':'#079780'}}/></span>
    <b className={tone(r.con)}>{pp(r.con)}</b>
   </button>)}
  </div>
  <div id="contrib-detail" aria-live="polite" aria-atomic="true">
   <strong>{name(row.code)} · 매매비용 차감 전</strong>
   <div className="contribNumbers">{[['전략 기여',strategy[idx]],['복제 기여',replica[idx]],['차이',row.con]].map(([label,v])=><span key={label}>{label}<b className={label==='차이'?tone(Number(v)):''}>{pp(Number(v))}</b></span>)}</div>
  </div>
  <small>종목을 누르면 상세 값이 바뀝니다. 차이는 반올림 전 값으로 계산합니다.</small>
 </div>
}

export default function App(){
 const [page,go]=useState(0),[id,choose]=useState<Exclude<Mode,'base'>>('blend'),[range,period]=useState(4),[month,when]=useState(calendar.length-1),[detail,load]=useState<IMonth[]|null>(null),[search,find]=useState(''),[info,explain]=useState(false),[loss,flip]=useState(false),[all,expand]=useState(false)
 const run=runs[id],days=run.days,end=days[days.length-1][0],limit=new Date(end)
 limit.setUTCMonth(limit.getUTCMonth()-[1,3,6,12,100][range])
 const start=days.findIndex(d=>d[0]>limit.toISOString().slice(0,10))
 const a=stats(days.map(d=>d[1]),start),b=stats(base.days.map(d=>d[1]),start),c=stats(view.index,start)
 const te=(x:number[],y:number[])=>sd(x.map((v,i)=>v-y[i]))*Math.sqrt(252)
 const [relative,toggle]=useState(false)
 const lens=decision.runs[id], industry=lens.ranges[range], exp=decision.experiment
 const sectors=decision.names.map((label,i)=>({label,values:industry.parts.map(r=>r[i]),risk:lens.sectorRisk[i],w:lens.current[i],base:lens.base[i]}))
 const costs=industry.fees
 const comparison=(key:Mode)=>{
   const v=stats(runs[key].days.map(d=>d[1]),start), tracking=te(v.ret,c.ret)
   const active=v.ret.map((r,i)=>r-c.ret[i])
   return [key==='base'?'복제 포트폴리오':strategies[key],pct(v.total),pp(v.total-c.total),pct(tracking),tracking?(sum(active)*252/active.length/tracking).toFixed(2):'—']
 }
 const dates=[days[start-1]?.[0]??calendar[0][1],...days.slice(start).map(x=>x[0])]
 useEffect(()=>{if((page===1||page===2||page===4)&&!detail)import('./index.months.json').then(m=>load(m.default as unknown as IMonth[]))},[page,detail])
 const trade=detail?.[month],tradeRows=trade?rows(trade,id):[],tradeRun=trade?.runs[id]
 const eligible=tradeRows.filter(r=>r[3]>0)
 const neutralCount=eligible.filter(r=>r[6]===null).length
 const ranked=eligible.sort((u,v)=>Math.abs(v[2]-v[3])-Math.abs(u[2]-u[3]))
 const [sortBy,sortTrades]=useState(0)
 const tradeKey=(r:Row)=>sortBy===0?r[2]:(r[2]-r[1])*(sortBy===1?1:-1)
 const sortedTrades=[...tradeRows].sort((u,v)=>tradeKey(v)-tradeKey(u))
 const biggest=[...sectors].sort((u,v)=>Math.abs(sum(v.values))-Math.abs(sum(u.values)))[0]
 const gross=sum(run.effects[range])-sum(base.effects[range])
 const [prior,last]=lens.fixed
 const ae=run.effects[range],be=base.effects[range]
 const top=lens.parts.indexOf(Math.max(...lens.parts))
 const ci=kodex.interval
 const positions=codes.map((code,i)=>({code,w:run.weights[i],gap:run.weights[i]-base.weights[i],con:ae[i]-be[i]}))
 const largestGap=positions.reduce((x,y)=>Math.abs(y.gap)>Math.abs(x.gap)?y:x)
 const holdings=positions.filter(r=>r.w>0).sort((u,v)=>v.w-u.w)
 const contrib=[...positions].sort((u,v)=>v.con-u.con),active=contrib.filter(r=>Math.abs(r.con)>5e-7)
 const rank=loss?[...contrib].reverse():contrib
 const n=Math.ceil(a.ret.length*.05)
 const feeGap=costs
 const metrics=[
 ['누적 수익률',pct(a.total),'KOSPI 200 '+pct(c.total),a.total],
 ['초과수익 · KOSPI 200',pp(a.total-c.total),'복제 포트폴리오 대비 '+pp(a.total-b.total),a.total-c.total],
 ['추적오차 · KOSPI 200',pct(te(a.ret,c.ret)),'복제 포트폴리오 '+pct(te(b.ret,c.ret)),0],
 ['최대 낙폭',pct(a.mdd),'KOSPI 200 '+pct(c.mdd),0]]
 function jump(p:number){go(p);find('');window.scrollTo(0,0)}
 const loading=<p>월별 종목 자료를 불러오는 중입니다.</p>
 function stock(code:string){return <span className="stock">{name(code)} <small>{code}</small></span>}
 const match=(r:Row)=>(name(r[0])+r[0]).toLowerCase().includes(search.trim().toLowerCase())
 const perf=[0,3,4].includes(page)
 const picks=<div className="switch">{periods.map((l,i)=><button key={l} aria-pressed={range===i} onClick={()=>period(i)}>{l}</button>)}</div>
 const legend=<div className="legend"><span>전략</span><span>복제 포트폴리오</span><span className="indexKey">KOSPI 200</span></div>
 const year=Object.entries(kodex.annual)
 const diagId=id==='limited'?'blend':id
 return <><header><div className="nav"><div className="brand"><i/><i/><i/>KOSPI 200 인핸스드 모의운용</div><nav>{tabs.map((t,i)=><button key={t} aria-pressed={i===page} onClick={()=>jump(i)}>{t}</button>)}</nav><span className="badge">모의운용</span></div></header>
 <main><div className="heading"><div><div className="eyebrow">모멘텀·저변동성 팩터　·　2022.01 ~ 2026.12　·　월간 리밸런싱</div><h1>KOSPI 200 인핸스드 전략</h1></div>
 <div className="controls"><select aria-label="전략 선택" value={id} onChange={e=>choose(e.target.value as Exclude<Mode,'base'>)}>{Object.entries(strategies).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select><button className="outline" onClick={()=>explain(true)}>산출 기준 ↗</button></div></div>
 {page===0&&<div className="introLine">
 <span>KODEX 200의 편입 종목을 바탕으로 {id==='stable'?'주가 변동성이 낮은 종목':id==='momentum'?'주가 상승세가 강한 종목':'주가 상승세가 강하거나 변동성이 낮은 종목'}에 더 높은 점수를 주고 매월 투자 비중을 조정했습니다.</span>
 <button className="more" onClick={()=>jump(3)}>성과분석 →</button>
 </div>}
 {page===0&&<p>지수보다 얼마나 더 벌었는지(<b>초과수익</b>), 지수와의 일별 수익률 차이가 얼마나 흔들렸는지(<b>추적오차</b>)를 비교했습니다.</p>}
 {page===5?<>
  {id==='limited'&&<p>비중 제한형의 신호 검증과 거래비용 실험에는 비중 제한을 적용하지 않은 혼합 전략을 사용합니다.</p>}
  <Diagnostics id={diagId} current={true} total={kodex.rows[diagId].total} lead={<><Enhanced/><Robustness id={id}/></>}/></>
 :<div className="bar"><span>{perf?dateLabel(dates[1])+'  –  '+dateLabel(end)+'　·　'+a.ret.length+'거래일':'신호일 '+dateLabel(calendar[month][0])+'　→　체결일 '+dateLabel(calendar[month][1])}</span>{perf?picks:<select aria-label="리밸런싱 월" value={month} onChange={e=>when(+e.target.value)}>{calendar.map((m,i)=><option key={i} value={i}>{dateLabel(m[1].slice(0,7))} 리밸런싱</option>).reverse()}</select>}</div>}
 {perf&&<div className="metrics">{metrics.map(([l,v,d,t])=><div key={l as string}><span>{l}</span><strong className={tone(Number(t))}>{v}</strong><small>{d}</small></div>)}</div>}
 {page===0&&id==='blend'&&range===4&&<p>모멘텀에 저변동성을 더하자 추적오차는 {comparison('momentum')[3]}에서 <b>{pct(te(a.ret,c.ret))}</b>로, 누적수익률은 {comparison('momentum')[1]}에서 <b>{pct(a.total)}</b>로 낮아졌습니다.</p>}
 {page===3&&<section className="wide"><div className="row"><h2>KOSPI 200 대비 누적 초과수익</h2>{legend}</div>
 <Plot gap a={a.curve.map((v,i)=>v-c.curve[i])} b={b.curve.map((v,i)=>v-c.curve[i])} c={c.curve.map(()=>0)} dates={dates} labels={['전략','복제 포트폴리오','KOSPI 200']}/>
 <div className="note">각 시점까지의 누적 수익률에서 같은 기간 KOSPI 200 누적 수익률을 뺀 값입니다. 0선이 지수이며, 복제 포트폴리오 선과 전략 선의 간격이 팩터 조정 효과입니다. 전략·복제 포트폴리오는 매수·매도 각각 0.1% 비용 반영, 모두 배당 제외.</div></section>}
 {perf&&page!==3&&<div className="grid"><section><div className="row">{page===4?<h2>고점 대비 낙폭</h2>:<div className="switch">{['누적 수익률','지수 대비'].map((v,i)=><button key={v} aria-pressed={relative===!!i} onClick={()=>toggle(!!i)}>{v}</button>)}</div>}{legend}</div>
 {page===0&&relative? <Plot gap a={a.curve.map((v,i)=>v-c.curve[i])} b={b.curve.map((v,i)=>v-c.curve[i])} c={c.curve.map(()=>0)} dates={dates} labels={['전략','복제 포트폴리오','KOSPI 200']}/>: <Plot a={page===4?a.dd:a.curve} b={page===4?b.dd:b.curve} c={page===4?c.dd:c.curve} dates={dates} labels={['전략','복제 포트폴리오','KOSPI 200']}/>}
 <div className="note">전략·복제 포트폴리오는 매수·매도 각각 0.1% 비용 반영 · KOSPI 200은 비용 없는 가격지수 · 모두 배당 제외. 복제 포트폴리오는 KODEX 200의 월초 주식 비중을 그대로 적용합니다.</div></section>
 <section><div className="row"><h2>{page===4?'과거 위험 · '+periods[range]:'종목별 초과수익 기여'}</h2>{page!==4&&<div className="switch">{['상위','하위'].map((v,i)=><button key={v} aria-pressed={loss===!!i} onClick={()=>flip(!!i)}>{v}</button>)}</div>}</div>
 {page===4?<><div className="riskPast"><Table head={['지표','전략','KOSPI 200']} rows={[['실현 추적오차 · 지수 대비',pct(te(a.ret,c.ret)),'—'],['연 변동성',pct(a.vol),pct(c.vol)],['최대 낙폭',pct(a.mdd),pct(c.mdd)],['1일 VaR 95%',...[a,c].map(s=>pct(-tail(s.ret,n)[n-1]))],['CVaR 95%',...[a,c].map(s=>pct(-sum(tail(s.ret,n))/n))]]}/></div><p>VaR와 CVaR는 선택 구간의 일별 손실 기준입니다. CVaR는 손실이 가장 큰 {n}일의 평균입니다.</p></>
 :<ContributionBars key={[id,range,loss].join('-')} rows={rank.slice(0,5)} strategy={ae} replica={be}/>}
 </section></div>}
 {page===0&&<section><div className="row"><h2>보유 비중 상위 5종목 <small>{dateLabel(end)} 종가 기준</small></h2><button className="more" onClick={()=>jump(2)}>리밸런싱 보기 →</button></div><Table head={['종목','전략 비중','복제 비중','비중 차이','누적 초과수익 기여 · '+periods[range]]} rows={holdings.slice(0,5).map(r=>[stock(r.code),pct(r.w),pct(r.w-r.gap),pp(r.gap),<b key="b" className={tone(r.con)}>{pp(r.con)}</b>])}/></section>}
 {page===1&&<section><h2>투자 비중은 어떻게 정할까?</h2>
 <p>종목 수와 관계없이 <b>50점은 기준 비중의 1배</b>입니다. 점수가 높을수록 더 많이, 낮을수록 더 적게 담도록 배수를 정합니다.</p>
 <div className="scoreScale" aria-label="최종 점수에 따른 조정 배수">{[0,25,50,75,100].map(v=><div key={v}><span>{v}점</span><b>{0.5+v/100}배</b></div>)}</div>
 <dl className="rules">
 <dt>기준 비중</dt><dd>매월 첫 거래일 KODEX 200에서 현금을 제외하고 주식 비중의 합을 100%로 맞춥니다.</dd>
 {id!=='stable'&&<><dt>모멘텀</dt><dd>최근 6개월 중 직전 1개월을 제외한 수익률이 높을수록 높은 순위</dd></>}
 {id!=='momentum'&&<><dt>저변동성</dt><dd>최근 3개월 동안 일별 수익률의 변동성이 낮을수록 높은 순위</dd></>}
 <dt>점수 산정</dt><dd>1위 100점부터 최하위 0점까지 순위마다 같은 간격으로 점수를 매깁니다. {id==='momentum'?'모멘텀 점수만 사용합니다.':id==='stable'?'저변동성 점수만 사용합니다.':'모멘텀과 저변동성 점수를 절반씩 반영합니다.'}</dd>
 <dt>자료 부족</dt><dd>신규 상장 등으로 최근 6개월의 종가가 부족하면 순위에서 빼고 50점을 줍니다. 자료가 없다는 이유로 비중을 늘리거나 줄이지 않기 위해서입니다.</dd>
 <dt>최종 비중</dt><dd>기준 비중에 배수를 곱한 뒤 전체 합계를 100%로 맞춥니다. 이때 50점 종목의 비중도 조금 달라질 수 있습니다.{id==='limited'?' 기준 비중과의 차이가 2%p를 넘는 종목이 있으면 모든 차이를 같은 비율로 줄입니다.':''}</dd>
 <dt>매매</dt><dd>월 첫 거래일 종가로 점수 산출 → 다음 거래일 시가 체결 · 매수·매도 각각 0.1%</dd></dl>
 <details className="scoreExample"><summary>5개 종목으로 보는 계산 예시와 공식</summary>
 <p>5개 종목의 1~5위 점수는 차례로 100점, 75점, 50점, 25점, 0점입니다. 동점이면 평균 순위를 적용합니다.</p>
 <p>{id==='momentum'||id==='stable'?'2위 종목은 75점으로, 기준 비중 4%에 1.25배를 곱해 5%가 됩니다.':'모멘텀 2위(75점), 저변동성 3위(50점)라면 평균 62.5점입니다. 기준 비중 4%에 1.125배를 곱해 4.5%가 됩니다.'} 전체 합계를 100%로 맞추기 전의 예시입니다.</p>
 <p>순위 점수 = (평가 종목 수 − 순위) ÷ (평가 종목 수 − 1) × 100<br/>조정 배수 = 0.5 + 최종 점수 ÷ 100</p>
 <p>1·3·6개월은 각각 21·63·126거래일로 계산합니다. 모든 전략에서 기준일을 포함한 127개 종가가 있는 종목끼리 순위를 매깁니다.</p></details>
 <div className="row"><h2>종목별 점수와 비중 조정 <small>순위 산정 {eligible.length-neutralCount}종목 · 자료 부족 {neutralCount}종목</small></h2><input placeholder="종목명 또는 코드" aria-label="종목 검색" value={search} onChange={e=>find(e.target.value)}/></div>
 <p>최종 비중은 모의 체결 후 비중입니다. 비중 차이는 최종 비중에서 KODEX 200 비중을 뺀 값입니다.</p>
 {trade?<Table head={['종목','KODEX 200 비중','모멘텀','변동성',id==='blend'||id==='limited'?'종합 점수':'점수','조정 배수','최종 비중','비중 차이']} tall rows={ranked.filter(match).map(r=>[
   stock(r[0]),pct(r[3]),r[4]===null?'—':pct(r[4]),r[5]===null?'—':pct(r[5]),
   r[6]===null?'50 (자료 부족)':(100*r[6]).toFixed(1),Number((.5+(r[6]??.5)).toFixed(3))+'배',
   pct(r[2]),<b key="g" className={tone(r[2]-r[3])}>{pp(r[2]-r[3])}</b>
 ])}/>:loading}</section>}
 {page===2&&<section><div className="row"><h2>월별 리밸런싱 내역</h2><input placeholder="종목명 또는 코드" aria-label="종목 검색" value={search} onChange={e=>find(e.target.value)}/></div>{trade&&tradeRun?<><p>매수·매도 합계 {pct(tradeRun.turnover)}　·　매매비용 {pct(tradeRun.cost)}　·　시가 기준 자산 대비</p><div className="switch">{['보유 비중순','매수 확대순','매도 축소순'].map((label,i)=><button key={label} aria-pressed={sortBy===i} onClick={()=>sortTrades(i)}>{label}</button>)}</div>
 <p>매매 증감은 매매 전후의 비중 변화입니다. KODEX 대비 차이는 매매 후 비중에서 월초 KODEX 200 주식 비중을 뺀 값입니다. 두 값 모두 반올림 전에 계산합니다.</p>
 <Table head={['종목','매매 전 비중','매매 후 비중','매매 증감','KODEX 200 비중','KODEX 대비 차이']} tall rows={sortedTrades.filter(match).map(r=>{
   const event=r[7]?'매매 보류':r[1]===0&&r[2]>0?'편입':r[1]>0&&r[2]===0?'편출':null
   return [<span key="security">{stock(r[0])}{event&&<span className="tradeEvent">{event}</span>}</span>,
    pct(r[1]),pct(r[2]),<b key="trade" className={tone(r[2]-r[1])}>{pp(r[2]-r[1])}</b>,pct(r[3]),pp(r[2]-r[3])]
 })}/></>:loading}</section>}
 {page===3&&<section><h2>초과수익 분해 <small>{periods[range]} · {strategies[id]}</small></h2>
 <div className="enhMath">{[['지수 복제 과정에서 발생한 차이',pp(b.total-c.total),'복제 포트폴리오 − KOSPI 200'],['종목 비중 조정 효과',pp(a.total-b.total),'전략 − 복제 포트폴리오 · 비용 반영'],['최종 초과수익',pp(a.total-c.total),'전략 − KOSPI 200']].map(([l,v,s])=><div key={l}><small>{l}</small><b>{v}</b><small>{s}</small></div>)}</div>
 <p>지수 복제 차이와 비중 조정 효과를 더하면 최종 초과수익이 됩니다. 표시값은 각각 반올림했습니다.</p><h3>비중 조정 효과는 어디서 나왔나?</h3>
 <p>{id==='blend'&&range===4?<>비용 차감 전 초과수익 기여의 약 <b>{Math.round(100*sum(biggest.values)/gross)}%</b>가 {biggest.label} 업종에서 나왔습니다.</>:<>손익 차이가 가장 큰 업종은 {biggest.label}입니다.</>} 복제 포트폴리오 대비 기여도는 <b>{pp(sum(biggest.values))}</b>입니다. 개별 종목의 비중을 조정하는 과정에서 업종 비중도 함께 달라졌습니다.</p>
 <details><summary>업종별 기여도 · 복제 포트폴리오 대비</summary> <p>업종 배분 {pp(sum(industry.parts[0]))} · 업종 내 종목 선택 {pp(sum(industry.parts[1]))} · 상호작용 {pp(sum(industry.parts[2]))} · 누적 손익에 따른 투자금 차이 {pp(sum(industry.parts[3]))} · 매매비용 차이 {pp(costs)}</p><p>배분과 선택 효과는 업종 분류에 따라 달라집니다.</p>
 <Table head={['업종','합계','배분','종목 선택','상호작용','투자금 차이']} rows={sectors.filter(s=>s.values.some(v=>v!==0)).sort((u,v)=>sum(v.values)-sum(u.values)).map(s=>[s.label,pp(sum(s.values)),...s.values.map(pp)])}/>
 <p>월초 KRX 업종을 적용하고 누락 시 직전 분류를 사용했습니다. 투자금 차이는 이전 손익과 매매비용으로 두 포트폴리오의 투자금이 달라져 발생한 손익입니다. 업종별 합계는 해당 업종 종목의 비용 차감 전 손익 차이와 같습니다.</p></details>
 <h3>전략별 결과 · {periods[range]}</h3>
 <Table head={['전략','누적수익률','지수 대비','추적오차','정보비율']} rows={[['KOSPI 200',pct(c.total),'—','—','—'],...(['base','blend','limited','momentum','stable'] as Mode[]).map(comparison)]}/>
 <p>정보비율은 일평균 초과수익을 연환산해 추적오차로 나눈 값입니다. 짧은 구간에서는 추정치가 크게 달라질 수 있습니다.</p>




 <details><summary>연도별 지수 대비 · 비용 민감도 · 신뢰구간</summary><p>혼합 전략 · 전체 기간 고정</p>
 <Table head={['연도','혼합','복제 포트폴리오','KOSPI 200','혼합 − 지수']} rows={year.map(([y,r])=>[y,pct(r.blend),pct(r.base),pct(r.index),pp(r.blend-r.index)])}/>
 <p>매매비용을 바꾸면 전체 기간 지수 대비 차이는 {Object.entries(kodex.costs).map(([bp,v])=>bp+'bp '+pp(v)).join(', ')}입니다.</p>
 <p>혼합 전략의 월평균 초과수익 95% 신뢰구간은 {pp(ci[0])} ~ {pp(ci[1])}입니다. 0을 포함해 지속적인 우위는 확인되지 않았습니다. 2026년 12월을 제외한 59개월을 3개월씩 묶어 5,000회 재표집했습니다.</p></details></section>}
 {page===3&&<section><h2>종목별 초과수익 기여도 <small>{!all&&active.length>10?'상위 5 · 하위 5':''}</small></h2><p>비용 차감 전 합계 {pp(sum(ae)-sum(be))} · 매매비용 차이 {pp(feeGap)} 포함 시 복제 포트폴리오 대비 {pp(a.total-b.total)}</p>
 <Table head={['종목','전략 기여','복제 포트폴리오 기여','초과수익 기여']} rows={(all||active.length<=10?active:[...active.slice(0,5),...active.slice(-5)]).map(r=>{const i=codes.indexOf(r.code);return [stock(r.code),pp(ae[i]),pp(be[i]),<b key={r.code} className={tone(r.con)}>{pp(r.con)}</b>]})}/>{active.length>10&&<button className="more" onClick={()=>expand(!all)}>{all?'상·하위 5개씩만 보기':'전체 '+active.length+'종목 보기'}</button>}</section>}
 {page===4&&<section><h2>현재 포트폴리오의 예상 추적오차 <small>{dateLabel(decision.asof)} 기준 고정 · 복제 포트폴리오 대비</small></h2>
 <div className="enhMath">
  <div><small>최근 6개월 실현 추적오차</small><b>{pct(lens.windows[1].realized)}</b><small>당시 보유 비중과 매매비용 반영</small></div>
  <div><small>현재 비중의 예상 추적오차</small><b>{pct(lens.te)}</b><small>현재 비중을 같은 기간에 적용</small></div>
  <div><small>최대 위험 기여 종목</small><b>{name(codes[top])} {Math.round(lens.parts[top]/lens.te*100)}%</b><small>예상 추적오차 중 {pp(lens.parts[top])} 기여</small></div>
 </div>
 <p>{Number(last.date.slice(5,7))}월 리밸런싱에서 {name(codes[top])} 비중을 복제 포트폴리오보다 {pct(Math.abs(last.topGap),'%p')} {last.topGap<0?'낮게':'높게'} 조정했습니다. 직전 매매 후보다 비중 차이가 {Math.abs(last.topGap)>Math.abs(prior.topGap)?'커졌고':'줄었고'}, 예상 추적오차는 {pct(prior.te)}에서 {pct(last.te)}로 {last.te>prior.te?'높아졌습니다.':'낮아졌습니다.'}</p>
 <h3>리밸런싱 전후 위험 비교</h3>
 <p>비중은 {name(codes[top])} 한 종목, 예상 추적오차는 포트폴리오 전체 기준입니다.</p>
 {detail?<Table head={['비중 기준일','전략 비중','복제 비중','비중 차이','예상 추적오차']} rows={[...[prior,last].map(v=>{
  const snapshot=detail.find(m=>m.date===v.date)
  const k=snapshot?.ids.indexOf(top)??-1
  return [dateLabel(v.date)+' 매매 후',snapshot&&k>=0?pct(snapshot.runs[id].after[k]):'—',snapshot&&k>=0?pct(snapshot.runs.base.after[k]):'—',pp(v.topGap),pct(v.te)]
 }),[dateLabel(decision.asof)+' 종가',pct(run.weights[top]),pct(base.weights[top]),pp(positions[top].gap),pct(lens.te)]]}/>:<p>매매 내역을 불러오는 중입니다.</p>}
 <p>세 시점의 비중에 {dateLabel(decision.asof)}까지 최근 6개월(126거래일)의 동일한 수익률 자료를 적용한 사후 비교입니다. 추적오차는 복제 포트폴리오 대비 연환산 값이며 상단 기간 선택과 무관합니다.</p>
 <details><summary>추정 기간에 따른 차이</summary>
 <Table head={['거래일','실현 추적오차','현재 비중 추정','이력 부족 비중 차이']} rows={lens.windows.map(v=>[v.days,pct(v.realized),pct(v.forecast),(v.omitted*100).toFixed(3)+'%p'])}/>
 <p>실현치는 과거 매매와 비용을 포함합니다. 추정치는 현재의 종목별 비중 차이와 과거 공분산을 사용하므로 최근 변동성에 민감합니다. 가격 이력이 부족한 종목은 추정에서 제외했습니다.</p></details>
 <Table head={['위험 기여 상위 업종','위험 기여','비중 차이','전략','복제 비중']} rows={sectors.filter(s=>s.risk>0).sort((u,v)=>v.risk-u.risk).slice(0,5).map(s=>[s.label,pp(s.risk),pp(s.w-s.base),pct(s.w),pct(s.base)])}/>
 <details><summary>종목별 위험 기여 상위 10개</summary><Table head={['종목','위험 기여']} rows={lens.parts.map((v,i)=>({v,i})).sort((a,b)=>b.v-a.v).slice(0,10).map(s=>[name(codes[s.i]),pp(s.v)])}/>
 <p>공분산을 반영한 기여도는 음수일 수도 있습니다. 가격 이력 부족으로 제외한 비중 차이 절댓값의 합은 {(lens.missing*100).toFixed(3)}%p입니다.</p></details>
 <details><summary>혼합 전략의 비중 조정을 제한하면? · 전체 기간 고정</summary>
 <p>1.5%는 별도 실험에서만 설정한 목표입니다. {id==='blend'&&lens.te>.015?'현재 혼합 전략에 같은 목표를 적용하면 비중 차이를 줄여야 합니다.':''}</p> <p>매월 목표 비중을 정할 때 복제 포트폴리오 대비 종목 ±2%p, 업종 ±3%p, 예상 추적오차 1.5% 이내가 되도록 비중 차이를 같은 비율로 줄였습니다. 가정한 제약이 적용된 달은 {exp.months}개월 중 {exp.bound}개월입니다.</p><p>축소 전 기준을 넘긴 달은 종목 {exp.triggers[1]}개월, 업종 {exp.triggers[2]}개월, 예상 추적오차 {exp.triggers[0]}개월입니다. 한 달에 여러 조건이 겹칠 수 있습니다.</p>
 <Table head={['혼합 전략','누적수익률','지수 대비 실현 추적오차']} rows={[[ '기존',pct(kodex.rows.blend.total),pct(kodex.rows.blend.te)],['종목 ±2%p 제한',pct(kodex.rows.limited.total),pct(kodex.rows.limited.te)],['세 제약 적용',pct(exp.total),pct(exp.te)]]}/></details></section>}
  {page===4&&<section><h2>보유 집중도 <small>{dateLabel(end)} 종가 기준</small></h2><p>상위 5종목 비중 {pct(sum(holdings.slice(0,5).map(x=>x.w)))}　·　전체 {holdings.length}종목　·　복제 포트폴리오와 비중 차이가 가장 큰 종목 {name(largestGap.code)} {pp(largestGap.gap)}</p><details><summary>보유 상위 10종목</summary><Table head={['종목','비중','복제 포트폴리오 비중','비중 차이']} rows={holdings.slice(0,10).map(r=>[stock(r.code),pct(r.w),pct(r.w-r.gap),pp(r.gap)])}/></details></section>}
 <footer>KOSPI 200 인핸스드 모의운용　·　과거 시뮬레이션이며 실제 운용 실적이 아닙니다.</footer>
 </main>
 {info&&<div className="cover" onClick={()=>explain(false)}><section role="dialog" aria-modal="true" aria-label="산출 기준" onClick={e=>e.stopPropagation()}><div className="row"><h2>산출 기준</h2><button className="outline" onClick={()=>explain(false)}>닫기 ×</button></div>
 <h3>복제 포트폴리오와 기준 지수</h3><p>월 첫 거래일 KODEX 200의 주식 편입 비중(원화예금·현금 제외)을 정규화해 기준 비중으로 씁니다. 공식 지수의 유동비율을 직접 확보하지 못해 ETF 비중으로 근사했습니다. 성과 기준은 KOSPI 200 가격지수(비용 없음)입니다.</p>
 <h3>팩터와 체결</h3><p>모멘텀은 126거래일 전부터 21거래일 전까지의 수익률, 저변동성은 최근 63거래일 일별 변동성의 연율 환산값입니다. 월 첫 거래일 종가까지 관찰하고 다음 거래일 시가에 매매합니다. 매수·매도 각각 10bp 비용, 소수점 매매를 가정합니다. 시가가 없거나 거래량이 0인 종목은 보유분을 유지합니다.</p>
 <h3>성과 해석</h3><p>종목별 기여도는 선택 기간의 매매·평가손익을 기간 초 자산으로 나눈 값입니다. 전략과 복제 포트폴리오의 종목별 기여도 차이를 합산한 뒤 매매비용 차이를 반영합니다. 표시값은 개별 반올림합니다.</p><p>가격 수익률 기준이며 현금배당·세금은 반영하지 않았습니다. 초과수익은 같은 기간 누적수익률의 차이, 추적오차는 일별 수익률 차이의 표준편차에 √252를 곱한 값입니다. 이미 관찰한 기간의 모의운용이며 향후 성과를 보장하지 않습니다.</p><p>자료　KRX 지수·ETF 구성종목(월초) · pykrx 수정 일봉(2026.09.14부터 KRX 일별 시가·종가) · KRX KOSPI 200 가격지수<br/>기간　{dateLabel(days[0][0])} ~ {dateLabel(end)}</p><p>과거 재현(2016~2021년)　KRX 월초 KODEX 200 구성종목, 편입 주식 수정 시가·종가와 거래량, KOSPI 200 가격지수(pykrx 조회)</p></section></div>}
 </>
}

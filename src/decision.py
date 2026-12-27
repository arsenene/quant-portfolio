"""Arithmetic sector attribution, prospective tracking risk and a constrained tilt experiment."""
import json
import numpy as np
import pandas as pd
from index_validation import IndexStudy, default_inputs
from audit_prices import ROOT, RAW
from index_view import RANGES

APP = ROOT/'frontend/app'
MODES = {'base':None,'blend':.5,'limited':.5,'momentum':1.,'stable':0.}


def groups(study):
    previous = {}
    labels = []
    for x in study.months:
        day = study.calendar[x['signal']].strftime('%Y-%m-%d')
        frame = pd.read_parquet(RAW/'sectors'/f'{day}.parquet')
        previous.update(frame.업종명.dropna().to_dict())
        labels.append([previous.get(c,'미분류') for c in study.codes])
    names = sorted(set(sum(labels,[])))
    return names, np.array([[names.index(c) for c in row] for row in labels])


def exposure(study, k, mix, limit):
    x = study.months[k]
    w = np.zeros(len(study.codes))
    w[x['ids']] = study.weights(k,mix,limit=limit)
    return w


def model(closes, gap):
    # Euler contributions to tracking volatility relative to the equity basket.
    usable = (closes>0).all(axis=0)
    prices = closes[:,usable]
    ret = prices[1:]/prices[:-1]-1
    active = (ret*gap[usable]).sum(axis=1)
    stdev = active.std(ddof=1)
    parts = np.zeros(len(gap))
    if stdev>1e-14:
        parts[usable] = gap[usable]*((ret*(active-active.mean())[:,None]).sum(axis=0)/(len(active)-1))*np.sqrt(252)/stdev
    assert abs(parts.sum()-stdev*np.sqrt(252))<1e-10
    return float(parts.sum()),parts,float(np.abs(gap[~usable]).sum())


class Scaled(IndexStudy):
    def weights(self,k,mix,m=126,v=63,limit=False):
        w=super().weights(k,mix,m,v,limit)
        x=self.months[k]
        tilt=w-x['base']
        s=x['signal']
        risk,_,_=model(self.cl[s-126:s+1,x['ids']],tilt)
        sector=np.bincount(self.sectors[k,x['ids']],weights=tilt)
        # Maximize exposure to the given tilt on a single line, not over all portfolios.
        scale=min(1.,.015/max(risk,1e-10),.02/max(abs(tilt).max(),1e-10),.03/max(abs(sector).max(),1e-10))
        self.scales.append(scale)
        self.triggers.append([bool(risk>.015), bool(abs(tilt).max()>.02), bool(abs(sector).max()>.03)])
        assert scale*risk<=.01500001 and abs(scale*sector).max()<=.03000001 and abs(scale*tilt).max()<=.02000001
        return x['base']+scale*tilt


def path(st,labels,size,mode):
    shares=np.zeros(len(st.codes))
    out=[]
    for k,x in enumerate(st.months):
        s,e=x['signal'],x['entry']
        ends=x['last']
        target=exposure(st,k,MODES[mode],mode=='limited')
        frozen=(st.op[e]<=0)|(st.vol[e]<=0)
        actual=np.where(frozen,st.cl[s],st.op[e])
        held=shares*actual
        initial=held.sum() if k else 1.
        available=initial-held[frozen].sum()
        target[frozen]=0
        target/=target.sum()
        fee=0.
        for _ in range(12):
            after=target*(available-fee)
            after[frozen]=held[frozen]
            fee=.001*np.abs(after-held).sum()
        def group(values):
            return np.bincount(labels[k],weights=values,minlength=size)
        if k:
            out.append((e,group(shares*st.cl[s]),group(held),0.,held-shares*st.cl[s]))
        shares=np.divide(after,actual,out=np.zeros_like(after),where=after>0)
        previous=after
        for day in range(e,ends+1):
            last=shares*st.cl[day]
            out.append((day,group(previous),group(last),fee if day==e else 0.,last-previous))
            previous=last
    return out


def attribute(strategy,base,first):
    # Each leg includes an optional fee followed by a buy-and-hold segment.
    # Each book starts at unit wealth. Account for unequal invested capital separately.
    pairs=[(a,b) for a,b in zip(strategy,base) if a[0]>=first]
    initial=pairs[0][0][1].sum()+pairs[0][0][3]
    baseline=pairs[0][1][1].sum()+pairs[0][1][3]
    parts=np.zeros((4,len(pairs[0][0][1])))
    fees=0.
    stock = np.zeros((2,len(strategy[0][4])))
    for (_,w,z,f,dw),(_,b,c,h,db) in pairs:
        p,q=w.sum(),b.sum()
        a=w/p
        d=b/q
        ra=np.divide(z,w,out=np.ones_like(z),where=w>0)-1
        rb=np.divide(c,b,out=np.ones_like(c),where=b>0)-1
        ra=np.where(w>0,ra,rb)
        rb=np.where(b>0,rb,ra)
        diff=a-d
        # BHB allocation, selection, interaction, then the P&L on the
        # difference in invested capital (including past and current fees).
        scale, ref = p/initial, q/baseline
        changes=np.array([scale*diff*rb, scale*d*(ra-rb),
                          scale*diff*(ra-rb), (scale-ref)*d*rb])
        assert np.max(abs(changes.sum(axis=0)-(z-w)/initial+(c-b)/baseline))<1e-10
        parts+=changes
        stock += np.array([dw/initial, db/baseline])
        fees += h/baseline-f/initial
    expected=pairs[-1][0][2].sum()/initial-pairs[-1][1][2].sum()/baseline
    assert abs(parts.sum()+fees-expected)<1e-9
    assert abs(stock[0].sum()-stock[1].sum()+fees-expected)<1e-9
    return parts,fees,expected,stock


def build():
    inputs=default_inputs()
    st=IndexStudy(inputs)
    names,labels=groups(st)
    view=json.loads((APP/'index.view.json').read_text(encoding='utf8'))
    ids=[st.codes.index(c) for c in view['codes']]
    snapshots=json.loads((APP/'index.months.json').read_text(encoding='utf8'))[-2:]
    base=path(st,labels,len(names),'base')
    output={}
    for mode,mix in MODES.items():
        if mode=='base':continue
        positions=path(st,labels,len(names),mode)
        stats=[]
        for r,months in enumerate(RANGES):
            limit=st.days[-1]-pd.DateOffset(months=months)
            first=st.calendar.get_loc(st.days[st.days>limit][0])
            parts,fees,gap,stock=attribute(positions,base,first)
            def total(m):
                nav=view['runs'][m]['days']
                return nav[-1][1]/(nav[first-st.months[0]['entry']-1][1] if first>st.months[0]['entry'] else 1)
            assert abs(gap-(total(mode)-total('base')))<1e-8
            for side,key in enumerate((mode,'base')):
                np.testing.assert_allclose(stock[side,ids],view['runs'][key]['effects'][r],atol=1e-8,rtol=0)
            assert abs(fees-(view['runs']['base']['fees'][r]-view['runs'][mode]['fees'][r]))<1e-8
            stats.append(dict(parts=parts.round(10).tolist(),fees=fees))
        w,b=[np.array(view['runs'][m]['weights']) for m in [mode,'base']]
        risk,parts,missing=model(st.cl[-127:,ids],w-b)
        windows=[]
        for n in (63,126,252):
            forecast,_,omitted=model(st.cl[-n-1:,ids],w-b)
            def returns(key):
                values=np.array(view['runs'][key]['days'][-n-1:])[:,1].astype(float)
                return values[1:]/values[:-1]-1
            realized=(returns(mode)-returns('base')).std(ddof=1)*np.sqrt(252)
            windows.append(dict(days=n,forecast=forecast,realized=realized,omitted=omitted))
        sector=labels[-1,ids]
        grouped=lambda x:np.bincount(sector,weights=x,minlength=len(names)).tolist()
        # Revalue both post-trade portfolios with identical end-date history.
        fixed=[]
        for snap in snapshots:
            gap=np.zeros(len(ids))
            gap[snap['ids']]=np.subtract(snap['runs'][mode]['after'],snap['runs']['base']['after'])
            estimate,_,missing_weight=model(st.cl[-127:,ids],gap)
            fixed.append(dict(date=snap['date'],te=estimate,omitted=missing_weight,
                              topGap=gap[int(np.argmax(parts))]))
        output[mode]=dict(fixed=fixed,windows=windows,ranges=stats,te=risk,missing=missing,parts=parts.round(10).tolist(),
                          sectorRisk=grouped(parts),current=grouped(w),base=grouped(b))
        print(mode,risk,missing, np.sum(stats[-1]['parts'],axis=1),stats[-1]['fees'])
    sim=Scaled(inputs)
    sim.sectors=labels
    sim.scales=[]
    sim.triggers=[]
    nav=sim.simulate(.5)
    ref=sim.ref()
    daily=lambda v:np.diff(np.r_[1.,v])/np.r_[1.,v[:-1]]
    experiment=dict(total=nav[-1]-1,te=(daily(nav)-daily(ref)).std(ddof=1)*np.sqrt(252),
                    triggers=np.sum(sim.triggers,axis=0).tolist(),bound=sum(int(s<1-1e-10) for s in sim.scales),months=len(sim.scales))
    print(experiment)
    result=dict(names=names,runs=output,experiment=experiment,asof=str(st.days[-1].date()))
    (APP/'decision.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')


if __name__=='__main__':
    build()

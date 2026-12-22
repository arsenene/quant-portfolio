"""Build a local alternative snapshot. Never edit the original inputs or publication."""
from pathlib import Path
import pandas as pd
import numpy as np
import shutil,json
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/raw'
SRC=RAW/'krx_20261221'
CACHE=RAW/'audit26'
WORK=ROOT/'qa/rebased'
DEST=WORK/'data/raw/krx_20261221'
CUT=pd.Timestamp('2026-09-14')

def get_krx():
    days=pd.read_csv(SRC/'index_1028.csv',index_col=0,parse_dates=True).loc['2026-09-10':].index
    assert len(days)==69
    frames={}
    for day in days:
        df=pd.read_parquet(CACHE/f'{day:%Y%m%d}.parquet')
        assert df.index.is_unique and len(df)>180
        df=df[['시가','종가','등락률','거래량']].astype(float)
        df.columns=['open','close','rate','volume']
        raw=pd.read_csv(RAW/f'replication/check_{day:%Y%m%d}.csv',dtype=str).set_index('ISU_SRT_CD')
        common=raw.index.intersection(df.index)
        close=raw.loc[common,'TDD_CLSPRC'].str.replace(',','').astype(float)
        delta=raw.loc[common,'STR_CMP_PRC'].str.replace(',','').astype(float)
        assert (close==df.loc[common,'close']).all()
        df['reference']=close-delta
        frames[day]=df
    return pd.concat(frames,names=['date','code']).swaplevel().sort_index()

def correct(c,old,df):
    s=old.copy().astype(float)
    d=df.loc[c].copy()
    d=d.loc[d.index.intersection(old.index)]
    if len(d)<2:return s,[],[]
    prior=d.close.shift()
    ref=d.reference.fillna(prior)
    diff=(d.close/prior-1)*100-d.rate
    guess=d.reference.isna() & (diff.abs()>.006)
    ref.loc[guess]=d.close[guess]/(1+d.rate[guess]/100)
    anomalies=(ref-prior).abs()>.001
    events=[(c,str(i.date()),prior[i],ref[i],bool(guess[i])) for i in d.index[anomalies]]
    ratio=(old.close.pct_change(fill_method=None).reindex(d.index)-d.rate/100).abs()*100
    audit=[(c,str(i.date()),float(v)) for i,v in ratio.dropna().items()]
    patch=d.index[d.index>=CUT]
    if len(patch)==0:return s,audit,events
    anchor=d.index[d.index<CUT]
    if len(anchor)==0:
        scale=1.
    else:
        scale=old.loc[anchor[-1],'close']/d.close[anchor[-1]]
    for t in patch:
        if anomalies[t]:scale*=prior[t]/ref[t]
        s.loc[t,'close']=d.close[t]*scale
        s.loc[t,'open']=d.open[t]*scale
        if 'volume' in s:s.loc[t,'volume']=d.volume[t]
    return s,audit,events

def build():
    kr=get_krx()
    for path in ['src','tests','frontend/app','data/raw/history_replay']:
        shutil.copytree(ROOT/path,WORK/path,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(SRC,DEST,dirs_exist_ok=True)
    records,events=[],[]
    for f in sorted((SRC/'ohlcv').glob('*.parquet')):
        if f.stem not in kr.index.levels[0]:continue
        new,a,e=correct(f.stem,pd.read_parquet(f),kr)
        # Zero-volume observations cannot be used as execution prices.
        volume=pd.read_parquet(CACHE/f'full_{f.stem}.parquet').거래량.reindex(new.index)
        volume.loc[CUT:]=kr.loc[f.stem].volume.reindex(new.loc[CUT:].index)
        new.loc[volume.eq(0),'open']=0.
        new.to_parquet(DEST/'ohlcv'/f.name)
        records+=a
        events+=e
    report=pd.DataFrame(records,columns=['ticker','date','error_pp'])
    report.to_csv(WORK/'audit.csv',index=False)
    print('paired',report.ticker.nunique(),'events',events)
    print(report.assign(mismatch=report.error_pp>.3).groupby('date').mismatch.sum().agg(['min','max','mean']))
    m=pd.read_csv(SRC/'universe.csv',dtype=str)
    active=set(m[m.date>='2026-09'].code)
    assert active.issubset(report.ticker.unique())
    print('active',len(active),'unmatched',sorted(set(m.code)-set(report.ticker)))
    print('before',report.loc[report.date<'2026-09-14','error_pp'].max())
if __name__=='__main__':build()

"""Can a model say 'wait, it will be at least 5% cheaper within 14 days'? Train up to mid November, test in December."""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.metrics import roc_auc_score as auc
D0=pd.Timestamp('2026-09-30'); TR=pd.to_datetime(['2026-10-31','2026-11-04','2026-11-08','2026-11-12','2026-11-16']); TE=pd.to_datetime(['2026-12-01','2026-12-04','2026-12-08','2026-12-11','2026-12-14'])
rng=np.random.default_rng(0); parts=[]
import glob
d=pd.concat([pd.read_csv(f,usecols=['chain','product_id','price','special_price'],dtype={'product_id':str}).assign(t=(pd.Timestamp(f[-17:-7])-D0).days) for f in sorted(glob.glob('data/*.csv.gz'))],ignore_index=True)
d=d[d.price>0].drop_duplicates(["chain","product_id","t"],keep="last")
for ci,(c,g) in enumerate(d.groupby('chain')):
    ids=g.product_id.unique()
    if len(ids)>12000: g=g[g.product_id.isin(rng.choice(ids,12000,replace=False))]
    P=g.pivot(index='t',columns='product_id',values='price').reindex(range(90)); S=g.assign(s=g.special_price.notna().astype(float)).pivot(index='t',columns='product_id',values='s').reindex(range(90))
    F=P.ffill(limit=4).to_numpy(); S=S.ffill(limit=4).to_numpy(); P=P.to_numpy()
    for day in [*TR,*TE]:
        t=(day-D0).days; h,s=F[t-30:t+1],S[t-30:t+1]; fut=P[t+1:t+15]
        ok=~np.isnan(F[t])&(S[t]==0)&(np.sum(~np.isnan(fut),0)>=5)&(np.sum(~np.isnan(h),0)>=20)
        now=F[t][ok]; h,s,fut=h[:,ok],np.nan_to_num(s[:,ok]),fut[:,ok]; idx=np.arange(31)[:,None]
        last=np.where(s.any(0),30-np.max(np.where(s>0,idx,-1),0),99); starts=(np.diff(s,axis=0)>0).sum(0)
        parts.append(pd.DataFrame({'chain':ci,'cn':c,'day':day,'now':now,'to_min':now/np.nanmin(h,0),'to_max':now/np.nanmax(h,0),'to_med':now/np.nanmedian(h,0),'since':last,'starts':starts,'promo_days':s.sum(0),'nchg':(np.abs(np.diff(h,axis=0))>.005).sum(0),'y':np.nanmin(fut,0)<now*.95}))
x=pd.concat(parts); X=['chain','now','to_min','to_max','to_med','since','starts','promo_days','nchg']
a,b=x[x.day.isin(TR)],x[x.day.isin(TE)]
m=H(max_iter=200,learning_rate=.06,min_samples_leaf=100,categorical_features=[0],random_state=0).fit(a[X],a.y); p=m.predict_proba(b[X])[:,1]
print('train',len(a),round(a.y.mean(),3),'test',len(b),'base rate',round(b.y.mean(),3),'AUC model',round(auc(b.y,p),3),'AUC simple(promo recently)',round(auc(b.y,-b.since),3))
r=b.assign(p=p).sort_values('p',ascending=False)
for f in (.005,.01,.02,.05,.1): k=int(len(r)*f); print(f'top {f:.1%}: n={k} right {r.y[:k].mean():.1%}  catches {r.y[:k].sum()/r.y.sum():.1%} of drops')
for c,g in r.groupby('cn'): k=max(1,int(len(g)*.02)); print(f'  {c:9s} base {g.y.mean():.1%} top2% {g.y[:k].mean():.1%} AUC {auc(g.y,g.p):.3f}')

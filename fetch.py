"""Save daily shelf prices of one fixed store per chain. Resumable: finished days are skipped."""
import csv, gzip, io, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from remote_zip import open_day
STORES={'konzum':'0005','kaufland':'1030','lidl':'104','spar':'87001','plodine':'001','tommy':'10100','studenac':'1010'}
COLS=['product_id','price','best_price_30','special_price','anchor_price']
def one(day):
    out=Path(f'data/{day}.csv.gz')
    if out.exists(): return f'{day} cached'
    for attempt in range(3):
        try:
            z=open_day(day); names=set(z.namelist()); rows=[]; got={}
            for c,s in STORES.items():
                if c+'/prices.csv' not in names: got[c]=0; continue
                n=0
                with z.open(c+'/prices.csv') as f:
                    for r in csv.DictReader(io.TextIOWrapper(f,encoding='utf8')):
                        if r['store_id']==s: rows.append([c]+[r[k] for k in COLS]); n+=1
                        elif r['store_id']>s: break
                got[c]=n
            tmp=out.with_suffix('.tmp')
            with gzip.open(tmp,'wt',encoding='utf8',newline='') as f:
                w=csv.writer(f); w.writerow(['chain']+COLS); w.writerows(rows)
            tmp.rename(out); return f'{day} {got}'
        except Exception as e: err=e; time.sleep(2)
    return f'{day} FAILED {err!r}'
if __name__=='__main__':
    a,b=map(date.fromisoformat,sys.argv[1:3]); t=time.time()
    days=[str(a+timedelta(i)) for i in range((b-a).days+1)]
    with ThreadPoolExecutor(5) as ex:
        for m in ex.map(one,days): print(m,flush=True)
    print(round(time.time()-t),'s')

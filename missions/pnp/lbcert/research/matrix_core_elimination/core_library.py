"""Monotone 4x4 orbit catalogue and bounded exact lower-bound screens."""
from itertools import permutations,combinations
from pathlib import Path
import json,collections,concurrent.futures,subprocess,time
from scan import solve

def transpose(t,n=4):
 return sum((t>>(i*n+j)&1)<<(j*n+i) for i in range(n) for j in range(n))

def orbit(t):
 perms=list(permutations(range(4)));rows=[(t>>(4*i))&15 for i in range(4)]
 out=set()
 for c in perms:
  rr=[sum((v>>j&1)<<q for q,j in enumerate(c)) for v in rows]
  for p in perms:
   a=sum(rr[i]<<(4*q) for q,i in enumerate(p))
   out.add(a);out.add(transpose(a))
 return out

def catalogue():
 unseen=set(range(1,65535));idx={};classes=[]
 while unseen:
  t=min(unseen);o=orbit(t);assert t==min(o)
  classes.append(t);unseen-=o;idx.update((u,t) for u in o)
 assert len(idx)==65534
 return classes,idx

def mandatory(t,n,m):
 rows=[(t>>(i*m))&((1<<m)-1) for i in range(n)]
 cols=[sum((t>>(i*m+j)&1)<<i for i in range(n)) for j in range(m)]
 # In a column with a zero, any positive cell forces its own row.
 r=[i for i in range(n) if any((rows[i]>>j&1) and cols[j]!=(1<<n)-1 for j in range(m))]
 c=[j for j in range(m) if any((cols[j]>>i&1) and rows[i]!=(1<<m)-1 for i in range(n))]
 return r,c

def lower(t,n,m):
 w=[sum(1<<(i*m+j) for i in range(n) for j in range(m) if (i==x if x<n else j==x-n)) for x in range(n+m)]
 pos=[p for p in range(n*m) if t>>p&1];neg=[p for p in range(n*m) if not t>>p&1]
 c=set(sum(1<<i for i,a in enumerate(w) if (a>>p&1) and not(a>>q&1)) for p in pos for q in neg)
 return min(s.bit_count() for s in range(1,1<<(n+m)) if all(s&a for a in c))-1

def screen(t):
 lb=lower(t,4,4);old=lb;trials=[];upper=None;w=None
 for k in range(lb,10):
  r=solve(t,4,4,k,seconds=8,cap=250000);trials.append(dict(k=k,**r))
  if r['status']=='none':lb=k+1
  elif r['status']=='found':upper=r['upper'];w=r['witness'];break
  else:break
 return dict(table=t,old=old,lower=lb,upper=upper,witness=w,trials=trials)

def transfer(rows,results,idx):
 known={r['table']:r for r in results};out=[]
 subs=list(combinations(range(6),4))
 for r in rows:
  t=r['table'];mr,mc=mandatory(t,6,6)
  best=dict(lower=r['lower'],core=None)
  for rr in subs:
   for cc in subs:
    a=sum((t>>(i*6+j)&1)<<(4*x+y) for x,i in enumerate(rr) for y,j in enumerate(cc))
    if not 0<a<65535:continue
    z=known.get(idx[a])
    if z is None:continue
    cost=len(set(mr)-set(rr))+len(set(mc)-set(cc))
    b=z['lower']+cost
    if b>best['lower'] or b==best['lower'] and best['core'] is not None and z['lower']<best['core_lower']:
     best=dict(lower=b,core=a,canonical=z['table'],core_lower=z['lower'],rows=list(rr),cols=list(cc),saved=cost,mandatory_rows=mr,mandatory_cols=mc)
  out.append(dict(id=r['id'],table=t,old=r['lower'],**best))
 return out

if __name__=='__main__':
 classes,idx=catalogue();print('classes',len(classes),flush=True)
 rows=json.load(open('snapshot.json'));freq=collections.Counter()
 for r in rows:
  t=r['table']
  for rr in combinations(range(6),4):
   for cc in combinations(range(6),4):
    a=sum((t>>(i*6+j)&1)<<(4*x+y) for x,i in enumerate(rr) for y,j in enumerate(cc))
    if 0<a<65535:freq[idx[a]]+=1
 classes.sort(key=lambda t:-freq[t]);out=[]
 Path('orbits.json').write_text(json.dumps(dict(classes=classes,index=idx),separators=(',',':'))+'\n')
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for r in e.map(screen,classes):
   out.append(r)
   if len(out)%5==0 or r['lower']>=9:
    Path('core-results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('progress',len(out),'exact',sum(x['upper']==x['lower'] for x in out),'high',sum(x['lower']>=9 for x in out),flush=True)
 Path('core-results.json').write_text(json.dumps(out,indent=2)+'\n')
 tr=transfer(rows,out,idx);Path('transfer-results.json').write_text(json.dumps(tr,indent=2)+'\n')
 print('finished',len(out),'raised',sum(x['lower']>x['old'] for x in tr),collections.Counter(x['lower'] for x in tr),flush=True)

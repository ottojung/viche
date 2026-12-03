"""Bounded rectangular-core support-conditioned exclusion. Native only."""
import json,subprocess,time,collections,itertools,sys
from pathlib import Path
from census import catalogue,supports
from controls import inputs
from transfer import mandatory
from conditional import replay
def project(t,n,m,rr,cc):
 return sum((t>>(i*m+j)&1)<<(a*len(cc)+b) for a,i in enumerate(rr) for b,j in enumerate(cc))
def cores(t,n,m,shapes):
 for p,q in shapes:
  for rr in itertools.combinations(range(n),p):
   for cc in itertools.combinations(range(m),q):
    a=project(t,n,m,rr,cc)
    if 0<a<(1<<(p*q))-1:
     ids=rr+tuple(n+j for j in cc)
     mask=sum(1<<i for i in ids)
     yield p,q,rr,cc,a,mask,ids
def screen(t,n,m,k,allowed,secs=8,cap=500000):
 st=time.monotonic()
 if k<0:return dict(status='none',reason='negative budget',seconds=0)
 try:
  q=subprocess.run(['./paid36-fast'],input=f'{n} {m} {k} {cap} {t} {min(1,k)} 3 {allowed} 0 -1\n',text=True,capture_output=True,check=True,timeout=secs)
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 ls=q.stdout.splitlines();h=ls[0].split()
 r=dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),starts=int(h[3]),prunes=int(h[4]),seconds=time.monotonic()-st)
 if r['status']=='found':replay(t,n,m,allowed,k,min(1,k),ls[1:]);r['path']=ls[1:]
 return r
def main():
 t,k=map(int,sys.argv[1:3]);p=Path(f'conditional-{t}-1-{k}.json')
 d=json.loads(p.read_text());rem=set(d['remaining'])
 print('initial remaining',len(rem),sorted(rem),flush=True)
 idx=catalogue()[1];base={r['table']:r['lower'] for r in json.load(open('core-1.json'))}
 C=list(cores(t,6,6,[(4,5),(5,4),(5,5)]));candidates=collections.defaultdict(list)
 for s in rem:
  for n,m,rr,cc,a,mask,ids in C:
   budget=k-(s&~mask).bit_count()
   allowed=sum(1<<i for i,j in enumerate(ids) if s>>j&1)
   b=max([0]+[base[idx[b]]+(allowed&~mask2).bit_count() for _,_,_,_,b,mask2,_ in cores(a,n,m,[(4,4)])])
   # rank using gap from lower, dimension, budget; structural impossible
   candidates[s].append((budget-b,n*m,budget,allowed.bit_count(),n,m,a,allowed,rr,cc))
 seen={};out=[];start=time.monotonic()
 while rem and time.monotonic()-start<210:
  ks=collections.defaultdict(set);info={}
  for s in rem:
   for r in sorted(candidates[s])[:60]:
    gap,cells,budget,sz,n,m,a,al,rr,cc=r;key=n,m,a,budget,al
    if key in seen:continue
    ks[key].add(s);info[key]=r
  if not ks:break
  key=max(ks,key=lambda q:(-info[q][0],len(ks[q]),-info[q][1],-q[3]))
  n,m,a,budget,al=key
  r=screen(a,n,m,budget,al)
  seen[key]=r;excluded=sorted(ks[key]) if r['status']=='none' else []
  rem.difference_update(excluded)
  row=dict(n=n,m=m,table=a,budget=budget,allowed=al,excluded=excluded,**r);out.append(row)
  if excluded or len(out)%5==0:print('trial',len(out),key,r['status'],'excluded',len(excluded),'remain',len(rem),round(time.monotonic()-start,1),flush=True)
  Path(f'rectangular-{t}-{k}.json').write_text(json.dumps(dict(t=t,k=k,initial=d['remaining'],remaining=sorted(rem),trials=out),indent=2)+'\n')
 print('FINAL',len(out),sorted(rem),flush=True)
if __name__=='__main__':main()

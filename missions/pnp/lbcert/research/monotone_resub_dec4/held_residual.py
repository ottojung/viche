"""Bounded independent numeric lower-bound search for two held monotone targets."""
import sys, os, time, json
from pathlib import Path
from collections import Counter
R=Path('/var/lib/lubko/wd/viche/missions/pnp/lbcert/research/ordered_live')
sys.path.insert(0,str(R))
from general_bounds import Bounds
from targeted import options,norm
from general_core import orbit, atomic
from live_search import run
targets=[('L-meta-79820',18368189229153970304),('L-meta-79856',18368752316611881088)]
B=Bounds(json.load(open(R/'binary-live.json')))
cache={}
def canonical(n,t):
    if (n,t) not in cache:
        s={norm(q,n) for q in orbit(t,n)}
        for x in s:cache[x]=min(s)
    return cache[n,t]
def install(n,t,k):
    for q in orbit(t,n):
        x=norm(q,n)
        B.extra[x]=max(B.extra.get(x,0),k)
    B.solve.cache_clear()
for f in ['targeted.json','goal-residuals.json']:
    for r in json.load(open(R/f)):
        if r['status']=='none':
            install(r['n'],r['table'],r['bound_tested']+1)
def report():
    return {i:B.solve(t,6,2)[0] for i,t in targets}
initial=report()
print('initial',initial,flush=True)
candidates={canonical(n,t) for _,z in targets for n,t in options(z,6) if n==5}
print('canonical residuals',len(candidates),flush=True)
results=[]; end=time.monotonic()+375
while time.monotonic()<end and candidates:
    current=report(); scores=[]
    for n,t in candidates:
        b=B.solve(t,n,2)[0]
        saved=B.extra.copy()
        install(n,t,b+1)
        gain=sum(report()[i]-current[i] for i in current)
        B.extra=saved;B.solve.cache_clear()
        scores.append((gain,-b,n,t))
    gain,neg,n,t=max(scores);candidates.remove((n,t))
    b=-neg
    a=run(t,n,b,seconds=min(22,max(1,end-time.monotonic())),cap=5000000)
    if a['status']=='none':install(n,t,b+1)
    result=dict(n=n,table=t,bound_tested=b,predicted_gain=gain,**a)
    results.append(result)
    print('trial',hex(t),b,a['status'],'gain',gain,'bounds',report(),flush=True)
    atomic('held-residual-results.json',dict(initial=initial,final=report(),trials=results))
print('FINAL',report(),Counter(r['status'] for r in results),flush=True)

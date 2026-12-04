"""Sensitivity-guided residual exclusion research; no kernel certificate."""
import json,itertools,collections,time
from general_core import full,active,compress,cofactor,atomic,orbit
from general_bounds import Bounds,contraction,decreases
from live_search import run

def norm(t,n):
    t,n,_=compress(t,n)
    return (n,t^full(n) if t&1 else t)

def options(t,n):
    return {norm(cofactor(t,n,i,c),n-1) for i in range(n) for c in (0,1)} | {
      norm(contraction(t,n,i,j,c),n-1) for i,j in itertools.combinations(range(n),2) for c in (0,1)}

def main():
    old=json.load(open('binary-core.json'));new=json.load(open('binary-live.json'))
    library=[dict(n=r['n'],table=r['table'],lower=r['lower']) for r in new]
    B=Bounds(library)
    rows=json.load(open('general-bounds.json'))['rows'];rows=sorted(rows,key=lambda x:x['upper_hub']-x['contract'])
    focus=rows[:30];scores=collections.Counter();cost={}
    bytarget={}
    for r in focus:
        t=r['table'];root=B.solve(t,6,2)[0];cases=options(t,6)
        cases={x for x in cases if x[0]==5}
        v=[]
        for n,z in cases:
            b=B.solve(z,n,2)[0]
            # Only one-step sensitivity; search the most useful residual first.
            B.extra[n,z]=b+1;B.solve.cache_clear()
            gain=B.solve(t,6,2)[0]-root
            B.extra.clear();B.solve.cache_clear()
            if gain>0:
                scores[n,z]+=gain*(4 if r['upper_hub']-r['contract']==1 else 1)
                cost[n,z]=b;v.append((n,z,b,gain))
        bytarget[r['id']]=v
        print('sensitivity',r['id'],root,len(v),flush=True)
    atomic('sensitivity.json',bytarget)
    results=[];excluded=set();end=time.monotonic()+360
    for (n,t),score in sorted(scores.items(),key=lambda a:(-a[1],cost[a[0]],a[0])):
        if time.monotonic()>=end:break
        if (n,t) in excluded:continue
        k=cost[n,t]
        a=run(t,n,k,seconds=12,cap=2500000)
        print('residual',hex(t),n,k,score,a['status'],round(a['seconds'],2),flush=True)
        results.append(dict(n=n,table=t,bound_tested=k,score=score,**a))
        if a['status']=='none':
            # Input permutation and complements preserve free-complement cost.
            for z in orbit(t,n):
                z=norm(z,n)[1]
                B.extra[n,z]=max(B.extra.get((n,z),0),k+1)
                excluded.add((n,z))
        atomic('targeted.json',results)
    B.solve.cache_clear()
    final=[]
    for r in rows:
        v=B.solve(r['table'],6,2)[0]+r['not_floor']
        assert v<=r['upper_hub'],(r,v)
        final.append(dict(id=r['id'],previous=r['contract'],new=v,hub=r['upper_hub']))
    atomic('targeted-bounds.json',final)
    print('SUMMARY',len(results),collections.Counter(r['status'] for r in results),'improved',sum(r['new']>r['previous'] for r in final),'matched',sum(r['new']==r['hub'] for r in final),flush=True)
    print('MATCHES',[r for r in final if r['new']==r['hub']],flush=True)
if __name__=='__main__':main()

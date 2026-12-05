"""Support-aware restrictions, numerical only: free-complement binary gates."""
import itertools,json,time,collections
from pathlib import Path
from matrix_binary import run
T=5739452190
N=M=6
K=11
def supports(t,n,m):
    rows=[(t>>(i*m))&((1<<m)-1) for i in range(n)]
    cols=[sum((t>>(i*m+j)&1)<<i for i in range(n)) for j in range(m)]
    rs=[0]+[s for s in range(1,1<<n) if len({rows[i] for i in range(n) if s>>i&1})==1]
    cs=[0]+[s for s in range(1,1<<m) if len({cols[i] for i in range(m) if s>>i&1})==1]
    return [((1<<(n+m))-1)^(r|(c<<n)) for r in rs for c in cs]
def cuts(t,s):
    out=[]
    for n,m in [(4,4),(4,5),(5,4),(5,5)]:
        for rr in itertools.combinations(range(N),n):
            for cc in itertools.combinations(range(M),m):
                pos=rr+tuple(N+j for j in cc)
                a=sum((t>>(i*M+j)&1)<<(m*x+y) for x,i in enumerate(rr) for y,j in enumerate(cc))
                if a in (0,(1<<(n*m))-1):continue
                keep=sum(1<<i for i in pos)
                d=(s&~keep).bit_count()
                allow=sum(1<<j for j,i in enumerate(pos) if s>>i&1)
                out.append((K-d,n,m,a,allow,rr,cc))
    return sorted(out,key=lambda q:(q[0],q[1]*q[2],q[4].bit_count()))
def main():
    end=time.monotonic()+140
    todo=supports(T,N,M);cache={};excluded=[];unresolved=[]
    for s in sorted(todo,key=int.bit_count,reverse=True):
        found=None
        for k,n,m,a,allow,rr,cc in cuts(T,s):
            if time.monotonic()>=end:break
            key=(n,m,a,k,allow)
            if key not in cache:cache[key]=run(n,m,a,k,allow,cap=300000,seconds=2)
            q=cache[key]
            if q['status']=='none':
                found=dict(support=s,budget=k,n=n,m=m,target=a,allowed=allow,rows=rr,cols=cc,result=q)
                excluded.append(found);print('excluded',s,'cut',k,n,m,a,allow,flush=True);break
        if found is None:unresolved.append(s);print('unresolved',s,flush=True)
        data=dict(target=T,binary_budget=K,excluded=excluded,unresolved=unresolved,
                  untested=[x for x in todo if x not in unresolved and x not in {z['support'] for z in excluded}],cache_size=len(cache))
        Path(__file__).with_name('matrix-binary-cores.json').write_text(json.dumps(data,indent=2)+'\n')
        if time.monotonic()>=end:break
    print('FINAL',len(excluded),len(unresolved),len(cache),flush=True)
if __name__=='__main__':main()

"""Independent forward enumeration and cross-check; no theorem receipt."""
import itertools,subprocess,time,json,random,os
from pathlib import Path
def inputs(n,m):
    return [sum(1<<(i*m+j) for i in range(n) for j in range(m) if (i==x if x<n else j==x-n)) for x in range(n+m)]
def forward(n,m,k,cap):
    start=tuple(sorted(inputs(n,m))); full=(1<<(n*m))-1
    frontier={(start,0)}; best={w:0 for w in start}
    for depth in range(1,k+1):
        nxt=set()
        for a,u in frontier:
            for i,x in enumerate(a):
                zs=[(z,u) for y in a[:i] for z in (x&y,x|y)]
                if u<cap:zs.append((full^x,u+1))
                for z,v in zs:
                    if z in a or z in (0,full):continue
                    best.setdefault(z,depth);nxt.add((tuple(sorted((*a,z))),v))
        frontier=nxt
    return best
def run(n,m,k,t,u,prune,limit=300000,seconds=15):
    p=subprocess.run([os.environ.get('PAID36_BINARY','./paid36')],input=f'{n} {m} {k} {limit} {t} {min(u,k)} {prune}\n',text=True,capture_output=True,check=True,timeout=seconds)
    out=p.stdout.splitlines(); h=out[0].split()
    if h[0]=='found':
        ws=set(inputs(n,m));full=(1<<(n*m))-1;nu=0
        for l in out[1:]:
            op,x,y,z=map(int,l.split()); assert x in ws and (op==2 or y in ws)
            assert z==(x&y if op==0 else x|y if op==1 else full^x)
            ws.add(z);nu+=op==2
        assert t in ws and len(out)-1<=k and nu<=u
    return dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),starts=int(h[3]),prunes=int(h[4]),path=out[1:])
def main():
    c=0; pruned=0; start=time.monotonic()
    for n,m,k in [(2,2,4),(2,3,3),(3,3,2)]:
        for u in range(0,min(2,k)+1):
            best=forward(n,m,k,u)
            for t in range(1,(1<<(n*m))-1):
                for b in range(k+1):
                    want='found' if best.get(t,99)<=b else 'none'
                    # all 2x2/2x3; fixed random-ish selection in 3x3
                    if n*m==9 and t%7!=0 and t not in best:continue
                    r=run(n,m,b,t,u,int(os.environ.get("PAID36_PRUNE","1")))
                    assert r['status']==want,(n,m,b,t,u,want,r)
                    c+=1;pruned+=r['prunes']
            print('control',n,m,k,u,'cumulative',c,'prunes',pruned,flush=True)
    print('PASS',c,'seconds',time.monotonic()-start,'prunes',pruned,flush=True)
if __name__=='__main__':main()

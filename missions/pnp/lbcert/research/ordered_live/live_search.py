"""Replay native witnesses; compare against a separate forward enumerator."""
import json,subprocess,time,itertools
from general_core import full,masks,active,atomic
def run(t,n,k,seconds=5,cap=500000):
    start=time.monotonic()
    try:
        p=subprocess.run(['./binary_live'],input=f'{n} {k} {cap} {t:x}\n',text=True,capture_output=True,check=True,timeout=seconds)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-start)
    lines=p.stdout.splitlines();h=lines[0].split();assert len(h)==3 and h[0] in ('found','none','limit')
    result=dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),seconds=time.monotonic()-start)
    if h[0]=='found':
        f=full(n);canon=lambda x:min(x&f,(x&f)^f)
        wires=set(canon(x) for x in masks(n));steps=[]
        for l in lines[1:]:
            x,y,op,z=l.split();x,y,z=int(x,16),int(y,16),int(z,16);op=int(op)
            assert x in wires and y in wires and 0<=op<4
            assert canon([x&y,x|y,x&~y,y&~x][op])==z
            wires.add(z);steps.append([x,y,op,z])
        assert len(steps)<=k and canon(t) in wires
        result['steps']=steps
    return result

def independent(n,k):
    f=full(n);canon=lambda x:min(x&f,(x&f)^f)
    start=frozenset(canon(x) for x in masks(n));states={start};cost={w:0 for w in start}
    for i in range(1,k+1):
        nxt=set()
        for a in states:
            for x,y in itertools.combinations(a,2):
                for z in (x&y,x|y,x&~y,y&~x):
                    w=canon(z)
                    if w and w not in a:
                        nxt.add(a|{w});cost.setdefault(w,i)
        states=nxt
        if len(cost)==f//2:break
    return cost

def test():
    d=independent(3,5)
    for t in range(1,128):
        if len(active(t,3))!=3:continue
        k=d.get(t,6)
        if k>0:assert run(t,3,k-1)['status']=='none',(t,k)
        assert run(t,3,k)['status']=='found',(t,k)
    print('All full-support 3-input canonical truth tables cross-checked',flush=True)

def main():
    test()
    rows=json.load(open('binary-core.json'))
    results=[]
    for r in rows:
        t,n=r['table'],r['n'];lo=r['lower'];hi=r['upper']
        k=hi if hi is not None else lo
        a=run(t,n,k,seconds=15,cap=3000000)
        if hi is not None:assert a['status'] in ('found','limit','timeout'),(r,a)
        elif a['status']=='none':lo=k+1
        if a['status']=='found':hi=k
        results.append(dict(n=n,table=t,lower=lo,upper=hi,trial=a))
        if len(results)%20==0 or r['upper'] is None:print(len(results),n,t,lo,hi,a['status'],round(a['seconds'],3),flush=True)
        atomic('binary-live.json',results)
    print('DONE',len(results),'witnessed',sum(r['trial']['status']=='found' for r in results),flush=True)
if __name__=='__main__':main()

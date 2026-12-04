"""Untrusted free-complement binary lower-bound research on one-hot matrices."""
import itertools,json,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent

def inputs(r,c):
    return [sum(1<<(i*c+j) for j in range(c)) for i in range(r)]+[sum(1<<(i*c+j) for i in range(r)) for j in range(c)]

def canon(x,f):
    x &= f
    return min(x,x^f)

def outputs(x,y,f):
    return {canon(z,f) for z in (x&y,x|y,x&~y,y&~x)}-{0}

def run(r,c,t,k,allowed=None,cap=1000000,seconds=15):
    if allowed is None:allowed=(1<<(r+c))-1
    try:
        q=subprocess.run([str(HERE/'matrix_binary')],input=f"{r} {c} {k} {cap} {t:x} {allowed}\n",text=True,capture_output=True,timeout=seconds,check=True)
    except subprocess.TimeoutExpired:return {"status":"timeout"}
    ls=q.stdout.splitlines();a=ls[0].split();d=dict(status=a[0],nodes=int(a[1]),hits=int(a[2]))
    if a[0]=='found':
        f=(1<<(r*c))-1
        mask=int(a[3]);assert not mask&~allowed
        known={canon(x,f) for i,x in enumerate(inputs(r,c)) if mask>>i&1}
        for line in ls[1:]:
            x,y,op,z=line.split();x,y,z=(int(v,16) for v in (x,y,z));op=int(op)
            assert x in known and y in known
            assert z==canon((x&y,x|y,x&~y,y&~x)[op],f)
            known.add(z)
        assert len(ls)-1<=k and canon(t,f) in known
        d.update(mask=mask,gates=ls[1:])
    return d

def brute(r,c,k,allowed):
    f=(1<<(r*c))-1
    start=frozenset(canon(x,f) for i,x in enumerate(inputs(r,c)) if allowed>>i&1)-{0}
    level={start};seen=set(start)
    for _ in range(k):
        new=set()
        for s in level:
            for x,y in itertools.combinations(s,2):
                for z in outputs(x,y,f)-s:
                    new.add(s|{z});seen.add(z)
        level=new
    return seen

def controls():
    n=0
    for r,c in [(2,2),(2,3)]:
        f=(1<<(r*c))-1
        for mask in [(1<<(r+c))-1, (1<<(r+c))-2]:
            for k in range(3):
                exact=brute(r,c,k,mask)
                for t in range(1,(f+1)//2):
                    got=run(r,c,t,k,mask)
                    assert got['status']==('found' if t in exact else 'none'),(r,c,mask,k,t,got)
                    n+=1
    print('controls',n,flush=True)

if __name__=='__main__':
    controls()
    r=c=6;t=5739452190
    results=[]
    for k in range(9,13):
        a=run(r,c,t,k,cap=3000000,seconds=40)
        results.append(dict(k=k,**a));print(results[-1],flush=True)
        (HERE/'matrix-binary-results.json').write_text(json.dumps(results,indent=2)+'\n')
        if a['status']!='none':break

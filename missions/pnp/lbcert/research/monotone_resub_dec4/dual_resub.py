"""Two-cut monotone resubstitution with independently replayed witnesses."""
import argparse,itertools,json,random,time
from pathlib import Path
from mono_resub import gen,rebuild,evaluate
def dual_moves(n,t,g,out,p,q,rng):
    k=len(g);w=evaluate(n,g,out);full=(1<<(1<<n))-1
    dep=[0]*n
    for i,(op,(a,b)) in enumerate(g):dep.append((1<<i)|dep[a]|dep[b])
    mp=1<<(p-n);mq=1<<(q-n)
    if dep[p]&mq or dep[q]&mp:return []
    avail=[j for j in range(n+k) if not dep[j]&(mp|mq)]
    fixed=0
    def walk(j):
        nonlocal fixed
        if j<n or j in (p,q) or fixed>>(j-n)&1:return
        fixed|=1<<(j-n)
        for x in g[j-n][1]:walk(x)
    walk(out)
    def forced(a,b):
        x=list(gen.input_masks(n))
        for i,(op,(u,v)) in enumerate(g,n):
            x.append(a if i==p else b if i==q else x[u]&x[v] if op=="and" else x[u]|x[v])
        return x[out]
    y00,y01,y10,y11=forced(0,0),forced(0,full),forced(full,0),forced(full,full)
    # Monotonicity lets us test exactly via f(a,b)=f00 | a*f10 | b*f01 | a*b*f11.
    assert not (y00&~t or t&~y11)
    entries=[(j,w[j],dep[j],0) for j in avail]
    for i,a in enumerate(avail):
        for b in avail[i+1:]:
            for op,z in (("and",w[a]&w[b]),("or",w[a]|w[b])):
                if z!=w[a] and z!=w[b]:entries.append(((op,a,b),z,dep[a]|dep[b],1))
    # After choosing the first replacement, derive required values and care for the second.
    hits=[]
    for ex,a,da,ca in entries:
        lo=y00|(a&y10)
        hi=y01|(a&y11)
        if lo&~t or t&~hi:continue
        care=hi^lo;want=t&care
        for ey,b,db,cb in entries:
            if b&care!=want:continue
            cost=(fixed|da|db).bit_count()+ca+cb-int(ex==ey and ca==1)
            if cost<=k+1:hits.append((cost,rng.random(),ex,ey))
    hits.sort(key=lambda x:x[:2]);ans=[];seen=set()
    # Replace both pivots in one DAG expansion; rebuild deduplicates functions.
    for _,__,ex,ey in hits[:300]:
        old=g
        def expr(j):
            if j==p:return ex
            if j==q:return ey
            if j<n:return j
            op,(a,b)=old[j-n]
            return (op,expr(a),expr(b))
        # ex and ey refer only to original non-descendant wires.
        z=rebuild(n,g,out,out,expr(out))
        assert gen.valid((n,t,len(z[0])),z)
        key=json.dumps(z)
        if key not in seen:seen.add(key);ans.append(z)
        if len(ans)>=20:break
    return ans
def search(t,seed,seconds):
    n=6;rng=random.Random(t^0xdec4);start=time.monotonic();best=cur=seed;pool=[seed];seen={json.dumps(seed)};i=0
    while time.monotonic()-start<seconds:
        if rng.random()<.2:cur=rng.choice(pool)
        if len(cur[0])<2:break
        p,q=rng.sample(range(n,n+len(cur[0])),2)
        choices=dual_moves(n,t,*cur,p,q,rng);i+=1
        for z in choices:
            size=len(z[0]);key=json.dumps(z)
            if size<len(best[0]):
                best=z;print('improved',t,size,i,flush=True);pool=[a for a in pool if len(a[0])<=size+1]
            if size<=len(best[0])+1 and key not in seen:
                pool.append(z);seen.add(key)
                if len(pool)>100:pool.pop(rng.randrange(len(pool)))
        choices=[z for z in choices if len(z[0])<=len(best[0])+1]
        if choices:cur=rng.choice(choices[:5])
        if i%1000==0:print('progress',t,i,len(best[0]),flush=True)
    assert gen.valid((n,t,len(best[0])),best)
    return dict(solution=best,trials=i,seconds=time.monotonic()-start)
def controls():
    rng=random.Random(42)
    for _ in range(60):
        n=4;g=[(rng.choice(("and","or")),rng.sample(range(n+i),2)) for i in range(10)]
        g,out=rebuild(n,g,n+9);t=gen.evaluate(n,(g,out))
        for p,q in itertools.combinations(range(n,n+len(g)),2):
            assert all(gen.evaluate(n,z)==t for z in dual_moves(n,t,g,out,p,q,rng))
    print('60 two-cut DAG controls passed',flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',action='store_true');p.add_argument('--seconds',type=float,default=120);a=p.parse_args()
    if a.test:controls();return
    out=[]
    for r in json.load(open('mono-resub-results.json')):
        z=search(r['table'],r['solution'],a.seconds)
        out.append(dict(id=r['id'],table=r['table'],**z))
        Path('dual-resub-results.json').write_text(json.dumps(out,indent=2)+'\n')
        print(r['id'],len(z['solution'][0]),z['trials'],flush=True)
if __name__=='__main__':main()

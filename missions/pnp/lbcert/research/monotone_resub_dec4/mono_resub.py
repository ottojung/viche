"""Bounded monotone resubstitution, independent full-table replay."""
import argparse,json,random,time
from pathlib import Path
from missions.pnp.lbcert.generators.hcsreuse import gen
def evaluate(n,g,out,force=None):
    w=list(gen.input_masks(n))
    for i,(op,(a,b)) in enumerate(g,n):
        w.append(force[1] if force and i==force[0] else (w[a]&w[b] if op=="and" else w[a]|w[b]))
    return w
def rebuild(n,g,out,pivot=None,replacement=None):
    w=list(gen.input_masks(n));new=[];seen={v:i for i,v in enumerate(w)};memo={}
    def go(e):
        if e in memo:return memo[e]
        if isinstance(e,int):
            if e<n:return e
            if e==pivot:return go(replacement)
            op,(a,b)=g[e-n]
        else:op,a,b=e
        a,b=sorted((go(a),go(b)))
        z=w[a]&w[b] if op=="and" else w[a]|w[b]
        if z not in seen:
            seen[z]=n+len(new);new.append((op,[a,b]));w.append(z)
        memo[e]=seen[z];return seen[z]
    r=go(out)
    live={r}
    for i in range(len(new)-1,-1,-1):
        if n+i in live:live.update(new[i][1])
    m={i:i for i in range(n)};ret=[]
    for i,(op,args) in enumerate(new,n):
        if i in live:
            m[i]=n+len(ret);ret.append((op,[m[j] for j in args]))
    return ret,m[r]
def moves(n,t,g,out,pivot,rng):
    k=len(g);w=evaluate(n,g,out);full=(1<<(1<<n))-1
    a=evaluate(n,g,out,(pivot,0))[out];b=evaluate(n,g,out,(pivot,full))[out]
    care=a^b;want=(t^a)&care;assert not ((t^a)&~care)
    dep=[0]*n
    for i,(op,(x,y)) in enumerate(g):dep.append((1<<i)|dep[x]|dep[y])
    avail=[j for j in range(n+k) if not(dep[j]&(1<<(pivot-n)))]
    fixed=0
    def walk(j):
        nonlocal fixed
        if j<n or j==pivot or fixed>>(j-n)&1:return
        fixed|=1<<(j-n)
        for x in g[j-n][1]:walk(x)
    walk(out)
    e=[(j,w[j],dep[j],0) for j in avail]
    for i,x in enumerate(avail):
        for y in avail[i+1:]:
            for op,z in (("and",w[x]&w[y]),("or",w[x]|w[y])):
                if z!=w[x] and z!=w[y]:e.append(((op,x,y),z,dep[x]|dep[y],1))
    hits=[]
    def add(ex,z,d,c):
        if z&care==want:
            v=(fixed|d).bit_count()+c
            if v<=k+1:hits.append((v,rng.random(),ex))
    for ex,z,d,c in e:add(ex,z,d,c)
    rng.shuffle(e)
    for i,(ex,z,d,c) in enumerate(e):
        for ey,y,dy,cy in e[i+1:]:
            cost=c+cy+1;dd=d|dy
            if (fixed|dd).bit_count()+cost>k+1:continue
            add(("and",ex,ey),z&y,dd,cost)
            add(("or",ex,ey),z|y,dd,cost)
    hits.sort(key=lambda x:x[:2]);seen=set();ans=[]
    for _,__,ex in hits[:1000]:
        q=rebuild(n,g,out,pivot,ex)
        assert gen.valid((n,t,len(q[0])),q)
        key=json.dumps(q)
        if key not in seen:seen.add(key);ans.append(q)
        if len(ans)>=30:break
    return ans
def optimize(n,t,sol,seconds):
    rng=random.Random(t);start=time.monotonic()
    seed=rebuild(n,*sol);best=cur=seed;pool=[seed];seen={json.dumps(seed)};tries=0;history=[]
    while time.monotonic()-start<seconds:
        if rng.random()<.2:cur=rng.choice(pool)
        if not cur[0]:break
        pivot=rng.randrange(n,n+len(cur[0]));tries+=1
        choices=moves(n,t,*cur,pivot,rng)
        rng.shuffle(choices);choices.sort(key=lambda q:len(q[0]))
        for q in choices:
            k=len(q[0]);key=json.dumps(q)
            if k<len(best[0]):
                best=q;history.append([tries,k,time.monotonic()-start]);pool=[s for s in pool if len(s[0])<=k+1]
                print("improvement",t,k,tries,flush=True)
            if key not in seen and k<=len(best[0])+1:
                seen.add(key);pool.append(q)
                if len(pool)>60:pool.pop(rng.randrange(len(pool)))
        options=[q for q in choices if len(q[0])<=len(best[0])+1]
        if options:cur=rng.choice(options[:5])
        if tries%50==0:print("progress",t,tries,len(best[0]),flush=True)
    assert gen.valid((n,t,len(best[0])),best)
    return {"initial":len(seed[0]),"solution":best,"trials":tries,"history":history,"seconds":time.monotonic()-start}
def controls():
    rng=random.Random(7)
    for n in (3,4,5,6):
        for _ in range(15):
            g=[(rng.choice(("and","or")),rng.sample(range(n+i),2)) for i in range(8)]
            g,out=rebuild(n,g,n+7);t=gen.evaluate(n,(g,out))
            for pivot in range(n,n+len(g)):
                assert all(gen.evaluate(n,q)==t for q in moves(n,t,g,out,pivot,rng))
    print("60 generated DAG controls passed",flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--seconds",type=float,default=120);a=p.parse_args()
    if a.test:controls();return
    root=Path("/var/lib/lubko/wd/viche/missions/pnp/lbcert/research")
    rows=json.loads((root/"live_signal/paid-results.json").read_text());out=[]
    for r in rows:
        if r["id"] not in ("L-meta-79820","L-meta-79856"):continue
        q=optimize(r["n"],r["table"],r["witness"],a.seconds)
        out.append({"id":r["id"],"table":r["table"],"prior_lower":r["lower"],**q})
        Path("mono-resub-results.json").write_text(json.dumps(out,indent=2)+"\n")
        print(r["id"],q["initial"],len(q["solution"][0]),q["trials"],flush=True)
if __name__=="__main__":main()

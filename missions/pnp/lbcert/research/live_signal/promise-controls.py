import itertools,random,json,collections
from promise_small import initial,search,orbit
def forward(n,k,h):
    full=(1<<(n*n))-1;layers={(0,0):{tuple(sorted(initial(n)))}}
    for i in range(k+1):
        for j in range(h+1):
            for a in layers.get((i,j),()):
                if i<k:
                    dst=layers.setdefault((i+1,j),set())
                    for x,y in itertools.combinations(a,2):
                        for v in (x&y,x|y):
                            if v not in a:dst.add(tuple(sorted(a+(v,))))
                if j<h:
                    dst=layers.setdefault((i,j+1),set())
                    for x in a:
                        v=full^x
                        if v not in a:dst.add(tuple(sorted(a+(v,))))
    return {v for layer in layers.values() for state in layer for v in state}
c=0
for n,k,h in [(2,k,h) for k in range(4) for h in range(3)]+[(3,k,h) for k in range(3) for h in range(2)]:
    f=forward(n,k,h);reps={orbit(t,n) for t in range(1,(1<<(n*n))-1)}
    for t in reps:
        r=search(n,t,k,h)
        assert r['status'] in ('none','found') and (r['status']=='found')==(t in f),(n,k,h,t,r)
        c+=1
print('independent controls',c,flush=True)
rng=random.Random(20261201);rows={};n=4;full=(1<<(n*n))-1
for j in range(4000):
    a=initial(n);g=[]
    for k in range(5):
        i=rng.randrange(len(a))
        if rng.random()<.3:
            g.append(('not',[i]));a.append(full^a[i])
        else:
            z=rng.randrange(len(a));op=rng.choice(['and','or'])
            g.append((op,[i,z]));a.append(a[i]&a[z] if op=='and' else a[i]|a[z])
    t=a[-1]
    if t in (0,full) or not any(op=='not' for op,_ in g):continue
    key=orbit(t,n)
    if key in rows:continue
    # Count reachable gates rather than unused random operations.
    seen=set()
    def visit(w):
        if w<2*n or w in seen:return
        seen.add(w)
        for i in g[w-2*n][1]:visit(i)
    visit(len(a)-1)
    if len(seen)<3:continue
    rows[key]=(t,len(seen),g,len(a)-1)
    if len(rows)>=40:break
out=[]
for key,(t,cost,g,o) in rows.items():
    r=search(n,t,cost+3,0,cap=1800000,seconds=8)
    out.append(dict(table=t,general_upper=cost,witness=[g,o],test=r))
    print('four',t,cost,r['status'],flush=True)
    open('promise-four-results.json','w').write(json.dumps(out,indent=2))
print(collections.Counter(r['test']['status'] for r in out),flush=True)

"""Optimize mixed OR clauses for one-row/one-column promised matrices.

All candidate gates are independently replayed on every promised input.
The source circuit is untrusted literal data; this module never runs Lean.
"""
import argparse
from collections import Counter
from itertools import combinations
import json,random,math,time,re,subprocess
from pathlib import Path

def bits(x):
    return [i for i in range(x.bit_length()) if x>>i&1]

def replay(n,gates,out):
    rows=(1<<n)-1
    v=[rows<<(i*n) for i in range(n)]+[sum(1<<(i*n+j) for i in range(n)) for j in range(n)]
    for o,a,b in gates:
        if o not in (0,1) or min(a,b)<0 or max(a,b)>=len(v):raise ValueError("bad gate")
        v.append(v[a]|v[b] if o else v[a]&v[b])
    if not 0<=out<len(v):raise ValueError("bad output")
    return v[out]

def rectangles(n,gates):
    v=[1<<i for i in range(2*n)]; m=(1<<n)-1; rect=[]; pairs=[]
    for o,a,b in gates:
        if not o and v[a] and v[b]:
            x,y=v[a],v[b]
            if x&y:raise ValueError("overlapping clauses")
            ids=[]
            for r,c in ((x&m,y>>n),(y&m,x>>n)):
                if r and c:ids.append(len(rect));rect.append((r,c))
            pairs.append(tuple(ids))
        v.append(v[a]|v[b] if o and v[a] and v[b] else 0)
    return rect,pairs

def compatible(x,y):
    return not(x[0]&y[0] or x[1]&y[1])

def build(n,rect,pairs,rng,noise=0):
    clauses=[]
    for group in pairs:
        x=rect[group[0]]
        if len(group)==1:clauses.extend([x[0],x[1]<<n])
        else:
            y=rect[group[1]]
            if not compatible(x,y):raise ValueError("bad pair")
            clauses.extend([x[0]|y[1]<<n,y[0]|x[1]<<n])
    sets=[set(bits(x)) for x in clauses]; gates=[]
    def merge(a,b):
        q=2*n+len(gates);gates.append((1,a,b))
        for s in sets:
            if a in s and b in s:s.difference_update((a,b));s.add(q)
    while True:
        counts=Counter(ab for s in sets for ab in combinations(sorted(s),2))
        choices=[(ab,c) for ab,c in counts.items() if c>1]
        if not choices:break
        ab,_=max(choices,key=lambda x:x[1]+rng.random()*noise)
        merge(*ab)
    for s in sets:
        while len(s)>1:
            a,b=sorted(s)[:2];merge(a,b)
    terms=[]
    for a,b in zip(sets[::2],sets[1::2]):
        terms.append(2*n+len(gates));gates.append((0,next(iter(a)),next(iter(b))))
    while len(terms)>1:
        a=terms.pop();b=terms.pop()
        terms.insert(0,2*n+len(gates));gates.append((1,a,b))
    return gates,terms[0]

def mutate(rect,pairs,rng):
    p=list(pairs);i,j=rng.sample(range(len(p)),2)
    a,b=p[i],p[j]
    if len(a)==1 and len(b)==1:return p
    if len(a)==1:a,b=b,a;i,j=j,i
    x,y=a;z=b[0]
    if len(b)==1:
        options=[((x,z),(y,)),((y,z),(x,))]
    else:
        w=b[1];options=[((x,z),(y,w)),((x,w),(y,z))]
    rng.shuffle(options)
    for u,v in options:
        if all(len(g)==1 or compatible(rect[g[0]],rect[g[1]]) for g in (u,v)):
            p[i],p[j]=u,v;return p
    return p

def shrink(rect,rng):
    """Remove redundant rows or columns while maintaining the exact union."""
    r=list(rect)
    counts=Counter((a,b) for x,y in r for a in bits(x) for b in bits(y))
    opts=[(i,side,z) for i,(x,y) in enumerate(r)
          for side,m in enumerate((x,y)) for z in bits(m)]
    rng.shuffle(opts)
    for i,side,z in opts:
        x,y=r[i];m=(x,y)[side]
        if m.bit_count()<=1 or not m>>z&1:continue
        cells=[(z,b) for b in bits(y)] if side==0 else [(a,z) for a in bits(x)]
        if all(counts[c]>1 for c in cells):
            for c in cells:counts[c]-=1
            r[i]=(x^(1<<z),y) if side==0 else (x,y^(1<<z))
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mirror',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=int,default=120);p.add_argument('--seed',type=int,default=11);p.add_argument('--shrink',action='store_true')
    a=p.parse_args();cmd=['git','--git-dir='+str(a.mirror)]
    rev=subprocess.check_output(cmd+['rev-parse','refs/remotes/upstream/main'],text=True).strip()
    path='lean/PEqualNP/Outside/L_meta_20578.lean'
    blob=subprocess.check_output(cmd+['rev-parse',rev+':'+path],text=True).strip()
    src=subprocess.check_output(cmd+['show',rev+':'+path],text=True)
    if re.search(r'[\u0400-\u052f]',src):raise ValueError("unsupported source language")
    m=re.search(r'\(\(\[(0x[0-9a-f, x]+)\] : List ℕ\)',src)
    rows=[int(s.strip(),16) for s in m[1].split(',')]
    n=len(rows);target=sum(x<<(i*n) for i,x in enumerate(rows))
    gates=[tuple(map(int,q)) for q in re.findall(r'\(([01]),(\d+),(\d+)\)',src.split('let C :')[0])]
    assert len(gates)==180 and replay(n,gates,2*n+len(gates)-1)==target
    rect,original=rectangles(n,gates);rng=random.Random(a.seed)
    best=len(gates); end=time.monotonic()+a.seconds; steps=0;pairs=original;current=best
    print("source",rev,blob,"rectangles",len(rect),"terms",len(original),flush=True)
    while time.monotonic()<end:
        if steps%100==0:
            pairs=original;current=best
            active=shrink(rect,rng) if a.shrink else rect
        trial=mutate(active,pairs,rng) if steps%3 else pairs
        g,o=build(n,active,trial,rng,noise=rng.choice([.01,.9,1.9,2.9]))
        steps+=1;cost=len(g)
        if cost<best:
            if replay(n,g,o)!=target:raise ValueError("replay failed")
            best=cost
            a.output.write_text(json.dumps(dict(revision=rev,blob=blob,source="L-meta-20578",rows=rows,gates=g,output=o,pairs=trial,rectangles=active),indent=2)+"\n")
            print("improvement",best,"steps",steps,flush=True)
            if best<=170:break
        temp=1.5+(100-steps%100)*.035
        if cost<=current or rng.random()<math.exp((current-cost)/temp):pairs=trial;current=cost
    print("best",best,"steps",steps,flush=True)

if __name__=='__main__':main()

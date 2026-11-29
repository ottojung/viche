"""Bounded semantic resynthesis on a finite promise domain; no proof claims."""
import argparse
import json
from pathlib import Path
import random
import re
import subprocess
import time

def evaluate(inputs,gates,force=None):
    v=list(inputs)
    for i,(op,a,b) in enumerate(gates,len(inputs)):
        if not (op in (0,1) and 0<=a<i and 0<=b<i):
            raise ValueError("invalid gate")
        v.append(force[1] if force is not None and force[0]==i else
                 (v[a]|v[b] if op else v[a]&v[b]))
    return v

def cone(n,gates):
    c=[0]*n
    for i,(_,a,b) in enumerate(gates):
        c.append(c[a]|c[b]|(1<<i))
    return c

def rebuild(inputs,gates,out,cut=None,expr=None):
    """Topologically rebuild, merge equal promise semantics, trim dead nodes."""
    n=len(inputs);new=[];values=list(inputs);known={v:i for i,v in enumerate(inputs)}
    memo={i:i for i in range(n)}
    def add(op,a,b):
        v=values[a]|values[b] if op else values[a]&values[b]
        if v in known:return known[v]
        i=n+len(new);new.append((op,a,b));values.append(v);known[v]=i
        return i
    def visit(i):
        if i in memo:return memo[i]
        if i==cut:
            z=visit(expr) if isinstance(expr,int) else add(expr[0],visit(expr[1]),visit(expr[2]))
        else:
            op,a,b=gates[i-n];z=add(op,visit(a),visit(b))
        memo[i]=z
        return z
    o=visit(out)
    reachable=cone(n,new)[o];ids={i:i for i in range(n)};clean=[]
    for i,(op,a,b) in enumerate(new):
        if reachable>>i&1:
            ids[n+i]=n+len(clean);clean.append((op,ids[a],ids[b]))
    return clean,ids[o]

def outside(n,gates,out,cut):
    seen=0;stack=[out]
    while stack:
        i=stack.pop()
        if i<n or i==cut or seen>>(i-n)&1:continue
        seen|=1<<(i-n);_,a,b=gates[i-n];stack.extend((a,b))
    return seen

def optimize(inputs,gates,out,full,seconds,seed=1,on_hit=None):
    if not 0<seconds<=600 or len(gates)>500 or not 1<=len(inputs)<=128 or not 0<=out<len(inputs)+len(gates) or full<=0:raise ValueError("bounds")
    if any(x<0 or x&~full for x in inputs):raise ValueError("input mask")
    target=evaluate(inputs,gates)[out]
    original=len(gates)
    gates,out=rebuild(inputs,gates,out)
    if evaluate(inputs,gates)[out]!=target:raise ValueError("initial rebuild failed")
    if len(gates)<original and on_hit:on_hit(gates,out,0,0)
    n=len(inputs);rng=random.Random(seed);end=time.monotonic()+seconds
    probes=0;rounds=0
    while time.monotonic()<end:
        rounds+=1;changed=False;v=evaluate(inputs,gates);c=cone(n,gates)
        order=list(range(n,n+len(gates)));rng.shuffle(order)
        for i in order:
            if time.monotonic()>=end:break
            care=evaluate(inputs,gates,(i,0))[out]^evaluate(inputs,gates,(i,full))[out]
            wanted=v[i]&care;fixed=outside(n,gates,out,i)
            # Exclude transitive descendants of cut; their values depend on it.
            avail=[j for j in range(len(v)) if not c[j]>>(i-n)&1]
            best=None;cost=len(gates)
            masked=[(j,v[j]&care,c[j]|fixed) for j in avail]
            for a,x,ac in masked:
                if x==wanted and ac.bit_count()<cost:
                    best=a;cost=ac.bit_count()
            # OR must have no unwanted true row; AND no unwanted false row.
            for op in (0,1):
                cand=[(a,x,ac) for a,x,ac in masked
                      if (wanted&~x==0 if not op else x&~wanted==0)
                      and ac.bit_count()+1<cost]
                for k,(a,x,ac) in enumerate(cand):
                    for b,y,bc in cand[k+1:]:
                        probes+=1
                        if (x|y if op else x&y)!=wanted:continue
                        w=(ac|bc).bit_count()+1
                        if w<cost:best=(op,a,b);cost=w
                    if time.monotonic()>=end:break
                if time.monotonic()>=end:break
            if best is None:continue
            new,o=rebuild(inputs,gates,out,i,best)
            if len(new)>=len(gates):continue
            if evaluate(inputs,new)[o]!=target:raise ValueError("care rewrite failed")
            gates,out=new,o;changed=True
            if on_hit:on_hit(gates,out,probes,rounds)
            break
        if not changed:break
    return gates,out,probes,rounds

def matrix_inputs(n):
    return [((1<<n)-1)<<(i*n) for i in range(n)]+[sum(1<<(i*n+j) for i in range(n)) for j in range(n)]

def load(mirror,revision,gid):
    path="lean/PEqualNP/Outside/L_meta_"+str(gid)+".lean"
    cmd=["git","--git-dir="+str(mirror)]
    blob=subprocess.check_output(cmd+["rev-parse",revision+":"+path],text=True).strip()
    src=subprocess.check_output(cmd+["show",revision+":"+path],text=True)
    if re.search(r"[\u0400-\u052f]",src):raise ValueError("unsupported source language")
    m=re.search(r"\(\(\[(0x[0-9a-f, x]+)\] : List ℕ\)",src)
    rows=[int(s.strip(),16) for s in m[1].split(",")]
    gates=[tuple(map(int,q)) for q in re.findall(r"\(([01]),(\d+),(\d+)\)",src.split("let C :")[0])]
    n=len(rows);out=2*n+len(gates)-1
    if not gates or evaluate(matrix_inputs(n),gates)[out]!=sum(x<<(i*n) for i,x in enumerate(rows)):
        raise ValueError("source circuit replay failed")
    return blob,rows,gates,out

def main():
    p=argparse.ArgumentParser();p.add_argument("mirror");p.add_argument("revision");p.add_argument("gid",type=int)
    p.add_argument("output",type=Path);p.add_argument("--seconds",type=float,default=120);p.add_argument("--seed",type=int,default=1)
    a=p.parse_args();blob,rows,gates,out=load(a.mirror,a.revision,a.gid)
    n=len(rows);inputs=matrix_inputs(n);full=(1<<(n*n))-1
    print("source",a.revision,blob,len(gates),flush=True)
    def hit(g,o,p,r):
        a.output.write_text(json.dumps(dict(revision=a.revision,blob=blob,source=a.gid,rows=rows,gates=g,output=o)))
        print("improvement",len(g),"probes",p,"rounds",r,flush=True)
    g,o,p,r=optimize(inputs,gates,out,full,a.seconds,a.seed,hit)
    print("best",len(g),"probes",p,"rounds",r,flush=True)

if __name__=="__main__":main()

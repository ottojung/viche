"""Offline reusable witness search through row/column-deletion cores.

No desk/lease/compiler operations. Results are audited circuits, not proofs.
"""
import argparse
from collections import defaultdict
import itertools
import json
from pathlib import Path
import random
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from missions.pnp.lbcert.generators.promise import gen as g


def core(p,remove_r=None,remove_c=None):
    _,n,m,_,mask,_=p
    rr=[i for i in range(n) if i!=remove_r]
    cc=[j for j in range(m) if j!=remove_c]
    b=sum(((mask>>(i*m+j))&1)<<(a*len(cc)+c)
          for a,i in enumerate(rr) for c,j in enumerate(cc))
    key,perm=g.iso_key(("matrix",len(rr),len(cc),0,b,"Monotone2"))
    wires=rr+[n+j for j in cc]
    return key,tuple(wires[i] for i in perm)


def variants(p,include_full=True):
    _,n,m,*_=p
    if include_full:yield core(p)
    for i in range(n):yield core(p,i,None)
    for j in range(m):yield core(p,None,j)
    for i in range(n):
        for j in range(m):yield core(p,i,j)


def index(entries):
    out=defaultdict(list)
    for e in entries:
        p=tuple(e["problem"])
        sol=e["solution"]
        if not g.valid(p,sol):continue
        for key,perm in variants(p):
            out[key].append((e,perm))
    return out


def seed(source,solution,src_perm,target,dst_perm):
    _,n,m,*_=source; _,a,b,*_=target
    src_n=n+m;dst_n=a+b
    wire=dict(zip(src_perm,dst_perm))
    # A same-size deletion maps the remaining row and column to one another.
    # A smaller source already has all its input wires mapped.
    for sa,sb,da,db in ((0,n,0,a),(n,src_n,a,dst_n)):
        old=[i for i in range(sa,sb) if i not in wire]
        new=[i for i in range(da,db) if i not in wire.values()]
        if len(old)>len(new):return None
        wire.update(zip(old,new))
    if len(wire)!=src_n:return None
    def w(i):return wire[i] if i<src_n else dst_n+i-src_n
    gates,out=solution
    return [(op,[w(i) for i in args]) for op,args in gates],w(out)


def patch(p,sol):
    """Search the entire existing wire pool plus at most two new gates.

    Count only the live dependency cone, not the entire seed; independently
    compact/replay any hit. This can replace a costly final subcircuit.
    """
    n,rows,target=g.domain(p); full=(1<<len(rows))-1
    gates,out=sol; allow=p[-1]=="FanInTwo"
    vals=g.input_tables(n,rows);deps=[0]*n
    for j,(op,args) in enumerate(gates):
        if op=="not" and not allow:return None
        vals.append(g.bit_eval(vals,full,(op,args)))
        d=1<<j
        for a in args:d|=deps[a]
        deps.append(d)
    best=None
    def accept(ext,output,dep):
        nonlocal best
        if dep.bit_count()>p[3]:return
        cand=g.compact(p,gates+ext,output)
        if cand and len(cand[0])<=p[3] and g.valid(p,cand):
            if best is None or len(cand[0])<len(best[0]):best=cand
    for i,v in enumerate(vals):
        if v==target:accept([],i,deps[i])
    if best:return best
    # Keep the cheapest representative of each first-gate value. Exact
    # dependency overlap could favor other representatives: this is heuristic.
    first={}
    for i,x in enumerate(vals):
        choices=[("not",[i],full^x,deps[i])] if allow else []
        for j in range(i,len(vals)):
            y=vals[j];d=deps[i]|deps[j]
            choices.extend((("and",[i,j],x&y,d),("or",[i,j],x|y,d)))
        for op,args,v,d in choices:
            if d.bit_count()+1>p[3]:continue
            if v==target:accept([(op,args)],len(vals),d|(1<<len(gates)))
            old=first.get(v)
            if old is None or d.bit_count()<old[2].bit_count():first[v]=(op,args,d)
    if best:return best
    for v,(op,args,d) in first.items():
        if d.bit_count()+2>p[3]:continue
        gate=(op,args);new=len(vals)
        if allow and full^v==target:
            accept([gate,("not",[new])],new+1,d|(3<<len(gates)))
        for j,x in enumerate(vals):
            if (v&x)==target or (v|x)==target:
                op2="and" if (v&x)==target else "or"
                accept([gate,(op2,[new,j])],new+1,d|deps[j]|(3<<len(gates)))
    return best


def search(p,idx,exclude=None,limit=100):
    seen=set();seeds=[]
    for key,perm in variants(p,False):
        for e,src_perm in idx.get(key,()):
            if e["gap"]==exclude:continue
            source=tuple(e["problem"])
            if source[1]>p[1] or source[2]>p[2]:continue
            sol=seed(source,e["solution"],src_perm,p,perm)
            if sol is None:continue
            if p[-1]=="Monotone2" and any(op=="not" for op,_ in sol[0]):continue
            identity=tuple((op,tuple(args)) for op,args in sol[0]),sol[1]
            if identity in seen:continue
            seen.add(identity)
            n,rows,target=g.domain(p)
            value=g.evaluate(n,rows,*sol)
            distance=(value^target).bit_count()
            seeds.append((distance,len(sol[0]),e["gap"],sol))
    seeds.sort(key=lambda r:r[:3])
    for dist,size,gap,sol in seeds[:limit]:
        candidate=patch(p,sol)
        if candidate is not None:
            return {"source":gap,"distance":dist,"size":len(candidate[0]),
                    "seeds":len(seeds),"solution":candidate}
    return {"seeds":len(seeds),"solution":None}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("library");ap.add_argument("--count",type=int,default=60)
    ap.add_argument("--out",required=True);ap.add_argument("--targets")
    args=ap.parse_args()
    data=json.loads(Path(args.library).read_text());entries=data["entries"]
    t=time.monotonic();idx=index(entries)
    print("index",len(idx),"keys",sum(map(len,idx.values())),"entries",round(time.monotonic()-t,2),flush=True)
    rng=random.Random(2911)
    targets=[e for e in entries if e["problem"][1]==6]
    rng.shuffle(targets);targets=targets[:args.count]
    if args.targets:targets+=json.loads(Path(args.targets).read_text())
    results=[]
    for i,e in enumerate(targets):
        p=tuple(e["problem"])
        baseline=g.heuristic(p,seconds=.2) or g.matrix_mixed(p,seconds=.2)
        r=search(p,idx,exclude=e["gap"],limit=80)
        if r["solution"] is not None:
            assert g.valid(p,r["solution"])
        r.update(gap=e["gap"],problem=p,baseline=baseline is not None)
        results.append(r)
        if r["solution"] is not None or i%10==0:
            print(e["gap"],"baseline",r["baseline"],"seeds",r["seeds"],
                  "transfer",r.get("size"),"bound",p[3],flush=True)
        Path(args.out).write_text(json.dumps({"base":data["base"],"results":results},indent=1)+"\n")
    print("total",len(results),"baseline",sum(r["baseline"] for r in results),
          "transfer",sum(r["solution"] is not None for r in results),
          "additional",sum(r["solution"] is not None and not r["baseline"] for r in results),flush=True)

if __name__=="__main__":main()

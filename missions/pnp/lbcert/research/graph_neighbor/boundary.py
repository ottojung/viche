"""Reuse the native promise annealer on exact monotone graph boundary rows."""
import hashlib
import json
import subprocess
from pathlib import Path
from run import evaluate, truth, ROOTS
from missions.pnp.lbcert.generators.promise import anneal

def boundary(edges):
    t=truth(edges)
    return sorted({(1<<a)|(1<<b) for a,b in edges} |
        {r for r in range(256) if not t>>r&1 and all(t>>(r|1<<i)&1 for i in range(8) if not r>>i&1)})

def compact(gates,out):
    """Remove semantic duplicate wires and unreachable gates; independent replay."""
    vals=ROOTS[:]; aliases=list(range(8)); result=[]; seen={v:i for i,v in enumerate(vals)}
    for op,ab in gates:
        if op not in ("and","or") or len(ab)!=2 or any(type(a) is not int or not 0<=a<len(aliases) for a in ab):
            raise ValueError("invalid graph gate")
        a,b=(aliases[i] for i in ab)
        val=vals[a]&vals[b] if op=="and" else vals[a]|vals[b]
        if val not in seen:
            seen[val]=len(vals); vals.append(val); result.append((a,b,int(op=="or")))
        aliases.append(seen[val])
    if type(out) is not int or not 0<=out<len(aliases):raise ValueError("invalid output")
    out=aliases[out]; live={out}
    for i in range(len(result)-1,-1,-1):
        if 8+i in live:live.update(result[i][:2])
    remap={i:i for i in range(8)}; compacted=[]
    for i,(a,b,o) in enumerate(result):
        if 8+i in live:
            remap[8+i]=8+len(compacted);compacted.append((remap[a],remap[b],o))
    return compacted

def search(edges,k,seconds=3,trial=0):
    rows=boundary(edges); t=truth(edges)
    if not (0<len(rows)<=64 and 1<=k<=31 and 0<seconds<=5):return None
    binary=anneal.executable()
    if binary is None:return None
    _,exe=binary
    target=sum((t>>r&1)<<i for i,r in enumerate(rows))
    inputs=[sum((r>>v&1)<<i for i,r in enumerate(rows)) for v in range(8)]
    seed=int.from_bytes(hashlib.sha256(repr((edges,k,trial)).encode()).digest()[:8],"big") or 1
    inp=f"8 {len(rows)} {k} 0 {target}\n"+" ".join(map(str,inputs))+"\n"
    try:
        r=subprocess.run([str(exe),str(seconds),str(seed)],input=inp,text=True,capture_output=True,timeout=seconds+2)
        if r.returncode or len(r.stdout)>16384:return None
        g=compact(*json.loads(r.stdout)["solution"])
        if not g or len(g)>k or evaluate(g)!=t:return None
        return g
    except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError,IndexError):return None

def main():
    import argparse,time
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("targets",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--seconds",type=float,default=3);p.add_argument("--limit",type=int,default=24)
    a=p.parse_args(); rows=json.loads(a.targets.read_text())
    rows=sorted(rows,key=lambda r:(r["greedy"]-r["floor"]-1,r["greedy"],r["id"]))
    found=[]
    for r in rows[:a.limit]:
        start=time.monotonic();g=search(r["edges"],r["floor"]+1,a.seconds)
        if not g:g=search(r["edges"],r["greedy"]-1,a.seconds,1)
        print(r["id"],"floor",r["floor"],"baseline",r["greedy"],"witness",len(g) if g else None,"elapsed",round(time.monotonic()-start,2),flush=True)
        if g:found.append({**r,"gates":g})
        a.out.write_text(json.dumps(found,indent=2)+"\n")

if __name__=="__main__":main()

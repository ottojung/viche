"""Offline graph witness neighborhood experiment; never acquires or submits."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[4]))
from missions.pnp.lbcert.generators.onenot_candidates import gen
EDGES=list(combinations(range(8),2))
ROOTS=[sum(1<<r for r in range(256) if r>>i&1) for i in range(8)]
GATE=re.compile(r"⟨\s*(?:GateOp)?\.(and|or)\s*,\s*\[\s*(\d+)\s*,\s*(\d+)\s*\]\s*⟩")

def mask(edges):
    return sum(1<<EDGES.index(tuple(e)) for e in edges)

def truth(edges):
    return sum(1<<r for r in range(256) if any(r>>a&1 and r>>b&1 for a,b in edges))

def evaluate(gates):
    w=ROOTS[:]
    if not gates:raise ValueError("empty witness")
    for a,b,o in gates:
        if not (0<=a<len(w) and 0<=b<len(w) and a!=b and o in (0,1)):
            raise ValueError("invalid gate")
        w.append(w[a]|w[b] if o else w[a]&w[b])
    return w[-1]

def extract(mirror,revision,count):
    cmd=['git','--git-dir='+str(mirror)]
    ref=subprocess.check_output(cmd+['rev-parse',revision],text=True).strip()
    commits=subprocess.check_output(cmd+['log','-n',str(count),'--format=%H%x09%s',ref],text=True).splitlines()
    seen=set();result=[]
    with subprocess.Popen(cmd+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
        for line in commits:
            c,s=line.split('\t',1)
            m=re.match(r'L-meta-(\d+) \(#\d+\)',s)
            if not m or m[1] in seen:continue
            num=m[1];seen.add(num)
            mod="PEqualNP.Outside.L_meta_"+num
            path="lean/"+mod.replace(".","/")+".lean"
            p.stdin.write((c+":"+path+"\n").encode());p.stdin.flush()
            hdr=p.stdout.readline().split()
            if len(hdr)!=3 or hdr[1]!=b'blob':continue
            raw=p.stdout.read(int(hdr[2]))
            if p.stdout.read(1)!=b'\n':raise IOError("invalid batch framing")
            if len(raw)>512*1024:continue
            src=raw.decode("utf-8","replace")
            if re.search(r'[\u0400-\u052f]',src):continue
            mt=re.search(r"(?ms)^theorem "+re.escape(mod)+r"\s*:\s*(.*?)\s*:=",src)
            if not mt:continue
            e=gen.edges_of(mt[1])
            if not e:continue
            candidate=[]
            for w in re.finditer(r"(?ms)^\s*(?:private )?def\s+(?:onWit|monoCircuit|witGates|witness|wgates|mono)\s*:[^\n]*?\s*:=\s*(?:⟨\s*)?\[(.*?)\]\s*(?:,\s*\d+\s*⟩)?\s*$",src):
                g=[(int(a),int(b),int(op=="or")) for op,a,b in GATE.findall(w[1])]
                if not 0<len(g)<=18:continue
                try:
                    if evaluate(g)==truth(e):candidate.append(g)
                except ValueError:continue
            if candidate:
                g=min(candidate,key=len)
                result.append({"id":"L-meta-"+num,"commit":c,"blob":hdr[0].decode(),"edges":e,"gates":g})
        p.stdin.close();p.wait()
    return ref,result

def live(catalog):
    rows=[]
    for q in catalog["gaps"]:
        if q.get("offerable_now") is not True or q.get("pr_open"):continue
        e=gen.edges_of(q.get("statement",""))
        if e:rows.append({"id":q["id"],"edges":e,"statement":q["statement"]})
    return rows

def transport(gates,p):
    perm=[(p>>(3*i))&7 for i in range(8)]
    if sorted(perm)!=list(range(8)):raise ValueError("invalid permutation")
    inverse={v:i for i,v in enumerate(perm)}
    return [(inverse.get(a,a),inverse.get(b,b),o) for a,b,o in gates]

def run(rows,seeds,out,depth=2,seconds=300):
    with tempfile.TemporaryDirectory(prefix='pnp-graph-neighbor-') as d:
        d=Path(d);exe=d/'search';t=d/'targets';s=d/'seeds'
        t.write_text(str(len(rows))+'\n'+'\n'.join(str(mask(r['edges'])) for r in rows)+'\n')
        with s.open('w') as f:
            for i,r in enumerate(seeds):
                print(i,len(r['gates']),*(v for gate in r['gates'] for v in gate),file=f)
        subprocess.run(['cc','-O3','-Wall','-Wextra','-Werror',str(HERE/'search.c'),'-o',str(exe)],check=True,timeout=30)
        # Keep partial valid results on timeout; native output is never trusted.
        try:
            p=subprocess.run([str(exe),str(t),str(s),str(depth)],capture_output=True,text=True,timeout=seconds,check=True)
            text=p.stdout;print(p.stderr.strip(),flush=True)
        except subprocess.TimeoutExpired as e:
            text=(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else (e.stdout or '')
            print("native budget exhausted",flush=True)
    found={}
    for line in text.splitlines():
        try:
            i,j,p,k,*v=map(int,line.split())
            if not (0<=i<len(seeds) and 0<=j<len(rows) and 1<=k<=18 and len(v)==3*k):continue
            gates=transport(list(zip(v[::3],v[1::3],v[2::3])),p)
            r=rows[j]
            if evaluate(gates)!=truth(r["edges"]):raise ValueError("native audit disagreement")
            if r["id"] not in found or len(found[r["id"]]["gates"])>k:
                source=seeds[i]
                found[r["id"]]={**r,"gates":gates,"source":source["id"],"commit":source["commit"],"blob":source["blob"]}
        except ValueError:raise
    out.write_text(json.dumps(list(found.values()),indent=2)+"\n")
    print("audited witnesses",len(found),Counter(len(r["gates"]) for r in found.values()),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mirror",type=Path);p.add_argument("catalog",type=Path)
    p.add_argument("output",type=Path);p.add_argument("--count",type=int,default=4000)
    p.add_argument("--seconds",type=int,default=300);p.add_argument("--depth",type=int,default=2)
    a=p.parse_args()
    catalog=json.loads(a.catalog.read_text())
    rows=live(catalog)
    rev,seeds=extract(a.mirror,'refs/remotes/upstream/main',a.count)
    print("revision",rev,"catalog",catalog.get("updated_at"),"eligible graph rows",len(rows),
          "audited public seeds",len(seeds),Counter(len(r["gates"]) for r in seeds),flush=True)
    if not rows or not seeds:return
    run(rows,seeds,a.output,a.depth,a.seconds)

if __name__=="__main__":main()

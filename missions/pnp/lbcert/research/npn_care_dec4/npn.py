"""Research-only NPN witness transport; no leases, Lean checks or publication."""
import itertools,json,os,re,subprocess,sys,time
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from missions.pnp.lbcert.generators.hcsreuse import gen

@lru_cache(maxsize=8)
def row_masks(n):
    return gen.input_masks(n)
def signature(n,t):
    full=(1<<(1<<n))-1
    def var(i):
        hi=row_masks(n)[i]; lo=full^hi
        a=(t&lo).bit_count(); b=(t&hi).bit_count()
        k=1<<(n-1)
        return min(tuple(sorted((a,b))),tuple(sorted((k-a,k-b)))), ((t^(t>>(1<<i)))&lo).bit_count()
    return min(t.bit_count(),(full^t).bit_count()),tuple(sorted(var(i) for i in range(n)))
def weights(n,t,i):
    hi=row_masks(n)[i]; return ((t&~hi).bit_count(),(t&hi).bit_count())
def maps(n,src,dst):
    if signature(n,src)!=signature(n,dst):return
    full=(1<<(1<<n))-1;k=1<<(n-1)
    for o in (0,1):
        goal=dst^(full if o else 0)
        if src.bit_count()!=goal.bit_count():continue
        options=[]
        for i in range(n):
            w=weights(n,src,i)
            options.append([(j,e) for j in range(n) for e in (0,1) if w==weights(n,goal,j)[::(-1 if e else 1)]])
        order=sorted(range(n),key=lambda i:len(options[i]))
        p=[0]*n; f=[0]*n
        def go(k,used):
            if k==n:
                z=0
                for r in range(1<<n):
                    if src>>r&1:
                        z|=1<<sum((((r>>i)&1)^f[i])<<p[i] for i in range(n))
                if z==goal:yield tuple(p),tuple(f),o
                return
            i=order[k]
            for j,e in options[i]:
                if used>>j&1:continue
                p[i]=j;f[i]=e
                yield from go(k+1,used|1<<j)
        yield from go(0,0)

def normalize(n,sol):
    """NOT and unary gates become signed aliases; retain only live binary gates."""
    gates,out=sol
    nodes={}; aliases=[(i,0) for i in range(n)]
    def const(v):
        i=n+len(nodes)
        nodes[i]=('and' if v else 'or',())
        return i,0
    for op,args in gates:
        a=[aliases[i] for i in args]
        if op=='not':
            x,s=a[0] if a else const(0); aliases.append((x,1^s));continue
        if len(a)==1 or len(a)==2 and a[0]==a[1]: aliases.append(a[0]);continue
        i=n+len(nodes);nodes[i]=(op,tuple(a));aliases.append((i,0))
    root=aliases[out] if out<len(aliases) else const(0)
    live=set()
    def visit(i):
        if i<n or i in live:return
        live.add(i)
        for j,s in nodes[i][1]:visit(j)
    visit(root[0]);return [(i,*nodes[i]) for i in sorted(live)],root

def transport(n,sol,perm,flips,output_flip,bound):
    nodes,root=normalize(n,sol)
    if len(nodes)>bound:return None
    best=None
    for bits in range(1<<len(nodes)):
        phase={i:flips[i] for i in range(n)}
        phase.update((i,(bits>>j)&1) for j,(i,_,_) in enumerate(nodes))
        need=set()
        for i,op,args in nodes:
            for j,s in args:
                if s^phase[i]^phase[j]:need.add(j)
        if root[1]^output_flip^phase[root[0]]:need.add(root[0])
        cost=len(nodes)+len(need)
        if cost>bound or best is not None and cost>=best[0]:continue
        best=cost,phase
    if best is None:return None
    _,phase=best; gs=[]; wires={(i,flips[i]):perm[i] for i in range(n)}
    def wire(i,s):
        key=i,s
        if key not in wires:
            z=wires[i,s^1];wires[key]=n+len(gs);gs.append(('not',[z]))
        return wires[key]
    for i,op,args in nodes:
        c=phase[i]
        aa=[wire(j,s^c) for j,s in args]
        wires[i,c]=n+len(gs);gs.append((('or' if op=='and' else 'and') if c else op,aa))
    w=wire(root[0],root[1]^output_flip)
    assert len(gs)==best[0]
    return gs,w

g1=r"Gate\.mk\s+\.(and|or|not)\s+\[([\d,\s]*)\]"
g2=r"⟨\s*(?:PEqualNP\.CircuitLowerBounds\.)?(?:GateOp)?\.(and|or|not)\s*,\s*\[([\d,\s]*)\]\s*⟩"
g3=r"\{\s*op\s*:=\s*(?:PEqualNP\.CircuitLowerBounds\.)?(?:GateOp)?\.(and|or|not)\s*,\s*inputs\s*:=\s*\[([\d,\s]*)\]\s*\}"
GATE=r"(?:"+g1+"|"+g2+"|"+g3+")"
CIRC=re.compile(r"(?:Circuit\.mk\s*\[|⟨\s*\[|\{\s*gates\s*:=\s*\[)\s*((?:"+GATE+r"\s*,?\s*)*)\]\s*,?\s*(?:output\s*:=\s*)?(\d+)\s*(?:⟩|\})?")
def extract(src):
    for c in CIRC.finditer(src):
        gs=[]
        for a,x,b,y,d,z in re.findall(GATE,c[1]):
            gs.append((a or b or d,[int(v) for v in (x if a else y if b else z).split(",") if v.strip()]))
        yield gs,int(c[c.lastindex])

def main():
    root=Path('/var/lib/lubko/wd/viche-state/pnp')
    frontier=json.loads((root/'frontier.json').read_text())['gaps']
    catalog=json.loads((root/'lbcert/gaps-cache.json').read_text())['gaps']
    targets={}
    for g in catalog:
        q=gen.parse(g.get('statement',''))
        if q and q[0]==6 and g['id'] in frontier and not frontier[g['id']].get('held') and g.get('offerable_now') and not g.get('pr_open'):
            targets[g['id']]=(q,g['statement'],frontier[g['id']]['points'])
    print('TARGETS',len(targets),[(k,v[0][2],v[2]) for k,v in targets.items()],flush=True)
    groups=defaultdict(list)
    for gid,(q,_,_) in targets.items():groups[signature(q[0],q[1])].append(gid)
    hits={};seen=set();stats=Counter()
    def consider(sol,source,blob):
        n=6; mask=gen.evaluate(n,sol)
        if mask is None:return
        # Dedup exact gate structure, not truth table: different phases can cost differently.
        key=repr(sol)
        if key in seen:return
        seen.add(key);stats['audited']+=1
        ids=groups.get(signature(n,mask),[])
        if not ids:return
        stats['signature']+=1
        for gid in ids:
            q,_,_=targets[gid]
            for p,f,o in maps(n,mask,q[1]):
                stats['matched']+=1
                lim=min(q[2],len(hits[gid]['solution'][0])-1) if gid in hits else q[2]
                s=transport(n,sol,p,f,o,lim)
                if s is not None:
                    assert gen.valid(q,s)
                    hits[gid]={'solution':s,'source':source,'blob':blob,'permutation':p,'flips':f,'output_flip':o,'source_mask':mask}
                    print('HIT',gid,len(s[0]),source,flush=True)
                    if len(s[0])==0:break
    for key,v in gen.library().items():
        n,mask=map(int,key.split(':'))
        if n==6:consider(v['solution'],v.get('source'),v.get('blob'))
    mirror=str(root/'cache/fork.git');git=['git','--git-dir='+mirror]
    rev=subprocess.check_output(git+['rev-parse','refs/remotes/upstream/main'],text=True).strip()
    tree=subprocess.check_output(git+['ls-tree','-l',rev,'lean/PEqualNP/Outside/'],text=True)
    candidates=[]
    for line in tree.splitlines():
        meta,path=line.split('\t'); m=re.search(r'/([LV])_meta_(\d+)(?:__k(\d+))?\.lean$',path)
        if not m:continue
        a=meta.split(); size=int(a[3]);num=int(m[2])
        if size>300000 or size<400:continue
        if m[1]=='V' and 127000<=num<130000 or m[1]=='L' and (130000<=num<138000 or 10200<=num<=11150):
            candidates.append((num,path,a[2],size))
    print('SCAN',rev,len(candidates),flush=True)
    p=subprocess.Popen(git+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    started=time.monotonic()
    try:
        for num,path,blob,size in candidates:
            p.stdin.write((blob+'\n').encode());p.stdin.flush()
            h=p.stdout.readline().split()
            if len(h)!=3:continue
            src=p.stdout.read(int(h[2])).decode('utf-8','replace');p.stdout.read(1);stats['scanned']+=1
            if 'HasCircuitSize 6' in src and not re.search(r'[\u0400-\u04ff]',src):
                for sol in extract(src):
                    if len(sol[0])<=18:consider(sol,path,blob)
            if stats['scanned']%500==0:print('progress',stats,len(hits),flush=True)
            if time.monotonic()-started>300:break
    finally:p.stdin.close();p.wait()
    result={'revision':rev,'stats':dict(stats),'targets':targets,'hits':hits}
    Path('npn-results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('DONE',stats,len(hits),flush=True)
if __name__=='__main__':main()

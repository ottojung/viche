"""Exact variable-permutation classes of nonconstant unate truth tables."""
from functools import lru_cache
from itertools import permutations,product
import argparse,collections,hashlib,json,pathlib,re,subprocess,sys,time
from interval import full,monotone,split

def minimal(t,n):
    return tuple(r for r in range(1<<n) if t>>r&1 and
                 all(not(t>>(r^(1<<i))&1) for i in range(n) if r>>i&1))

@lru_cache(20000)
def canon(t,n):
    if t in (0,full(n)):return None
    neg=not monotone(n,t)
    v=t^full(n) if neg else t
    if not monotone(n,v):return None
    terms=minimal(v,n)
    signatures=[]
    for i in range(n):
        incidence=tuple(sum(m>>i&1 and m.bit_count()==k for m in terms) for k in range(1,n+1))
        pair=tuple(sorted(tuple(sum((m>>i&1) and (m>>j&1) and m.bit_count()==k for m in terms)
                           for k in range(1,n+1)) for j in range(n) if j!=i))
        signatures.append((incidence,split(n,v,i)[0].bit_count(),pair))
    groups=collections.defaultdict(list)
    for i,k in enumerate(signatures):groups[k].append(i)
    best=None
    for choices in product(*(permutations(g) for _,g in sorted(groups.items()))):
        perm=sum(choices,())
        q=tuple(sorted(sum(1<<j for j,i in enumerate(perm) if m>>i&1) for m in terms))
        if best is None or q<best[0]:best=q,perm
    return (n,neg,best[0]),best[1]

def transport(n,source,target,w):
    a,b=canon(source,n),canon(target,n)
    if a is None or b is None or a[0]!=b[0]:raise ValueError('not equivalent')
    m={i:j for i,j in zip(a[1],b[1])}
    gs,o=w
    return [(op,[m.get(i,i) if i<n else i for i in args]) for op,args in gs],m.get(o,o) if o<n else o

def catalog(p):
    raw=p.read_bytes();doc=json.loads(raw);rows=[]
    pat=re.compile(r'HasCircuitSize 7 \(fun x : Fin 7 → Bool => \((\d+) : ℕ\)')
    for q in doc['gaps']:
        if q.get('kind')!='value' or q.get('offerable_now') is not True or q.get('pr_open')!=0:continue
        m=pat.search(q.get('template',''))
        if not m:continue
        t=int(m[1]);c=canon(t,7)
        if c:rows.append((q['id'],t,c[0]))
    return doc.get('updated_at'),hashlib.sha256(raw).hexdigest(),rows

def sources(git,rev):
    tree=subprocess.check_output(git+['ls-tree','-r',rev,'lean/PEqualNP/Outside'],text=True)
    paths=[]
    for line in tree.splitlines():
        meta,path=line.split('\t',1)
        m=re.fullmatch(r'lean/PEqualNP/Outside/(V_meta_(\d+)__k(\d+))\.lean',path)
        if m and int(m[2])>=90000:paths.append((meta.split()[2],path,m[1],int(m[3])))
    p=subprocess.Popen(git+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    found=[];skips=collections.Counter()
    for sha,path,mod,k in paths:
        p.stdin.write((sha+'\n').encode());p.stdin.flush()
        hdr=p.stdout.readline().split()
        n=int(hdr[2]);raw=p.stdout.read(n);p.stdout.read(1)
        src=raw.decode('utf-8','replace')
        if re.search(r'[\u0400-\u052f]',src):skips['language']+=1;continue
        m=re.search(r'(?ms)^theorem PEqualNP\.Outside\.'+re.escape(mod)+r'\s*:\s*(.*?)\s*:=',src)
        if not m:skips['theorem']+=1;continue
        stmt=' '.join(m[1].split())
        pat=r'PEqualNP\.MetaComplexity\.HasCircuitSize 7 \(fun x : Fin 7 → Bool => \((\d+) : ℕ\)\.testBit \(PEqualNP\.MetaComplexity\.tableIndex x\)\) (\d+) ∧ ∀ t : ℕ, PEqualNP\.MetaComplexity\.HasCircuitSize 7 \(fun x : Fin 7 → Bool => \((\d+) : ℕ\)\.testBit \(PEqualNP\.MetaComplexity\.tableIndex x\)\) t → (\d+) ≤ t'
        q=re.fullmatch(pat,stmt.strip('()')) # exact literal form only
        if not q or q[1]!=q[3] or int(q[2])!=k or int(q[4])!=k:
            skips['shape']+=1;continue
        t=int(q[1]);c=canon(t,7)
        if c:found.append((c[0],dict(source=path,blob=sha,table=t,n=7,lower=k,upper=k,kind='exact',bytes=n)))
    p.stdin.close();p.wait()
    return len(paths),found,dict(skips)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('catalog',type=pathlib.Path)
    parser.add_argument('mirror',type=pathlib.Path)
    parser.add_argument('output',type=pathlib.Path)
    a=parser.parse_args()
    from interval import Solver,replay
    import random
    r=random.Random(9)
    for _ in range(40):
        n=7;m=[sum(1<<x for x in range(128) if x>>i&1) for i in range(n)]
        for j in range(7):
            u,v=r.sample(m,2);m.append(u&v if r.randrange(2) else u|v)
        t=m[-1];perm=list(range(n));r.shuffle(perm)
        u=sum((t>>sum(((x>>p)&1)<<i for i,p in enumerate(perm))&1)<<x for x in range(128))
        assert canon(t,n)[0]==canon(u,n)[0]
        w=Solver().witness(n,t,2)
        if w:assert replay(n,u,*transport(n,t,u,w))
    print('permutation and transported witness controls passed',flush=True)
    at,sha,rows=catalog(a.catalog)
    by=collections.defaultdict(list)
    for gid,t,c in rows:by[c].append((gid,t))
    git=['git','--git-dir='+str(a.mirror)]
    rev=subprocess.check_output(git+['rev-parse','refs/remotes/upstream/main'],text=True).strip()
    print('catalog',at,'rows',len(rows),'orbits',len(by),'duplicate members',sum(len(x)-1 for x in by.values()),'largest',max(map(len,by.values()),default=0),flush=True)
    count,found,skips=sources(git,rev)
    index={}
    for key,f in found:
        old=index.get(key)
        if old and old['lower']!=f['lower']:raise ValueError('source lower mismatch')
        if old is None or f['bytes']<old['bytes']:index[key]=f
    leads=[]
    for key,items in by.items():
        if key not in index:continue
        for gid,t in items:
            if t==index[key]['table']:continue
            leads.append(dict(gid=gid,table=t,fact=index[key]))
    result=dict(catalog_at=at,source_sha256=sha,revision=rev,rows=len(rows),orbits=len(by),duplicates=sum(len(x)-1 for x in by.values()),scanned=count,recognized=len(found),source_orbits=len(index),skips=skips,leads=leads)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print({k:v for k,v in result.items() if k!='leads'},'leads',len(leads),flush=True)
if __name__=='__main__':main()

"""Independent forward finite reachability crosschecks."""
import itertools,subprocess,random,time,json
from pathlib import Path

def input_tables(n,m):
    return [sum(1<<(i*m+j) for i in range(n) for j in range(m) if (i==x if x<n else j==x-n)) for x in range(n+m)]

def forward(n,m,k,relax):
    full=(1<<(n*m))-1
    canon=lambda x:min(x,full^x) if relax else x
    states={frozenset(map(canon,input_tables(n,m)))}
    reachable=[]
    for d in range(k+1):
        reachable.append(set().union(*states))
        if d==k:break
        nxt=set(states)
        for state in states:
            candidates={0,full}
            for a,b in itertools.combinations(state,2):
                candidates.update((a&b,a|b))
                if relax:candidates.update((a&~b,b&~a))
            if not relax:candidates.update(full^a for a in state)
            for z in map(canon,candidates):
                if z not in state:nxt.add(state|{z})
        states=nxt
    return reachable

def audit_path(n,m,t,k,lines):
    values=input_tables(n,m);full=(1<<(n*m))-1
    gates=[]
    for line in lines:
        op,a,b,z=map(int,line.split())
        assert a in values and (op==2 or b in values)
        assert z==(a&b if op==0 else a|b if op==1 else full^a)
        gates.append((op,values.index(a),values.index(b) if op!=2 else None))
        values.append(z)
    assert t in values and len(gates)<=k
    out=values.index(t)
    for r in range(n*m):
        v=[int(r//m==i) for i in range(n)]+[int(r%m==j) for j in range(m)]
        for op,a,b in gates:v.append((v[a]&v[b]) if op==0 else (v[a]|v[b]) if op==1 else 1-v[a])
        assert v[out]==t>>r&1

def run(name,txt):
    p=subprocess.run(['./'+name],input=txt,text=True,capture_output=True,check=True,timeout=10)
    return p.stdout.splitlines()

if __name__=='__main__':
    rng=random.Random(661);counts={}
    for n,m,kmax in [(2,2,4),(2,3,3),(3,3,3)]:
        full=(1<<(n*m))-1
        targets=list(range(1,full))
        if n==m==3:
            targets=rng.sample(targets,70)
        for relax in (0,1):
            reach=forward(n,m,kmax,relax)
            total=0
            for t in targets:
                for k in range(kmax+1):
                    actual=(min(t,full^t) if relax else t) in reach[k]
                    for name in ('matrix_live',) if relax else ('matrix_paid','matrix_live'):
                        txt=f'{n} {m} {k} {relax} 1000000 {t}\n' if name=='matrix_live' else f'{n} {m} {k} 1000000 {t}\n'
                        lines=run(name,txt)
                        status=lines[0].split()[0]
                        assert status==('found' if actual else 'none'),(name,n,m,k,t,status,actual)
                        if name=='matrix_paid' and actual:audit_path(n,m,t,k,lines[1:])
                        total+=1
                    if not relax:
                        pp=[(i,j) for i in range(n*m) if t>>i&1 for j in range(n*m) if not t>>j&1]
                        txt=f'{n} {m} {k} 1000000 {t} {len(pp)}\n'+'\n'.join(f'{a} {b}' for a,b in pp)+'\n'
                        lines=run('matrix_tree',txt)
                        assert lines[0].split()[0]==('found' if actual else 'none'),(n,m,k,t,actual)
                        total+=1
            counts[f'{n}x{m}:relax={relax}']=total
            print(n,m,relax,total,'passed',flush=True)
    Path('controls.json').write_text(json.dumps(counts,indent=2)+'\n')
    print('all',sum(counts.values()),flush=True)

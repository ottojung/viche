"""Numerical screen of small bipartite promise circuits, no proof receipt."""
import itertools,json,subprocess,time
from pathlib import Path
P=Path(__file__).resolve().parent

def initial(n):
    return [sum(1<<(n*i+j) for j in range(n)) for i in range(n)]+[sum(1<<(n*i+j) for i in range(n)) for j in range(n)]

def orbit(t,n):
    return min(sum(((t>>(n*i+j))&1)<<(n*p[i]+q[j] if not tr else n*q[j]+p[i])
                   for i in range(n) for j in range(n))
               for p in itertools.permutations(range(n)) for q in itertools.permutations(range(n)) for tr in (0,1))

def search(n,t,k,h,cap=5000000,seconds=15):
    try:
        r=subprocess.run([str(P/'promise-paid')],input=f'{n} {k} {h} {cap} {t:x}\n',capture_output=True,text=True,timeout=seconds,check=True)
    except subprocess.TimeoutExpired:return {'status':'timeout'}
    rows=r.stdout.splitlines()
    state,nodes,hits=rows[0].split()
    res=dict(status=state,nodes=int(nodes),hits=int(hits))
    if state=='found':
        masks=initial(n);g=[];full=(1<<(n*n))-1
        for row in rows[1:]:
            op,x,y,z=row.split();x,y,z=map(lambda v:int(v,16),(x,y,z))
            assert x in masks
            a=masks.index(x)
            if op=='n':
                assert z==full^x;g.append(('not',[a]))
            else:
                assert y in masks and z==(x&y if op=='a' else x|y)
                g.append(('and' if op=='a' else 'or',[a,masks.index(y)]))
            masks.append(z)
        assert t in masks
        res['witness']=[g,masks.index(t)]
    return res

def main():
    n=3;full=(1<<(n*n))-1
    reps=sorted({orbit(t,n) for t in range(1,full)})
    out=[]
    for t in reps:
        a=None;b=None;unknown=False;tests=[]
        for k in range(9):
            r=search(n,t,k,0);tests.append([k,0,r])
            if r['status']=='found':a=k;break
            if r['status']!='none':unknown=True;break
        if a is not None:
            for total in range(max(0,a-2)+1):
                for h in range(min(total,4)+1):
                    r=search(n,t,total-h,h);tests.append([total-h,h,r])
                    if r['status']=='found':b=total;break
                    if r['status']!='none':unknown=True
                if b is not None:break
        row=dict(table=t,mono=a,general=b,unknown=unknown,tests=tests)
        out.append(row);print(t,a,b,unknown,flush=True)
        (P/'promise-small-results.json').write_text(json.dumps(out,indent=2))
    print('classes',len(out),'separations',[(r['table'],r['mono'],r['general']) for r in out if r['general'] is not None],flush=True)
if __name__=='__main__':main()

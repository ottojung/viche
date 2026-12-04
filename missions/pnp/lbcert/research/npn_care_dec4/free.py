"""Bounded free-complement search followed by optimal paid phase assignment.
Research only: no claim of a lower bound from capped search."""
import json,sys,time,subprocess
from pathlib import Path
import npn
from decomp import from_steps,compile_expr
from missions.pnp.lbcert.generators.hcsreuse import gen
def decreases(t,n):
    d=[0]*(1<<n)
    for v in range(1<<n):
        for i in range(n):
            if v>>i&1:
                u=v^(1<<i);d[v]=max(d[v],d[u]+int(bool(t>>u&1) and not(t>>v&1)))
    return max(d).bit_length()
def solve(n,t,k):
    minnot=decreases(t,n)
    if not minnot:minnot=0
    rows=[]
    for b in range(n-1,k-minnot+1):
        st=time.monotonic()
        try:
            p=subprocess.run(['./binary_live'],input=f'{n} {b} 2000000 {t:x}\n',text=True,capture_output=True,timeout=20)
        except subprocess.TimeoutExpired:
            rows.append({'binary':b,'status':'timeout','seconds':time.monotonic()-st});continue
        if p.returncode:rows.append({'binary':b,'status':'error','diagnostic':p.stderr[:100]});continue
        ls=p.stdout.splitlines();h=ls[0].split();row=dict(binary=b,status=h[0],nodes=int(h[1]),seconds=time.monotonic()-st);rows.append(row)
        if h[0]=='found':
            steps=[]
            for l in ls[1:]:
                x,y,op,z=l.split();steps.append([int(x,16),int(y,16),int(op),int(z,16)])
            expr=from_steps(n,t,steps);s=compile_expr(n,expr)
            sol=npn.transport(n,s,tuple(range(n)),(0,)*n,0,k)
            row['steps']=steps;row['solution']=sol
            if sol is not None:
                assert gen.valid((n,t,k),sol);return sol,rows
    return None,rows
def main():
    targets=json.loads(Path('npn-results.json').read_text())['targets']
    # prioritize recently offered high point targets
    out=[]
    for gid,(q,stmt,pts) in sorted(targets.items(),key=lambda x:-x[1][2])[:12]:
        n,t,k=q;sol,rows=solve(n,t,k)
        print(gid,k,[(r['binary'],r['status'],r.get('nodes')) for r in rows],len(sol[0]) if sol else None,flush=True)
        out.append(dict(id=gid,table=t,bound=k,statement=stmt,points=pts,solution=sol,attempts=rows))
        Path('free-results.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

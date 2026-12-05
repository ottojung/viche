import json,subprocess,time,os
from pathlib import Path
t=5739452190
def sub(rows,cols):
    return sum(((t>>(6*r+c))&1)<<(i*len(cols)+j) for i,r in enumerate(rows) for j,c in enumerate(cols))
cases=[]
for n,k in [(4,7),(4,8),(4,9),(5,10),(5,11),(6,13)]:
    a=list(range(n));cases.append((n,n,k,sub(a,a),1,100000))
out=[]
for case in cases:
    n,m,k,t,u,lim=case
    for mode,cap,lo,hi in [(3,0,3,12),(4,12000,5,7),(4,30000,5,8)]:
        st=time.monotonic()
        inp=f'{n} {m} {k} {lim} {t} {u} {mode} {(1<<(n+m))-1}\n'
        try:
            p=subprocess.run(['./paid36-ro'],input=inp,text=True,capture_output=True,timeout=35,env={**os.environ,'RO_LIMIT':str(cap),'RO_MIN_N':str(lo),'RO_MAX_N':str(hi)})
            lines=p.stdout.splitlines()
            assert p.returncode==0 and lines
            h=lines[0].split()
            if h[0]=='found':
                from controls import inputs
                ws=set(inputs(n,m));full=(1<<(n*m))-1;nu=0
                for l in lines[1:]:
                    op,x,y,z=map(int,l.split());assert x in ws and (op==2 or y in ws)
                    assert z==(x&y if op==0 else x|y if op==1 else full^x);ws.add(z);nu+=op==2
                assert t in ws and len(lines)-1<=k and nu<=u
            result=dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),starts=int(h[3]),partition_prunes=int(h[4]),stats=p.stderr.strip())
        except subprocess.TimeoutExpired:result={'status':'timeout'}
        row=dict(case=case,mode=mode,cap=cap,lo=lo,hi=hi,seconds=round(time.monotonic()-st,4),**result)
        print(row,flush=True);out.append(row);Path('bench-ro-results.json').write_text(json.dumps(out,indent=2)+'\n')
    done={r['status'] for r in out[-3:] if r['status'] in ('found','none')}
    assert len(done)<=1

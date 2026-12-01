import json,subprocess,collections,time,concurrent.futures
from pathlib import Path
from live_bench import run
def witness(t,k):
    p=subprocess.run(['./matrix_witness'],input=f'5 5 {k} 0 10000000 {t}\n',text=True,capture_output=True,check=True,timeout=40)
    lines=p.stdout.splitlines();info=lines[0].split()
    if info[0]!='found':return dict(status=info[0])
    vals=[sum(1<<(i*5+j) for i in range(5) for j in range(5) if (i==x if x<5 else j==x-5)) for x in range(10)]
    gates=[]
    for line in lines[1:]:
        op,a,b,z=map(int,line.split())
        x=vals.index(a);y=vals.index(b) if op!=2 else x
        assert z==(a&b if op==0 else a|b if op==1 else ((1<<25)-1)^a)
        gates.append((('and','or','not')[op],[x,y] if op!=2 else [x]));vals.append(z)
    out=vals.index(t)
    assert len(gates)<=k
    from missions.pnp.lbcert.generators.promise import gen as p
    sol=(gates,out);prob=('matrix',5,5,k,t,'FanInTwo')
    assert p.valid(prob,sol)
    return dict(status='found',witness=sol,upper=len(gates),nodes=int(info[1]))
def item(r):
    if r['upper'] is not None:k=r['upper']
    else:k=r['lower']
    try:w=witness(r['table'],k)
    except subprocess.TimeoutExpired:w=dict(status='timeout')
    return dict(id=r['id'],table=r['table'],lower=r['lower'],k=k,**w)
if __name__=='__main__':
    rows=json.load(open('live-results.json'));out=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
        for r in e.map(item,rows):
            out.append(r);print(r['id'],r['lower'],r.get('upper'),r['status'],flush=True)
            Path('recovered.json').write_text(json.dumps(out,indent=2)+'\n')
    print('final',collections.Counter(r['status'] for r in out),flush=True)

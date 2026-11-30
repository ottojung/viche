import argparse,collections,hashlib,json,pathlib,sys,time
from interval import Solver,library_index,replay
P=pathlib.Path(__file__).resolve().parent.parent/'value_factor'
sys.path.insert(0,str(P))
from factoring import synthesize,decreasing
from rewrite import rewrite
p=argparse.ArgumentParser()
p.add_argument('input',type=pathlib.Path)
p.add_argument('output',type=pathlib.Path)
p.add_argument('--seconds',type=float,default=3)
p.add_argument('--depth',type=int,default=3)
p.add_argument('--width',type=int,default=2)
p.add_argument('--splits',type=int,default=5)
a=p.parse_args()
raw=a.input.read_bytes();rows=json.loads(raw)['rows']
for n in range(1,7):library_index(n,a.depth)
solvers=[Solver(a.width,a.depth,False,a.splits),Solver(a.width,a.depth,True,a.splits)]
counts=collections.Counter();out=[];start=time.monotonic()
for j,r in enumerate(rows):
    n=r.get('n',7);t=r['table'];old=r.get('witness')
    if old is not None and not replay(n,t,*old):raise ValueError('historical baseline mismatch')
    floor=max(r.get('lower') or 0,r.get('binary_floor') or 0)
    w=(decreasing if t&1 else synthesize)(t,n,seconds=.25,trials=32)
    if w:
        w=rewrite(n,*w,seconds=.25)
        if not replay(n,t,*w):raise ValueError('baseline replay')
        if old is None or len(w[0])<len(old[0]):old=w
    base=len(old[0]) if old else None
    counts['rows']+=1
    if base==floor:counts['baseline_match']+=1
    res=[None,None];ts=[0.,0.]
    # No extra search for cases already at the source-backed floor.
    if base!=floor:
        for i in ([0,1] if j%2==0 else [1,0]):
            clock=time.process_time()
            w=solvers[i].witness(n,t,a.seconds)
            if w:
                w=rewrite(n,*w,seconds=.25)
                if not replay(n,t,*w):raise ValueError('paired replay')
                if len(w[0])<floor:raise ValueError('contradicts floor')
            res[i]=w;ts[i]=time.process_time()-clock
            if w is None:counts[f'timeout_{i}']+=1
            elif base is None or len(w[0])<base:
                counts[f'improve_{i}']+=1
                if len(w[0])==floor:counts[f'match_{i}']+=1
        sizes=[len(w[0]) if w else None for w in res]
        if all(k is not None for k in sizes):
            counts['paired']+=1
            if sizes[1]<sizes[0]:counts['interval_wins']+=1
            elif sizes[0]<sizes[1]:counts['closure_wins']+=1
            else:counts['ties']+=1
        out.append(dict(gid=r['gid'],n=n,table=t,baseline=base,floor=floor,sizes=sizes,cpu=ts,witnesses=res))
    if j%20==19 or j==len(rows)-1:
        summary=dict(input_sha256=hashlib.sha256(raw).hexdigest(),seconds=round(time.monotonic()-start,2),counts=dict(counts),cache=[str(s.solve.cache_info()) for s in solvers],rows=out)
        a.output.write_text(json.dumps(summary,indent=2)+'\n')
        print(j+1,{k:v for k,v in summary.items() if k!='rows'},flush=True)

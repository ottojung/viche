"""Large accepted matrix: bounded exact care alias/complement replacement."""
import argparse,collections,json,random,re,subprocess,time,sys
from pathlib import Path
import signed_care as s

def load(mirror,rev,gid):
    path=f'lean/PEqualNP/Outside/L_meta_{gid}.lean';cmd=['git','--git-dir='+str(mirror)]
    blob=subprocess.check_output(cmd+['rev-parse',rev+':'+path],text=True).strip()
    src=subprocess.check_output(cmd+['show',rev+':'+path],text=True)
    if re.search(r'[\u0400-\u052f]',src):raise ValueError('unsupported source language')
    rows=[int(t.strip(),16) for t in re.search(r'\(\(\[(0x[0-9a-f, x]+)\] : List ℕ\)',src)[1].split(',')]
    g=[(int(op=='true'),int(a),int(b)) for op,a,b in re.findall(r'\((true|false),(\d+),(\d+)\)',src.split('def witness')[0])]
    n=len(rows);o=2*n+len(g)-1;full=(1<<(n*n))-1
    assert s.evaluate(s.matrix_inputs(n),g,full)[o]==sum(x<<(i*n) for i,x in enumerate(rows))
    return blob,rows,g,o

def run(rows,g,o,seconds,seed,out):
    n=len(rows);inp=s.matrix_inputs(n);full=(1<<(n*n))-1;target=s.evaluate(inp,g,full)[o]
    # Literal accepted circuit is bounded and topological; Python depth
    # bound permits the existing finite DAG rebuild on a long OR chain.
    sys.setrecursionlimit(max(3000,2*len(g)+100))
    g,o=s.rebuild(inp,g,o,full);rng=random.Random(seed);end=time.monotonic()+seconds
    attempts=0;changes=0;passes=0;history=[]
    def save():
        out.write_text(json.dumps(dict(cost=len(g),gates=g,output=o,attempts=attempts,changes=changes,passes=passes,history=history,rows=rows))+'\n')
    save()
    while time.monotonic()<end:
        passes+=1;v=s.evaluate(inp,g,full);c=s.cones(len(inp),g)
        order=list(range(len(inp),len(v)));rng.shuffle(order);changed=False
        # Prioritize more private gates, but don't repeatedly optimize the
        # same massive output cone without a useful matching divisor.
        order.sort(key=lambda i:-(c[i].bit_count()**.5+rng.random()*4))
        for cut in order:
            if time.monotonic()>=end:break
            attempts+=1
            f=s.fixed(len(inp),g,o,cut)
            care=s.evaluate(inp,g,full,(cut,0))[o]^s.evaluate(inp,g,full,(cut,full))[o]
            want=v[cut]&care;best=None;cost=len(g)
            for i,x in enumerate(v):
                if c[i]>>(cut-len(inp))&1:continue
                masked=x&care
                if masked!=want and care^masked!=want:continue
                extra=0 if masked==want else 1
                cc=(f|c[i]).bit_count()+extra
                if cc<cost:cost=cc;best=i if extra==0 else (2,i,i)
            if best is not None:
                ng,no=s.rebuild(inp,g,o,full,cut,best)
                assert s.evaluate(inp,ng,full)[no]==target
                if len(ng)<len(g):
                    history.append(dict(before=len(g),after=len(ng),cut=cut,attempt=attempts))
                    g,o=ng,no;changes+=1;changed=True;save()
                    print('best',len(g),'attempts',attempts,flush=True);break
            if attempts%100==0:print('progress',len(g),attempts,flush=True)
        if not changed:break
    save();print('final',len(g),attempts,changes,passes,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('mirror');p.add_argument('revision');p.add_argument('gid',type=int);p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=120)
    a=p.parse_args();blob,rows,g,o=load(a.mirror,a.revision,a.gid)
    print('source',a.revision,blob,len(g),collections.Counter(x[0] for x in g),flush=True)
    run(rows,g,o,a.seconds,17,a.output)
    d=json.loads(a.output.read_text());d.update(revision=a.revision,blob=blob,source=a.gid);a.output.write_text(json.dumps(d)+'\n')
if __name__=='__main__':main()

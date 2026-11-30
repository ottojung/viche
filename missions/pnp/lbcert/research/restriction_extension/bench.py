"""Evaluate lift-and-insert against a pinned checked six-input corpus."""
import argparse,collections,json,random,subprocess,sys,time
from pathlib import Path
from functools import lru_cache
from extend import extract,solve,replay
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'value_seven'),str(HERE.parent/'value_exact')]
import census7
import emit7
import lease_route
from missions.pnp import validate

def run(a):
    rev,num,facts,skips=census7.accepted(a.mirror,a.revision,cache=a.cache)
    F=census7.Floors(facts)
    index=collections.defaultdict(list)
    for f in facts:
        if f['kind']=='exact' and f['n']==6:
            index[F.orbits.canon(f['table'],6)].append(f)
    print('index',rev,num,len(facts),len(index),flush=True)
    @lru_cache(300)
    def witnesses(blob,t,k):
        src=subprocess.check_output(['git','--git-dir='+a.mirror,'cat-file','blob',blob],text=True,timeout=15)
        return extract(src,6,t,k)
    doc=json.loads(Path(a.catalog).read_text())
    rows=census7.offered(doc);random.Random(20261130).shuffle(rows)
    rows=rows[:a.limit]
    counts=collections.Counter();out=[];start=time.monotonic()
    for q in rows:
        t=q['table'];gid=q['gid'];best,chain=census7.low(F,t)
        b=lease_route.binary_bound(t)
        counts['cases']+=1
        if b is not None and best<b:counts['binary_stronger']+=1;continue
        if not chain or chain[-1]['kind']!='source' or len(chain)!=2:continue
        counts['restriction_sources']+=1
        # Try ALL equal-bound six-input children, not merely the first one.
        found=None
        for p in range(7):
            if found:break
            for sign in (False,True):
                child=census7.restrict(t,p,sign,7)
                for f in index.get(F.orbits.canon(child,6),()):
                    if f['lower']+1!=best:continue
                    for w in witnesses(f['blob'],f['table'],f['lower']):
                        counts['source_witnesses']+=1
                        lifted=solve(7,t,p,sign,f['table'],w,seconds=.08)
                        if lifted:
                            found=(p,sign,f,lifted);break
                    if found:break
                if found:break
        if found:
            p,sign,f,w=found;child=census7.restrict(t,p,sign,7)
            if replay(7,*w)!=t:raise AssertionError
            counts['upper_matches']+=1
            result=dict(q,upper=best,lower=best,witness=w,chain=[
                dict(kind='restriction',table=t,n=7,i=p,b=sign,child=child),
                dict(kind='source',table=child,n=6,fact=f)])
            baseline=lease_route.portfolio(t,.6,b)
            result['baseline_upper']=len(baseline[0]) if baseline else None
            counts['added_vs_fast']+=result['baseline_upper']!=best
            try:
                meta,raw,digest=emit7.build(a.mirror,rev,result)
                result.update(static=True,sha256=digest,bytes=len(raw))
                counts['static']+=1
            except (ValueError,validate.InvalidCandidate) as e:result.update(static=False,error=str(e)[:300])
            out.append(result);print('MATCH',gid,best,result['baseline_upper'],result['static'],flush=True)
        if counts['cases']%25==0:print(dict(counts),round(time.monotonic()-start,1),flush=True)
        Path(a.output).write_text(json.dumps(dict(revision=rev,catalog_at=doc.get('updated_at'),
            counts=dict(counts),rows=out,seconds=time.monotonic()-start),indent=2)+'\n')
    print(dict(counts),round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mirror');p.add_argument('catalog');p.add_argument('output')
    p.add_argument('--revision',default='refs/remotes/upstream/main')
    p.add_argument('--cache');p.add_argument('--limit',type=int,default=400)
    run(p.parse_args())

"""Bounded local exact-value source replenishment, never a proof-of receipt."""
import argparse,collections,json,sys,time
from pathlib import Path
from missions.pnp import competition,config,exact_target,gitctl,publication_history,value,validate,value_research
ROOT=value_research.ENGINE.parent
sys.path.insert(0,str(ROOT/'value_seven'))
import lease_route as lr
from census import QueryFloors,accepted
from census7 import low,audit,offered,unate
sys.path.insert(0,str(ROOT/'restriction_extension'))
import extend
from interval import Solver

def rows(catalog):
    return [r for r in offered(dict(gaps=list(catalog.values())))
            if catalog[r['gid']].get('held_now') is False]

def screen(queue,limit,observe=None):
    """Bounded indexed competition screening; unknown is not free.

    Read-only, never desk acquisition. Preserve original order within
    the selected bounded prefix; check only enough to fill a search run.
    """
    observe=observe or competition.observe
    width=getattr(competition,"EXACT_BATCH",competition.MAX_BATCH)
    cap=min(len(queue),2*limit,5*width)
    selected=[];counts={}
    for off in range(0,cap,width):
        group=queue[off:min(cap,off+width)]
        result=observe([q["gid"] for q in group])
        for q in group:
            g=q["gid"];c=result.get(g)
            if type(c) is int and c>=0:counts[g]=c
            if type(c) is int and c==0:selected.append(q)
        if len(selected)>=limit:break
    return selected[:limit],counts


def candidate(q,floor,facts,mirror,rev,solver):
    t=q['table'];b=lr.binary_bound(t);l,chain=low(floor,t)
    lower=max(l,b or 0)
    w=lr.portfolio(t,.6,lower);baseline=len(w[0]) if w else None
    method='portfolio'
    if baseline!=lower:
        u=solver.witness(7,t,seconds=1.2)
        if u:
            u=lr.rewrite.rewrite(7,*u,seconds=.12)
            if not audit(t,*u):raise ValueError('invalid interval witness')
            if w is None or len(u[0])<len(w[0]):w=u;method='interval'
    if w is None or len(w[0])>lower:
        u=lr.decomposition(t,lower,1.2)
        if u:w=u;method='decomposition'
    if (w is None or len(w[0])>lower) and l==lower:
        u=extend.matching(mirror,t,lower,floor,facts,seconds=.7)
        if u:w,chain=u;method='restriction-extension'
    upper=len(w[0]) if w else None
    r=dict(gid=q['gid'],lower=lower,baseline=baseline,upper=upper,method=method)
    if upper is not None and (upper<lower or not audit(t,*w)):
        raise ValueError('inconsistent upper witness')
    if upper!=lower:return r,None
    q=dict(q,lower=lower,upper=upper,witness=w,chain=chain,polarity=unate(t))
    try:
        if upper==b:meta,raw,digest=lr.binary.build(q)
        elif chain and chain[-1]['kind']=='source':meta,raw,digest=lr.emit7.build(mirror,rev,q)
        else:raise ValueError('no checked leaf')
        if validate.validate(meta,raw)!=digest:raise ValueError('digest mismatch')
        r.update(digest=digest,bytes=len(raw))
        return r,raw
    except (ValueError,validate.InvalidCandidate) as e:
        r['emit_error']=str(e)[:200];return r,None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--mirror',default=gitctl.MIRROR)
    p.add_argument('--limit',type=int,default=40)
    p.add_argument('--seconds',type=float,default=180)
    p.add_argument('--stage',action='store_true',help='admit source only through the canonical audit')
    p.add_argument('--screen-rivals',action='store_true',help='screen indexed rivals even in research-only mode')
    p.add_argument('--cache',type=Path,default=Path(config.CACHE_DIR)/"value-corpus.json",
                   help='shared versioned corpus cache; use a private path for isolated research')
    a=p.parse_args()
    if not 1<=a.limit<=200 or not 1<=a.seconds<=900:p.error('bounded limit/seconds required')
    start=time.monotonic();catalog=exact_target.catalogue(time.time())
    if not catalog:print('no fresh catalogue');return
    queue=[q for q in rows(catalog) if not publication_history.published(q['gid'])
           and exact_target.value_source(catalog[q['gid']]) is None]
    a.out.mkdir(parents=True,exist_ok=True)
    counts={}
    if a.stage or a.screen_rivals:
        queue,counts=screen(queue,a.limit)
        print('competition observed',len(counts),'selected',len(queue),flush=True)
        if not queue:
            (a.out/'report.json').write_text(json.dumps(dict(rows=[],competition=counts),indent=2)+'\n')
            return
    rev,num,facts,skips=accepted(a.mirror,'refs/remotes/upstream/main',cache=a.cache)
    floor=QueryFloors(facts);solver=Solver(width=2,interpolation=False,max_splits=5)
    report=dict(revision=rev,files=num,facts=len(facts),competition=counts,rows=[])
    prepared=[]
    for q in queue[:a.limit]:
        if time.monotonic()-start>=a.seconds:break
        r,raw=candidate(q,floor,facts,a.mirror,rev,solver);report['rows'].append(r)
        if raw is not None:
            path=a.out/Path(value.file_for(q['gid'],r['lower'])).name
            path.write_bytes(raw);prepared.append((q['gid'],path,r))
        (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if a.stage:
        clear,_=screen([dict(gid=gid) for gid,_,_ in prepared],len(prepared)) if prepared else ([],{})
        clear={q['gid'] for q in clear}
        live=exact_target.catalogue(time.time())
        for gid,path,r in prepared:
            if gid not in clear:continue
            q=live.get(gid)
            if not q or q.get('offerable_now') is not True or q.get('held_now') is not False or q.get('pr_open')!=0:continue
            if publication_history.published(gid) or value.packet(q)!=value.packet(catalog[gid]):continue
            try:
                exact_target.stage(q,path.read_bytes(),a.mirror,rev)
                r['staged']=True
            except (ValueError,validate.InvalidCandidate) as e:r['stage_error']=str(e)[:200]
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('searched',len(report['rows']),'generated',len(prepared),'staged',
          sum(x.get('staged',False) for x in report['rows']),flush=True)

if __name__=='__main__':main()

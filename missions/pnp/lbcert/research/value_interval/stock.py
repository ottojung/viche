"""Bounded local exact-value source replenishment, never a proof-of receipt."""
import argparse,collections,json,sys,time
from pathlib import Path
from missions.pnp import exact_target,gitctl,publication_history,value,validate,value_research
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

def candidate(q,floor,facts,mirror,rev,solver):
    t=q['table'];b=lr.binary_bound(t);l,chain=low(floor,t)
    lower=max(l,b or 0)
    lower,chain=lr.emit7.diagonal_bound(t,floor,lower,chain)
    w=lr.portfolio(t,.6,lower);baseline=len(w[0]) if w else None
    method='diagonal' if chain and chain[0]['kind']=='diagonal' else 'portfolio'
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
    a=p.parse_args()
    if not 1<=a.limit<=200 or not 1<=a.seconds<=900:p.error('bounded limit/seconds required')
    start=time.monotonic();catalog=exact_target.catalogue(time.time())
    if not catalog:print('no fresh catalogue');return
    queue=[q for q in rows(catalog) if not publication_history.published(q['gid'])
           and exact_target.value_source(catalog[q['gid']]) is None]
    a.out.mkdir(parents=True,exist_ok=True)
    rev,num,facts,skips=accepted(a.mirror,'refs/remotes/upstream/main',cache=a.out/'corpus.json')
    floor=QueryFloors(facts);solver=Solver(width=2,interpolation=False,max_splits=5)
    report=dict(revision=rev,files=num,facts=len(facts),rows=[])
    prepared=[]
    for q in queue[:a.limit]:
        if time.monotonic()-start>=a.seconds:break
        r,raw=candidate(q,floor,facts,a.mirror,rev,solver);report['rows'].append(r)
        if raw is not None:
            path=a.out/Path(value.file_for(q['gid'],r['lower'])).name
            path.write_bytes(raw);prepared.append((q['gid'],path,r))
        (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if a.stage:
        live=exact_target.catalogue(time.time())
        for gid,path,r in prepared:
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

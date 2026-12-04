import json,collections,sys,time,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(root/'missions/pnp/lbcert/research/value_exact'))
from census import accepted,Orbits,active,compress,restrict,FULL
m='/var/lib/lubko/wd/viche-state/pnp/cache/fork.git'
def dual(t,n):
 return sum((1-(t>>((1<<n)-1-x)&1))<<x for x in range(1<<n))
def main():
 now=time.monotonic()
 # Own cache; no production state writes.
 rev,files,facts,skips=accepted(m,'refs/remotes/upstream/main',cache='value-corpus.json')
 print('census',rev,files,len(facts),skips,round(time.monotonic()-now,1),flush=True)
 orb=Orbits();index={}
 for f in facts:
  if f['kind']!='exact':continue
  key=orb.canon(f['table'],f['n'])
  if key not in index or f['bytes']<index[key]['bytes']:index[key]=f
 d=json.load(open('sketch-snapshot.json'));rows=[]
 for q in d['rows']:
  r=q['packet']
  if not r.get('offerable_now') or r.get('held_now') or r.get('pr_open')!=0:continue
  t=int(r['title'].split('table ')[1].split()[0]);u=r['value_max']
  hits=[]
  for mode,v in [('direct',t),('dual',dual(t,6))]:
   f=index.get(orb.canon(v,6))
   if f:hits.append(dict(mode=mode,**f))
  for i in range(6):
   for b in (0,1):
    z=restrict(t,i,b,6)
    if len(active(z,5))!=5:continue
    for mode,v in [('restrict',z),('restrict-dual',dual(z,5))]:
     f=index.get(orb.canon(v,5))
     if f:hits.append(dict(mode=mode,i=i,b=b,**f))
  if hits:
   rows.append(dict(id=r['id'],upper=u,table=t,hits=hits,packet=r))
   print(r['id'],u,[(x['mode'],x['lower'],x['source']) for x in hits],flush=True)
 print('total hits',len(rows),'matches',sum(any(x['mode'] in ('direct','dual') or x['lower']+1==r['upper'] for x in r['hits']) for r in rows))
 Path('transfer-results.json').write_text(json.dumps(dict(rev=rev,rows=rows),indent=2)+'\n')
if __name__=='__main__':main()

"""Continue the 4x4 catalogue on the unresolved budget-9 classes."""
import json,concurrent.futures
from pathlib import Path
from scan import solve
def item(r):
 t=r['table'];a=dict(r,trials=list(r['trials']))
 for k in range(r['lower'],12):
  x=solve(t,4,4,k,seconds=35,cap=1200000);a['trials'].append(dict(k=k,**x))
  if x['status']=='none':a['lower']=k+1
  elif x['status']=='found':
   a.update(upper=x['upper'],witness=x['witness']);break
  else:break
 return a
if __name__=='__main__':
 rows=json.load(open('core-results.json'))
 pending=[r for r in rows if r['upper'] is None]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  results={x['table']:x for x in e.map(item,pending)}
 merged=[results.get(x['table'],x) for x in rows]
 Path('core-complete.json').write_text(json.dumps(merged,indent=2)+'\n')
 print('complete',sum(x['upper']==x['lower'] for x in merged),len(merged))

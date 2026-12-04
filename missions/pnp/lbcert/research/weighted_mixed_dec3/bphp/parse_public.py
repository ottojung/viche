"""Recover the public ordinary-resolution control and replay every line."""
import re,subprocess,json
from pathlib import Path
from bphp_drup import php,audit
m='/var/lib/lubko/wd/viche-state/pnp/cache/fork.git'
src='lean/PEqualNP/Outside/L_pcx_137.lean'
s=subprocess.check_output(['git','--git-dir='+m,'show','refs/remotes/upstream/main:'+src],text=True)
lines=[]
for m in re.finditer(r'def l(\d+) : LC := (.*?)\ndef p\1 : List LC :=.*?\ntheorem d\1 : IsLinDerivation F p\1 :=\n(.*?)(?=\ndef l\d+ :|\nend )',s,re.S):
 i=int(m[1]);assert i==len(lines);v=m[2];d=m[3]
 if v.startswith('linOfClause'):
  a,b,h=map(int,re.search(r'inputClause (\d+) (\d+) (\d+)',v).groups())
  c=[(2*p+k+1)*(-1 if h>>k&1 else 1) for p in (a,b) for k in range(2)];why=None
 else:
  c=[(2*int(p)+int(k)+1)*(1 if x=='true' else -1) for p,k,x in re.findall(r'\(\{\((\d+),(\d+)\)\} : Finset V\),(true|false)',v)]
  a,b=map(int,re.search(r'\(C := l(\d+)\) \(D := l(\d+)\)',d).groups())
  p,k=map(int,re.search(r'⟨\(\{\((\d+),(\d+)\)\} : Finset V\)',d).groups())
  why=(b,a,2*p+k+1) # false in C and true in D
 lines.append((sorted(c),why))
assert audit(lines,5,2)==156
Path('public156.json').write_text(json.dumps(dict(source=src,proof=lines,size=len(lines)),indent=2)+'\n')
print('replayed',len(lines))

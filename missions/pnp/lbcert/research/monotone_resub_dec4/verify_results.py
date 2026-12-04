"""Independent scalar replay of all committed constructive witness artifacts."""
import json
from pathlib import Path
HERE=Path(__file__).parent
def check(n,t,solution):
    gates,out=solution
    assert type(out)==int and 0<=out<n+len(gates)
    for i,(op,ab) in enumerate(gates,n):
        assert op in ('and','or') and len(ab)==2
        assert all(type(j)==int and 0<=j<i for j in ab)
    observed=0
    for r in range(1<<n):
        w=[bool(r>>j&1) for j in range(n)]
        for op,(a,b) in gates:
            w.append(w[a] and w[b] if op=='and' else w[a] or w[b])
        observed|=int(w[out])<<r
    assert observed==t,(n,t,observed)
    return len(gates)
if __name__=='__main__':
    count=0
    for f in sorted(HERE.glob('*-results.json')):
        rows=json.loads(f.read_text())
        if not isinstance(rows,list):continue
        for row in rows:
            if row.get('solution') is None:continue
            k=check(row.get('n',6),row['table'],row['solution'])
            if 'initial' in row:assert k<=row['initial']
            if 'k' in row:assert k==row['k']
            count+=1
        print(f.name,len(rows))
    print('Independent complete truth-table replay:',count,'witnesses')

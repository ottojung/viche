"""Independent scalar replay and exact-packet static-source checks."""
import copy
import json
import unittest
from pathlib import Path
from emit_matrix import emit,parse
D=Path(__file__).resolve().parent

def data(name):return json.loads((D/name).read_text())

def replay(t,w):
    g,o=w
    assert type(o) is int and 0<=o<10+len(g)
    for i in range(5):
        for j in range(5):
            v=[int(x==i) for x in range(5)]+[int(y==j) for y in range(5)]
            for op,args in g:
                assert all(type(a) is int and 0<=a<len(v) for a in args)
                if op=='not':
                    assert len(args)==1
                    v.append(1-v[args[0]])
                elif op=='and':
                    v.append(int(all(v[a] for a in args)))
                elif op=='or':
                    v.append(int(any(v[a] for a in args)))
                else:raise ValueError(op)
            assert v[o]==t>>(5*i+j)&1,(t,i,j,w)

def expr_value(expr,row,col):
    i=0;gates=0
    def rec():
        nonlocal i,gates
        if expr[i]=='x':
            i+=1;x=int(expr[i]);i+=1
            return int(row==x if x<5 else col==x-5)
        assert expr[i]=='(';i+=1
        if expr[i]=='!':
            i+=1;a=1-rec()
        else:
            a=rec();op=expr[i];i+=1;b=rec()
            assert op in ('&','|')
            a=(a&b) if op=='&' else (a|b)
        assert expr[i]==')';i+=1;gates+=1
        return a
    a=rec();assert i==len(expr)
    return a,gates

def records():
    r={x['id']:x for f in ('tree-paid.json','tree-extra.json') for x in data(f) if x['best']}
    for x in data('optimized-pairs.json'):
        if x['best'] and x['id'] in r:
            r[x['id']]['best']=x['best']
    return r

class Tests(unittest.TestCase):
    def test_formula(self):
        b={x['table']:x for x in data('matrix-baseline.json')}
        seen=set();improved=0
        for line in (D/'formula-results.txt').read_text().splitlines():
            t,k,e=line.split(maxsplit=2);t=int(t);k=int(k)
            self.assertNotIn(t,seen);seen.add(t)
            for i in range(5):
                for j in range(5):
                    v,c=expr_value(e,i,j)
                    self.assertEqual(v,t>>(5*i+j)&1)
                    self.assertEqual(c,k)
            improved+=b[t]['upper'] is None or k<b[t]['upper']
        self.assertEqual(len(seen),205)
        print('formula independently replayed',len(seen),'strict improvements',improved,flush=True)

    def test_all_witnesses(self):
        exact=set();checked=0
        for f in ('matrix-baseline.json','recovered.json','paid-results.json'):
            for r in data(f):
                if r.get('witness') is None:continue
                replay(r['table'],r['witness'])
                self.assertEqual(len(r['witness'][0]),r['upper'])
                checked+=1
                if r['lower']==r['upper'] and f!='matrix-baseline.json':
                    exact.add(r['id'])
        self.assertEqual(len(exact),34)
        print('witnesses independently replayed',checked,'distinct numerical exact',len(exact),flush=True)

    def test_static(self):
        packets={x['id']:x['packet'] for x in data('matrix-input.json')}
        r=records();self.assertEqual(len(r),28)
        fast=0;all_results=[]
        for gid,row in sorted(r.items()):
            replay(row['table'],row['witness'])
            raw,digest=emit(packets[gid],row)
            self.assertLess(len(raw),512*1024)
            self.assertEqual(len(digest),64)
            fast+=row['best']['nodes']<=200000
            all_results.append(dict(id=gid,k=row['k'],digest=digest,bytes=len(raw),nodes=row['best']['nodes'],pairs=len(row['best']['pairs'])))
        print('static sources',len(r),'<=200000 node proxy',fast,flush=True)
        # Expose aggregate evidence without writing generated Lean source.
        print(json.dumps(all_results),flush=True)

    def test_refusal(self):
        r=next(iter(records().values()))
        p=next(x['packet'] for x in data('matrix-input.json') if x['id']==r['id'])
        for q in [dict(p,template=p['template'].replace('ReadsBack 10','ReadsBack 9')),
                  dict(p,template=p['template'].replace('C.size ≤','C.size <')),
                  dict(p,value_holes=1)]:
            with self.assertRaises(ValueError):parse(q)
        for x in [dict(r,id='L-meta-0'),dict(r,table=r['table']^1),dict(r,k=0),dict(r,best=None),
                  dict(r,best=dict(r['best'],status='timeout')),dict(r,best=dict(r['best'],pairs=[(0,0)])),
                  dict(r,witness=([],0))]:
            with self.assertRaises(ValueError):emit(p,x)

if __name__=='__main__':unittest.main()

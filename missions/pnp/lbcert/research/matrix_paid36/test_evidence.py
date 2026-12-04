"""Check archived numerical witness and transfer data without desk or Lean operations."""
import json
from census import catalogue,supports
from controls import inputs
from restriction_controls import replay
from transfer import lower_case
def main():
    cls,idx=catalogue()
    mono0=json.load(open('mono-core.json'))
    mono0=mono0['results'] if isinstance(mono0,dict) else mono0
    mono={r['table']:r for r in mono0}
    assert len(cls)==len(mono)==190
    cores={}
    for cap in (1,15):
        rows=json.load(open(f'core-{cap}.json'))
        assert len(rows)==190 and {r['table'] for r in rows}==set(cls)
        for r in rows:
            t=r['table'];assert r['structural']<=r['lower']<=r['upper']<=mono[t]['upper']
            assert r['structural']==min(s.bit_count() for s in supports(t,4,4))-1
            for a in r['trials']:
                if a['status']=='none':assert a['k']+1<=r['lower']
                if a['status']=='found':
                    ws=set(inputs(4,4));n=0
                    for l in a['path']:
                        op,x,y,z=map(int,l.split())
                        assert x in ws and (op==2 or y in ws)
                        assert z==(x&y if op==0 else x|y if op==1 else 65535^x)
                        ws.add(z);n+=op==2
                    assert t in ws and n<=cap and len(a['path'])<=a['k']
            if r['upper']<mono[t]['upper']:
                assert r['witness'] and len(r['witness'])==r['upper']
        cores[cap]={r['table']:r for r in rows}
        print('core',cap,'classes',len(rows),'exact',sum(r['lower']==r['upper'] for r in rows))
    data=json.load(open('transfer-results.json'))
    snap=json.load(open('snapshot.json'))
    assert len(data)==len(snap)==427
    sm={(r['id'],r['kind']):r for r in snap}
    for row in data:
        r=sm[row['id'],row['kind']]
        assert r['table']==row['table']
        cap=1 if r['kind']=='one' else 15
        expected=lower_case(row['table'],cores[cap],idx,mono,row['kind'])
        expected=json.loads(json.dumps(expected))
        assert all(row[k]==v for k,v in expected.items())
        assert row['lower']>row['structural']
    print('transfer rows',len(data),'reproduced')
    c=json.load(open('care-results.json'));assert len(c)==240
    td={r['id']:r for r in data if r['kind']=='one'}
    for r in c:
        w=r['witness'];assert w is not None
        assert replay(6,6,w)==r['table'] and len(w[0])==r['upper']
        assert sum(op=='not' for op,_ in w[0])<=1
        assert r['upper']>=td[r['id']]['lower']
    print('witnesses',len(c),'improved',sum(r['upper']<r['baseline'] for r in c))
    print('PASS archived data; native evidence only')
if __name__=='__main__':main()

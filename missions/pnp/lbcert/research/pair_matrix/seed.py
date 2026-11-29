"""Choose nearby isomorphic source circuits, without assuming equal masks."""
import argparse,json
from pathlib import Path
from census import TRANSFORMS,transform,FULL
from sat import replay

def seeds(records,mask,k):
    ranked=[]
    for r in records:
        w=r.get("witness")
        if not w:continue
        for c,ws in TRANSFORMS:
            t=transform(r["mask"],c)
            distance=min((t^mask).bit_count(),(t^(FULL^mask)).bit_count())
            def wire(i):return ws[i] if i<8 else i
            g=[(op,wire(a),wire(b)) for op,a,b in w["gates"]]
            outs=[wire(x) for x in w["outputs"]]
            assert replay(4,g,outs)==(t,FULL^t)
            ranked.append((distance,abs(len(g)-k),tuple(g)))
    seen=set()
    for dist,delta,g in sorted(ranked):
        if g in seen:continue
        seen.add(g)
        yield g
        if len(seen)>=1000:break

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("census",type=Path);p.add_argument("--mask",type=int,required=True);p.add_argument("--gates",type=int,required=True)
    a=p.parse_args()
    for g in seeds(json.loads(a.census.read_text())["records"],a.mask,a.gates):
        print(len(g),*(x for gate in g for x in gate))

if __name__=="__main__":main()

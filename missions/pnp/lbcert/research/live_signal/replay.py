"""Replay historical constructive results using the independent evaluators."""
from pathlib import Path
import json
from missions.pnp.lbcert.research.value_factor import factoring
from missions.pnp.lbcert.generators.promise import gen

HERE=Path(__file__).resolve().parent

def rows(name):
    return json.loads((HERE/name).read_text())

def main():
    count=0
    for name in ("paid-results.json","interpolation-results.json"):
        for x in rows(name):
            for t in [x]+x.get("tests",[]):
                if t.get("witness") is not None:
                    assert factoring.replay(x["table"],x["n"],*t["witness"])
                    count+=1
    for name in ("promise-exact-three-results.json","promise-small-results.json","promise-four-results.json"):
        for x in rows(name):
            n=4 if name=="promise-four-results.json" else 3
            p=("matrix",n,n,20,x["table"],"FanInTwo")
            ts=[x,x["test"]] if n==4 else ([z[2] for z in x["tests"]] if name=="promise-small-results.json" else x["tests"])
            for t in ts:
                if t.get("witness") is not None:
                    assert gen.valid(p,t["witness"])
                    count+=1
    print("Independent constructive replays:",count)
    assert count==264

if __name__=="__main__":main()

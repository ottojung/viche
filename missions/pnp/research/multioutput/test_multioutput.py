"""Independent small computational checks; no Lean or desk access."""
import itertools
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
import cover_parity as cp
import matching_synth as ms
import small_matrix_gap as sm
import degree_two as dt
import joint_sat as js
P = Path(__file__).parent

def read(name):
    return json.loads((P / name).read_text())

def scalar(v, gates):
    v = list(v)
    for op, a, b in gates:
        assert op in range(5) and 0 <= a < len(v) and 0 <= b < len(v)
        v.append((v[a] & v[b]) if op == 0 else
                 (v[a] | v[b]) if op == 1 else
                 (1-v[a]) if op == 2 else int(op == 4))
    return v

class ResearchTests(unittest.TestCase):
    def test_parity(self):
        for f in sorted(P.glob("parity-*.json")) + sorted(P.glob("rewrite-*.json")) + sorted(P.glob("joint-*.json")):
            d = json.loads(f.read_text())
            w = d["best"]
            if w is None:
                continue
            self.assertEqual(w["cost"], len(w["gates"]))
            a,b,c = d["marks"]
            for x in range(256):
                v = [(x >> i) & 1 for i in range(8)]
                y = scalar(v+[0,1], w["gates"])
                cov = all(v[i] or v[j] for i,j in cp.graph(d["mask"]))
                self.assertEqual(y[w["output"]], cov, (f,x))
                if cov:
                    self.assertEqual(y[w["p"]], v[a]^v[b], (f,x))
                    self.assertEqual(y[w["q"]], v[b]^v[c], (f,x))

    def test_matching(self):
        def pairs(vs):
            if not vs:
                yield ()
                return
            for j in vs[1:]:
                for tail in pairs([k for k in vs[1:] if k != j]):
                    yield ((vs[0],j),)+tail
        edges = list(itertools.combinations(range(6),2))
        for n in (9,15):
            if n == 9:
                terms = [sum(1 << (3*i+j) for i,j in enumerate(p))
                         for p in itertools.permutations(range(3))]
            else:
                terms = [sum(1 << edges.index(e) for e in p)
                         for p in pairs(list(range(6)))]
            self.assertEqual(set(terms),set(ms.TERMS[n]))
            truth = [int(any(x&t == t for t in terms)) for x in range(1<<n)]
            self.assertEqual(ms.specification(n),truth)
            self.assertEqual(len(ms.boundary(n,truth)),21 if n==9 else 106)
            for f in P.glob(f"matching{n}-*.json"):
                d = json.loads(f.read_text())
                if d["gates"] is not None:
                    for x,t in enumerate(truth):
                        self.assertEqual(scalar([(x>>i)&1 for i in range(n)],d["gates"])[-1],t,(f,x))

    def test_matrix(self):
        d=read("matrix3-census.json")
        self.assertEqual(len(d["results"]),26)
        universe={}
        perms=list(itertools.permutations(range(3)))
        for r in d["results"]:
            t=r["table"]
            orbit=sm.orbit(t,3,perms)
            self.assertEqual(len(orbit),r["orbit"])
            self.assertFalse(set(universe)&orbit)
            for x in orbit:
                universe[x]=r
            for mode in ("mono","general"):
                w=r[mode];g,o=w["witness"]
                self.assertEqual(len(g),w["upper"])
                for i,j in itertools.product(range(3),repeat=2):
                    v=scalar([int(k==i) for k in range(3)]+[int(k==j) for k in range(3)],g)
                    self.assertEqual(v[o],(t>>(3*i+j))&1)
                if mode=="mono":
                    self.assertNotIn(2,[op for op,a,b in g])
            self.assertLessEqual(r["mono"]["upper"]-r["general"]["lower"],1)
        self.assertEqual(set(universe),set(range(512)))
        self.assertLessEqual(max(r["mono"]["upper"]-universe[511^t]["mono"]["lower"] for t,r in universe.items()),2)

    def test_degree(self):
        unresolved=set()
        for n,c,l in [(5,7,16),(6,35,266),(7,155,4374)]:
            d=read(f"degree-{n}.json")
            self.assertEqual(d["classes"],c)
            self.assertEqual(d["labelled"],l)
            self.assertEqual([(m,s) for m,s,g in dt.reps(n)],[(r["mask"],r["orbit"]) for r in d["rows"]])
            for r in d["rows"]:
                self.assertTrue(dt.admissible(n,[tuple(e) for e in r["edges"]]))
                self.assertLessEqual(r["lower"],r["upper"])
                if r["status"]=="holds":
                    self.assertGreaterEqual(r["lower"],r["threshold"][1])
                else:
                    self.assertEqual(r["status"],"unresolved")
                    unresolved.add((n,r["mask"]))
        refine=read("degree-refine.json")
        self.assertEqual({(r["n"],r["mask"]) for r in refine},unresolved)
        self.assertEqual(sum(r["result"]=="none" for r in refine),14)
        self.assertEqual(sum(r["result"]=="timeout" for r in refine),9)

    def test_screen(self):
        # Independent forward enumeration of free-complement gate sets,
        # compared to live-wire backward forgetting on all full-support
        # three-input truth tables through three binary gates.
        full=255
        canonical=lambda x:min(x,full^x)
        inputs=tuple(sorted(canonical(sum(1<<x for x in range(8) if x>>i&1)) for i in range(3)))
        states={frozenset(inputs)}
        reachable=[]
        for k in range(4):
            reachable.append(set().union(*states))
            nxt=set()
            if k==3:
                break
            for s in states:
                for a,b in itertools.combinations(s,2):
                    for z in (a&b,a|b,a&~b,b&~a):
                        z=canonical(z)
                        if z and z not in s:
                            nxt.add(s|{z})
            states=nxt
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"screen"
            subprocess.run(["cc","-O2",str(P/"screen128_exact.c"),"-o",str(exe)],check=True)
            for t in range(1,128):
                if not all(any((t>>x&1)!=(t>>(x^(1<<i))&1) for x in range(8)) for i in range(3)):
                    continue
                for k in range(4):
                    q=subprocess.run([str(exe)],input=f"3 {k} 100000 {t:x}\n",text=True,capture_output=True,check=True)
                    self.assertEqual(q.stdout.split()[0],"found" if t in reachable[k] else "none",(t,k))

if __name__=="__main__":
    unittest.main()

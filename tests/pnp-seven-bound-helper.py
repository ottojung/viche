"""Offline integration of the seven-input research portfolio and value binder."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import value, value_research, validate

def packet(t):
    f=f"PEqualNP.MetaComplexity.HasCircuitSize 7 (fun x : Fin 7 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    return dict(id="L-meta-123",kind="value",template=f+" @@VALUE@@ ∧ ∀ t : ℕ, "+f+" t → @@VALUE@@ ≤ t",
                value_holes=2,value_max=20,file_form="lean/PEqualNP/Outside/V_meta_123__k<k>.lean",imports=["PEqualNP.Defs"])

class Tests(unittest.TestCase):
    def test_binary_both_polarities_no_corpus_needed(self):
        for t,k in ((1<<127,6),((1<<127)-1,7)):
            p=packet(t)
            r,raw=value_research.make_candidate(p,"/nonexistent","fixture",.3)
            self.assertEqual(r["status"],"candidate",r)
            self.assertEqual(r["value"],k)
            self.assertEqual(r["method"],"binary")
            self.assertFalse(r["local_lean_checked"])
            exact=value.concrete(p,k)
            self.assertEqual(validate.validate(dict(exact,id=p["id"],file=exact["path"],imports=p["imports"]),raw),r["sha256"])
    def test_mismatched_packet_and_range(self):
        p=packet(1<<127)
        with self.assertRaises(ValueError):value_research.make_candidate(dict(p,template=p["template"].replace("7","6",1)),"/no","fixture",.2)
        r,raw=value_research.make_candidate(dict(p,value_max=5),"/no","fixture",.2)
        self.assertIsNone(raw)
        self.assertEqual(r["status"],"unknown")
    def test_unproved_not_candidate(self):
        # The branch must not guess a value just because no certificate exists.
        value_research.table_of(packet(1<<127),7)
        root=Path(value_research.__file__).parent/"lbcert/research/value_seven"
        sys.path.insert(0,str(root))
        import lease_route
        with patch.object(lease_route,"portfolio",return_value=None):
            r,raw=lease_route.candidate(packet(1<<127),1<<127,"/no","fixture",.1)
            self.assertIsNone(raw);self.assertEqual(r["status"],"unknown")

    def test_bounded_fallback_only_after_baseline_miss(self):
        root=Path(value_research.__file__).parent/"lbcert/research/value_seven"
        sys.path.insert(0,str(root))
        import lease_route
        t=1<<127
        w=lease_route.portfolio(t,.3,6)
        self.assertIsNotNone(w)
        with patch.object(lease_route,"portfolio",return_value=None),patch.object(lease_route,"decomposition",return_value=w) as extra:
            r,raw=lease_route.candidate(packet(t),t,"/no","fixture",.1,binary_only=True,fallback_seconds=.9)
            self.assertEqual(r["status"],"candidate")
            self.assertEqual(r["value"],6)
            extra.assert_called_once_with(t,6,.9)
        with patch.object(lease_route,"decomposition") as extra:
            r,raw=lease_route.candidate(packet(t),t,"/no","fixture",.3,binary_only=True,fallback_seconds=.9)
            self.assertEqual(r["status"],"candidate")
            extra.assert_not_called()

    def test_restriction_extension_never_on_binary_fast_path(self):
        import lease_route
        root=Path(value_research.__file__).parent/"lbcert/research/restriction_extension"
        sys.path.insert(0,str(root))
        import extend
        t=1<<127
        w=lease_route.portfolio(t,.3,6)
        # A deliberately redundant but valid upper bound.
        extra=([*w[0],("and",[w[1],w[1]])],7+len(w[0]))
        f=dict(kind="exact",n=6,table=1<<63,lower=5,bytes=1,blob="fixture")
        chain=[dict(kind="source",fact=f)]
        with patch.object(lease_route,"portfolio",return_value=extra),patch.object(lease_route,"accepted",return_value=("fixture",1,[f],{})),patch.object(lease_route,"low",return_value=(6,chain)),patch.object(extend,"matching",return_value=(w,chain)) as lift,patch.object(lease_route.emit7,"build",side_effect=lambda m,r,q:lease_route.binary.build(q)):
            r,raw=lease_route.candidate(packet(t),t,"/no","fixture",.3,binary_only=True)
            self.assertIsNone(raw)
            lift.assert_not_called()
            r,raw=lease_route.candidate(packet(t),t,"/no","fixture",.3)
            self.assertEqual(r["method"],"restriction-extension",r)
            self.assertEqual(r["value"],6)
            self.assertTrue(raw)
            lift.assert_called_once()

if __name__=="__main__":unittest.main()

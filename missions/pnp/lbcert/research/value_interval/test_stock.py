"""Regression tests for bounded competition screening; no live calls."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
p=Path(__file__).resolve().parent/'stock.py'
spec=importlib.util.spec_from_file_location('stock',p)
s=importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
class TestScreen(unittest.TestCase):
    def test_unknown_and_bool_refused(self):
        q=[dict(gid=str(i)) for i in range(7)]
        obs=lambda ids:{g:{'0':1,'1':0,'2':False,'4':0}.get(g) for g in ids}
        with patch.object(s.competition,'EXACT_BATCH',3):
            sel,c=s.screen(q,3,obs)
        self.assertEqual([x['gid'] for x in sel],['1','4'])
        self.assertEqual(c,{'0':1,'1':0,'4':0})
    def test_bounded_and_preserves_order(self):
        q=[dict(gid=str(i)) for i in range(100)]; calls=[]
        def obs(ids):
            calls.append(ids);return {g:0 for g in ids}
        with patch.object(s.competition,'EXACT_BATCH',5):
            sel,c=s.screen(q,8,obs)
        self.assertEqual([x['gid'] for x in sel],[str(i) for i in range(8)])
        self.assertEqual(len(calls),2)
        self.assertEqual(len(c),10)
    def test_all_contested_bounded_five_calls(self):
        q=[dict(gid=str(i)) for i in range(1000)];calls=[]
        def obs(ids):
            calls.append(ids);return {g:1 for g in ids}
        with patch.object(s.competition,'EXACT_BATCH',15):
            sel,c=s.screen(q,200,obs)
        self.assertEqual(sel,[])
        self.assertEqual(len(calls),5)
        self.assertEqual(len(c),75)
if __name__=='__main__':unittest.main()

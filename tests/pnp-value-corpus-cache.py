"""Immutable tree and optional source-attestation cache regression tests."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'missions/pnp/lbcert/research/value_exact'))
import census

class Cache(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.repo=self.root/'repo'
        self.repo.mkdir()
        self.git('init','-q')
        self.git('config','user.name','Fixture')
        self.git('config','user.email','fixture@example.invalid')
        self.git('config','commit.gpgsign','false')
        self.mirror=self.repo/'.git'
        self.cache=self.root/'cache.json'
        self.folder=self.repo/'lean/PEqualNP/Outside'
        self.folder.mkdir(parents=True)
    def git(self,*args):
        return subprocess.check_output(['git','-C',str(self.repo),*args],text=True).strip()
    def write(self,name,table,k):
        f=f'PEqualNP.MetaComplexity.HasCircuitSize 6 (fun x : Fin 6 → Bool => ({table} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))'
        (self.folder/(name+'.lean')).write_text(f'theorem PEqualNP.Outside.{name} : {f} {k} ∧ ∀ t : ℕ, {f} t → {k} ≤ t := fixture\n')
    def commit(self):
        self.git('add','-A')
        self.git('commit','-qm','fixture')
        return self.git('rev-parse','HEAD')
    def test_cache_and_pinned_tree(self):
        self.write('V_meta_1__k4',42,4)
        a=self.commit()
        cold=census.accepted(self.mirror,a)
        self.assertEqual(len(cold[2]),1)
        self.assertEqual(census.accepted(self.mirror,a,self.cache),cold)
        with patch.object(census,'extract',side_effect=AssertionError('unexpected extraction')):
            self.assertEqual(census.accepted(self.mirror,a,self.cache),cold)
        self.write('V_meta_2__k5',43,5)
        b=self.commit()
        with patch.object(census,'extract',wraps=census.extract) as ex:
            warm=census.accepted(self.mirror,b,self.cache)
            self.assertEqual(ex.call_count,1)
        self.assertEqual(warm,census.accepted(self.mirror,b))
        self.assertEqual(len(warm[2]),2)
        self.assertEqual(census.accepted(self.mirror,a,self.cache),cold)
        self.assertEqual(len(json.loads(self.cache.read_text())['blobs']),1)
    def test_corruption_recovers(self):
        self.write('V_meta_1__k4',42,4)
        a=self.commit()
        expected=census.accepted(self.mirror,a,self.cache)
        data=json.loads(self.cache.read_text())
        next(iter(data['blobs'].values()))[0][0]['lower']=999
        self.cache.write_text(json.dumps(data))
        self.assertEqual(census.accepted(self.mirror,a,self.cache),expected)
        self.cache.write_text('broken')
        self.assertEqual(census.accepted(self.mirror,a,self.cache),expected)
        self.assertEqual(census.accepted(self.mirror,a,self.root/'absent'/'cache.json'),expected)

if __name__=='__main__':unittest.main()

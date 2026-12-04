import contextlib, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import assignment, config, retention, snapshot_index as s, state

def git(*a):
    return subprocess.check_output(["git",*map(str,a)],stderr=subprocess.STDOUT)

class Snapshot(unittest.TestCase):
    @contextlib.contextmanager
    def fixture(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);gaps=root/"gaps";gaps.mkdir()
            snap=root/"snap";snap.mkdir()
            with patch.object(config,"STATE_ROOT",str(root)),patch.object(config,"GAPS_DIR",str(gaps)),patch.object(s,"ROOT",snap),patch.object(s,"MIN_SIZE",1),patch.object(s,"MIN_AGE",0),patch.object(retention,"idle",return_value=True):
                rec=state.create("L-meta-7",state="LEASED",lease="fixture")
                work=Path(assignment.prepare("L-meta-7",checkout=False,worker="general")["cwd"])
                src=root/"source";git("init","-q",src)
                for sub in ("Defs","Outside"):(src/"lean/PEqualNP"/sub).mkdir(parents=True)
                (src/"lean/PEqualNP/Defs/base.lean").write_text("keep\n")
                for i in range(1200):
                    (src/"lean/PEqualNP/Outside"/f"long_research_theorem_{i:05d}.lean").write_text(f"lemma x{i} : True := by trivial\n")
                git("-C",src,"add",".")
                git("-C",src,"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false","commit","-qm","initial")
                git("-C",src,"worktree","add","--no-checkout","--detach",work)
                git("-C",work,"sparse-checkout","set","--cone","--no-sparse-index","lean/PEqualNP/Defs")
                git("-C",work,"read-tree","-mu","HEAD")
                gd=Path(git("-C",work,"rev-parse","--absolute-git-dir").decode().strip())
                p=snap/("a"*40)/("b"*40);p.parent.mkdir()
                git("init","--bare","--template=",p)
                git("--git-dir="+str(p),"config","core.bare","false")
                git("--git-dir="+str(p),"config","core.worktree",work)
                (p/"objects/info").mkdir(exist_ok=True)
                (p/"objects/info/alternates").write_text(str(src/".git/objects")+"\n")
                (p/"index").write_bytes((gd/"index").read_bytes())
                (work/"unique.txt").write_text("research not in snapshot")
                (work/"lean/PEqualNP/Defs/base.lean").write_text("modified research")
                rec["state"]="RELEASED";state.save(rec)
                yield root,p/"index",work,rec

    def test_lossless_sparse_conversion(self):
        with self.fixture() as (root,ix,work,rec):
            empty=root/"empty";empty.mkdir()
            before=s.fingerprint(ix.parent,ix,empty)
            status=git("-C",work,"status","--porcelain=v1")
            orig=ix.read_bytes();plan=s.compact(ix)
            self.assertEqual(plan["status"],"eligible")
            self.assertEqual(ix.read_bytes(),orig)
            self.assertGreater(plan["sparse_trees"],0)
            q=s.compact(ix,True)
            self.assertEqual(q["status"],"compacted")
            self.assertGreater(q["allocated_saved"],65536)
            self.assertEqual(s.fingerprint(ix.parent,ix,empty),before)
            self.assertEqual(git("-C",work,"status","--porcelain=v1"),status)
            self.assertEqual((work/"unique.txt").read_text(),"research not in snapshot")
            self.assertEqual((work/"lean/PEqualNP/Defs/base.lean").read_text(),"modified research")
            self.assertFalse((work/"lean/PEqualNP/Outside").exists())
            self.assertFalse(ix.with_name("index.lock").exists())

    def test_terminal_and_idle_and_lock(self):
        with self.fixture() as (_,ix,work,rec):
            raw=ix.read_bytes()
            rec["state"]="LEASED";state.save(rec)
            self.assertEqual(s.compact(ix,True)["status"],"ineligible")
            rec["state"]="RELEASED";state.save(rec)
            with patch.object(retention,"idle",return_value=False):
                self.assertEqual(s.compact(ix,True)["status"],"busy")
            lock=ix.with_name("index.lock");lock.write_text("other writer")
            self.assertEqual(s.compact(ix,True)["status"],"index_locked")
            self.assertEqual(lock.read_text(),"other writer")
            self.assertEqual(ix.read_bytes(),raw)

    def test_pressure_unknown_or_healthy_refuses(self):
        for free,expected in [(None,False),(0,True),(s.build_control.DISK_LIGHT_RESERVE,False)]:
            with patch.object(s.build_control,"disk_headroom",return_value=free):
                self.assertEqual(s.pressure(),expected)

    def test_changed_index_refusal(self):
        with self.fixture() as (_,ix,work,rec):
            old=s.proposed
            def changed(*args):
                q=old(*args)
                os.utime(ix,None)
                return q
            with patch.object(s,"proposed",side_effect=changed):
                self.assertEqual(s.compact(ix,True)["status"],"changed")

if __name__=="__main__":unittest.main()

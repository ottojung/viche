import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from missions.pnp import terminal_source as t
from missions.pnp import assignment, config, retention, state

def git(p,*args):
    return subprocess.check_output(["git","-C",str(p),*args],stderr=subprocess.STDOUT).decode().strip()

class Tests(unittest.TestCase):
    def fixture(self,root,kind="cone",outside=False):
        g=root/"gaps";g.mkdir()
        with patch.object(config,"STATE_ROOT",str(root)),patch.object(config,"GAPS_DIR",str(g)):
            rec=state.create("L-meta-1",state="LEASED",lease="fixture")
            p=Path(assignment.prepare("L-meta-1",checkout=False,worker="general")["cwd"])
            p.mkdir()
            git(p,"init","-q")
            for a in ("Defs","Library","MetaComplexity","Outside","Search"):
                q=p/"lean/PEqualNP"/a
                q.mkdir(parents=True);(q/"clean.lean").write_bytes((a.encode()+b"\n")*10000)
            (p/"notes").mkdir();(p/"notes/readme").write_text("old")
            (p/"lean/lean-toolchain").write_text("fixture")
            (p/".gitignore").write_text(".lake/\n*.ignored\n")
            git(p,"add",".");git(p,"-c","user.name=T","-c","user.email=t@example.invalid","-c","commit.gpgsign=false","commit","-qm","fixture")
            if kind=="cone":
                git(p,"sparse-checkout","set","--cone","--sparse-index","lean/PEqualNP/Defs","lean/PEqualNP/Library","lean/PEqualNP/MetaComplexity","lean/PEqualNP/Search","notes")
            else:
                git(p,"sparse-checkout","set","--no-cone","--no-sparse-index",*t.OLD)
            (p/"lean/.lake").mkdir();(p/"lean/.lake/packages").symlink_to(root/"shared")
            (p/"lean/PEqualNP/MetaComplexity/changed.ignored").write_text("unique ignored")
            (p/"lean/PEqualNP/Search/clean.lean").write_text("unique dirty")
            (p/"notes/readme").write_text("unique changed")
            (p/"notes/new").write_text("unique new")
            if outside:
                (p/"lean/PEqualNP/Outside").mkdir(exist_ok=True)
                (p/"lean/PEqualNP/Outside/unique.ignored").write_text("must never delete")
            rec["state"]="RELEASED";state.save(rec)
        return p,g,rec

    def run_case(self,kind):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p,g,rec=self.fixture(root,kind)
            # Real linked worktrees have a .git file. In this isolated fixture
            # move .git to a private path and use the same pointer form.
            (p/".git").rename(root/"repo.git");(p/".git").write_text("gitdir: "+str(root/"repo.git")+"\n")
            before=git(p,"status","--porcelain=v1","--untracked-files=all")
            with patch.object(config,"GAPS_DIR",str(g)),patch.object(config,"STATE_ROOT",str(root)),patch.object(retention,"idle",return_value=True),patch.object(retention,"extra_clear",return_value=True):
                q=t.compact(p,False);self.assertEqual(q["status"],"eligible")
                self.assertEqual(set(q["removed_roots"]),{"lean/PEqualNP/Library"})
                rec["state"]="LEASED";state.save(rec);self.assertEqual(t.compact(p,True)["status"],"active_or_unbound")
                rec["state"]="RELEASED";state.save(rec)
                with patch.object(retention,"idle",return_value=False):
                    self.assertEqual(t.compact(p,True)["status"],"busy")
                self.assertEqual(t.compact(p,True)["status"],"compacted")
                self.assertEqual(t.compact(p,True)["status"],"already")
            self.assertEqual(git(p,"status","--porcelain=v1","--untracked-files=all"),before)
            self.assertFalse((p/"lean/PEqualNP/Library").exists())
            self.assertFalse((p/"lean/PEqualNP/Outside/clean.lean").exists())
            self.assertEqual((p/"lean/PEqualNP/MetaComplexity/changed.ignored").read_text(),"unique ignored")
            self.assertEqual((p/"lean/PEqualNP/Search/clean.lean").read_text(),"unique dirty")
            self.assertEqual((p/"notes/new").read_text(),"unique new")
            self.assertEqual((p/"notes/readme").read_text(),"unique changed")
            self.assertTrue((p/"lean/.lake/packages").is_symlink())
            m=json.loads((p.parent/t.MARKER).read_text())
            self.assertEqual(m["phase"],"complete")
            self.assertEqual(git(p,"rev-parse",m["ref"]),m["base"])
            with patch.object(retention,"allocated_free",return_value=0):
                with self.assertRaisesRegex(ValueError,"disk reserve"):
                    t.restore_for_assignment(p)
            self.assertTrue((p.parent/t.MARKER).exists())
            with patch.object(retention,"allocated_free",return_value=100*1024**3):
                self.assertTrue(t.restore_for_assignment(p))
            self.assertFalse((p.parent/t.MARKER).exists())
            self.assertTrue((p/"lean/.lake/packages").is_symlink())
            self.assertTrue((p/"lean/PEqualNP/Library/clean.lean").is_file())
            self.assertEqual((p/"lean/PEqualNP/Search/clean.lean").read_text(),"unique dirty")
    def test_cone(self):self.run_case("cone")
    def test_default(self):self.run_case("default")
    def test_outside_ignored_refuses(self):
        with tempfile.TemporaryDirectory() as d:
            p,_,_=self.fixture(Path(d),outside=True)
            self.assertIsNone(t.plan(p))
            self.assertEqual((p/"lean/PEqualNP/Outside/unique.ignored").read_text(),"must never delete")
    def test_assume_unchanged_or_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p,_,_=self.fixture(Path(d))
            path="lean/PEqualNP/Library/clean.lean"
            git(p,"update-index","--assume-unchanged",path)
            self.assertIsNone(t.plan(p))
            git(p,"update-index","--no-assume-unchanged",path)
            q=p/path;st=q.stat();q.write_bytes(b"z"*st.st_size);os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns))
            self.assertIsNone(t.exact_clean(p,"lean/PEqualNP/Library","sha1"))
    def test_staged_change_not_eligible(self):
        with tempfile.TemporaryDirectory() as d:
            p,_,_=self.fixture(Path(d));q=p/"lean/PEqualNP/Library/clean.lean";q.write_text("new");git(p,"add",str(q))
            self.assertIsNone(t.plan(p))

if __name__=="__main__":unittest.main()


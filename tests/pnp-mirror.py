import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import config,gitctl,mirror,mirror_storage


def git(path,*args):
    return subprocess.check_output(["git","-C",str(path),*args],stderr=subprocess.STDOUT,text=True).strip()


class MirrorTest(unittest.TestCase):
    def test_local_fetch_single_flight_and_freshness(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            repo=root/"source";repo.mkdir()
            git(repo,"init","-q","-b","main")
            (repo/"proof").write_text("original")
            git(repo,"add",".")
            git(repo,"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false","commit","-qm","first")
            sha=git(repo,"rev-parse","HEAD")
            dest=root/"cache/fork.git"
            with patch.object(config,"CACHE_DIR",str(dest.parent)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                self.assertEqual(mirror.refresh(dest,str(repo),str(repo))["revision"],sha)
                self.assertEqual(mirror.ensure(dest,True),sha)
                with mirror.lock():
                    self.assertEqual(mirror.refresh(dest,str(repo),str(repo))["status"],"busy")
                mirror.write_report(status="deferred")
                with patch.object(mirror,"launch") as launch:
                    self.assertEqual(mirror.ensure(dest),sha)
                    with self.assertRaises(gitctl.GitError):
                        mirror.ensure(dest,True)
                    self.assertEqual(launch.call_count,2)

    def test_abandoned_file_allowlist_and_no_loss(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            pack=repo/"objects/pack"
            p=pack/"tmp_pack_fixture";p.write_bytes(b"partial"*1000)
            old=time.time()-1200;os.utime(p,(old,old))
            fresh=pack/"tmp_pack_fresh";fresh.write_bytes(b"active")
            unknown=pack/"unique.txt";unknown.write_bytes(b"unique")
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror_storage,"referenced",return_value=False):
                self.assertEqual(mirror_storage.clean(repo,True)["scratch_files"],1)
                self.assertTrue(p.exists())
                self.assertEqual(mirror_storage.clean(repo)["scratch_files"],1)
                self.assertFalse(p.exists())
                self.assertTrue(fresh.exists() and unknown.exists())

    def test_repack_keeps_unreachable_objects(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git";root.mkdir(exist_ok=True)
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            gd=["git","--git-dir="+str(repo)]
            def blob(text):
                return subprocess.check_output(gd+["hash-object","-w","--stdin"],input=text,text=True).strip()
            a,b,c=map(blob,("shared object","unique first","unique second"))
            pack=repo/"objects/pack"
            for ids in ((a,b),(a,c)):
                subprocess.run(gd+["pack-objects",str(pack/"pack")],input="\n".join(ids)+"\n",text=True,check=True,stdout=subprocess.DEVNULL)
            subprocess.run(gd+["prune-packed"],check=True)
            old=mirror_storage.packed(pack)[0]
            self.assertEqual(len(old),3)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                result=mirror_storage.clean(repo,force=True)
            self.assertEqual(result["status"],"repacked")
            self.assertEqual(mirror_storage.packed(pack)[0],old)
            self.assertEqual(result["after"]["packs"],1)
            for oid in (a,b,c):
                subprocess.run(gd+["cat-file","-e",oid],check=True)

    def test_failed_refresh_backoff(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                result=mirror.refresh(repo,str(root/"absent"),str(repo))
                self.assertEqual(result["status"],"deferred")
                self.assertEqual(result["failures"],1)
                self.assertGreater(result["next_retry_at"],time.time())
                self.assertEqual(mirror.refresh(repo,str(root/"absent"),str(repo))["status"],"backoff")

    def test_timeout_stops_child_group(self):
        with tempfile.TemporaryDirectory() as d,patch.object(config,"CACHE_DIR",d):
            marker=Path(d)/"child-finished"
            with self.assertRaises(TimeoutError):
                mirror.command(["/bin/sh","-c",'(sleep 2; touch "$1") & wait',"fixture",str(marker)],.1)
            time.sleep(2.1)
            self.assertFalse(marker.exists())


if __name__=="__main__":
    unittest.main()

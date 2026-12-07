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

    def test_pinned_public_ref_probe_and_fallback(self):
        import json
        from missions.pnp import github
        from unittest.mock import MagicMock
        url="https://github.com/owner/repo.git"
        api="https://api.github.com/repos/owner/repo/git/ref/heads/main"
        sha="a"*40
        response=MagicMock()
        response.__enter__.return_value=response
        response.geturl.return_value=api;response.status=200
        response.read.return_value=json.dumps({"ref":"refs/heads/main","object":{"type":"commit","sha":sha}}).encode()
        with patch.object(github,"repository_name",return_value="owner/repo") as identity,patch.object(mirror.urllib.request,"urlopen",return_value=response) as get,patch.object(mirror,"checked") as gitprobe:
            self.assertEqual(mirror.probe_head(url),(sha,"public-ref-api"))
            identity.assert_called_once_with(config.UPSTREAM_ID)
            req=get.call_args.args[0]
            self.assertEqual(req.full_url,api)
            self.assertIsNone(req.get_header("Authorization"))
            gitprobe.assert_not_called()
            for bad in (b"{}",b"null",b"[]",b"x"*16385,json.dumps({"ref":"refs/heads/other","object":{"type":"commit","sha":sha}}).encode()):
                response.read.return_value=bad
                gitprobe.return_value=sha+"\trefs/heads/main"
                self.assertEqual(mirror.probe_head(url),(sha,"git-ls-remote"))
            response.geturl.return_value=api+"-redirect"
            self.assertIsNone(mirror.public_head(url))
        with patch.object(github,"repository_name",return_value="owner/different"),patch.object(mirror.urllib.request,"urlopen") as get:
            self.assertIsNone(mirror.public_head(url));get.assert_not_called()

    def test_refresh_probe_and_fetch_stages(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs,patch.object(mirror,"current",return_value="a"*40),patch.object(mirror,"checked") as run:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                with patch.object(mirror,"probe_head",side_effect=TimeoutError("probe")):
                    self.assertEqual(mirror.refresh(repo,"fixture","fixture")["stage"],"probe")
                mirror.write_report(status="deferred",failures=1)
                def checked(args,*a,**kw):
                    if "fetch" in args:raise TimeoutError("fetch")
                    return ""
                run.side_effect=checked
                with patch.object(mirror,"probe_head",return_value=("b"*40,"public-ref-api")):
                    self.assertEqual(mirror.refresh(repo,"fixture","fixture")["stage"],"fetch")
                mirror.write_report(status="deferred",failures=1)
                run.side_effect=None;run.reset_mock()
                with patch.object(mirror,"probe_head",return_value=("a"*40,"public-ref-api")):
                    report=mirror.refresh(repo,"fixture","fixture")
                    self.assertEqual(report["probe_method"],"public-ref-api")
                    self.assertEqual(report["status"],"ok")
                    self.assertFalse(any("fetch" in c.args[0] for c in run.call_args_list))

    def test_fork_sync_fixed_ref_and_backoff(self):
        from missions.pnp import github
        rev="a"*40; old="b"*40
        with tempfile.TemporaryDirectory() as tmp,patch.object(config,"CACHE_DIR",tmp),patch.object(mirror,"current",return_value=rev),patch.object(github,"identity"),patch.object(gitctl,"remote_branch_sha",side_effect=[old,rev]) as remote,patch.object(gitctl,"sync_fork_base") as push:
            self.assertEqual(mirror.sync_fork()["status"],"ok")
            push.assert_called_once_with(rev,seconds=300)
            self.assertEqual([c.args for c in remote.call_args_list],[(gitctl.SYNC_BRANCH,)]*2)
            self.assertEqual(mirror.sync_fork()["status"],"unchanged")
            with mirror.lock():
                self.assertEqual(mirror.sync_fork()["status"],"busy")
        with tempfile.TemporaryDirectory() as tmp,patch.object(config,"CACHE_DIR",tmp),patch.object(mirror,"current",return_value=rev),patch.object(github,"identity"),patch.object(gitctl,"remote_branch_sha",return_value=old),patch.object(gitctl,"sync_fork_base",side_effect=gitctl.GitError("timeout")) as push:
            self.assertEqual(mirror.sync_fork()["status"],"deferred")
            self.assertEqual(mirror.sync_fork()["status"],"backoff")
            push.assert_called_once()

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
            # No-prune preservation: every unique object, ref and worktree
            # registration survives a forced consolidation unchanged.
            self.assertTrue(result["objects_preserved"])
            self.assertTrue(result["refs_preserved"])
            self.assertTrue(result["worktrees_preserved"])
            self.assertEqual(result["packed_objects_preserved"],len(old))
            self.assertGreaterEqual(result["duration_seconds"],0)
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


    def test_consolidation_threshold(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            gd=["git","--git-dir="+str(repo)]
            pack=repo/"objects/pack"
            for i in range(3):
                blob=subprocess.check_output(gd+["hash-object","-w","--stdin"],
                        input=("pack payload %d"%i).encode(),text=False).strip().decode()
                subprocess.run(gd+["pack-objects",str(pack/"pack")],
                               input=(blob+"\n").encode(),check=True,stdout=subprocess.DEVNULL)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                below=mirror_storage.clean(repo)
                self.assertEqual(below["status"],"complete")
                self.assertEqual(below["before"]["packs"],3)
                with patch.object(mirror_storage,"PACK_THRESHOLD",2):
                    above=mirror_storage.clean(repo)
                self.assertEqual(above["status"],"repacked")
                self.assertEqual(above["after"]["packs"],1)
                # Pack bytes can trigger independently of pack count.
                with patch.object(mirror_storage,"PACK_THRESHOLD",1000),patch.object(mirror_storage,"BYTE_THRESHOLD",1):
                    by_bytes=mirror_storage.clean(repo)
                self.assertEqual(by_bytes["status"],"repacked")

    def test_loose_objects_trigger_consolidation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            gd=["git","--git-dir="+str(repo)]
            for i in range(3):
                subprocess.check_output(gd+["hash-object","-w","--stdin"],
                        input=("loose payload %d"%i).encode(),text=False)
            self.assertEqual(mirror_storage.loose(repo)["loose_objects"],3)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                # Pack thresholds are far away, so only loose accumulation can trigger.
                below=mirror_storage.clean(repo)
                self.assertEqual(below["status"],"complete")
                self.assertEqual(below["before"]["loose_objects"],3)
                with patch.object(mirror_storage,"LOOSE_OBJECT_THRESHOLD",2):
                    above=mirror_storage.clean(repo)
                self.assertEqual(above["status"],"repacked")
                self.assertEqual(above["after"]["loose_objects"],0)
                # Loose bytes trigger independently of the object count.
                subprocess.check_output(gd+["hash-object","-w","--stdin"],
                        input=b"x"*200000,text=False)
                self.assertGreater(mirror_storage.loose(repo)["loose_bytes"],1)
                with patch.object(mirror_storage,"LOOSE_OBJECT_THRESHOLD",10**9),patch.object(mirror_storage,"LOOSE_BYTE_THRESHOLD",1):
                    by_bytes=mirror_storage.clean(repo)
                self.assertEqual(by_bytes["status"],"repacked")

    def test_full_repack_timeout_falls_back_to_loose_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            gd=["git","--git-dir="+str(repo)]
            for i in range(3):
                blob=subprocess.check_output(gd+["hash-object","-w","--stdin"],
                        input=("loose fallback %d"%i).encode(),text=False).strip().decode()
                tree=subprocess.check_output(gd+["mktree"],
                        input=("100644 blob %s\tfile\n"%blob).encode()).strip().decode()
                commit=subprocess.check_output(
                        gd+["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit-tree",tree],
                        input=("c%d"%i).encode()).strip().decode()
                subprocess.run(gd+["update-ref","refs/heads/b%d"%i,commit],check=True)
            real=mirror.checked
            def checked(args,*a,**kw):
                if "-a" in args:
                    raise TimeoutError("full repack deadline")
                return real(args,*a,**kw)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs,patch.object(mirror,"checked",side_effect=checked):
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                with patch.object(mirror_storage,"LOOSE_OBJECT_THRESHOLD",2):
                    result=mirror_storage.clean(repo)
            self.assertEqual(result["status"],"repack-failed")
            self.assertEqual(result["loose_repack"]["status"],"loose-repacked")
            self.assertEqual(result["loose_repack"]["after"]["loose_objects"],0)
            self.assertEqual(mirror_storage.loose(repo)["loose_objects"],0)
            self.assertGreater(float((root/"mirror-full-repack-retry").read_text()),time.time())
            # A recent full-repack failure defers the expensive retry, but the
            # bounded loose path still runs and the full -a repack is not retried.
            for i in range(2):
                subprocess.check_output(gd+["hash-object","-w","--stdin"],
                        input=("more loose %d"%i).encode(),text=False)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror_storage,"mirror_up_to_date",return_value=True),patch.object(mirror.os,"statvfs") as fs,patch.object(mirror,"checked") as run:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                with patch.object(mirror_storage,"LOOSE_OBJECT_THRESHOLD",1):
                    deferred=mirror_storage.clean(repo,automatic=True)
            self.assertEqual(deferred["status"],"repack-backoff")
            self.assertFalse(any("-a" in c.args[0] for c in run.call_args_list))

    def test_refs_and_worktrees_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"src";src.mkdir()
            git(src,"init","-q","-b","main")
            (src/"proof").write_text("proof bytes")
            git(src,"add",".")
            git(src,"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false","commit","-qm","first")
            sha=git(src,"rev-parse","HEAD")
            repo=root/"fork.git"
            subprocess.run(["git","clone","--bare","-q",str(src),str(repo)],check=True)
            gd=["git","--git-dir="+str(repo)]
            subprocess.run(gd+["update-ref","refs/heads/extra",sha],check=True)
            wt=root/"wt"
            subprocess.run(gd+["worktree","add","-q","-b","wtbranch",str(wt),sha],
                           check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            pack=repo/"objects/pack"
            for i in range(3):
                oid=subprocess.check_output(gd+["hash-object","-w","--stdin"],
                        input=("unique %d"%i).encode(),text=False).strip().decode()
                subprocess.run(gd+["pack-objects",str(pack/"pack")],
                               input=(oid+"\n").encode(),check=True,stdout=subprocess.DEVNULL)
            before_refs=mirror_storage.refs_snapshot(repo)
            before_wt=mirror_storage.worktrees_snapshot(repo)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"PACK_THRESHOLD",2),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                result=mirror_storage.clean(repo)
            self.assertEqual(result["status"],"repacked")
            self.assertEqual(result["refs_digest_before"],result["refs_digest_after"])
            self.assertEqual(result["worktrees_digest_before"],result["worktrees_digest_after"])
            self.assertEqual(mirror_storage.refs_snapshot(repo),before_refs)
            self.assertEqual(mirror_storage.worktrees_snapshot(repo),before_wt)
            self.assertTrue(result["objects_preserved"])
            subprocess.run(gd+["cat-file","-e",sha],check=True)

    def test_concurrent_fetch_exclusion(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False):
                with mirror.lock():
                    self.assertEqual(mirror_storage.clean(repo)["status"],"busy")

    def test_maintenance_failure_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"source";src.mkdir()
            git(src,"init","-q","-b","main")
            (src/"proof").write_text("original")
            git(src,"add",".")
            git(src,"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false","commit","-qm","first")
            dest=root/"cache/fork.git"
            with patch.object(config,"CACHE_DIR",str(dest.parent)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                self.assertEqual(mirror.refresh(dest,str(src),str(src))["status"],"ok")
                report=mirror.report()
                gd=["git","--git-dir="+str(dest)]
                oid=subprocess.check_output(gd+["hash-object","-w","--stdin"],
                        input=b"extra pack",text=False).strip().decode()
                subprocess.run(gd+["pack-objects",str(dest/"objects/pack/pack")],
                               input=(oid+"\n").encode(),check=True,stdout=subprocess.DEVNULL)
            with patch.object(config,"CACHE_DIR",str(dest.parent)),patch.object(gitctl,"MIRROR",str(dest)),patch.object(mirror_storage,"PACK_THRESHOLD",1),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror,"checked",side_effect=RuntimeError("simulated repack failure")),patch.object(mirror.os,"statvfs") as fs:
                fs.return_value.f_bavail=100000000
                fs.return_value.f_frsize=4096
                res=mirror_storage.clean(dest)
            self.assertEqual(res["status"],"repack-failed")
            with patch.object(config,"CACHE_DIR",str(dest.parent)):
                self.assertEqual(mirror.report(),report)

    def test_automatic_invocation_bounded(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False):
                self.assertEqual(mirror_storage.clean(repo,automatic=True)["status"],"complete")
                self.assertEqual(mirror_storage.clean(repo,automatic=True)["status"],"not-due")

    def test_automatic_repack_yields_to_stale_mirror(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            stats={"packs":32,"pack_bytes":100,"packed_entries":0,"unique_objects":0}
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror_storage,"packed",return_value=(set(),stats)),patch.object(mirror_storage,"available",return_value=20*mirror.GIB),patch.object(mirror,"fresh",return_value=False),patch.object(mirror_storage,"mirror_up_to_date",return_value=False),patch.object(mirror,"checked") as checked:
                self.assertEqual(mirror_storage.clean(repo,automatic=True)["status"],"repack-deferred-stale-mirror")
                checked.assert_not_called()

    def test_up_to_date_ignores_report_age(self):
        with patch.object(mirror,"report",return_value={"status":"ok","revision":"abc"}),patch.object(mirror,"current",return_value="abc"):
            self.assertTrue(mirror_storage.mirror_up_to_date("repo"))
        with patch.object(mirror,"report",return_value={"status":"refreshing","revision":"abc"}),patch.object(mirror,"current",return_value="abc"):
            self.assertFalse(mirror_storage.mirror_up_to_date("repo"))
        with patch.object(mirror,"report",return_value={"status":"ok","revision":"abc"}),patch.object(mirror,"current",return_value="def"):
            self.assertFalse(mirror_storage.mirror_up_to_date("repo"))

    def test_automatic_failure_throttle_from_completion(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);repo=root/"repo.git"
            subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
            stats={"packs":32,"pack_bytes":100,"packed_entries":0,"unique_objects":0}
            clock=[10000.]
            def fail(*args,**kwargs):
                clock[0]+=901
                raise TimeoutError("simulated deadline")
            with patch.object(config,"CACHE_DIR",str(root)),patch.object(gitctl,"MIRROR",str(repo)),patch.object(mirror_storage,"active_writers",return_value=False),patch.object(mirror_storage,"packed",return_value=(set(),stats)),patch.object(mirror_storage,"available",return_value=20*mirror.GIB),patch.object(mirror,"fresh",return_value=True),patch.object(mirror_storage,"mirror_up_to_date",return_value=True),patch.object(mirror_storage,"refs_snapshot",return_value=[]),patch.object(mirror_storage,"worktrees_snapshot",return_value=[]),patch.object(mirror_storage.time,"time",side_effect=lambda:clock[0]),patch.object(mirror,"checked",side_effect=fail) as checked:
                self.assertEqual(mirror_storage.clean(repo,automatic=True)["status"],"repack-failed")
                self.assertEqual(float((root/"mirror-maintenance.last").read_text()),10901.)
                self.assertEqual(mirror_storage.clean(repo,automatic=True)["status"],"not-due")
                self.assertEqual(checked.call_count,1)


if __name__=="__main__":
    unittest.main()

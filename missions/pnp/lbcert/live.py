"""The live desk frontier: which steps are open right now (desk/status), with holders and points.

data/desk/gaps.json lists ~25% more steps than are open (2026-11-26: 2359 vs 1827): sub-steps of
cuts, waiting twins and steps already closed.  Generating, checking or asking proof-of leases for
those is wasted work (four checked proofs sat unpublishable for hours because their steps had
closed).  open_ids() returns positively observed IDs, not a complete set
when status is sampled. Cached for CACHE_SECONDS in
PNP_STATE_ROOT/lbcert/live.json; None when the desk cannot be read (callers then keep their old
behaviour, never "nothing is open").
"""
import fcntl
import json
import os
import time
import threading
import urllib.error
import urllib.request

STATE = os.environ.get('PNP_STATE_ROOT', '/var/lib/lubko/wd/viche-state/pnp')
CACHE = os.path.join(STATE, 'lbcert', 'live.json')
URL = 'https://pequalnp.com/desk/status?handle=ottojung'
CACHE_SECONDS = 60


def snapshot(max_age=CACHE_SECONDS):
    try:
        with open(CACHE) as f:d = json.load(f)
        if type(d.get('complete')) is bool and 0 <= time.time() - d['at'] < max_age:
            return d
    except (OSError, ValueError, KeyError):
        pass
    try:
        s, observed = status_doc(max_age=max_age, with_time=True)
        from missions.pnp import frontier
        normalized = frontier.normalize(s, observed)
        gaps = normalized['gaps']
        d = {'at': observed, 'updated_at': s.get('updated_at'), 'gaps': gaps,
             'complete': normalized['complete'],
             'issuing': s.get('issuing') if isinstance(s.get('issuing'), str) else None}
        tmp = '%s.%d.%d.tmp' % (CACHE, os.getpid(), threading.get_ident())
        with open(tmp, 'w') as f:json.dump(d, f)
        os.replace(tmp, CACHE)
        return d
    except Exception:
        try:
            with open(CACHE) as f:d = json.load(f)  # stale but real, bounded age
            return d if 0 <= time.time() - d['at'] < 900 else None
        except (OSError, ValueError, KeyError):
            return None


STATUS_CACHE = os.path.join(STATE, 'lbcert', 'status-cache.json')


def status_doc(max_age=15, timeout=45, with_time=False):
    """Single-flight fresh status. Cached observations preserve their original age."""
    os.makedirs(os.path.dirname(STATUS_CACHE), exist_ok=True)
    def cached():
        try:
            with open(STATUS_CACHE,"rb") as f:
                at=os.fstat(f.fileno()).st_mtime
                if 0<=time.time()-at<max_age:
                    doc=json.load(f)
                    if isinstance(doc,dict) and "open_gaps" in doc:
                        return doc,at
        except (OSError,ValueError,TypeError):
            pass
        return None
    with open(STATUS_CACHE+".lock","a") as lk:
        try:
            fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            hit=cached()
            if hit is None:raise OSError("status observation already in flight")
            return hit if with_time else hit[0]
        hit=cached()
        if hit is None:
            from missions.pnp import desk
            retry=desk.status_retry_until()
            if retry>time.time():raise OSError("status observation cooldown")
            # Share ordinary request-start pacing with the desk broker.
            desk.pace(desk.config.REQUEST_MIN_INTERVAL)
            if desk.status_retry_until()>time.time():raise OSError("status observation cooldown")
            req=urllib.request.Request(URL,headers={'User-Agent':'viche-town','Accept-Encoding':'gzip'})
            try:
                with urllib.request.urlopen(req,timeout=timeout) as resp:
                    body=resp.read()
                    if resp.headers.get('Content-Encoding')=='gzip':
                        import gzip
                        body=gzip.decompress(body)
            except urllib.error.HTTPError as exc:
                if exc.code==429:
                    desk.record_status_retry(desk.retry_response(exc.read(),exc.headers))
                raise
            doc=json.loads(body)
            if not isinstance(doc,dict) or 'open_gaps' not in doc:
                raise ValueError('unexpected desk status shape')
            at=time.time()
            tmp='%s.%d.%d.tmp'%(STATUS_CACHE,os.getpid(),threading.get_ident())
            try:
                with open(tmp,"wb") as f:f.write(body)
                os.utime(tmp,(at,at));os.replace(tmp,STATUS_CACHE)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            hit=doc,at
        return hit if with_time else hit[0]


GAPS_URL = 'https://data.pequalnp.com/data/desk/gaps.json'
GAPS_CACHE = os.path.join(STATE, 'lbcert', 'gaps-cache.json')


def gaps_bytes(timeout=40, max_age=15):
    """Share one catalog request across callers; never refresh age on failure."""
    os.makedirs(os.path.dirname(GAPS_CACHE), exist_ok=True)
    def cached(age):
        try:
            with open(GAPS_CACHE + '.meta') as f:
                m = json.load(f)
            if 0 <= time.time() - m['at'] <= age:
                with open(GAPS_CACHE, 'rb') as f:
                    return f.read()
        except (OSError, ValueError, KeyError, TypeError):
            return None
    with open(GAPS_CACHE + '.lock', 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            body = cached(600)
            if body is not None:
                return body
            raise OSError("catalog refresh already running and no usable cache")
        body = cached(max_age)
        return body if body is not None else _fetch_gaps(timeout)


def _fetch_gaps(timeout):
    """gaps.json is 6.2 MB (850 kB gzipped) and was fetched whole every 20 s by autosolve, plus by
    the sweep and the radar.  Ask with gzip and If-None-Match against one shared on-disk copy:
    unchanged -> 304 and the cached bytes; a failure with a copy younger than 10 minutes -> the
    copy.  Same bytes as an unconditional GET."""
    import gzip
    meta = GAPS_CACHE + '.meta'
    try:
        m = json.load(open(meta))
    except (OSError, ValueError):
        m = {}
    headers = {'User-Agent': 'viche-town', 'Accept-Encoding': 'gzip'}
    if m.get('etag') and os.path.exists(GAPS_CACHE):
        headers['If-None-Match'] = m['etag']
    try:
        r = urllib.request.urlopen(urllib.request.Request(GAPS_URL, headers=headers), timeout=timeout)
        body = r.read()
        if r.headers.get('Content-Encoding') == 'gzip':
            body = gzip.decompress(body)
        doc = json.loads(body)
        if not isinstance(doc, dict) or not isinstance(doc.get('gaps'), list):
            raise ValueError('unexpected catalog shape')
        tmp = '%s.%d.%d.tmp' % (GAPS_CACHE, os.getpid(), threading.get_ident())
        open(tmp, 'wb').write(body)
        os.replace(tmp, GAPS_CACHE)
        m = {'etag': r.headers.get('ETag'), 'at': time.time()}
        tmp = '%s.%d.%d.tmp' % (meta, os.getpid(), threading.get_ident())
        json.dump(m, open(tmp, 'w'))
        os.replace(tmp, meta)
        return body
    except urllib.error.HTTPError as e:
        if e.code == 304 and os.path.exists(GAPS_CACHE):
            m['at'] = time.time()
            tmp = '%s.%d.%d.tmp' % (meta, os.getpid(), threading.get_ident())
            json.dump(m, open(tmp, 'w'))
            os.replace(tmp, meta)
            return open(GAPS_CACHE, 'rb').read()
        raise
    except Exception:
        if os.path.exists(GAPS_CACHE) and time.time() - m.get('at', 0) < 600:
            return open(GAPS_CACHE, 'rb').read()
        raise


def exact_held(q, rec, now=None):
    """Local lease identity, not proof/check/publication authority."""
    from missions.pnp import support
    return bool(support.active(rec, now) and q.get("id") == rec.get("gap_id")
                and isinstance(q.get("statement"), str) and q["statement"] == rec.get("statement")
                and isinstance(q.get("module"), str) and q["module"] == rec.get("module")
                and isinstance(q.get("file"), str) and q["file"] == rec.get("path")
                and isinstance(q.get("imports"), list) and q["imports"] == rec.get("imports"))


def generation_rows(gaps, snap, records, now=None):
    """Preserve exactly bound held rows in a partial/unavailable observation.

    Never treat absent unheld rows as confirmed open. No new speculative
    generation from unknown status; an explicit fresh pause selects held
    work only. Complete positive evidence can still select normal rows.
    """
    now=time.time() if now is None else now
    records={r["gap_id"]:r for r in records if isinstance(r,dict) and "gap_id" in r}
    recent=bool(snap and type(snap.get("at")) in (int,float) and 0<=now-snap["at"]<=120)
    observed=snap.get("gaps",{}) if recent else {}
    complete=recent and snap.get("complete") is True
    paused=recent and snap.get("issuing")=="paused"
    from missions.pnp import support
    out=[]
    for q in gaps:
        gid=q.get("id");rec=records.get(gid)
        if support.active(rec,now):
            if exact_held(q,rec,now) and (not complete or gid in observed):out.append(q)
        elif gid in observed and not paused:
            out.append(q)
    return out


def open_ids():
    d = snapshot()
    return set(d['gaps']) if d else None


def points(gid):
    d = snapshot()
    return ((d or {}).get('gaps', {}).get(gid) or {}).get('points') or 0

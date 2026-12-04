"""Eligibility for local plugin output, without confusing generation with proof.

Exact checked bytes survive generator revisions. Unchecked plugin stock must
bind the current matching route, the actual provider and the source digest.
Legacy unbound plugin stock is regenerated rather than blindly posted.
"""
import hashlib
import re

from . import plugins, ready

HEX=re.compile(r"[0-9a-f]{64}")


def fields(status):
    s=status.split()
    if len(s)>=2 and s[1]=="plugin" and s[0] in ("generated","ok"):
        return s
    return None


def attributes(parts):
    return dict(x.split("=",1) for x in parts[4:] if "=" in x)


def success_marker(kind,routes,used,data):
    name,version=plugins.route_identity(routes)
    provider_version=dict(routes)[used]
    return (f"{kind} plugin {name} {version} provider={used} "
            f"provider_version={provider_version} digest={hashlib.sha256(data).hexdigest()}")


def hint(status):
    """Cheap candidate hint, never proof authority or a substitute for eligible."""
    if status.split()[:1] not in (["ok"],["generated"]):
        return False
    parts=fields(status)
    if not parts:
        return True
    if len(parts)<4:
        return False
    meta=attributes(parts)
    return bool(meta.get("provider") and meta.get("provider_version")
                and HEX.fullmatch(meta.get("digest",""))
                and not plugins.quarantined(parts[2])
                and not plugins.quarantined(meta["provider"]))


def eligible(gid,status,statement,data):
    if not isinstance(data,bytes):
        return False
    parts=fields(status)
    if not parts and status.split()[:1] in (["ok"],["generated"]):
        return True  # existing non-plugin lower-bound / explicit stock lane
    digest=hashlib.sha256(data).hexdigest()
    receipt=ready.verified(gid)
    if receipt and receipt.get("digest")==digest:
        return True
    if not parts or len(parts)<4 or not isinstance(statement,str):
        return False
    name,version=parts[2:4]
    meta=attributes(parts)
    provider=meta.get("provider")
    if (not provider or plugins.quarantined(name) or plugins.quarantined(provider)
            or meta.get("digest")!=digest):
        return False
    routes=list(plugins.families_of(statement))
    if not routes or plugins.route_identity(routes)!=(name,version):
        return False
    return dict(routes).get(provider)==meta.get("provider_version") and provider in dict(routes)


def needs_regeneration(gid,status,route_version,source_path=None):
    parts=fields(status)
    if not parts or not route_version or ready.verified(gid):
        return False
    if len(parts)<4:return True
    meta=attributes(parts)
    if source_path is not None:
        try:
            if hashlib.sha256(source_path.read_bytes()).hexdigest()!=meta.get("digest"):
                return True
        except OSError:
            return True
    return (parts[3]!=route_version or plugins.quarantined(parts[2])
            or not meta.get("provider") or plugins.quarantined(meta["provider"])
            or not meta.get("provider_version") or not HEX.fullmatch(meta.get("digest","")))

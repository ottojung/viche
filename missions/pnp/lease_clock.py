"""Lease expiry is desk evidence; beat cadence is measured locally."""
import math
from datetime import datetime
from . import config

def finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False

def parse_expiry(lease):
    try:
        dt = datetime.fromisoformat(lease["expires_at"].replace("Z", "+00:00"))
        return dt.timestamp() if dt.tzinfo is not None else None
    except (KeyError, TypeError, AttributeError, ValueError, OverflowError, OSError):
        return None

def fields(expires, observed):
    return {"lease_expires_at": expires if finite(expires) else observed + config.LEASE_TTL_SECONDS,
            "lease_beat_at": observed}

def due(rec, now):
    expiry, beat = rec.get("lease_expires_at"), rec.get("lease_beat_at")
    # A legacy record has no reliable acknowledged beat timestamp.
    return (not finite(expiry) or expiry <= now + config.BEAT_INTERVAL_SECONDS
            or not finite(beat) or beat > now
            or now - beat >= config.BEAT_INTERVAL_SECONDS)

def fresh(rec, now, max_age):
    expiry, beat = rec.get("lease_expires_at"), rec.get("lease_beat_at")
    return (finite(expiry) and expiry > now + 30 and finite(beat)
            and 0 <= now - beat <= max_age)

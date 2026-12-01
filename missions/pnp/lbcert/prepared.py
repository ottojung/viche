"""Version fence for unverified plugin output, not a compilation gate.

Checked byte receipts are independent of generator versions. Old generated
sources remain on disk for research but must not be selected for acquisition
or publication under a changed or quarantined generator.
"""
import re

def hint(marker, allow_generated=True):
    """Cheap status check; no file or generator discovery."""
    if not marker or marker[0] not in (('ok','generated') if allow_generated else ('ok',)):
        return False
    if len(marker)>1 and marker[1]=='plugin':
        if len(marker)<4 or not re.fullmatch(r'[a-z0-9_-]+',marker[2]) or not re.fullmatch(r'[0-9a-f]{12}',marker[3]):
            return False
        from . import plugins
        if plugins.quarantined(marker[2]):return False
    return True

def current(marker, statement, allow_generated=True, found=None):
    if not hint(marker,allow_generated):return False
    if len(marker)>1 and marker[1]=='plugin':
        if not isinstance(statement,str) or not statement:return False
        from . import plugins
        # The marker stores the first route name and the combined route
        # fingerprint, not necessarily the final engine that emitted bytes.
        return plugins.family_of(statement,found)==(marker[2],marker[3])
    return True

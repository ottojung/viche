"""Refresh only public status/catalog data, without proof or desk mutations."""
import json
from .. import frontier, observation
from . import live


def refresh():
    try:
        frontier.refresh()
    finally:
        body=live.gaps_bytes(timeout=20)
        if isinstance(body,bytes):
            observation.record_posted(json.loads(body))


if __name__ == "__main__":
    try:
        refresh()
    except Exception as exc:
        print("PnP catalog observation unavailable:", exc, flush=True)

import json as JsonTools
import re as RegexTools
from typing import BinaryIO


# only bounded canonical session identifiers may survive event filtering for exact session validation
def KeepSessionMut(Payload: bytes, Sessions: BinaryIO) -> None:
    if Sessions.tell() > 200:
        return
    try:
        Event = JsonTools.loads(Payload)
        if not isinstance(Event, dict):
            raise ValueError("Invalid event")
        if Event.get("type") != "thread.started":
            return
        Identity = Event.get("thread_id")
        if not isinstance(Identity, str) or not RegexTools.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", Identity
        ):
            Identity = None
    except (ValueError, RecursionError):
        Identity = None
    _ = Sessions.write(
        JsonTools.dumps({"type": "thread.started", "thread_id": Identity}).encode()
        + b"\n"
    )

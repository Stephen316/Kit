import json as JsonTools
import re as RegexTools
from typing import BinaryIO


# only the exact prior review session can retain source assessments across turns
def ReadSessionMut(EventsFile: BinaryIO, Session: str | None) -> str:
    EventsFile.seek(0)
    Started = []
    for EventLine in EventsFile:
        Event = JsonTools.loads(EventLine)
        if Event.get("type") == "thread.started":
            Started.append(Event.get("thread_id"))
    if (
        len(Started) != 1
        or not isinstance(Started[0], str)
        or not RegexTools.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            Started[0],
        )
        or (Session is not None and Started[0] != Session)
    ):
        raise ValueError("Invalid review session identity")
    return Started[0]

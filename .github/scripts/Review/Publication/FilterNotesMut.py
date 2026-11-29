from typing import cast

from ObjectMap import ObjectMap
from ReadPages import ReadPages


# repeated findings should reuse existing native conversations instead of duplicating review noise
def FilterNotesMut(
    PullRoute: str,
    Payload: dict[str, object],
    Report: dict[str, object],
    UserIdent: object,
) -> None:
    if not Payload["comments"]:
        return
    Posted = {
        (Entry.get("path"), Entry.get("line"), Entry.get("side"), Entry.get("body"))
        for Entry in ReadPages(f"{PullRoute}/comments")
        if ObjectMap(Entry["user"])["id"] == UserIdent
        and Entry.get("commit_id") == Report["head"]
    }
    Payload["comments"] = [
        Entry
        for Entry in cast(list[dict[str, object]], Payload["comments"])
        if (Entry["path"], Entry["line"], Entry["side"], Entry["body"]) not in Posted
    ]

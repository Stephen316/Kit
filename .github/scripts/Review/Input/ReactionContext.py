import json as JsonTools
import os as OsTools
from pathlib import Path

from ObjectMap import ObjectMap
from Security.ResolveChannel import ResolveChannel


# authorized mentions need an acknowledgement before source collection or model setup can fail
def ReactionContext() -> dict[str, object]:
    ContextPath = Path("ReviewInput/Context.json")
    if ContextPath.exists():
        return ObjectMap(JsonTools.loads(ContextPath.read_text()))
    RequestPath = Path("ReviewRequest/Event.json")
    if RequestPath.exists():
        EventData = ObjectMap(JsonTools.loads(RequestPath.read_text()))
        return {"mention_comment": ObjectMap(EventData["comment"])["id"]}
    EventData = ObjectMap(
        JsonTools.loads(
            ResolveChannel(OsTools.environ["GITHUB_EVENT_PATH"]).read_text()
        )
    )
    CommentId = ObjectMap(EventData.get("inputs", {})).get("comment")
    if not str(CommentId).isdigit() or int(str(CommentId)) < 1:
        raise ValueError("Completion requires the admitted workflow comment identity")
    return {"mention_comment": int(str(CommentId))}

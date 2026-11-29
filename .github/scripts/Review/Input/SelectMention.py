import json as JsonTools
import os as OsTools

from ApiCall import ApiCall
from IsCommand import IsCommand
from ObjectMap import ObjectMap
from ReadMention import ReadMention
from Security.ResolveChannel import ResolveChannel


# only an explicitly named collaborator command may enter the protected account runtime
def SelectMention(
    RepoName: str, Settings: dict[str, object], QueueMode: bool = False
) -> dict[str, object] | None:
    EventName = OsTools.environ["GITHUB_EVENT_NAME"]
    Inputs = ObjectMap(
        ObjectMap(
            JsonTools.loads(
                ResolveChannel(OsTools.environ["GITHUB_EVENT_PATH"]).read_text()
            )
        ).get("inputs", {})
    )
    CommentId = Inputs.get("comment") if EventName == "workflow_dispatch" else None
    if not CommentId:
        return None
    if not str(CommentId).isdigit() or int(str(CommentId)) < 1:
        raise ValueError("Invalid requested comment identity")
    Comments = [ApiCall(f"repos/{RepoName}/issues/comments/{CommentId}")]
    Candidates = [
        ObjectMap(Entry)
        for Entry in Comments
        if IsCommand(ObjectMap(Entry).get("body"), Settings)
        and ObjectMap(Entry)["created_at"] == ObjectMap(Entry)["updated_at"]
        and ObjectMap(ObjectMap(Entry)["user"]).get("type") == "User"
    ]
    for Comment in Candidates:
        Request = ReadMention(RepoName, Comment, Settings, QueueMode)
        if Request is not None:
            return Request
    raise ValueError("Requested comment is unauthorized invalid or already handled")

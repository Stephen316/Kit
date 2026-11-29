import json as JsonTools
import os as OsTools
from datetime import datetime
from pathlib import Path
from typing import cast

from CheckPull import CheckPull
from Input.MakeContext import MakeContext
from Input.SelectReview import SelectReview
from ObjectMap import ObjectMap


# request parsing must bind trusted policy and live scope before input preparation or account execution
def ReadRequest(RepoName: str) -> tuple[dict[str, object], dict[str, object]] | None:
    RequestPath = Path("ReviewRequest/Event.json")
    if not RequestPath.exists():
        return None
    EventData = ObjectMap(JsonTools.loads(RequestPath.read_text()))
    RequestId = (
        int(str(ObjectMap(EventData["comment"])["id"]))
        if "comment" in EventData
        else None
    )
    Config = ObjectMap(
        JsonTools.loads(
            Path(".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
        )
    )
    Reviewer = ObjectMap(cast(list[object], Config["Reviewers"])[0])
    Settings = {
        **ObjectMap(Config["AccountReview"]),
        "UserId": Reviewer["UserId"],
        "PolicyRevision": OsTools.environ["GITHUB_SHA"],
        "TrustedRequest": "comment" in EventData,
        "ReviewDeadline": datetime.fromisoformat(
            str(ObjectMap(EventData["comment"])["created_at"]).replace("Z", "+00:00")
        ).timestamp()
        + int(str(ObjectMap(Config["AccountReview"])["DeadlineSeconds"])),
    }
    Evidence = SelectReview(RepoName, EventData, Settings)
    if Evidence is None:
        return None
    return (
        MakeContext(Evidence, CheckPull(RepoName, Evidence), Settings, RequestId),
        Settings,
    )

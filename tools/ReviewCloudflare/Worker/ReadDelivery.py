from __future__ import annotations

from typing import TYPE_CHECKING

from ReadObject import ReadObject

if TYPE_CHECKING:
    from WorkerTypes import ReviewSettings


# signed repository metadata must bind every selected comment to the configured installation
def ReadDelivery(
    Settings: ReviewSettings, Event: dict[str, object]
) -> tuple[int, int] | None:
    Repository = ReadObject(Event.get("repository", {}))
    IssueData = ReadObject(Event.get("issue", {}))
    if (
        Event.get("action") != "created"
        or Repository.get("id") != int(Settings.REVIEW_REPOSITORY_ID)
        or Repository.get("full_name") != Settings.REVIEW_REPOSITORY
        or ReadObject(Event.get("installation", {})).get("id")
        != int(Settings.REVIEW_INSTALLATION_ID)
        or "pull_request" not in IssueData
    ):
        return None
    CommentId = ReadObject(Event.get("comment", {})).get("id")
    PullNumber = IssueData.get("number")
    if (
        type(CommentId) is not int
        or type(PullNumber) is not int
        or CommentId <= 0
        or PullNumber <= 0
    ):
        return None
    return CommentId, PullNumber

from __future__ import annotations

from typing import TYPE_CHECKING

from ReadComment import ReadComment
from ReadDelivery import ReadDelivery
from ReadPull import ReadPull

if TYPE_CHECKING:
    from WorkerTypes import ReviewJobData, ReviewSettings


# signed deliveries still need current authorization before account credentials become available
async def AdmitMention(
    Settings: ReviewSettings, Event: dict[str, object], Token: str
) -> ReviewJobData | None:
    Delivery = ReadDelivery(Settings, Event)
    if Delivery is None:
        return None
    CommentId, PullNumber = Delivery
    Created = await ReadComment(Settings, Event, Token, CommentId, PullNumber)
    if Created is None:
        return None
    HeadSha = await ReadPull(Settings, Token, PullNumber)
    if HeadSha is None:
        return None
    return {
        "repository": Settings.REVIEW_REPOSITORY,
        "pull": PullNumber,
        "comment": CommentId,
        "deadline": Created + 300,
        "head": HeadSha,
    }

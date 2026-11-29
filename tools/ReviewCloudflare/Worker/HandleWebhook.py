from __future__ import annotations

from typing import TYPE_CHECKING

from js import Request as IncomingRequest
from workers import Request, Response

from AdmitMention import AdmitMention
from DispatchReview import DispatchReview
from ReadEvent import ReadEvent
from ReadObject import ReadObject
from ReadRegistry import ReadRegistry
from ReadResponse import ReadResponse
from ReadToken import ReadToken

if TYPE_CHECKING:
    from WorkerTypes import ReviewSettings


# webhook acknowledgement must avoid hosted runner startup without exposing account credentials
async def HandleWebhook(
    Settings: ReviewSettings, Incoming: IncomingRequest
) -> Response:
    RequestData = Request(Incoming)
    if RequestData.method != "POST":
        return ReadResponse(405, "method not allowed")
    if RequestData.headers.get("content-type", "").split(";")[0] != "application/json":
        return ReadResponse(415, "json required")
    Event = await ReadEvent(Settings, RequestData)
    EventName = RequestData.headers.get("x-github-event", "")
    if EventName == "ping":
        return ReadResponse(200, "ready")
    if EventName != "issue_comment" or Event.get("action") != "created":
        return ReadResponse(202, "ignored")
    Registry = ReadRegistry(Settings)
    CommentBody = ReadObject(Event.get("comment", {})).get("body")
    if (
        not isinstance(CommentBody, str)
        or len(CommentBody) > 128
        or CommentBody.strip().lower()
        not in [
            Command.lower() for Command in Registry["AccountReview"]["MentionCommands"]
        ]
    ):
        return ReadResponse(202, "ignored")
    if str(Settings.REVIEW_RUNTIME_ENABLED) != "true":
        return ReadResponse(503, "review dispatch disabled")
    Token = await ReadToken(Settings)
    ReviewJob = await AdmitMention(Settings, Event, Token)
    if ReviewJob is None:
        return ReadResponse(202, "ignored")
    await DispatchReview(Registry, ReviewJob, Token)
    return ReadResponse(202, "review queued")

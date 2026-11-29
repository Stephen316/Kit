from __future__ import annotations

from hashlib import sha256
from typing import TYPE_CHECKING, cast
from urllib.parse import urlsplit

from js import Request as IncomingRequest
from workers import Response, WorkerEntrypoint

from HandleWebhook import HandleWebhook
from ReadResponse import ReadResponse

if TYPE_CHECKING:
    from WorkerTypes import ReviewSettings


# public github delivery handling needs one constrained ingress with no account secrets
class Default(WorkerEntrypoint):

    # rejected public traffic must not consume unbounded upstream credentials or requests
    async def Fetch(self, Request: IncomingRequest) -> Response:
        Settings: ReviewSettings = cast("ReviewSettings", self.env)
        SourceKey = sha256(
            (Request.headers.get("cf-connecting-ip") or "local").encode()
        ).hexdigest()
        Allowed = await Settings.REQUEST_RATE.limit({"key": SourceKey})
        if not Allowed["success"]:
            return ReadResponse(429, "rate limited")
        RequestUrl = urlsplit(str(Request.url))
        if RequestUrl.scheme != "https":
            return ReadResponse(400, "https required")
        if RequestUrl.path == "/health" and str(Request.method) == "GET":
            return ReadResponse(
                200,
                (
                    "ready"
                    if str(Settings.REVIEW_RUNTIME_ENABLED) == "true"
                    else "dispatch disabled"
                ),
            )
        if RequestUrl.path != "/webhook" or RequestUrl.query:
            return ReadResponse(404, "not found")
        try:
            return await HandleWebhook(Settings, Request)
        except PermissionError:
            print("review_webhook_rejected")
            return ReadResponse(401, "invalid signature")
        except (ValueError, KeyError, TypeError):
            print("review_webhook_invalid")
            return ReadResponse(400, "invalid request")
        except Exception:
            print("review_webhook_dispatch_failed")
            return ReadResponse(503, "review dispatch unavailable")

    fetch = Fetch

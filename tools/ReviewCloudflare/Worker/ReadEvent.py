from __future__ import annotations

from hashlib import sha256
from hmac import compare_digest, new
from re import fullmatch
from typing import TYPE_CHECKING

from workers import Request

from ReadBody import ReadBody
from ReadObject import ReadObject

if TYPE_CHECKING:
    from WorkerTypes import ReviewSettings


# only authenticated bounded github deliveries may select privileged upstream operations
async def ReadEvent(
    Settings: ReviewSettings, RequestData: Request
) -> dict[str, object]:
    Signature = RequestData.headers.get("x-hub-signature-256", "")
    if fullmatch(r"sha256=[a-f0-9]{64}", Signature) is None:
        raise PermissionError("Invalid webhook signature")
    SourceBytes, Event = await ReadBody(RequestData, 262_144)
    Expected = (
        "sha256="
        + new(
            str(Settings.REVIEW_WEBHOOK_SECRET).encode(), SourceBytes, sha256
        ).hexdigest()
    )
    if not compare_digest(Expected, Signature):
        raise PermissionError("Invalid webhook signature")
    return ReadObject(Event)

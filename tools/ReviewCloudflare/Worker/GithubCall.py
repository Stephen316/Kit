from json import dumps, loads
from typing import cast

from workers import fetch


# github responses must stay bounded and authenticated without leaking upstream errors
async def GithubCall(
    Token: str, Route: str, Method: str = "GET", Payload: object = None
) -> object:
    if not Route.startswith("repos/") or ".." in Route or "?" in Route:
        raise ValueError("Unexpected repository route")
    Result = await fetch(
        f"https://api.github.com/{Route}",
        method=Method,
        headers={
            "authorization": f"Bearer {Token}",
            "accept": "application/vnd.github+json",
            "x-github-api-version": "2022-11-28",
            "user-agent": "AccountReviewer",
            "content-type": "application/json",
        },
        body=None if Payload is None else dumps(Payload),
        redirect="manual",
    )
    SourceBytes = await Result.text()
    if not 200 <= Result.status < 300 or len(SourceBytes) > 1_000_000:
        raise RuntimeError("GitHub operation failed")
    return cast(object, loads(SourceBytes)) if SourceBytes else None

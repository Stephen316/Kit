from __future__ import annotations

from re import fullmatch
from typing import TYPE_CHECKING

from GithubCall import GithubCall
from ReadObject import ReadObject

if TYPE_CHECKING:
    from WorkerTypes import ReviewSettings


# forked and closed pull requests must not reach the account authenticated runtime
async def ReadPull(Settings: ReviewSettings, Token: str, PullNumber: int) -> str | None:
    PullData = ReadObject(
        await GithubCall(
            Token, f"repos/{Settings.REVIEW_REPOSITORY}/pulls/{PullNumber}"
        )
    )
    HeadData = ReadObject(PullData.get("head", {}))
    BaseData = ReadObject(PullData.get("base", {}))
    HeadSha = HeadData.get("sha")
    if (
        PullData.get("state") != "open"
        or ReadObject(HeadData.get("repo", {})).get("id")
        != int(Settings.REVIEW_REPOSITORY_ID)
        or ReadObject(BaseData.get("repo", {})).get("id")
        != int(Settings.REVIEW_REPOSITORY_ID)
        or not isinstance(HeadSha, str)
        or fullmatch(r"[a-f0-9]{40}", HeadSha) is None
    ):
        return None
    return HeadSha

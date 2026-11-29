from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import quote

from GithubCall import GithubCall
from ReadObject import ReadObject

if TYPE_CHECKING:
    from WorkerTypes import ReviewJobData, ReviewRegistry


# hosted admission should begin only after a visible acknowledgement and trusted branch selection
async def DispatchReview(
    Registry: ReviewRegistry, ReviewJob: ReviewJobData, Token: str
) -> None:
    ReactionRoute = f"repos/{ReviewJob['repository']}/issues/comments/{ReviewJob['comment']}/reactions"
    Reaction = ReadObject(
        await GithubCall(Token, ReactionRoute, "POST", {"content": "eyes"})
    )
    try:
        Repository = ReadObject(
            await GithubCall(Token, f"repos/{ReviewJob['repository']}")
        )
        Workflow = Registry["AccountReview"]["Workflow"].rsplit("/", 1)[-1]
        if not Workflow.endswith(".yml") or len(Workflow) > 100:
            raise ValueError("Invalid review workflow")
        _ = await GithubCall(
            Token,
            f"repos/{ReviewJob['repository']}/actions/workflows/{quote(Workflow, safe='')}/dispatches",
            "POST",
            {
                "ref": Repository["default_branch"],
                "inputs": {"comment": str(ReviewJob["comment"])},
            },
        )
    except Exception:
        _ = await GithubCall(Token, f"{ReactionRoute}/{Reaction['id']}", "DELETE")
        _ = await GithubCall(Token, ReactionRoute, "POST", {"content": "confused"})
        raise

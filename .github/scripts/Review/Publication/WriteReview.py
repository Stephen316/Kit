import subprocess as ProcessTools

from ApiCall import ApiCall
from CheckPull import CheckPull
from ObjectMap import ObjectMap
from Publication.BuildReview import BuildReview
from Publication.WriteCheck import WriteCheck
from ReadPages import ReadPages
from Publication.HasBudgetMut import HasBudgetMut
from Publication.DismissOwn import DismissOwn
from Publication.FilterNotesMut import FilterNotesMut
from ReviewBody import ReviewBody


# native findings and ratings must remain publishable even when external conditions forbid approval
def WriteReview(
    RepoName: str,
    Context: dict[str, object],
    Report: dict[str, object],
    Reviewer: dict[str, object],
) -> None:
    PublishContext = {**Context}
    Evidence = ObjectMap(PublishContext["evidence"])
    _ = HasBudgetMut(PublishContext)
    PullRoute = f"repos/{RepoName}/pulls/{Evidence['pull_number']}"
    Publication = BuildReview(
        PublishContext,
        Report,
        ReadPages(f"{PullRoute}/files") if Report["findings"] else [],
    )
    Payload = ObjectMap(Publication["review"])
    FilterNotesMut(PullRoute, Payload, Report, Reviewer["UserId"])
    CheckPull(RepoName, Evidence)
    if Payload["event"] == "APPROVE" and not HasBudgetMut(PublishContext):
        Payload["event"] = "COMMENT"
        Payload["body"] = ReviewBody(Report, PublishContext, "COMMENT")
    if Payload["event"] == "COMMENT":
        try:
            DismissOwn(RepoName, Evidence["pull_number"], Reviewer["UserId"])
        except (
            ValueError,
            ProcessTools.CalledProcessError,
            ProcessTools.TimeoutExpired,
        ):
            PublishContext["approval_gate"] = {
                "passed": False,
                "reason": "Prior approval dismissal could not be verified; changes requested to withdraw approval",
            }
            Payload["event"] = "REQUEST_CHANGES"
            Payload["body"] = ReviewBody(Report, PublishContext, "REQUEST_CHANGES")
        CheckPull(RepoName, Evidence)
    ReviewData = ObjectMap(ApiCall(f"{PullRoute}/reviews", Payload))
    if (
        ObjectMap(ReviewData["user"])["id"] != Reviewer["UserId"]
        or ReviewData["commit_id"] != Report["head"]
        or ReviewData["state"]
        != {
            "APPROVE": "APPROVED",
            "REQUEST_CHANGES": "CHANGES_REQUESTED",
            "COMMENT": "COMMENTED",
        }[str(Payload["event"])]
    ):
        raise ValueError("Unexpected review identity or revision")
    CheckPull(RepoName, Evidence)
    WriteCheck(RepoName, PublishContext, Report, Reviewer, Publication)

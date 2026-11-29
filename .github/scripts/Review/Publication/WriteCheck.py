import json as JsonTools

from ApiCall import ApiCall
from ObjectMap import ObjectMap


# native checks must report the actual submitted review rather than anticipating successful approval
def WriteCheck(
    RepoName: str,
    Context: dict[str, object],
    Report: dict[str, object],
    Reviewer: dict[str, object],
    Publication: dict[str, object],
) -> None:
    ReviewData = ObjectMap(Publication["review"])
    CheckData = ObjectMap(
        ApiCall(
            f"repos/{RepoName}/check-runs",
            {
                "name": str(ObjectMap(Context["settings"])["CheckName"]),
                "head_sha": Report["head"],
                "external_id": str(ObjectMap(Context["evidence"])["review_id"]),
                "status": "completed",
                "conclusion": {
                    "APPROVE": "success",
                    "COMMENT": "neutral",
                    "REQUEST_CHANGES": "failure",
                }[str(ReviewData["event"])],
                "output": {
                    "title": f"Soundness {Report['score']}/5",
                    "summary": ReviewData["body"],
                    "text": JsonTools.dumps(
                        {"approval_eligible": Publication["eligible"]}
                    ),
                },
            },
        )
    )
    if ObjectMap(CheckData["app"])["id"] != Reviewer["AppId"]:
        raise ValueError("Unexpected publishing app identity")

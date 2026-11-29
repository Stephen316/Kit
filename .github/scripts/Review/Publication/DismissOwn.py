from ApiCall import ApiCall
from ObjectMap import ObjectMap
from ReadPages import ReadPages


# a neutral reassessment must not leave an earlier app approval effective for merging
def DismissOwn(RepoName: str, PullNumber: object, UserIdent: object) -> None:
    ReviewRoute = f"repos/{RepoName}/pulls/{PullNumber}/reviews"
    for Review in ReadPages(ReviewRoute):
        if (
            Review["state"] != "APPROVED"
            or ObjectMap(Review["user"])["id"] != UserIdent
        ):
            continue
        ReviewIdent = Review["id"]
        if type(ReviewIdent) is not int or ReviewIdent < 1:
            raise ValueError("Invalid prior approval identity")
        Dismissed = ObjectMap(
            ApiCall(
                f"{ReviewRoute}/{ReviewIdent}/dismissals",
                {
                    "message": "Superseded by a current assessment that does not permit approval",
                    "event": "DISMISS",
                },
                MethodName="PUT",
            )
        )
        if (
            Dismissed["id"] != ReviewIdent
            or ObjectMap(Dismissed["user"])["id"] != UserIdent
            or Dismissed["commit_id"] != Review["commit_id"]
            or Dismissed["state"] != "DISMISSED"
        ):
            raise ValueError("Prior approval dismissal was not verified")

from Input.ReadSnapshot import ReadSnapshot
from ObjectMap import ObjectMap


# arbitrary pull numbers and background discovery must never authorize unsolicited account reviews
def SelectReview(
    RepoName: str, EventData: dict[str, object], Settings: dict[str, object]
) -> dict[str, object] | None:
    if "comment" not in EventData or "issue" not in EventData:
        return None
    TargetPull = ObjectMap(EventData["issue"])["number"]
    if type(TargetPull) is not int or TargetPull < 1:
        raise ValueError("Invalid mentioned PR number")
    return ReadSnapshot(RepoName, TargetPull, Settings)

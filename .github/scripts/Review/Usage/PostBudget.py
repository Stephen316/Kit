import os as OsTools

from ApiCall import ApiCall
from ObjectMap import ObjectMap
from ReadPages import ReadPages


# each requested budget stop needs one attributable public explanation without duplicate retry comments
def PostBudget(RepoName: str, PullNumber: int, Summary: str, UserId: int) -> None:
    if PullNumber < 1 or len(Summary.encode()) > 16000:
        raise ValueError("Invalid budget notification")
    Marker = f"<!-- kit-review-budget:{int(OsTools.environ['GITHUB_RUN_ID'])}:{int(OsTools.environ['GITHUB_RUN_ATTEMPT'])} -->"
    RouteName = f"repos/{RepoName}/issues/{PullNumber}/comments"
    for Entry in ReadPages(RouteName):
        if ObjectMap(Entry["user"])["id"] == UserId and Marker in str(Entry["body"]):
            return
    Published = ObjectMap(ApiCall(RouteName, {"body": f"{Summary}\n\n{Marker}"}))
    if ObjectMap(Published["user"])["id"] != UserId:
        raise ValueError("Unexpected budget notification identity")

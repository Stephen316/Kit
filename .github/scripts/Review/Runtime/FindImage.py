import json as JsonTools
import os as OsTools
import re as RegexTools
from time import time
from urllib.parse import quote

from ObjectMap import ObjectMap
from Runtime.ReadImageApi import ReadImageApi
from Runtime.ReadRunImage import ReadRunImage
from Security.ResolveChannel import ResolveChannel


# default branch build receipts permit automatic immutable reuse without trusting mutable registry tags
def FindImage(Context: dict[str, object]) -> str | None:
    Context = {
        **Context,
        "review_deadline": min(float(str(Context["review_deadline"])), time() + 60),
    }
    RepoName = OsTools.environ["GITHUB_REPOSITORY"]
    EventData = ObjectMap(
        JsonTools.loads(
            ResolveChannel(OsTools.environ["GITHUB_EVENT_PATH"]).read_text()
        )
    )
    DefaultName = str(ObjectMap(EventData["repository"])["default_branch"])
    if OsTools.environ["GITHUB_REF"] != "refs/heads/" + DefaultName:
        raise ValueError("Runtime image discovery requires the default branch")
    Workflow = ".github/workflows/ReviewImage.yml"
    RunData = ObjectMap(
        JsonTools.loads(
            ReadImageApi(
                f"repos/{RepoName}/actions/workflows/ReviewImage.yml/runs?branch={quote(DefaultName, safe='')}&status=success&per_page=20",
                Context,
            )
        )
    )
    if not isinstance(RunData["workflow_runs"], list):
        raise TypeError("Runtime image workflow inventory is invalid")
    for EntryData in RunData["workflow_runs"]:
        RunEntry = ObjectMap(EntryData)
        if (
            RunEntry.get("path") != Workflow
            or RunEntry.get("head_branch") != DefaultName
            or RunEntry.get("event") not in ("push", "workflow_dispatch")
            or RunEntry.get("status") != "completed"
            or RunEntry.get("conclusion") != "success"
            or ObjectMap(RunEntry["repository"])["full_name"] != RepoName
            or ObjectMap(RunEntry["head_repository"])["full_name"] != RepoName
        ):
            continue
        SourceSha = str(RunEntry["head_sha"])
        RunNumber = RunEntry["id"]
        if not RegexTools.fullmatch(r"[0-9a-f]{40}", SourceSha) or (
            type(RunNumber) is not int or RunNumber < 1
        ):
            raise ValueError("Runtime image workflow identity is invalid")
        Comparison = ObjectMap(
            JsonTools.loads(
                ReadImageApi(
                    f"repos/{RepoName}/compare/{SourceSha}...{OsTools.environ['GITHUB_SHA']}?per_page=1",
                    Context,
                )
            )
        )
        if Comparison.get("status") not in ("ahead", "identical"):
            continue
        ImageName = ReadRunImage(RepoName, RunNumber, SourceSha, Context)
        if ImageName is not None:
            return ImageName
    return None

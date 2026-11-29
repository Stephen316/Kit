import json as JsonTools
import os as OsTools
from pathlib import Path
from typing import cast

from Approval.ReadGate import ReadGate
from ObjectMap import ObjectMap
from CheckPull import CheckPull
from Publication.WriteReview import WriteReview
from Validate import ValidateReport
from Publication.HasBudgetMut import HasBudgetMut


# publishing must recheck live scope ci and identity outside the model runtime
def PublishRun() -> None:
    RepoName = OsTools.environ["GITHUB_REPOSITORY"]
    Context = ObjectMap(JsonTools.loads(Path("ReviewInput/Context.json").read_text()))
    Report = ValidateReport(
        JsonTools.loads(Path("ReviewOutput/Report.json").read_text()), Context
    )
    Evidence = ObjectMap(Context["evidence"])
    PullData = CheckPull(RepoName, Evidence)
    if (PullData["title"], PullData["body"]) != (Context["title"], Context["body"]):
        raise ValueError("PR description changed during review")
    Config = ObjectMap(
        JsonTools.loads(
            Path(".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
        )
    )
    Reviewers = cast(list[object], Config["Reviewers"])
    Matches = [
        ObjectMap(Entry)
        for Entry in Reviewers
        if ObjectMap(Entry)["AppId"] == int(OsTools.environ["REVIEW_APP_ID"])
    ]
    if len(Matches) != 1:
        raise ValueError(
            "Installed app must be registered in ReviewBot.json before activation"
        )
    Reviewer = Matches[0]
    Settings = ObjectMap(Config["AccountReview"])
    if HasBudgetMut(Context):
        Context["approval_gate"] = ReadGate(RepoName, Evidence, PullData)
    Context["settings"] = Settings
    Context["repository_name"] = RepoName
    WriteReview(RepoName, Context, Report, Reviewer)


if __name__ == "__main__":
    PublishRun()

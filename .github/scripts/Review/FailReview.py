import json as JsonTools
import os as OsTools
from pathlib import Path
from typing import cast as CastValue

from ApiCall import ApiCall
from ObjectMap import ObjectMap
from Usage.PostBudget import PostBudget
from Input.SelectMention import SelectMention


# failed runtime jobs need a native result instead of leaving contributors waiting for an absent review
def FailReview() -> None:
    Config = ObjectMap(
        JsonTools.loads(
            Path(".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
        )
    )
    Settings = ObjectMap(Config["AccountReview"])
    if not Path("ReviewInput/Context.json").exists():
        ReportLostInput(Config)
        return
    Context = ObjectMap(JsonTools.loads(Path("ReviewInput/Context.json").read_text()))
    Evidence = ObjectMap(Context["evidence"])
    UsagePath = Path("ReviewUsage/Usage.json")
    IsBudget = (
        UsagePath.exists()
        and ObjectMap(JsonTools.loads(UsagePath.read_text())).get("status")
        == "budget_exhausted"
    )
    Summary = (
        "The review workflow did not complete successfully; no code approval has been issued. This failed report must be resolved before readiness.\n\n"
        f"[Workflow log](https://github.com/{OsTools.environ['GITHUB_REPOSITORY']}/actions/runs/{OsTools.environ['GITHUB_RUN_ID']})"
    )
    if IsBudget:
        Summary = f"The requested review reached its ${int(str(Settings['ReviewBudgetCents'])) / 100:.2f} API-equivalent hard spending limit before completing. Source data has not been omitted; no code approval has been issued. Reduce review cost or scope before another attempt.\n\n[Usage report](https://github.com/{OsTools.environ['GITHUB_REPOSITORY']}/actions/runs/{OsTools.environ['GITHUB_RUN_ID']})"
    if Context.get("mention_comment") is not None:
        Summary += f"\n\nMention comment: {Context['mention_comment']}"
    Summary += f"\n\nReview snapshot: {Evidence['review_id']}"
    CheckData = ObjectMap(
        ApiCall(
            f"repos/{OsTools.environ['GITHUB_REPOSITORY']}/check-runs",
            {
                "name": Settings["CheckName"],
                "head_sha": Evidence["head_sha"],
                "external_id": str(Evidence["review_id"]),
                "status": "completed",
                "conclusion": "neutral" if IsBudget else "failure",
                "output": {
                    "title": (
                        "Review spending limit reached"
                        if IsBudget
                        else "Review workflow failed"
                    ),
                    "summary": Summary,
                },
            },
        )
    )
    if ObjectMap(CheckData["app"])["id"] != Settings["AppId"]:
        raise ValueError("Unexpected failure report identity")
    PostBudget(
        OsTools.environ["GITHUB_REPOSITORY"],
        int(str(Evidence["pull_number"])),
        Summary,
        int(str(ObjectMap(CastValue(list[object], Config["Reviewers"])[0])["UserId"])),
    )


# cancelled jobs can lose output metadata even after admitting a valid request
def ReportLostInput(Config: dict[str, object]) -> None:
    RepoName = OsTools.environ["GITHUB_REPOSITORY"]
    Request = SelectMention(RepoName, ObjectMap(Config["AccountReview"]), True)
    if Request is None:
        return
    PostBudget(
        RepoName,
        int(str(ObjectMap(Request["issue"])["number"])),
        "The requested review failed before its input snapshot could be recovered; no code approval has been issued.\n\n"
        f"[Workflow log](https://github.com/{RepoName}/actions/runs/{OsTools.environ['GITHUB_RUN_ID']})\n\n"
        f"Mention comment: {ObjectMap(Request['comment'])['id']}",
        int(str(ObjectMap(CastValue(list[object], Config["Reviewers"])[0])["UserId"])),
    )


if __name__ == "__main__":
    FailReview()

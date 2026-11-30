import json as JsonTools
import os as OsTools
from pathlib import Path
from typing import cast as CastValue

from ApiCall import ApiCall
from ObjectMap import ObjectMap
from Usage.PostBudget import PostBudget


# spending exhaustion is a visible paused review rather than an omitted source verdict or approval
def ReportBudget() -> None:
    Event = ObjectMap(JsonTools.loads(Path("ReviewRequest/Event.json").read_text()))
    PullNumber = int(str(ObjectMap(Event["issue"])["number"]))
    PullData = ObjectMap(
        ApiCall(f"repos/{OsTools.environ['GITHUB_REPOSITORY']}/pulls/{PullNumber}")
    )
    Config = ObjectMap(
        JsonTools.loads(
            Path(".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
        )
    )
    Settings = ObjectMap(Config["AccountReview"])
    Summary = f"The shared ${int(str(Settings['DailyBudgetCents'])) / 100:.2f} daily API-equivalent review budget is spent or reserved across all workers. No model was started for this request. Source data has not been omitted and no code approval has been issued.\n\n[Budget report](https://github.com/{OsTools.environ['GITHUB_REPOSITORY']}/actions/runs/{OsTools.environ['GITHUB_RUN_ID']})"
    CheckData = ObjectMap(
        ApiCall(
            f"repos/{OsTools.environ['GITHUB_REPOSITORY']}/check-runs",
            {
                "name": Settings["CheckName"],
                "head_sha": ObjectMap(PullData["head"])["sha"],
                "external_id": f"budget:{OsTools.environ['GITHUB_RUN_ID']}",
                "status": "completed",
                "conclusion": "neutral",
                "output": {
                    "title": "Review paused at shared daily budget",
                    "summary": Summary,
                },
            },
        )
    )
    if ObjectMap(CheckData["app"])["id"] != Settings["AppId"]:
        raise ValueError("Unexpected budget report identity")
    PostBudget(
        OsTools.environ["GITHUB_REPOSITORY"],
        PullNumber,
        Summary,
        int(str(ObjectMap(CastValue(list[object], Config["Reviewers"])[0])["UserId"])),
    )


if __name__ == "__main__":
    ReportBudget()

import json as JsonTools
from pathlib import Path
from time import time
from typing import cast

from tests.Policy.ReviewPublication.CreateInput import CreateInput


# publisher cases bind recorded live state and reports to the same immutable request metadata
def MakeApproval(
    RootPath: Path, CaseName: str
) -> tuple[dict[str, object], dict[str, object], dict[str, object], dict[str, object]]:
    Context, Report = CreateInput(RootPath, "clean")
    Config = JsonTools.loads(
        (RootPath / ".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
    )
    Context.update(
        {
            "title": "Recorded delivery",
            "body": "Recorded scope",
            "review_target": time() + 300,
        }
    )
    cast(dict[str, object], Context["evidence"]).update(
        {
            "pull_number": 123,
            "repository_id": 123,
            "base_ref": "main",
            "authorized_request": True,
        }
    )
    if CaseName == "late":
        Context["review_target"] = 0
    if CaseName == "partial":
        Context["input_complete"] = False
        Report["complete"] = False
    RepoData = {"full_name": "example/repository", "id": 123}
    Fixture: dict[str, object] = {
        "ci": "failed" if CaseName == "failed" else "pending",
        "reviewer": Config["Reviewers"][0],
        "pull": {
            "state": "open",
            "head": {
                "sha": "c" * 40 if CaseName == "stale" else "a" * 40,
                "repo": RepoData,
            },
            "base": {"ref": "main", "repo": RepoData},
            "title": Context["title"],
            "body": Context["body"],
            "draft": CaseName == "draft",
            "mergeable": None if CaseName == "unknown" else CaseName != "conflict",
        },
    }
    return Config, Context, Report, Fixture

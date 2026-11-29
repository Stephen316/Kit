import json as JsonTools
from pathlib import Path
from typing import cast


# recorded policy and source metadata keep process checks aligned with the real publisher contract
def CreateInput(
    RootPath: Path, CaseName: str
) -> tuple[dict[str, object], dict[str, object]]:
    Config = cast(
        dict[str, object],
        JsonTools.loads(
            (
                RootPath / ".agents/skills/standard-pr-practice/ReviewBot.json"
            ).read_text()
        ),
    )
    Context: dict[str, object] = {
        "evidence": {
            "head_sha": "a" * 40,
            "base_sha": "b" * 40,
            "merge_base_sha": "b" * 40,
            "review_id": "review:process-fixture",
        },
        "files": [
            {
                "path": "Source.py",
                "status": "removed" if CaseName == "removed" else "modified",
            }
        ],
        "input_complete": CaseName != "partial",
        "settings": Config["AccountReview"],
        "approval_gate": {
            "passed": CaseName != "pending",
            "reason": "Process supplied CI readiness",
        },
        "repository_name": "example/repository",
        "policy_sha": "b" * 40,
        "review_runtime": {"model": "recorded runtime", "reasoning_effort": "medium"},
        "mention_comment": 123,
    }
    if CaseName in ("expired", "expired-blocking"):
        Context["review_deadline"] = 0
    Report: dict[str, object] = {
        "head": "a" * 40,
        "base": "b" * 40,
        "complete": CaseName != "partial",
        "scope_matches": CaseName != "scope",
        "score": 3 if CaseName == "score" else 4,
        "summary": "Recorded publisher process assessment",
        "findings": (
            []
            if CaseName == "clean"
            else [
                {
                    "priority": (
                        "P2"
                        if CaseName == "expired-blocking"
                        else CaseName if CaseName in ("P1", "P2") else "P3"
                    ),
                    "path": "Source.py",
                    "line": (
                        28
                        if CaseName == "truncated"
                        else 15 if CaseName == "outside" else 2
                    ),
                    "title": "Recorded finding",
                    "body": "Evidence without notifications @example or <markup>",
                }
            ]
        ),
    }
    return Context, Report

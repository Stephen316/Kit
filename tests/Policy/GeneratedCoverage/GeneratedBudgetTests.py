import hashlib as HashTools
import json as JsonTools
import subprocess as ProcessTools
from pathlib import Path
from typing import cast as CastValue

from tests.Policy.GeneratedCoverage.CreatePlan import CreatePlan
from tests.Policy.GeneratedCoverage.MakePlanRequest import MakePlanRequest
from tests.Policy.GeneratedCoverage.RunPlanContext import RunPlanContext


# generated reconstruction must reclaim patch space before any complete snapshot is irreversibly discarded
def CheckPlanBudget(TmpPath: Path) -> None:
    BeforeSha, HeadValue, EnvState = CreatePlan(TmpPath, "budget")
    Request = MakePlanRequest(TmpPath, BeforeSha, HeadValue, EnvState)
    Baseline = RunPlanContext(TmpPath, Request, EnvState)
    Initial = JsonTools.loads(Baseline)
    assert Initial["input_complete"] is True
    Initial["related_context"]["sources"] = []
    for Source in Initial["files"]:
        if isinstance(Source.get("before"), str) and isinstance(
            Source.get("after"), str
        ):
            Source["patch"] = None
        if isinstance(Source.get("target"), str) and Source["target"] == Source.get(
            "before"
        ):
            Source["target"] = None
            Source["target_matches_before"] = True
    PullData = CastValue(dict[str, object], Request["PullData"])
    Padding = 870000 - len(JsonTools.dumps(Initial).encode())
    assert Padding > 0
    PullData["body"] = "b" * Padding
    Content = RunPlanContext(TmpPath, Request, EnvState)
    Context = JsonTools.loads(Content)
    assert len(Content.encode()) <= 900000
    assert Context["input_complete"] is True
    assert Context["body"] == PullData["body"]
    assert any(
        Source.get("target_matches_before") is True for Source in Context["files"]
    )
    assert not any("omitted" in Source for Source in Context["files"])
    AssertReceipts(TmpPath, BeforeSha, HeadValue, EnvState, Context["files"])


# exact board receipts remain required when the budget also reconstructs other generated views
def AssertReceipts(
    WorkPath: Path,
    BeforeSha: str,
    HeadValue: str,
    EnvState: dict[str, str],
    Files: list[dict[str, object]],
) -> None:
    Verified = {
        str(Source["path"]): CastValue(dict[str, object], Source["verified_generated"])
        for Source in Files
        if "verified_generated" in Source
    }
    assert {
        "Documentation/Planning/Generated/BoardData.js",
        "Documentation/Planning/Generated/BoardData.json",
    } <= Verified.keys()
    for FileName, Receipts in Verified.items():
        for PhaseName, Revision in (("before", BeforeSha), ("after", HeadValue)):
            Content = ProcessTools.run(
                ["git", "show", f"{Revision}:{FileName}"],
                cwd=WorkPath,
                env=EnvState,
                capture_output=True,
                check=True,
            ).stdout
            assert Receipts[PhaseName] == {
                "bytes": len(Content),
                "sha256": HashTools.sha256(Content).hexdigest(),
            }

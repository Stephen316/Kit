import json as JsonTools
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
    LinkSource = next(
        Source
        for Source in Initial["files"]
        if Source["path"] == "Documentation/Planning/Links.json"
    )
    assert 160000 < len(LinkSource["after"].encode()) <= 200000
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
    Padding = 899000 - len(JsonTools.dumps(Initial).encode())
    assert Padding > 0
    assert len(Baseline.encode()) + Padding > 900000
    PullData["body"] = "b" * Padding
    Content = RunPlanContext(TmpPath, Request, EnvState)
    Context = JsonTools.loads(Content)
    assert len(Content.encode()) <= 900000
    assert Context["input_complete"] is True
    assert Context["body"] == PullData["body"]
    assert (
        next(
            Source
            for Source in Context["files"]
            if Source["path"] == "Documentation/Planning/Links.json"
        )["patch"]
        is None
    )
    assert any(
        Source.get("target_matches_before") is True for Source in Context["files"]
    )
    assert not any("omitted" in Source for Source in Context["files"])
    assert (
        len([Source for Source in Context["files"] if "verified_generated" in Source])
        == 2
    )


# oversized planning sources must fail closed even when generated outputs can otherwise be rebuilt
def CheckOversized(TmpPath: Path) -> None:
    BeforeSha, HeadValue, EnvState = CreatePlan(TmpPath, "oversized")
    Request = MakePlanRequest(TmpPath, BeforeSha, HeadValue, EnvState)
    Context = JsonTools.loads(RunPlanContext(TmpPath, Request, EnvState))
    LinkSource = next(
        Source
        for Source in Context["files"]
        if Source["path"] == "Documentation/Planning/Links.json"
    )
    assert Context["input_complete"] is False
    assert "omitted" in LinkSource
    assert not any("verified_generated" in Source for Source in Context["files"])

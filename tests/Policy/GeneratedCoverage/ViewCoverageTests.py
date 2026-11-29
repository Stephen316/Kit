import hashlib as HashTools
import json as JsonTools
import subprocess as ProcessTools
from pathlib import Path

import pytest as Pytest

from tests.Policy.GeneratedCoverage.CreatePlan import CreatePlan
from tests.Policy.GeneratedCoverage.RunViewContext import RunViewContext


# budget pressure must trigger exact reconstruction for every eligible view and preserve refusal of altered or symlinked output
@Pytest.mark.parametrize(
    "CaseName", ("views", "viewtamper", "viewsymlink", "viewmanifest", "viewhtml")
)
def CheckViews(TmpPath: Path, CaseName: str) -> None:
    Revision, HeadSha, EnvState = CreatePlan(TmpPath, CaseName)
    Baseline = JsonTools.loads(RunViewContext(TmpPath, Revision, HeadSha, EnvState, ""))
    ViewNames = {
        f"Documentation/Planning/Generated/{FileName}"
        for FileName in (
            "DependencyTiers.svg",
            "Gantt.svg",
            "Gantt.html",
            "Tasks.md",
            "Manifest.json",
        )
    }
    assert ViewNames <= {Source["path"] for Source in Baseline["files"]}
    for Source in Baseline["files"]:
        if Source["path"] in ViewNames:
            Source.update(
                {"before": None, "after": None, "target": None, "patch": None}
            )
        elif isinstance(Source.get("target"), str) and Source["target"] == Source.get(
            "before"
        ):
            Source["target"] = None
            Source["target_matches_before"] = True
    Baseline["related_context"]["sources"] = []
    BodyText = "b" * max(0, 896000 - len(JsonTools.dumps(Baseline).encode()))
    Result = RunViewContext(TmpPath, Revision, HeadSha, EnvState, BodyText)
    Context = JsonTools.loads(Result)
    assert len(Result.encode()) <= 900000
    assert Context["input_complete"] == (CaseName == "views")
    Verified = [Source for Source in Context["files"] if "verified_generated" in Source]
    assert len(Verified) == (7 if CaseName == "views" else 0)
    for Source in Verified:
        for PhaseName, CommitSha in (("before", Revision), ("after", HeadSha)):
            Content = ProcessTools.run(
                ["git", "show", f"{CommitSha}:{Source['path']}"],
                env=EnvState,
                cwd=TmpPath,
                capture_output=True,
                check=True,
            ).stdout
            assert Source["verified_generated"][PhaseName] == {
                "bytes": len(Content),
                "sha256": HashTools.sha256(Content).hexdigest(),
            }

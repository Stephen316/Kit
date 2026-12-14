import json as JsonTools
from pathlib import Path
from typing import cast as CastValue


# valid fixture sources must preserve catalogue semantics while oversized inputs remain explicitly incomplete
def VerifyPlanInput(Initial: dict[str, object], CaseName: str) -> None:
    Sources = CastValue(list[dict[str, object]], Initial["files"])
    Source = next(
        Source
        for Source in Sources
        if Source["path"] == "Documentation/Planning/Links.json"
    )
    if CaseName == "oversize":
        assert Initial["input_complete"] is False
        assert Source["omitted"] == (
            "Changed content requires a separate binary or large file review"
        )
        assert not any("verified_generated" in Source for Source in Sources)
        return
    assert Initial["input_complete"] is True
    RootPath = Path(__file__).resolve().parents[3]
    assert JsonTools.loads(str(Source["before"])) == JsonTools.loads(
        (RootPath / "Documentation/Planning/Links.json").read_text()
    )

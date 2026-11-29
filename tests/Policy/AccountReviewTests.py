import json as JsonTools
import subprocess as ProcessTools
import sys as SysTools
import tempfile as TempTools
from pathlib import Path

import pytest as Pytest

from tests.Policy.ReviewSecurity.MakeLinkedInput import MakeLinkedInput


# the real validation process must reject malformed or stale reports before any publisher can consume them
@Pytest.mark.parametrize(
    "CaseName",
    (
        "valid",
        "stale",
        "extra",
        "score",
        "location",
        "outside",
        "symlink",
        "symlinkparent",
    ),
)
def CheckReviewCli(CaseName: str) -> None:
    RootPath = Path(__file__).resolve().parents[2]
    Context: dict[str, object] = {
        "evidence": {"head_sha": "a" * 40, "base_sha": "b" * 40},
        "files": [{"path": "Source.py"}],
    }
    Report: dict[str, object] = {
        "head": "a" * 40,
        "base": "b" * 40,
        "complete": True,
        "scope_matches": True,
        "score": 4,
        "summary": "Source review only",
        "findings": [],
    }
    if CaseName == "stale":
        Report["head"] = "c" * 40
    if CaseName == "extra":
        Report["approve"] = True
    if CaseName == "score":
        Report["score"] = True
    if CaseName == "location":
        Report["findings"] = [
            {
                "priority": "P1",
                "path": "Other.py",
                "line": 1,
                "title": "Wrong source",
                "body": "Outside the reviewed change",
            }
        ]
    with TempTools.TemporaryDirectory() as TempName:
        TempPath = Path(TempName)
        WriteCount = (TempPath / "Report.json").write_text(JsonTools.dumps(Report))
        assert WriteCount > 0
        WorkPath = TempPath / "Work"
        WorkPath.mkdir()
        WriteCount = (WorkPath / "Context.json").write_text(JsonTools.dumps(Context))
        assert WriteCount > 0
        if CaseName == "symlink":
            (WorkPath / "Report.json").symlink_to(TempPath / "Report.json")
        ReportPath = (
            WorkPath / "Report.json"
            if CaseName == "symlink"
            else TempPath / "Report.json"
        )
        if CaseName == "symlinkparent":
            ReportPath = MakeLinkedInput(TempPath, Report)
        Result = ProcessTools.run(
            [
                SysTools.executable,
                str(RootPath / ".github/scripts/Review/Validate.py"),
                str(ReportPath),
                str(WorkPath / "Context.json"),
            ],
            cwd=WorkPath if CaseName in ("outside", "symlink") else TempPath,
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
    assert (Result.returncode == 0) == (
        CaseName in ("valid", "symlinkparent")
    ), Result.stderr

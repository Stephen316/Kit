import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
import tempfile as TempTools
from pathlib import Path
from typing import cast

import pytest as Pytest

from tests.Policy.ReviewPublication.UsageFixture import UsageFixture


# real child process failures must retain safe usage without counting cached or reasoning tokens twice
@Pytest.mark.parametrize(
    "CaseName", ("success", "failed", "truncated", "invalid", "livebudget")
)
def CheckUsageFlow(CaseName: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    with TempTools.TemporaryDirectory() as TempName:
        WorkPath = Path(TempName)
        Producer = UsageFixture(WorkPath, CaseName)
        Result = ProcessTools.run(
            [
                SysTools.executable,
                "-c",
                "import sys;from Runtime.RunAttempt import RunAttempt;from Runtime.Diagnostics.EventCounts import EventCounts\ntry: RunAttempt([sys.executable,sys.argv[1],'--name','kit-review-budget-fixture'],'',10,None,EventCounts())\nexcept RuntimeError: pass\nexcept ValueError:\n if sys.argv[2] != 'truncated': raise",
                str(Producer),
                CaseName,
            ],
            cwd=WorkPath,
            env={
                **OsTools.environ,
                "PYTHONPATH": str(RootPath / ".github/scripts/Review"),
                "PATH": str(WorkPath) + OsTools.pathsep + OsTools.environ["PATH"],
            },
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
        assert Result.returncode == 0, Result.stderr
        UsageText = (WorkPath / "ReviewUsage/Usage.json").read_text()
        Report = cast(dict[str, object], JsonTools.loads(UsageText))
    assert "private account sentinel" not in UsageText
    Attempts = cast(list[dict[str, object]], Report["attempts"])
    assert len(Attempts) == 1
    assert Attempts[0]["usage_complete"] is (CaseName == "success")
    assert Report["reported_input_tokens"] == (
        0
        if CaseName in ("truncated", "invalid")
        else 300000 if CaseName == "livebudget" else 100
    )
    if CaseName == "livebudget":
        assert Report["status"] == "budget_exhausted"
        assert Report["usage_source"] == "session_token_count"
    assert Report["reported_output_tokens"] == (
        0 if CaseName in ("truncated", "invalid") else 12
    )

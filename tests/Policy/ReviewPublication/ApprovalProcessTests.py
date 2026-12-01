import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
import tempfile as TempTools
from pathlib import Path
from typing import cast

import pytest as Pytest

from tests.Policy.ReviewPublication.MakeApproval import MakeApproval


# the real publisher must separate ci from code approval while retaining every live approval boundary
@Pytest.mark.parametrize(
    "CaseName",
    (
        "pending",
        "failed",
        "draft",
        "conflict",
        "unknown",
        "stale",
        "late",
        "partial",
        "scoped-five",
        "scoped-four",
        "scoped-blocking",
        "scoped-incomplete",
    ),
)
def CheckApproval(CaseName: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    Config, Context, Report, Fixture = MakeApproval(RootPath, CaseName)
    with TempTools.TemporaryDirectory() as TempName:
        TempPath = Path(TempName)
        for FileName, Value in (
            ("Fixture.json", Fixture),
            ("ReviewInput/Context.json", Context),
            ("ReviewOutput/Report.json", Report),
            (".agents/skills/standard-pr-practice/ReviewBot.json", Config),
        ):
            FilePath = TempPath / FileName
            FilePath.parent.mkdir(parents=True, exist_ok=True)
            Written = FilePath.write_text(JsonTools.dumps(Value))
            assert Written > 0
        ShimPath = TempPath / ("gh.cmd" if OsTools.name == "nt" else "gh")
        FixturePath = RootPath / "tests/Policy/ReviewPublication/ApiFixture.py"
        Written = ShimPath.write_text(
            f'@"{SysTools.executable}" "{FixturePath}" %*\n'
            if OsTools.name == "nt"
            else f'#!/bin/sh\nexec "{SysTools.executable}" "{FixturePath}" "$@"\n'
        )
        assert Written > 0
        ShimPath.chmod(0o700)
        Result = ProcessTools.run(
            [SysTools.executable, str(RootPath / ".github/scripts/Review/Publish.py")],
            cwd=TempPath,
            env={
                **OsTools.environ,
                "PATH": str(TempPath)
                + OsTools.pathsep
                + OsTools.environ.get("PATH", ""),
                "PYTHONPATH": str(RootPath / ".github/scripts/Review"),
                "GITHUB_REPOSITORY": "example/repository",
                "REVIEW_APP_ID": str(
                    cast(dict[str, object], Fixture["reviewer"])["AppId"]
                ),
            },
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        Requests = [
            JsonTools.loads(JsonLine)
            for JsonLine in (TempPath / "Requests.jsonl").read_text().splitlines()
        ]
    Reviews = [
        Entry["payload"]
        for Entry in Requests
        if Entry["route"].endswith("/reviews") and Entry["payload"] is not None
    ]
    if CaseName == "stale":
        assert Result.returncode != 0
        assert not Reviews
        return
    assert Result.returncode == 0, Result.stderr
    assert len(Reviews) == 1
    assert Reviews[0]["event"] == (
        "REQUEST_CHANGES"
        if CaseName == "scoped-blocking"
        else (
            "APPROVE"
            if CaseName in ("pending", "failed", "late", "scoped-five")
            else "COMMENT"
        )
    )
    Checks = [
        Entry["payload"]
        for Entry in Requests
        if Entry["route"].endswith("/check-runs") and Entry["payload"] is not None
    ]
    assert len(Checks) == 1
    assert Checks[0]["conclusion"] == (
        "failure"
        if CaseName == "scoped-blocking"
        else (
            "success"
            if CaseName in ("pending", "failed", "late", "scoped-five")
            else "neutral"
        )
    )

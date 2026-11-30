import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path

import pytest as Pytest

from tests.Policy.ReviewRuntime.MakeDiagnostic import MakeDiagnostic


# real subprocess exits and malicious event payloads must preserve failure behavior and emit only safe counters
@Pytest.mark.skipif(
    OsTools.name == "nt", reason="docker transport fixture uses a posix executable"
)
@Pytest.mark.parametrize(
    "CaseName",
    ("success", "progress", "failure", "timeout", "malformed", "oversized", "mismatch"),
)
def CheckDiagnostic(TmpPath: Path, CaseName: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    Digest = MakeDiagnostic(TmpPath)
    Result = ProcessTools.run(
        [
            SysTools.executable,
            "-c",
            "from Runtime.RunProcess import RunProcess; RunProcess({'model':'gpt-6.1-terra','reasoning_effort':'medium','service_tier':'priority','bundle_sha256':__import__('sys').argv[1]}, 'private prompt', 0.5 if __import__('os').environ['KIT_DIAGNOSTIC_CASE']=='timeout' else 10)",
            Digest,
        ],
        cwd=TmpPath,
        env={
            **OsTools.environ,
            "PATH": str(TmpPath) + OsTools.pathsep + OsTools.environ["PATH"],
            "PYTHONPATH": str(RootPath / ".github/scripts/Review"),
            "GITHUB_RUN_ID": "1",
            "GITHUB_RUN_ATTEMPT": "1",
            "KIT_DIAGNOSTIC_CASE": CaseName,
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=40,
    )
    assert (Result.returncode == 0) == (
        CaseName in ("success", "progress")
    ), Result.stderr
    RawData = (TmpPath / "ReviewOutput/Diagnostics.json").read_text()
    assert "fixture credential" not in RawData + Result.stdout + Result.stderr
    assert "private prompt" not in RawData
    Diagnostic = JsonTools.loads(RawData)
    assert (
        Diagnostic["process"]
        == {
            "success": "success",
            "progress": "success",
            "failure": "failure",
            "timeout": "timeout",
            "malformed": "failure",
            "oversized": "failure",
            "mismatch": "failure",
        }[CaseName]
    )
    assert Diagnostic["events"]["tool_calls"] == (
        2 if CaseName in ("progress", "success", "mismatch") else 1
    )
    assert Diagnostic["events"]["unknown_events"] == (
        2 if CaseName in ("progress", "success", "mismatch") else 1
    )
    assert Diagnostic["events"]["oversized_lines"] == (CaseName == "oversized")
    assert Diagnostic["events"]["invalid_lines"] == (CaseName == "malformed")
    assert len(RawData) < 2048
    assert Diagnostic["events"]["turn.completed"] == (
        0
        if CaseName in ("failure", "timeout")
        else (2 if CaseName in ("progress", "success", "mismatch") else 1)
    )
    assert Diagnostic["events"]["turn.failed"] == (CaseName == "failure")
    assert Diagnostic["report_available"] == (CaseName in ("success", "progress"))
    assert Diagnostic["events"]["input_tokens"] == (
        0
        if CaseName in ("failure", "timeout")
        else (34 if CaseName in ("progress", "success", "mismatch") else 17)
    )
    assert Diagnostic["source_delivery"] == {
        "status": "recorded",
        "required_sources": 2,
        "fully_read_sources": 2 if CaseName == "progress" else 1,
        "read_calls": 3 if CaseName == "progress" else 2,
    }

    if CaseName in ("success", "progress"):
        assert (
            JsonTools.loads((TmpPath / "ReviewOutput/Report.json").read_text())[
                "complete"
            ]
            is False
        )

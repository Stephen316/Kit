import json as JsonCodec
import subprocess as Subprocess
import sys as System
from pathlib import Path as FilePath


# offline correlation must preserve identity gaps while authenticating receipts across real decoder and cli processes
def CheckCorrelate(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    Result = Subprocess.run(
        [
            System.executable,
            "-B",
            str(
                RootPath / "re/automation/Acceptance/SketchCorrelation/ProcessSmoke.py"
            ),
            str(TmpPath / "Correlation"),
        ],
        capture_output=True,
        text=True,
        timeout=240,
        check=False,
    )
    assert Result.returncode == 0, Result.stderr
    Summary = JsonCodec.loads(Result.stdout)
    assert Summary == {
        "status": "passed",
        "fixture_only": True,
        "native_launches": 0,
        "scenarios": 4,
    }

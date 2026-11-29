import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path


# a handled queued comment must reach the actual runtime selector without restoring account credentials
def CheckReused(TempPath: Path, RootPath: Path) -> None:
    (TempPath / "ReviewInput").mkdir()
    _ = (TempPath / "ReviewInput/Context.json").write_text(
        JsonTools.dumps(
            {
                "mention_comment": 27,
                "evidence": {
                    "pull_number": 415,
                    "head_sha": "a" * 40,
                    "base_sha": "b" * 40,
                    "base_ref": "main",
                    "repository_id": 1,
                    "authorized_request": True,
                },
            }
        )
    )
    Result = ProcessTools.run(
        [SysTools.executable, "-m", "Runtime.SelectRuntime"],
        cwd=TempPath,
        env={
            **OsTools.environ,
            "PATH": str(TempPath) + OsTools.pathsep + OsTools.defpath,
            "PYTHONPATH": str(RootPath / ".github/scripts/Review"),
            "GITHUB_REPOSITORY": "TryUniCAD/Kit",
            "GITHUB_OUTPUT": str(TempPath / "Output.txt"),
            "GH_TOKEN": "",
            "GITHUB_TOKEN": "",
        },
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert Result.returncode == 0, Result.stderr
    assert (TempPath / "Output.txt").read_text() == "mention=true\nrun=false\n"

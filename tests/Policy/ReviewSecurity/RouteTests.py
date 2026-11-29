import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest as Pytest

# a recording api executable proves hostile routes never cross the real subprocess boundary
KRecorder = """import json, os, sys
with open(os.environ["REVIEW_CALL_LOG"], "a") as Output:
    Output.write(json.dumps(sys.argv[1:]) + "\\n")
print(json.dumps({"body":"unrelated","created_at":"t","updated_at":"t","user":{"type":"User"}}))
"""


# production mention selection must preserve valid api arguments and reject option or traversal injection
@Pytest.mark.parametrize(
    "RepoName",
    (
        "TryUniCAD/Kit",
        "TryUniCAD/Kit --method=DELETE",
        "TryUniCAD/../Kit",
        "TryUniCAD/%2e%2e",
        "TryUniCAD%2fKit/x",
    ),
)
def CheckRoutes(RepoName: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    with TemporaryDirectory(dir=RootPath) as TempName:
        TempPath = Path(TempName)
        ProgramPath = TempPath / "gh"
        _ = ProgramPath.write_text(f"#!{SysTools.executable}\n{KRecorder}")
        ProgramPath.chmod(0o755)
        EventPath = TempPath / "Event.json"
        _ = EventPath.write_text(JsonTools.dumps({"inputs": {"comment": "5"}}))
        LogPath = TempPath / "Calls.jsonl"
        Result = ProcessTools.run(
            [
                SysTools.executable,
                str(RootPath / ".github/scripts/Review/PollMentions.py"),
            ],
            cwd=RootPath,
            env={
                **OsTools.environ,
                "PATH": f"{TempName}{OsTools.pathsep}{OsTools.environ['PATH']}",
                "REVIEW_CALL_LOG": str(LogPath),
                "GITHUB_REPOSITORY": RepoName,
                "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_EVENT_PATH": str(EventPath),
                "GITHUB_OUTPUT": str(TempPath / "Output.txt"),
            },
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
        Calls = (
            [JsonTools.loads(LineText) for LineText in LogPath.read_text().splitlines()]
            if LogPath.exists()
            else []
        )
        assert Result.returncode != 0
        if RepoName == "TryUniCAD/Kit":
            assert Calls == [
                [
                    "api",
                    "repos/TryUniCAD/Kit/issues/comments/5",
                    "--hostname",
                    "github.com",
                ]
            ]
            assert "Requested comment is unauthorized" in Result.stderr
            return
        assert not Calls
        assert "Unexpected API" in Result.stderr

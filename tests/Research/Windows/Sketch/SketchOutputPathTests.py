from pathlib import Path as FilePath
from subprocess import run as RunChild
from sys import platform as HostPlatform

from pytest import mark as TestMark


# the native output boundary must refuse traversal and reparse points in a real process
@TestMark.skipif(HostPlatform != "win32", reason="Windows native output boundary")
def CheckSketchPath(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[4]
    ScriptPath = (
        RootPath / "re/automation/Acceptance/SketchIdentity/OutputPathSmoke.ps1"
    )
    Result = RunChild(
        [
            "powershell.exe",
            "-NoProfile",
            "-File",
            str(ScriptPath),
            "-Directory",
            str(TmpPath),
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert Result.returncode == 0, (Result.stdout, Result.stderr)
    assert "passed 3 real file writes and 12 invalid path refusals" in Result.stdout

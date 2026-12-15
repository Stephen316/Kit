from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from sys import platform as PlatformName

from pytest import mark as TestMark

from tests.Research.SupervisorClient import KRepoRoot


# shared account refusals must cross the actual profile command boundary before registry mutation
@TestMark.skipif(PlatformName != "win32", reason="requires Windows account registry")
def CheckProfile(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/Profiles/ReplayProfileRefusals.py"
            ),
            str(TmpPath / "ProfileRefusals"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert (
        "passed 3 profile process refusals without registry mutation" in Process.stdout
    )

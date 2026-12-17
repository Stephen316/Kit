from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from sys import platform as KPlatform

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot


# a hung owned process must be stopped and must hold launches through the real catalogue phase without spending attempts on blocked siblings
@CaseMark.skipif(
    KPlatform != "win32", reason="Windows job objects and hung window detection"
)
def CheckOwnedHang(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/CaptureTools/Catalogue/SolidWorks/OwnedHangProbe.py"
            ),
            str(TmpPath / "OwnedHang"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert (
        "passed owned hang scenarios: HungWindowDetection, SiblingHangRealPhases, "
        + "BlockedRetryBound, RetryClassification, LongP02Build, WindowHandoffAndBriefOverlap, StandbyReplacement"
        in Process.stdout
    )

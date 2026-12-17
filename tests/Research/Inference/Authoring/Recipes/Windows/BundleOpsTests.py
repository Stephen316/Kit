from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from sys import platform as KPlatform

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot


# boundary deployment rollback relaunch and win32 process creation must hold across real process and mutex boundaries
@CaseMark.skipif(
    KPlatform != "win32", reason="Windows WMI process creation and guard mutex boundary"
)
def CheckBundleOps(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/Boundary/CheckBundleOps.py"
            ),
            str(TmpPath / "BundleOps"),
            str(KRepoRoot),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "passed 20 bundle deployment scenarios" in Process.stdout

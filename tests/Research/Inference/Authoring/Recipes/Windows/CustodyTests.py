from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from sys import platform as KPlatform

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot


# custody must drain real processes and ledgers before admitting bounded boundary work
@CaseMark.skipif(KPlatform != "win32", reason="Windows guard mutex process boundary")
def CheckCustody(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(KRepoRoot / "re/automation/Operations/CaptureGuard/CheckCustody.py"),
            str(TmpPath),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=45,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert (
        "custody process drain hold release expiry overrun and fencing passed"
        in Process.stdout
    )

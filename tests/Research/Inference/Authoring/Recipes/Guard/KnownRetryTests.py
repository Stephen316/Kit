from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.Research.SupervisorClient import KRepoRoot


# persisted crash classification and recovery must survive the actual host process boundary
def CheckKnownRetry(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/CheckKnownRecovery.py"
            ),
            str(TmpPath / "KnownRecovery"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "passed 29 filesystem recovery scenarios" in Process.stdout

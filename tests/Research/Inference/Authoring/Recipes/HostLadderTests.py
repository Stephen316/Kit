from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from sys import platform as KPlatform

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot


# real receipt persistence must retain three workers before a separately recorded serial incident
def CheckHostLadder(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot / "re/automation/Operations/CaptureGuard/CheckParallelHost.py"
            ),
            str(TmpPath / "HostLadder"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "five to three to incident one" in Process.stdout


# measured group receipts must constrain future hosts without rewriting sealed capture settings
def CheckSevenHost(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/CheckSevenAdmission.py"
            ),
            str(TmpPath / "SevenHost"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "seven five three incident one" in Process.stdout


# completed native store evidence must constrain successors without changing capture or memory custody
def CheckSuccessor(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/CheckSuccessorSelection.py"
            ),
            str(TmpPath / "Successor"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "completed evidence selection" in Process.stdout


# recovery journals must survive a process restart and deny unsafe ownership observations
def CheckRecovery(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/CheckRecoveryPromotion.py"
            ),
            str(TmpPath / "Recovery"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "native acceptance not exercised" in Process.stdout


# capture admission must preserve decoder progress and stop native claims at durable batch boundaries
def CheckAutoGate(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(KRepoRoot / "re/automation/Operations/CaptureGuard/CheckAutoGate.py"),
            str(TmpPath / "CaptureGate"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "passed subprocess/filesystem admission" in Process.stdout


# mixed variant holds must preserve passing capture and decoder progress without sealed job mutation
def CheckMixedGate(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/CheckMixedAdmission.py"
            ),
            str(TmpPath / "MixedGate"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "passed mixed cohort held native jobs" in Process.stdout


# an interrupted running canary must hold only its own variant and never block admission forever
@CaseMark.skipif(KPlatform != "win32", reason="Windows process creation time liveness")
def CheckCanaryStop(TmpPath: FilePath) -> None:
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/Operations/CaptureGuard/CheckCanaryInterruption.py"
            ),
            str(TmpPath / "CanaryInterruption"),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "passed 5 canary interruption scenarios" in Process.stdout

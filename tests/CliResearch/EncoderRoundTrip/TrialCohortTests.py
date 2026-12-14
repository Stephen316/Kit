from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExecutable

from pytest import mark as TestMark


# a subprocess must exercise trial grouping across isolated editor and verifier process exits
@TestMark.parametrize("FileLimit", (3, 8))
def CheckReopens(TmpPath: FilePath, FileLimit: int) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    ProcessResult = RunProcess(
        [
            PythonExecutable,
            "-B",
            str(
                RootPath
                / "re"
                / "automation"
                / "Acceptance"
                / "DesktopReaderWriter20261205"
                / "TrialCohortProcess.py"
            ),
            str(TmpPath),
            str(FileLimit),
        ],
        cwd=RootPath,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert ProcessResult.returncode == 0, ProcessResult.stderr

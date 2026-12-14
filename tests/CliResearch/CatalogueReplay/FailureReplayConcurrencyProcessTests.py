from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# verify sealed replay admission can coexist with a decoder writing to the same controller
def CheckReplaySync(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            "-B",
            str(RootPath / "re/automation/FailureRecovery/ConcurrencySmoke.py"),
            str(TmpPath / "ReplayConcurrency"),
        ],
        cwd=RootPath,
        check=True,
        timeout=120,
    )

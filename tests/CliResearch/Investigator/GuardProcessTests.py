from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# retained native evidence must reproduce a caught guard without changing the strict document
def CheckGuard(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/GuardSmoke.py"),
            str(TmpPath / "GuardFlow"),
        ],
        cwd=RootPath,
        check=True,
        timeout=600,
    )

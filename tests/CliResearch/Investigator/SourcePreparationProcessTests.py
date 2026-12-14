from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# interrupt an actual sparse git checkout inside the supervised worker and retry its existing job
def CheckSourcePrep(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/SourcePreparationSmoke.py"),
            str(TmpPath / "SourcePreparation"),
        ],
        cwd=RootPath,
        check=True,
        timeout=360,
    )

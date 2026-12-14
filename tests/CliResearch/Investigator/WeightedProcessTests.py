from pathlib import Path as FilePath

from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# actual claims and child lifetimes must prove weighted stage overlap and pressure refusal
def CheckWeights(TmpPath: FilePath) -> None:

    RootPath = ResearchRoot()

    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/WeightedSmoke.py"),
            str(TmpPath / "WeightedFlow"),
            str(FilePath(__file__).resolve().parents[3]),
        ],
        cwd=RootPath,
        check=True,
        timeout=300,
    )

from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# interrupted provider requests must retain their charge while other questions continue
def CheckRepairPool(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/InvestigationPoolSmoke.py"),
            str(TmpPath / "RepairPool"),
        ],
        cwd=RootPath,
        check=True,
        timeout=900,
    )

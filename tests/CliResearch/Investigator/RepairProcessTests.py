from pathlib import Path as FilePath

from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# the real cli must acquire corpus receipts retry through a provider process and preserve reservations across restart
def CheckRepairLoop(TmpPath: FilePath) -> None:

    RootPath = ResearchRoot()

    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/RepairSmoke.py"),
            "--directory",
            str(TmpPath / "RepairLoop"),
        ],
        cwd=RootPath,
        check=True,
        timeout=900,
    )

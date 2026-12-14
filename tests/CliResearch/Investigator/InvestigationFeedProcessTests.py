from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# the repair feeder must queue only a reproducible guard from the admitted evidence
def CheckRepairFeed(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/InvestigationFeedSmoke.py"),
            str(TmpPath / "RepairFeed"),
        ],
        cwd=RootPath,
        check=True,
        timeout=400,
    )

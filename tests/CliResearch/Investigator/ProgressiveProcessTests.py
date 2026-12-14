from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# a restarted watcher must expose newly completed decoder receipts without preparing the native group again
def CheckProgress(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/ProgressiveEvidenceSmoke.py"),
            str(TmpPath / "ProgressiveFlow"),
        ],
        cwd=RootPath,
        check=True,
        timeout=360,
    )

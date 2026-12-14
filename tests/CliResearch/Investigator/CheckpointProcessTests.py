from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# the published decoder input must cross the owned checkpoint and controller process boundaries
def CheckCheckpoint(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/CheckpointSmoke.py"),
            str(TmpPath / "CheckpointFlow"),
        ],
        cwd=RootPath,
        check=True,
        timeout=360,
    )

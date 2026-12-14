from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# supervisor recovery must retain native custody through its actual bootstrap and reader process boundary
def CheckOverlay(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/OverlaySmoke.py"),
            str(TmpPath / "OverlayFlow"),
            str(FilePath(__file__).resolve().parents[3]),
        ],
        cwd=RootPath,
        check=True,
        timeout=300,
    )

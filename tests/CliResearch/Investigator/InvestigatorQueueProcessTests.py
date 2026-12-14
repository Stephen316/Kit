from pathlib import Path as FilePath

from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# actual programme processes must overlap slow repair recover exited workers and retain per item quarantine on resume
def CheckQueueFlow(TmpPath: FilePath) -> None:

    RootPath = ResearchRoot()

    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/QueueSmoke.py"),
            "--directory",
            str(TmpPath / "QueueFlow"),
            "--helpers",
            str(FilePath(__file__).resolve().parents[1] / "CatalogueReplay"),
        ],
        cwd=RootPath,
        check=True,
        timeout=600,
    )

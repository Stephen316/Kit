from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# a gracefully sealed checkpoint must survive an interrupted authenticated controller switch
def CheckMigration(TmpPath: FilePath) -> None:

    RootPath = ResearchRoot()

    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/QueueSmoke.py"),
            "--directory",
            str(TmpPath / "MigrationFlow"),
            "--helpers",
            str(FilePath(__file__).resolve().parents[1] / "CatalogueReplay"),
            "--migration",
        ],
        cwd=RootPath,
        check=True,
        timeout=300,
    )

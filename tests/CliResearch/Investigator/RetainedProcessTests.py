from pathlib import Path as FilePath

from subprocess import run as RunProcess

from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# retained evidence must cross the actual broker process without changing private source stores
def CheckRetained(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/RetainedProcessSmoke.py"),
            "--directory",
            str(TmpPath / "RetainedProtocol"),
        ],
        cwd=RootPath,
        check=True,
        timeout=240,
    )

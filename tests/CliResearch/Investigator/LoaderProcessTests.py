# process artifacts must use the suite-owned directory boundary
from pathlib import Path as FilePath

# the loader contract must execute in fresh interpreter processes
from subprocess import run as RunProcess

# the suite and subprocess peers must use the same pinned interpreter
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# real adapter protocol processes must authenticate artifacts before exposing sanitized evidence
def CheckLoader(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/LoaderProcessSmoke.py"),
            "--directory",
            str(TmpPath / "LoaderProtocol"),
        ],
        cwd=RootPath,
        check=True,
        timeout=120,
    )

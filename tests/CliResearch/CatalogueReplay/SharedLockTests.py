from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe, platform as Platform

from pytest import mark as TestMark

from tests.CliResearch.ResearchRoot import ResearchRoot


# shared ownership must delay model work while preserving native progress and operator controls
@TestMark.skipif(Platform == "win32", reason="uses posix executable protocol peers")
@TestMark.parametrize("Scenario", ("release", "pause", "changed"))
def CheckSharedLock(TmpPath: FilePath, Scenario: str) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Acceptance/SharedRepairWait/ProcessCheck.py"),
            Scenario,
            str(TmpPath / "Process"),
        ],
        check=True,
        timeout=240,
    )

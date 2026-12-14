from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe, platform as Platform

from pytest import mark as TestMark

from tests.CliResearch.ResearchRoot import ResearchRoot


# reader recovery must survive separate provider and verifier processes without resetting reservations
@TestMark.skipif(Platform == "win32", reason="uses posix executable protocol peers")
@TestMark.parametrize(
    "Scenario", ("baseline", "candidate", "refuted", "limit", "interrupted", "unknown")
)
def CheckRecovery(TmpPath: FilePath, Scenario: str) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(
                RootPath
                / "re/automation/Acceptance/ReaderReportRecovery/ProcessChecks.py"
            ),
            Scenario,
            str(TmpPath / "Process"),
        ],
        check=True,
        timeout=360,
    )

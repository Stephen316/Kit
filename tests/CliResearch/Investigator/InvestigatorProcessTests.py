from subprocess import run as RunProcess
from sys import executable as PythonExe, platform as Platform

from pytest import mark as TestMark

from tests.CliResearch.ResearchRoot import ResearchRoot


# real cli processes must preserve privacy charges and isolated edits across investigator restarts
@TestMark.skipif(Platform == "win32", reason="uses posix executable protocol peers")
def CheckInvestigator() -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [PythonExe, str(RootPath / "re/automation/Investigator/ProcessSmoke.py")],
        cwd=RootPath,
        check=True,
        timeout=360,
    )

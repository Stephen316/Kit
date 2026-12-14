from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from pytest import mark as TestMark

from tests.CliResearch.ResearchRoot import ResearchRoot


# native ownership must remain renewed during a single slow controller exchange
@TestMark.parametrize(
    "CaseMode",
    (
        "healthy",
        "deadline",
        "cancel",
        "target_cancel",
        "shutdown",
        "fetch",
        "held_pause",
        "held_shutdown",
        "fetch_cancel",
        "nested_held",
        "nested_fetch",
    ),
)
def CheckHeartbeat(TmpPath: FilePath, CaseMode: str) -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/HeartbeatSmoke.py"),
            str(TmpPath / "HeartbeatFlow"),
            str(FilePath(__file__).resolve().parents[3]),
            CaseMode,
        ],
        cwd=RootPath,
        check=True,
        timeout=180,
    )

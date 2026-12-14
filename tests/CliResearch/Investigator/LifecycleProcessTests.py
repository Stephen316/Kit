# caller-owned fixture paths keep protocol artifacts outside live campaign stores
from pathlib import Path as FilePath

from subprocess import run as RunProcess
from sys import executable as PythonExe

from tests.CliResearch.ResearchRoot import ResearchRoot


# real cli migration and materialization must preserve earlier charges and reject stale operator authority
def CheckLifecycle() -> None:
    RootPath = ResearchRoot()
    _ = RunProcess(
        [PythonExe, str(RootPath / "re/automation/Investigator/LifecycleSmoke.py")],
        cwd=RootPath,
        check=True,
        timeout=900,
    )


# real imported capture artifacts must preserve repetition and unchanged host failure guards across cli upgrades
def CheckImportedProgress(TmpPath: FilePath) -> None:
    # the complete candidate supplies the authenticated capture-import and migration implementations
    RootPath = ResearchRoot()
    # the child replays protocol artifacts and preseeded decisions without a model or native application
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/Investigator/NativeExitCheck.py"),
            str(TmpPath / "NativeProgress"),
        ],
        cwd=RootPath,
        check=True,
        timeout=600,
    )

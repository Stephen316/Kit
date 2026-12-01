import os as OsTools
import sys as SysTools
from pathlib import Path
from subprocess import run as RunProcess


# approval must depend on complete immutable input delivery through real collector reader and validator processes
def CheckBundle() -> None:
    RootPath = Path(__file__).resolve().parents[3]
    Result = RunProcess(
        [
            "node",
            str(Path(__file__).with_name("RunBundle.cjs")),
            str(RootPath / ".github/scripts/Review/Bundle"),
        ],
        env={
            **OsTools.environ,
            "PATH": str(Path(SysTools.executable).parent)
            + OsTools.pathsep
            + OsTools.environ.get("PATH", ""),
        },
        check=False,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr


# scoped approval must retain immutable delivery evidence through the real collector and prompt boundary
def CheckScoped() -> None:
    RootPath = Path(__file__).resolve().parents[3]
    Result = RunProcess(
        [
            "node",
            str(Path(__file__).with_name("ScopedProcess.cjs")),
            str(RootPath / ".github/scripts/Review/Bundle"),
        ],
        env={
            **OsTools.environ,
            "PATH": str(Path(SysTools.executable).parent)
            + OsTools.pathsep
            + OsTools.environ.get("PATH", ""),
        },
        check=False,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr

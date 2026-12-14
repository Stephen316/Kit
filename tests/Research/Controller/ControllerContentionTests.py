from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from pytest import mark as TestMark


# independent processes must preserve transactions and lease servicing through transient sqlite locks
@TestMark.parametrize(
    "ModeArgs", ((), ("--commit",), ("--supervisor",), ("--invalid",))
)
def CheckContention(TmpPath: FilePath, ModeArgs: tuple[str, ...]) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    _ = RunProcess(
        [
            PythonExe,
            str(RootPath / "re/automation/LedgerContentionProbe.py"),
            "--root",
            str(RootPath),
            "--directory",
            str(TmpPath / "Contention"),
            "--seconds",
            "1.5",
            *ModeArgs,
        ],
        cwd=RootPath,
        check=True,
        timeout=300,
    )

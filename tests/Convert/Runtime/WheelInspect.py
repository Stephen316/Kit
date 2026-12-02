from pathlib import Path as FilePath
from shutil import which as FindProgram
from subprocess import run as RunProcess
from sys import executable as PythonExe
from zipfile import ZipFile

from tests.Convert.Runtime.RuntimeRules import KNativeSuffixes
from tests.Convert.Runtime.WheelMetadata import CheckWheelMeta


# wheel inspection and installation keep isolated execution limited to declared runtime packages
def ExtractWheel(WheelPath: FilePath, InstallRoot: FilePath) -> None:
    with ZipFile(WheelPath) as ArchiveData:
        EntryNames = tuple(ArchiveData.namelist())
        assert not any(
            NameValue.casefold().endswith(KNativeSuffixes) for NameValue in EntryNames
        )
        CheckWheelMeta(ArchiveData, EntryNames)
    UvPath = FindProgram("uv")
    assert UvPath is not None
    InstallResult = RunProcess(
        (
            UvPath,
            "pip",
            "install",
            "--no-progress",
            "--python",
            PythonExe,
            "--target",
            str(InstallRoot),
            str(WheelPath),
        ),
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert InstallResult.returncode == 0, InstallResult.stdout + InstallResult.stderr

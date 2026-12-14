from json import loads as DecodeJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from sys import platform as HostPlatform

from pytest import mark as TestMark


# the desktop source planner must preserve both generated parts and refuse altered neutral bytes
@TestMark.skipif(
    HostPlatform != "win32", reason="desktop campaign uses Windows native locators"
)
def CheckReuse(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[4]
    ScriptPath = (
        RootPath / "re/automation/Acceptance/DesktopWriterReuse/CompareWriter.py"
    )
    RunValue = RunProcess(
        [PythonExe, "-B", str(ScriptPath), str(TmpPath)],
        cwd=RootPath,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert RunValue.returncode == 0, RunValue.stderr
    Report = DecodeJson(RunValue.stdout)
    assert Report["artifacts_equal"] == 5 and Report["changed_source"] == "rejected"

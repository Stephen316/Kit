from json import loads as ReadJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from sys import platform as HostPlatform

from pytest import mark as TestMark

# framework capture numbers must survive their actual python and native process boundary
KWindowsOnly = TestMark.skipif(
    HostPlatform != "win32", reason="Windows Framework capture"
)


# exact capture metadata must retain recorded regressions and arbitrary finite binary values
@KWindowsOnly
def CheckNumbers(TmpPath: FilePath) -> None:
    RepoRoot = FilePath(__file__).resolve().parents[4]
    ReplayPath = (
        RepoRoot
        / "re/automation/CaptureTools/Catalogue/SolidWorks/NumericReplay/Replay.py"
    )
    ReportPath = TmpPath / "Report.json"
    Result = RunProcess(
        [PythonExe, str(ReplayPath), "--report", str(ReportPath)],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
    Report = ReadJson(ReportPath.read_bytes())
    assert Report["passed"] and Report["failures"] == []
    assert Report["recorded_regressions"] == 28
    assert Report["previously_matching"] == 532
    assert Report["values_per_culture"] >= 20000
    assert Report["cultures"] == 2
    assert Report["literal_forms"] == 2

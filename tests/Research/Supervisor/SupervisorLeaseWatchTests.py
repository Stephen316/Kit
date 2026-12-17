import subprocess as Subprocess
import sys as System
from pathlib import Path as FilePath


# blocked subprocess calls must leave passive evidence without changing supervisor control decisions
def CheckLeaseWatch() -> None:
    RepoRoot = FilePath(__file__).resolve().parents[3]
    ResultInfo = Subprocess.run(
        [System.executable, str(RepoRoot / "re/automation/LeaseWatchProbe.py")],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert ResultInfo.returncode == 0, ResultInfo.stderr
    assert '"outcome": "passed"' in ResultInfo.stdout

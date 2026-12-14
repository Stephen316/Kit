import subprocess as Subprocess
import sys as System
from pathlib import Path as FilePath


# saved native edit evidence must agree through the public reader in a fresh process
def CheckSavedEdit() -> None:
    RootValue = FilePath(__file__).resolve().parents[3]
    Result = Subprocess.run(
        [
            System.executable,
            str(RootValue / "re/solidworks/SavedEdit20261207/Verify.py"),
        ],
        cwd=RootValue,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Result.returncode == 0, Result.stderr + Result.stdout

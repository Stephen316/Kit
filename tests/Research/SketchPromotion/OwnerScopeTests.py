from pathlib import Path as FilePath
from subprocess import run as RunChild
from sys import executable as PythonPath


# scoped identities must cross the independent verifier process without relying on opaque token equality
def CheckOwnerScope(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    Process = RunChild(
        [
            PythonPath,
            "-B",
            str(
                RootPath
                / "re/automation/Acceptance/SketchIdentity/OwnerProcessSmoke.py"
            ),
            "--output",
            str(TmpPath),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert Process.returncode == 0, (Process.stdout, Process.stderr)

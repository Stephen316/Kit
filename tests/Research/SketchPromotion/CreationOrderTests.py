from pathlib import Path as FilePath
from subprocess import run as RunChild
from sys import executable as PythonPath
from tempfile import mkdtemp as MakeTemp


# the registered authoring probe must cross controller and receipt boundaries without touching the native oracle
def CheckCreation() -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    OutputPath = MakeTemp(prefix="KitCreationOrderProcess")
    Process = RunChild(
        [
            PythonPath,
            "-B",
            str(
                RootPath
                / "re/automation/Acceptance/SketchIdentity/CreationOrder/ProcessSmoke.py"
            ),
            "--output",
            OutputPath,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert Process.returncode == 0, (Process.stdout, Process.stderr)

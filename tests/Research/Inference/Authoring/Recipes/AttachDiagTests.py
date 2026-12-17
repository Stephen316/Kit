from pathlib import Path as FilePath
from subprocess import run as RunProcess

from tests.Research.Inference.Authoring.SolidWorks.NativeInterop import LoadInterop
from tests.Research.Inference.Authoring.SolidWorks.SystemShell import SystemShell
from tests.Research.SupervisorClient import KRepoRoot


# a live process must retain missing registration evidence without changing its lifetime
def CheckAttachDiag(TmpPath: FilePath) -> None:
    _, InteropPath = LoadInterop()
    Process = RunProcess(
        [
            str(SystemShell()),
            "-NoProfile",
            "-NonInteractive",
            "-STA",
            "-File",
            str(FilePath(__file__).parent / "Windows/AttachProbe.ps1"),
            "-Repository",
            str(KRepoRoot),
            "-InteropAssembly",
            str(InteropPath),
            "-Destination",
            str(TmpPath),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "live missing ROT" in Process.stdout

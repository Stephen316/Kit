import os as OsLayer
from pathlib import Path as FilePath
from subprocess import CompletedProcess, run as RunProcess
from sys import executable as KPythonPath


# absolute source paths keep cli subprocesses on the tested checkout after they change directories
def RunFusionCli(
    Directory: FilePath, ModuleName: str, *Arguments: str
) -> CompletedProcess[str]:
    RootPath = FilePath(__file__).resolve().parents[4]
    Environment = dict(OsLayer.environ)
    Environment["PYTHONPATH"] = OsLayer.pathsep.join(
        (str(RootPath / "src"), str(RootPath / "Cli"), str(RootPath))
    )
    return RunProcess(
        (KPythonPath, "-m", ModuleName, *Arguments),
        cwd=Directory,
        env=Environment,
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )

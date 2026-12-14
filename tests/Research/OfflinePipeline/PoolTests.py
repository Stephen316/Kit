from os import environ as CurrentEnv, pathsep as PathSep
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExec

from tests.CliResearch.EncoderRoundTrip.ExactReceiptTests import BuildColdSource
from tests.CliResearch.ResearchRoot import ResearchRoot


# a normal interpreter must exercise reused writer and replay processes and reject corrupted evidence
def CheckPool(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    InputsPath = RootPath / "re/solidworks/measurements/2026/EncoderRoundTrip"
    SourcePath = BuildColdSource(TmpPath, RootPath, InputsPath)
    ScriptPath = FilePath(__file__).with_name("PoolProcess.py")
    SearchPaths = (RootPath / "re/automation", RootPath / "re", RootPath / "src")
    Result = RunProcess(
        (
            PythonExec,
            "-B",
            str(ScriptPath),
            str(RootPath),
            str(SourcePath),
            str(TmpPath),
        ),
        env={**CurrentEnv, "PYTHONPATH": PathSep.join(map(str, SearchPaths))},
        cwd=TmpPath,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr

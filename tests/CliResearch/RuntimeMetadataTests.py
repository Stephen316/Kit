from json import loads as DecodeJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from tests.CliResearch.ResearchRoot import ResearchRoot


# real sparse Git preparation must fail before catalogue state or native jobs exist
def CheckRuntimeMetadata(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    Result = RunProcess(
        (
            KPythonPath,
            "-B",
            str(RootPath / "re/automation/RuntimeMetadataAcceptance.py"),
            str(TmpPath),
        ),
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Result.returncode == 0, Result.stderr or Result.stdout
    Report = DecodeJson(Result.stdout)
    assert Report["sparse_omission_rejected"]
    assert Report["restored_sparse_accepted"]
    assert Report["programme_rejected_before_output"] == ["pyproject.toml", "uv.lock"]

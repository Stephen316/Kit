from json import loads as LoadJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from tests.Convert.Api.SupportOwner.SupportFixture import (
    CheckTarget,
    KSource,
    PrepareTarget,
)


# a subprocess exercises public convert and write independently of internal qualification helpers
def CheckOwner() -> None:
    Result = RunProcess(
        (
            KPythonPath,
            "-m",
            "tests.Convert.Api.SupportOwner.RunSupportSdk",
        ),
        cwd=FilePath(__file__).resolve().parents[4],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stderr


# the installed command checks the full source history before publishing any destination
def CheckCliHistory(TmpPath: FilePath) -> None:
    Target, Companion = PrepareTarget(TmpPath)
    Result = RunProcess(
        (
            KPythonPath,
            "-m",
            "KitCli",
            "convert",
            str(KSource),
            str(Target),
            "--from",
            "solidworks.sldprt",
            "--to",
            "fusion.f3d",
            "--overwrite",
            "--json",
        ),
        cwd=FilePath(__file__).resolve().parents[4],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert Result.returncode == 1 and not Result.stdout
    assert (
        "NativeFeature records are not conversion-ready"
        in LoadJson(Result.stderr)["message"]
    )
    CheckTarget(Target, Companion)

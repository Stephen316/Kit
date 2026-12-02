from json import loads as LoadJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from convert.Formats.Fusion.DocumentCodec.EmitDocument import EmitDocument
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from tests.Convert.Api.InputAlias.AliasTargets import AliasTargets
from tests.Convert.Commands.CliProcess import CliProcess


# installed sdk conversion must protect input files and buffers across both real output routes
def CheckSdkAlias() -> None:
    Result = RunProcess(
        (KPythonPath, "-m", "tests.Convert.Api.InputAlias.RunPathSdk"),
        cwd=FilePath(__file__).resolve().parents[4],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stderr


# ordinary cli alias checks must continue to refuse all forms of input identity
def CheckCliAlias(TmpPath: FilePath) -> None:
    Source = TmpPath / "design.f3d"
    Target = TmpPath / "output.f3d"
    Content = EmitDocument(
        DocumentSpec(
            "Path identity",
            "height",
            17.0,
            ProfileKind="rectangle",
            ConstrainRectangle=True,
        )
    )
    _ = Source.write_bytes(Content)
    _ = Target.write_bytes(b"occupied native destination")
    Options = ("--from", "fusion.f3d", "--to", "fusion.f3d", "--overwrite", "--json")
    Unmeasured = CliProcess(TmpPath, "convert", str(Source), str(Target), *Options)
    assert Unmeasured.returncode == 1 and Unmeasured.stdout == ""
    assert "application usability" in LoadJson(Unmeasured.stderr)["message"]
    assert Target.read_bytes() == b"occupied native destination"
    for Alias in AliasTargets(Source):
        Refusal = CliProcess(TmpPath, "convert", str(Source), str(Alias), *Options)
        assert Refusal.returncode == 1 and Refusal.stdout == ""
        assert (
            LoadJson(Refusal.stderr)["message"]
            == "Source and destination must be different files"
        )
        assert Alias.samefile(Source) and Source.read_bytes() == Content
        assert Target.read_bytes() == b"occupied native destination"

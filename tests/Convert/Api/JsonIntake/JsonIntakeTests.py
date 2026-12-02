from json import loads as LoadJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from convert import open_document as OpenDocument
from convert import write_document as WriteDocument
from interchange.Payloads.PayloadRoles import PayloadRole
from tests.Convert.Api.JsonIntake.BuildIntake import BuildIntake
from tests.Convert.Commands.CliProcess import CliProcess


# filtered conversion must reach the same sdk admission boundary from a fresh python process
def CheckSdkIntake() -> None:
    Result = RunProcess(
        (KPythonPath, "-m", "tests.Convert.Api.JsonIntake.RunSdkIntake"),
        cwd=FilePath(__file__).resolve().parents[4],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stderr


# ordinary cli conversion must preserve destinations for unmeasured and retained record refusals
def CheckCliIntake(TmpPath: FilePath) -> None:
    Source = TmpPath / "source.json"
    Target = TmpPath / "target.f3d"
    Arguments = (
        "convert",
        str(Source),
        str(Target),
        "--from",
        "interchange.json",
        "--to",
        "fusion.f3d",
        "--overwrite",
        "--json",
    )
    _ = Source.write_text(BuildIntake().to_json(), encoding="utf-8")
    _ = Target.write_bytes(b"occupied destination")
    Result = CliProcess(TmpPath, *Arguments)
    assert Result.returncode == 1 and Result.stdout == ""
    assert "application usability" in LoadJson(Result.stderr)["message"]
    assert Target.read_bytes() == b"occupied destination"
    Prior = Target.read_bytes()
    Original = BuildIntake(PayloadRole.KBrep).to_json()
    _ = Source.write_text(Original, encoding="utf-8")
    Refusal = CliProcess(TmpPath, *Arguments)
    assert Refusal.returncode == 1 and Refusal.stdout == ""
    assert "RetainedPayload" in LoadJson(Refusal.stderr)["message"]
    assert Target.read_bytes() == Prior
    assert Source.read_text(encoding="utf-8") == Original


# the ordinary command must retain a saved inspection view or refuse native publication
def CheckCliView(TmpPath: FilePath) -> None:
    Source = TmpPath / "source.json"
    Neutral = TmpPath / "filtered.json"
    Target = TmpPath / "view.f3d"
    CopyPath = TmpPath / "copy.json"
    Document = BuildIntake(PayloadRole.KBrep)
    _ = Source.write_text(Document.to_json(), encoding="utf-8")
    ViewDoc = OpenDocument(Source, source_format="interchange.json", include_brep=False)
    _ = WriteDocument(ViewDoc, Neutral, destination_format="interchange.json")
    _ = Target.write_bytes(b"occupied")
    Arguments = ("--from", "interchange.json", "--overwrite", "--json")
    Refusal = CliProcess(TmpPath, "convert", str(Neutral), str(Target), *Arguments)
    assert Refusal.returncode == 1 and Refusal.stdout == ""
    assert "RetainedPayload" in LoadJson(Refusal.stderr)["message"]
    assert Target.read_bytes() == b"occupied"
    Export = CliProcess(TmpPath, "convert", str(Neutral), str(CopyPath), *Arguments)
    assert Export.returncode == 0, Export.stderr
    assert OpenDocument(CopyPath, source_format="interchange.json") == ViewDoc

from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath

from pytest import mark as TestMark

from tests.Convert.Api.Fusion.SetProbeSolids import SetProbeSolids
from tests.Convert.Commands.CliProcess import CliProcess


# the public conversion process must refuse every nonliteral solid observation before mutating output
@TestMark.parametrize(
    "StageName",
    (
        "before",
        "after",
        "opened",
        "rebuilt",
        "measured",
        "restored",
        "reopened",
        "restored_reopened",
    ),
)
@TestMark.parametrize("FlagName", ("false", "missing", "number", "null"))
def CheckSolid(TmpPath: FilePath, StageName: str, FlagName: str) -> None:
    FixtureRoot = (
        FilePath(__file__).resolve().parents[4] / "re/Fusion/WriterMeasurement"
    )
    Source = FixtureRoot / "edited.f3d"
    Receipt = LoadJson((FixtureRoot / "edited-receipt.json").read_bytes())
    Original = Source.read_bytes()
    SetProbeSolids(Receipt)
    if StageName in ("before", "after"):
        State = Receipt["controls"][StageName]["opened"]
    elif StageName in ("opened", "rebuilt"):
        State = Receipt["candidate"][StageName]
    else:
        State = Receipt["candidate"]["edits"][0][StageName]
    Solid = State["bodies"][0]
    if FlagName == "missing":
        del Solid["solid"]
    else:
        Solid["solid"] = {"false": False, "number": 1, "null": None}[FlagName]
    ReceiptPath = TmpPath / "ProtocolReceipt.json"
    Encoded = DumpJson(Receipt).encode()
    _ = ReceiptPath.write_bytes(Encoded)
    Target = TmpPath / "Existing.f3d"
    _ = Target.write_bytes(b"existing output")
    Result = CliProcess(
        TmpPath,
        "convert",
        str(Source),
        str(Target),
        "--overwrite",
        "--native-measurement",
        str(ReceiptPath),
        "--json",
    )
    assert Result.returncode == 1, Result.stdout + Result.stderr
    assert "explicitly solid body" in Result.stderr
    assert Target.read_bytes() == b"existing output"
    assert Source.read_bytes() == Original
    assert ReceiptPath.read_bytes() == Encoded

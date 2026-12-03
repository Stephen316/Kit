from pathlib import Path as FilePath

from pytest import mark as MarkTests, raises as RaisesError

from convert import open_document as OpenDocument
from convert.adapters.Fusion import PrepareNeutral
from tests.Convert.Commands.CliProcess import CliProcess
from tests.Convert.Integration.Fusion.SpanAuthoring.BreakSpanOwner import BreakSpanOwner
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel


# actual encoded ownership corruption must refuse through both strict public readers
@MarkTests.parametrize(
    ("CaseName", "Message"),
    (
        ("owner", "parameter owner is inconsistent"),
        ("reciprocal", "binding is not reciprocal"),
        ("result", "requires one extrusion body"),
        ("body_owner", "circular span body ownership disagrees"),
    ),
)
def TestSpanWire(TmpPath: FilePath, CaseName: str, Message: str) -> None:
    Prepared = PrepareNeutral(MakeSpanModel())
    Candidate = TmpPath / "Malformed.f3d"
    _ = Candidate.write_bytes(BreakSpanOwner(Prepared.Payload, CaseName))
    with RaisesError(ValueError, match=Message):
        _ = OpenDocument(Candidate, strict=True)
    Output = TmpPath / "Absent.json"
    Refusal = CliProcess(TmpPath, "decode", str(Candidate), "--output", str(Output))
    assert Refusal.returncode == 1 and not Output.exists()
    assert Message in Refusal.stderr and "Traceback" not in Refusal.stderr

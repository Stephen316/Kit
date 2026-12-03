from dataclasses import replace as ReplaceData
from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert.adapters.Fusion import PrepareNeutral

from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel
from tests.Convert.Integration.Fusion.SpanAuthoring.RunPrepCli import RunPrepCli


# malformed neutral state must fail before staging any candidate bytes
def TestPrepFail(TmpPath: FilePath) -> None:
    Model = ReplaceData(MakeSpanModel(), metadata={"unexpected": True})
    Source = TmpPath / "Model.json"
    Target = TmpPath / "Absent.f3d"
    _ = Source.write_bytes(Model.to_json().encode())
    Refusal = RunPrepCli(TmpPath, "convert", str(Source), str(Target))
    assert Refusal.returncode == 1 and not Target.exists()
    assert not Refusal.stdout and "Traceback" not in Refusal.stderr
    assert set(TmpPath.iterdir()) == {Source}


# a literal zero taper must match the exact driver value before preparation can publish
def TestTaperSign(TmpPath: FilePath) -> None:
    Model = MakeSpanModel()
    Along, Taper, Against, Second = Model.parameters
    Negative = -0.0
    assert Negative.hex() == "-0x0.0p+0" and Taper.value.value == 0.0
    Modified = ReplaceData(Taper, value=ReplaceData(Taper.value, value=Negative))
    Document = ReplaceData(Model, parameters=(Along, Modified, Against, Second))
    with RaisesError(
        ValueError, match="does not preserve the supplied owned d2 driver"
    ):
        _ = PrepareNeutral(Document)
    Source = TmpPath / "Model.json"
    Target = TmpPath / "Absent.f3d"
    Original = Document.to_json()
    assert "-0.0" in Original
    _ = Source.write_text(Original, encoding="utf-8")
    Refusal = RunPrepCli(TmpPath, "KitCli", str(Source), str(Target))
    assert Refusal.returncode == 1
    assert "does not preserve the supplied owned d2 driver" in Refusal.stderr
    assert not Refusal.stdout and Source.read_text(encoding="utf-8") == Original
    assert set(TmpPath.iterdir()) == {Source}

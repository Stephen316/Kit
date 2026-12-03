from hashlib import sha256 as HashBytes
from json import loads as LoadJson
from pathlib import Path as FilePath

from pytest import mark as MarkTests

from convert import open_document as OpenDocument
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanDoc import CheckSpanDoc
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel
from tests.Convert.Integration.Fusion.SpanAuthoring.RunPrepCli import RunPrepCli


# the command must publish only its prepared bytes and attest neither native acceptance flag
@MarkTests.parametrize("ModuleName", ("convert", "KitCli"))
def TestPrepCli(TmpPath: FilePath, ModuleName: str) -> None:
    Model = MakeSpanModel()
    Source = TmpPath / "Model.json"
    Target = TmpPath / "Prepared.f3d"
    Original = Model.to_json().encode()
    _ = Source.write_bytes(Original)
    Result = RunPrepCli(TmpPath, ModuleName, str(Source), str(Target))
    assert Result.returncode == 0, Result.stderr
    Payload = Target.read_bytes()
    assert LoadJson(Result.stdout) == {
        "candidate_bytes": len(Payload),
        "candidate_sha256": HashBytes(Payload).hexdigest(),
        "status": "prepared",
        "vendor_loadable": False,
        "application_usable": False,
    }
    CheckSpanDoc(Model, OpenDocument(Target, strict=True))
    Refusal = RunPrepCli(TmpPath, ModuleName, str(Source), str(Target))
    assert Refusal.returncode == 1
    assert Target.read_bytes() == Payload and Source.read_bytes() == Original
    assert set(TmpPath.iterdir()) == {Source, Target}

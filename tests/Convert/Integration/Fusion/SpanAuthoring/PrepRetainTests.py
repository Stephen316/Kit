from dataclasses import replace as ReplaceData
from hashlib import sha256 as HashBytes
from pathlib import Path as FilePath

from interchange.document.Models.DocumentModel import CadDocument
from interchange.Payloads.PayloadRecord import BrepPayload
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel
from tests.Convert.Integration.Fusion.SpanAuthoring.RunPrepCli import RunPrepCli


# the command must admit only the original full graph so json loading cannot discard a retained payload before refusal
def TestPrepRetain(TmpPath: FilePath) -> None:
    DataBytes = b"independent retained payload"
    Retained = BrepPayload(
        "payload",
        "kit.retained",
        "auxiliary",
        "opaque fixture",
        HashBytes(DataBytes).hexdigest(),
        data=DataBytes,
    )
    Original = ReplaceData(MakeSpanModel(), brep_payloads=(Retained,))
    Source = TmpPath / "Model.json"
    Target = TmpPath / "Absent.f3d"
    _ = Source.write_bytes(Original.to_json().encode())
    Restored = CadDocument.read_json(Source)
    assert Restored.brep_payloads == (Retained,)
    Refusal = RunPrepCli(TmpPath, "convert", str(Source), str(Target))
    assert Refusal.returncode == 1 and not Target.exists()
    assert not Refusal.stdout and "Traceback" not in Refusal.stderr
    assert set(TmpPath.iterdir()) == {Source}

from hashlib import sha256 as HashBytes
from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert import open_document as OpenDocument, write_document as WriteDocument
from convert.adapters.Fusion import PrepareNeutral, SpanCandidate
from convert.adapters.registry.RegistryErrors import AdapterNotFoundError
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanCaps import CheckSpanCaps
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanCli import CheckSpanCli
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanDoc import CheckSpanDoc
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel


# preparation must retain exact candidate bytes and allow inspection without granting publication
def TestSpanPrep(TmpPath: FilePath) -> None:
    Source = TmpPath / "Request.json"
    Original = MakeSpanModel()
    _ = Source.write_bytes(Original.to_json().encode())
    Model = OpenDocument(Source, strict=True)
    assert Model == Original
    Prepared = PrepareNeutral(Model)
    assert isinstance(Prepared, SpanCandidate)
    Candidate = TmpPath / "Candidate.f3d"
    _ = Candidate.write_bytes(Prepared.Payload)
    assert Prepared.Digest == HashBytes(Candidate.read_bytes()).hexdigest()
    Reopened = OpenDocument(Candidate, strict=True)
    assert Reopened.source.sha256 == Prepared.Digest
    CheckSpanDoc(Original, Reopened)
    CheckSpanCaps(Prepared.Payload)
    with RaisesError(ValueError):
        _ = PrepareNeutral(Reopened)
    CheckSpanCli(TmpPath, Candidate, Reopened)
    assert Candidate.read_bytes() == Prepared.Payload


# ordinary sdk writing must leave an existing destination intact for read only native results
def TestSpanWrite(TmpPath: FilePath) -> None:
    Prepared = PrepareNeutral(MakeSpanModel())
    Reopened = OpenDocument(Prepared.Payload, source_format="f3d", strict=True)
    Target = TmpPath / "Unchanged.f3d"
    Sentinel = b"existing output"
    _ = Target.write_bytes(Sentinel)
    with RaisesError(AdapterNotFoundError, match="does not support the destination"):
        _ = WriteDocument(
            Reopened,
            Target,
            destination_format="f3d",
            allow_carrier=False,
            overwrite=True,
        )
    assert Target.read_bytes() == Sentinel and set(TmpPath.iterdir()) == {Target}

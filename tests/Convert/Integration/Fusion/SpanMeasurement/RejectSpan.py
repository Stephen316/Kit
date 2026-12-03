from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert.adapters.Fusion import PublishSpan, SpanCandidate
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Integration.Fusion.SpanMeasurement.CheckUntouched import (
    CheckUntouched,
    ReadTreeBytes,
)


# every refusal is checked with and without a populated caller destination
def RejectSpan(
    Directory: FilePath,
    Model: CadDocument,
    Candidate: SpanCandidate,
    Receipt: bytes,
    Evidence: dict[str, bytes],
    Diagnostic: str,
) -> None:
    Absent = Directory / "Absent.f3d"
    Occupied = Directory / "Occupied.f3d"
    _ = Occupied.write_bytes(b"existing destination")
    Expected = ReadTreeBytes(Directory)
    Payload = Candidate.Payload
    Original = Model.to_json()
    with RaisesError(ValueError, match=Diagnostic):
        _ = PublishSpan(Model, Candidate, Receipt, Evidence, Absent)
    CheckUntouched(Directory, Expected)
    with RaisesError(FileExistsError):
        _ = PublishSpan(Model, Candidate, Receipt, Evidence, Occupied)
    assert Candidate.Payload == Payload and Model.to_json() == Original
    CheckUntouched(Directory, Expected)

from hashlib import sha256 as HashBytes
from json import loads as LoadJson
from pathlib import Path as FilePath

from convert import open_document as OpenDocument
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanDoc import CheckSpanDoc
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel
from tests.Convert.Integration.Fusion.SpanMeasurement.CheckUntouched import (
    CheckUntouched,
    ReadTreeBytes,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.ReadSpanRecord import (
    ReadSpanRecord,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.RunSpanCli import RunSpanCli


# an actual prepare command must remain usable while pending publication and ordinary conversion refuse
def TestPublishCli(TmpPath: FilePath) -> None:
    Model = MakeSpanModel()
    Source = TmpPath / "Source.json"
    Candidate = TmpPath / "Candidate.f3d"
    _ = Source.write_bytes(Model.to_json().encode())
    Prepared = RunSpanCli(
        TmpPath, "KitCli", "prepare-fusion", str(Source), str(Candidate)
    )
    assert Prepared.returncode == 0, Prepared.stderr
    Payload = Candidate.read_bytes()
    assert LoadJson(Prepared.stdout) == {
        "candidate_bytes": len(Payload),
        "candidate_sha256": HashBytes(Payload).hexdigest(),
        "status": "prepared",
        "vendor_loadable": False,
        "application_usable": False,
    }
    CheckSpanDoc(Model, OpenDocument(Candidate, strict=True))
    DenyPublishCli(TmpPath, Source, Candidate)


# refusing a real pending record must neither stage output nor advertise native acceptance
def DenyPublishCli(Directory: FilePath, Source: FilePath, Candidate: FilePath) -> None:
    Receipt = Directory / "Receipt.json"
    _ = Receipt.write_bytes(ReadSpanRecord("PublicCandidateReceipt.json"))
    EvidenceDir = Directory / "Evidence"
    EvidenceDir.mkdir()
    Absent = Directory / "Absent.f3d"
    Occupied = Directory / "Occupied.f3d"
    _ = Occupied.write_bytes(b"existing destination")
    Expected = ReadTreeBytes(Directory)
    for Target in (Absent, Occupied):
        Failure = RunSpanCli(
            Directory,
            "KitCli",
            "publish-fusion",
            str(Source),
            str(Candidate),
            str(Receipt),
            str(Target),
            "--evidence",
            str(EvidenceDir),
        )
        assert Failure.returncode == 1 and not Failure.stdout, Failure.stderr
        assert Failure.stderr and "Traceback" not in Failure.stderr
        if Target == Absent:
            assert "receipt" in Failure.stderr.lower()
        assert "vendor_loadable" not in Failure.stderr
        assert "application_usable" not in Failure.stderr
        CheckUntouched(Directory, Expected)
    Failure = RunSpanCli(Directory, "KitCli", "convert", str(Source), str(Absent))
    assert Failure.returncode == 1 and not Failure.stdout, Failure.stderr
    assert "UnqualifiedGeometry" in Failure.stderr
    CheckUntouched(Directory, Expected)

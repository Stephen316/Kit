from collections.abc import Mapping
from hashlib import sha256 as HashBytes
from json import loads as LoadJson
from pathlib import Path as FilePath
from typing import cast as CastValue

from pytest import mark as MarkTests, raises as RaisesError

from convert.adapters.Fusion import PublishSpan, SpanCandidate
from interchange import CadDocument
from tests.Convert.Integration.Fusion.SpanMeasurement.CheckUntouched import (
    CheckUntouched,
    ReadTreeBytes,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.ReadDirectSeal import (
    ReadDirectSeal,
    RehashBlueBox,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.RunSpanCli import RunSpanCli


# the two actual public entry points must publish only measured bytes and refuse a coherent false observation
@MarkTests.parametrize("CaseName", ("Blue", "Green"))
@MarkTests.parametrize("Boundary", ("sdk", "cli"))
def TestDirPublish(TmpPath: FilePath, Boundary: str, CaseName: str) -> None:
    Source, Payload, Receipt, Evidence = ReadDirectSeal(CaseName)
    Candidate = SpanCandidate(Payload)
    Document = CadDocument.from_json(Source.decode())
    Target = TmpPath / "Published.f3d"
    CheckRefusals = CaseName == "Blue"
    if Boundary == "sdk":
        AssertDirSdk(Document, Candidate, Receipt, Evidence, Target, CheckRefusals)
    else:
        AssertDirCli(TmpPath, Target, Source, Payload, Receipt, Evidence, CheckRefusals)
    assert Target.read_bytes() == Payload


# the successful sdk result identifies the measured producer and keeps its output immutable
def AssertDirSdk(
    Document: CadDocument,
    Candidate: SpanCandidate,
    Receipt: bytes,
    Evidence: dict[str, bytes],
    Target: FilePath,
    CheckRefusals: bool,
) -> None:
    Result = PublishSpan(Document, Candidate, Receipt, Evidence, Target)
    assert Result.IsVendorLoadable and Result.IsAppUsable
    assert Result.ByteCount == len(Candidate.Payload) and Result.OutputPath == Target
    assert Result.metadata["receipt_sha256"] == HashBytes(Receipt).hexdigest()
    Intake = LoadJson(Evidence["Intake.json"])
    Identities = CastValue(
        Mapping[str, object], Result.metadata["fusion.span_measurement"]
    )
    for KeyValue in (
        "case",
        "model_sha256",
        "candidate_sha256",
        "sdk_revision",
        "producer_revision",
        "application_build",
        "executable_sha256",
        "native_summary_sha256",
    ):
        assert Identities[KeyValue] == Intake[KeyValue]
    assert Identities["finish_mode"] == "direct-modern-v1"
    JobsValue = CastValue(tuple[str, ...], Identities["native_jobs"])
    assert len(JobsValue) == len(set(JobsValue)) == 8
    if not CheckRefusals:
        return
    Snapshot = ReadTreeBytes(Target.parent)
    with RaisesError(FileExistsError):
        _ = PublishSpan(Document, Candidate, Receipt, Evidence, Target)
    BadReceipt, BadEvidence = RehashBlueBox(Receipt, Evidence)
    with RaisesError(ValueError, match="ordinary body bounds"):
        _ = PublishSpan(
            Document,
            Candidate,
            BadReceipt,
            BadEvidence,
            Target.with_name("Refused.f3d"),
        )
    with RaisesError(ValueError, match="lacks independent publication qualification"):
        _ = PublishSpan(
            Document,
            Candidate,
            Receipt + b"\n",
            Evidence,
            Target.with_name("Unsealed.f3d"),
        )
    CheckUntouched(Target.parent, Snapshot)


# real cli publication reports acceptance and can neither overwrite nor publish rebound bad evidence
def AssertDirCli(
    Directory: FilePath,
    Target: FilePath,
    Source: bytes,
    Payload: bytes,
    Receipt: bytes,
    Evidence: dict[str, bytes],
    CheckRefusals: bool,
) -> None:
    OriginalPacket = Directory / "Good"
    ArgsValue = StageDirArgs(OriginalPacket, Source, Payload, Receipt, Evidence)
    Result = RunSpanCli(
        Directory,
        "KitCli",
        "publish-fusion",
        *ArgsValue,
        str(Target),
        "--evidence",
        str(OriginalPacket / "Evidence"),
    )
    assert Result.returncode == 0, Result.stderr
    Report = LoadJson(Result.stdout)
    assert Report["vendor_loadable"] is True and Report["application_usable"] is True
    assert (
        Report["candidate_sha256"] == HashBytes(Payload).hexdigest()
        and Report["receipt_sha256"] == HashBytes(Receipt).hexdigest()
    )
    assert Report["bytes_written"] == len(Payload) and Report["dropped"] == []
    assert (
        Report["acceptance"]
        == "Exact output matches a qualified offline Fusion measurement"
    )
    if not CheckRefusals:
        return
    ChangedPacket = Directory / "Bad"
    BadReceipt, BadEvidence = RehashBlueBox(Receipt, Evidence)
    BadArgs = StageDirArgs(ChangedPacket, Source, Payload, BadReceipt, BadEvidence)
    UnsealedPacket = Directory / "Unsealed"
    UnsealedArgs = StageDirArgs(
        UnsealedPacket, Source, Payload, Receipt + b"\n", Evidence
    )
    Snapshot = ReadTreeBytes(Directory)
    for Packet, Inputs, Destination, ErrorName, Message in (
        (OriginalPacket, ArgsValue, Target, "FileExistsError", Target.name),
        (
            UnsealedPacket,
            UnsealedArgs,
            Directory / "Unsealed.f3d",
            "ValueError",
            "lacks independent publication qualification",
        ),
        (
            ChangedPacket,
            BadArgs,
            Directory / "Refused.f3d",
            "ValueError",
            "ordinary body bounds",
        ),
    ):
        Failure = RunSpanCli(
            Directory,
            "KitCli",
            "publish-fusion",
            *Inputs,
            str(Destination),
            "--evidence",
            str(Packet / "Evidence"),
        )
        assert Failure.returncode == 1 and not Failure.stdout, Failure.stderr
        Detail = LoadJson(Failure.stderr)
        assert Detail["error"] == ErrorName and Message in Detail["message"]
        CheckUntouched(Directory, Snapshot)


# the two separate inputs preserve the original receipt and the coherently modified copy
def StageDirArgs(
    Directory: FilePath,
    Source: bytes,
    Candidate: bytes,
    Receipt: bytes,
    Evidence: dict[str, bytes],
) -> tuple[str, ...]:
    EvidenceDir = Directory / "Evidence"
    EvidenceDir.mkdir(parents=True)
    for NameValue, Payload in Evidence.items():
        _ = (EvidenceDir / NameValue).write_bytes(Payload)
    Paths = tuple(
        Directory / NameValue
        for NameValue in ("Source.json", "Candidate.f3d", "Receipt.json")
    )
    for PathValue, Payload in zip(Paths, (Source, Candidate, Receipt), strict=True):
        _ = PathValue.write_bytes(Payload)
    return tuple(map(str, Paths))

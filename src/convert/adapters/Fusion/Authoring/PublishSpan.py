from hashlib import sha256 as HashBytes
from pathlib import Path as FilePath
from typing import Mapping as TypeMap
from typing import cast as CastValue

from convert.adapters.base.TransferContract import CapTransfer, TransferMode
from convert.adapters.base.WriteResult import WriteResult
from convert.adapters.Fusion.Authoring.SpanCandidate import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanMeasurement.ProofIntake import ProofIntake
from convert.adapters.Fusion.Authoring.SpanMeasurement.SpanSeal import CheckSpanSeal
from convert.adapters.Fusion.Authoring.StageSpanBytes import StageSpanBytes
from convert.adapters.Fusion.Bridge.WriterInfo import KWriterInfo
from convert.adapters.Staging.PathStaging import HasPath
from interchange import CadDocument, frozen_mapping as FreezeMapping
from interchange.document.Models.DocumentCaps import InferCaps


# native publication must verify the exact prepared bytes before opening a destination
def PublishSpan(
    Model: CadDocument,
    Candidate: SpanCandidate,
    Receipt: bytes,
    Evidence: TypeMap[str, bytes],
    Target: FilePath,
) -> WriteResult:
    if (
        type(CastValue(object, Candidate)) is not SpanCandidate
        or type(Candidate.Payload) is not bytes
    ):
        raise ValueError("Fusion publication requires immutable prepared bytes")
    Destination = Target.expanduser().absolute()
    if Destination.suffix.casefold() != ".f3d":
        raise ValueError("Fusion publication requires a .f3d destination")
    if HasPath(Destination):
        raise FileExistsError(Destination)
    Snapshot = CadDocument.from_dict(Model.to_dict())
    Identifiers = ProofIntake(Snapshot, Candidate, Receipt, Evidence)
    ReceiptDigest = HashBytes(Receipt).hexdigest()
    CheckSpanSeal(ReceiptDigest)
    CapsValue = InferCaps(Snapshot) | Snapshot.capabilities
    if CapsValue - KWriterInfo.capabilities:
        raise ValueError("Unsupported Fusion measured publication capabilities")

    # stable capability ordering makes the measured result reproducible
    Transfers = tuple(
        CapTransfer(Value, TransferMode.KNative)
        for Value in sorted(CapsValue, key=lambda Value: Value.value)
    )
    Result = WriteResult(
        Destination,
        KWriterInfo.format_id,
        len(Candidate.Payload),
        metadata=FreezeMapping(
            {
                "fusion.span_measurement": FreezeMapping(Identifiers),
                "receipt_sha256": ReceiptDigest,
            }
        ),
        transfers=Transfers,
        application_usable=True,
        vendor_loadable=True,
    )
    StageSpanBytes(Candidate.Payload, Destination)
    return Result

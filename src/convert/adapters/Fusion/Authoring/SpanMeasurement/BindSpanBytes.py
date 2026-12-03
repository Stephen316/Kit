from hashlib import sha256 as HashBytes
from typing import cast as CastValue

from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import CheckSpanRead
from convert.adapters.Fusion.Authoring.SpanCandidate import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanMeasurement.CheckSpanWire import (
    CheckSpanWire,
)
from convert.adapters.Fusion.Native.Projection.ProjectVendor import ProjectVendor
from convert.Formats.Fusion.ArchiveRead.ArchiveBounds import KArchiveLimit
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Records.RecordSource import CadSource


# intake must prove the original emitted bytes correspond to the validated input graph
def BindSpanBytes(
    Model: CadDocument,
    Candidate: SpanCandidate,
    Request: SpanRequest,
    AlongCm: float,
    AgainstCm: float,
) -> str:
    if (
        type(CastValue(object, Candidate)) is not SpanCandidate
        or type(Candidate.Payload) is not bytes
    ):
        raise ValueError("Fusion span measurement requires immutable prepared bytes")
    Payload = Candidate.Payload
    if len(Payload) > KArchiveLimit:
        raise ValueError("Fusion ZIP exceeds input size limit")
    Digest = HashBytes(Payload).hexdigest()
    if Digest != Candidate.Digest:
        raise ValueError("Fusion span measurement candidate digest disagrees")
    Native = ReadDocument(Payload)
    if (
        len(Native.Bodies) != 1
        or len(Native.Snapshots) != 1
        or len(Native.Materials) != 1
        or Native.Graphics is not None
        or Native.Configurations
        or Native.Meshes
        or Native.Forms
        or Native.Images
        or Native.Properties is not None
        or Native.Redirects is not None
    ):
        raise ValueError(
            "Prepared Fusion span has unsupported native archive components"
        )
    Projection = ProjectVendor(Native, CadSource("fusion.f3d", "", Digest))
    CheckSpanRead(Request, Model, Projection)
    CheckSpanWire(Native, Request, AlongCm, AgainstCm)
    return Digest

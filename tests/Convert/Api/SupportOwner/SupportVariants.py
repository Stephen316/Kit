from dataclasses import replace as ReplaceValue
from hashlib import sha256 as HashBytes
from struct import pack as PackBytes, unpack_from as ReadInt
from typing import Iterator

from convert.adapters.solidworks import build_sldprt as BuildSldprt
from convert.adapters.solidworks.Container.Container import (
    SldprtArchive,
    container_signatures as ContainerSignatures,
)
from interchange.document.Models.DocumentModel import CadDocument


# an unknown feature id can remain inspectable as a fallback but cannot prove an attachment
def UnknownArchive(Original: bytes, Document: CadDocument) -> bytes:
    (SketchValue,) = Document.sketches
    assert SketchValue.provenance is not None
    (SpanValue,) = tuple(
        Value
        for Value in SketchValue.provenance.spans
        if Value.record_kind == "sketch-support-reference"
    )
    Archive = SldprtArchive.from_bytes(Original)
    Streams = Archive.streams
    Source = Streams[SpanValue.stream]
    assert SpanValue.length == 4 and ReadInt("<i", Source, SpanValue.offset) == (2,)
    Streams[SpanValue.stream] = (
        Source[: SpanValue.offset]
        + PackBytes("<i", 2147483647)
        + Source[SpanValue.offset + 4 :]
    )
    return BuildSldprt(
        Streams,
        file_id=Archive.file_id,
        format_version=Archive.format_version,
        signatures=ContainerSignatures(Original),
    )


# plausible typed claims must not replace the independently decoded support edge
def ForgedSketches(Document: CadDocument, Original: bytes) -> Iterator[CadDocument]:
    (SketchValue,) = Document.sketches
    Plane = next(
        Value
        for Value in Document.support_planes
        if Value.id == SketchValue.support_plane_id
    )
    OtherPlane = next(
        Value for Value in Document.support_planes if Value.id != Plane.id
    )
    yield ReplaceValue(
        Document, sketches=(ReplaceValue(SketchValue, support_plane_id=OtherPlane.id),)
    )
    yield ReplaceValue(
        Document,
        support_planes=tuple(
            (
                ReplaceValue(Value, transform=OtherPlane.transform)
                if Value is Plane
                else Value
            )
            for Value in Document.support_planes
        ),
    )
    yield ReplaceValue(
        Document,
        metadata={
            FieldName: Value
            for FieldName, Value in Document.metadata.items()
            if FieldName != "solidworks_source_bytes"
        },
    )
    BadBytes = UnknownArchive(Original, Document)
    BadSha = HashBytes(BadBytes).hexdigest()
    yield ReplaceValue(
        Document,
        source=ReplaceValue(Document.source, sha256=BadSha),
        metadata={
            **Document.metadata,
            "solidworks_source_bytes": BadBytes,
            "solidworks_source_sha256": BadSha,
        },
    )

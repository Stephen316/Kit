from hashlib import sha256 as HashBytes
from math import isclose as IsClose

from pytest import mark as TestMark, raises as RaisesError

from convert.Geometry.Parasolid import EncodePartData, ParaHeaderData
from convert.adapters.solidworks.Container.Container import SldprtFormatError
from convert.adapters.solidworks.Container.Format import KPartitionStream
from convert.adapters.solidworks.Container.Parasolid import DecodePartition
from tests.Convert.Solidworks.Core.ConstrainedBossBrep.SourceOrderFixture import (
    DepthCache,
    ReadBossPart,
    WithPartition,
)
from tests.Convert.Solidworks.Core.SolidworksLocalBodyTests import ShellMeasures


# member identity prevents an unreadable partition from being mistaken for intentional omission
@TestMark.parametrize(
    ("Member", "Payload"),
    (
        (KPartitionStream, b""),
        (KPartitionStream, b"unreadable partition"),
        ("Contents/Config-0-GhostPartition", b"unreadable ghost partition"),
        ("Contents/Config-3-Partition", b"unreadable configuration partition"),
        ("contents/cOnFiG-0-pArTiTiOn", b"unreadable case variant"),
    ),
)
def TestOpaqueCache(Member: str, Payload: bytes) -> None:
    Candidate = WithPartition(Payload, Member)
    with RaisesError(SldprtFormatError, match="no readable Parasolid payload"):
        _ = ReadBossPart(Candidate)
    Partial = ReadBossPart(Candidate, Strict=False)
    assert Partial.brep is None and not Partial.brep_payloads
    assert len(Partial.bodies) == 1


# a recognized wrapper with damaged compression must surface the existing decode error
def TestBrokenCache() -> None:
    Active, *_ = DecodePartition(DepthCache(), KPartitionStream)
    Candidate = WithPartition(EncodePartData(Active.data)[:-1])
    with RaisesError(SldprtFormatError, match="truncated Parasolid chain section"):
        _ = ReadBossPart(Candidate)
    Partial = ReadBossPart(Candidate, Strict=False)
    assert Partial.brep is None and not Partial.brep_payloads
    assert any(
        Entry.code == "sldprt.parasolid_decode_failed"
        and Entry.attributes["stream"] == KPartitionStream
        for Entry in Partial.diagnostics
    )


# a real wrapper and complete header can still carry an unqualified topology body
def TestUnknownBody() -> None:
    Active, *_ = DecodePartition(DepthCache(), KPartitionStream)
    Header = ParaHeaderData(Active.data)
    assert Header is not None
    BodyItem = Active.data[: Header.body_offset] + b"\xfe\xff"
    Document = ReadBossPart(WithPartition(EncodePartData(BodyItem)))
    assert Document.brep is None
    (RawPayload,) = Document.brep_payloads
    assert (RawPayload.kind, RawPayload.source_stream, RawPayload.sha256) == (
        "partition",
        KPartitionStream,
        HashBytes(BodyItem).hexdigest(),
    )


# the twelve millimetre active cache makes native priority distinguishable from derived depth
def TestValidCache() -> None:
    Document = ReadBossPart(WithPartition(DepthCache()))
    assert Document.brep is not None and Document.brep_payloads
    Volume, FaceArea, Center = ShellMeasures(Document.brep)
    assert IsClose(Volume, 9600, rel_tol=1e-12)
    assert IsClose(FaceArea, 3040, rel_tol=1e-12)
    assert all(
        IsClose(Actual, Expected, rel_tol=1e-12)
        for Actual, Expected in zip(Center, (20, 10, 6), strict=True)
    )
    (Depth,) = (Value for Value in Document.parameters if Value.name == "depth_mm")
    assert Depth.value.value == 10.0

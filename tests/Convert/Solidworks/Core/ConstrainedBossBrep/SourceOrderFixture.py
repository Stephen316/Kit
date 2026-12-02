from hashlib import sha256 as HashBytes
from json import loads as ReadJson
from typing import TypedDict, cast as CastValue

from convert import open_document as OpenDocument
from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from convert.adapters.solidworks.Container.Format import KPartitionStream
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Api.ApiTestPaths import KRootPath

# the generated fixture and native geometry receipt stay outside the sdk package
KFixtureDir = KRootPath / "re/solidworks/Fixtures/ConstrainedBossSourceOrder"

# the existing native depth edit supplies a different and independently measured active partition
KDepthEdit = (
    KRootPath
    / "re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-edit-depth_mm-12.SLDPRT"
)


# measurement fields give typed assertions a boundary separate from generated archive decoding
class NativeGeometry(TypedDict):
    body_face_edge_vertex_counts: list[int]
    bounds_mm: list[list[float]]
    volume_mm3: float
    area_mm2: float
    center_mm: list[float]
    vertices_mm: list[list[float]]
    linear_edge_vertex_indices: list[list[int]]


# the digest and observed shape describe the exact generated archive under test
class SourceManifest(TypedDict):
    archive_sha256: str
    archive_bytes: int
    archive_stream_count: int
    native_geometry: NativeGeometry


# each control must start from the same immutable and independently measured candidate
def SourceFixture() -> tuple[bytes, SourceManifest]:
    Manifest = CastValue(
        SourceManifest, ReadJson((KFixtureDir / "Manifest.json").read_bytes())
    )
    ArchiveBytes = (KFixtureDir / "SourceOrder.SLDPRT").read_bytes()
    assert len(ArchiveBytes) == Manifest["archive_bytes"]
    assert HashBytes(ArchiveBytes).hexdigest() == Manifest["archive_sha256"]
    return ArchiveBytes, Manifest


# the competing cache must retain its independently captured bytes before substitution
def DepthCache() -> bytes:
    StockBytes = KDepthEdit.read_bytes()
    assert (
        HashBytes(StockBytes).hexdigest()
        == "fbb7e64901270cb4e7e9e6906590d94cba12d0d94c13fbe3c25426513ae1df43"
    )
    return SldprtArchive.from_bytes(StockBytes).require(KPartitionStream)


# rebuilding the envelope isolates geometry member changes from feature and sketch streams
def WithPartition(Partition: bytes, Member: str = KPartitionStream) -> bytes:
    Candidate, _ = SourceFixture()
    Archive = SldprtArchive.from_bytes(Candidate)
    assert Member not in Archive.streams
    Result = BuildSldprt(
        {**Archive.streams, Member: Partition},
        FileId=Archive.file_id,
        FormatVersion=Archive.format_version,
    )
    assert SldprtArchive.from_bytes(Result).streams[Member] == Partition
    return Result


# public reader options must exercise the same strict and partial boundary as caller files
def ReadBossPart(
    Candidate: bytes, *, Strict: bool = True, IncludeBrep: bool = True
) -> CadDocument:
    return OpenDocument(
        Candidate,
        source_format="solidworks.sldprt",
        strict=Strict,
        include_brep=IncludeBrep,
        include_tessellation=False,
    )

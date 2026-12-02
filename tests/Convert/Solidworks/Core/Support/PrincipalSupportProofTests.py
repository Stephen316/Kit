from hashlib import sha256 as HashBytes
from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath

from pytest import MonkeyPatch as PatchScope, raises as RaisesError

from convert import open_document as OpenDocument
from convert.adapters.solidworks.Container.Archive import ArchiveError
from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from convert.adapters.solidworks.Core.Native import KStreamOrderSupportSource
from convert.adapters.solidworks.Core.OrdinaryRead import KArchiveSupport
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureExtrude import ExtrudeFeature
from tests.Convert.Api.ApiTestPaths import KRootPath
from tests.Convert.Commands.CliProcess import CliProcess

# the frozen native p03 corpus separates the right datum and reversed front extrusion
KSupportCases = (
    (
        "baseline-a",
        "db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357",
        2,
        (0, 0, 1),
    ),
    (
        "plane-yz",
        "ef0140048ad24a48cb35749083548625513064840a9b38829a3f94f1415af4c5",
        4,
        (1, 0, 0),
    ),
    (
        "direction-negative",
        "188872f26f80a71cf784db2622255c57540f02c7db60f85c3e08d6e005491112",
        2,
        (0, 0, -1),
    ),
)

# the corpus owner lives in the same resolved member as the owned datum and sketch
KResolvedName = "Contents/Config-0-ResolvedFeatures"

# the paired capture paths bind all inputs to the independently reopened native family
KCorpusPath = KRootPath / "re/automation/PairedCaptures/P03/solidworks-db1390476325"


# the actual sketch dependency identifies the same plane and signed operation direction
def AssertSupport(
    Document: CadDocument, DatumId: int, Direction: tuple[int, int, int]
) -> None:
    (SketchValue,) = Document.sketches
    assert SketchValue.support_plane_id == f"sldprt:plane:{DatumId}"
    assert SketchValue.attributes["support_plane_source"] == KArchiveSupport
    assert SketchValue.attributes["support_plane_native_id"] == DatumId
    assert SketchValue.attributes["unframed_support_plane_native_id"] is None
    assert SketchValue.provenance is not None
    assert any(
        (SpanValue.stream, SpanValue.record_kind, SpanValue.offset, SpanValue.length)
        == (KResolvedName, "sketch-support-reference", 11577, 4)
        for SpanValue in SketchValue.provenance.spans
    )
    (PlaneValue,) = (
        Plane
        for Plane in Document.support_planes
        if Plane.id == SketchValue.support_plane_id
    )
    assert PlaneValue.name == ("Front Plane" if DatumId == 2 else "Right Plane")
    FirstAxis = PlaneValue.transform.x_axis
    SecondAxis = PlaneValue.transform.y_axis
    Normal = PlaneValue.transform.z_axis
    assert (FirstAxis.x, FirstAxis.y, FirstAxis.z) == (
        (1, 0, 0) if DatumId == 2 else (0, 0, -1)
    )
    assert (SecondAxis.x, SecondAxis.y, SecondAxis.z) == (0, 1, 0)
    assert (Normal.x, Normal.y, Normal.z) == ((0, 0, 1) if DatumId == 2 else (1, 0, 0))
    (SketchStep,) = (
        StepValue
        for StepValue in Document.feature_timeline
        if StepValue.sketch_id == SketchValue.id and StepValue.operation is None
    )
    assert SketchStep.input_feature_ids == (f"sldprt:feature:{DatumId}",)
    (BossStep,) = (
        StepValue
        for StepValue in Document.feature_timeline
        if isinstance(StepValue.definition, ExtrudeFeature)
    )
    Definition = BossStep.definition
    assert isinstance(Definition, ExtrudeFeature) and Definition.direction is not None
    Vector = Definition.direction
    SignValue = -1 if Definition.reversed else 1
    assert (
        tuple(SignValue * Value for Value in (Vector.x, Vector.y, Vector.z))
        == Direction
    )


# public sketch placement survives both sdk modes and the same checkout command process
def TestSavedPlane(TmpPath: FilePath, MonkeyPatch: PatchScope) -> None:
    for CaseName, Digest, DatumId, Direction in KSupportCases:
        SourcePath = KCorpusPath / f"P03-solidworks-{CaseName}.SLDPRT"
        assert HashBytes(SourcePath.read_bytes()).hexdigest() == Digest
        for IncludeBrep in (True, False):
            AssertSupport(
                OpenDocument(SourcePath, strict=True, include_brep=IncludeBrep),
                DatumId,
                Direction,
            )
        with MonkeyPatch.context() as Scope:
            Scope.setenv("PYTHONPATH", str(KRootPath / "src"))
            Result = CliProcess(
                TmpPath, "decode", str(SourcePath), "--from", "solidworks.sldprt"
            )
        assert Result.returncode == 0, Result.stderr
        Payload = LoadJson(Result.stdout)
        assert Payload["partial"] is False
        AssertSupport(
            CadDocument.from_json(DumpJson(Payload["document"])), DatumId, Direction
        )


# an independent edit leaves all other archive members intact
def ChangeSupport(
    Source: bytes, Offset: int, Original: bytes, FieldValue: bytes
) -> bytes:
    Streams = SldprtArchive.from_bytes(Source).streams
    Member = Streams[KResolvedName]
    Finish = Offset + len(Original)
    assert len(Original) == len(FieldValue) and Member[Offset:Finish] == Original
    Streams[KResolvedName] = Member[:Offset] + FieldValue + Member[Finish:]
    Output = BuildSldprt(Streams, Template=Source)
    assert SldprtArchive.from_bytes(Output).streams == Streams
    return Output


# fallback cannot promote the same numerically correct frame after native owner rejection
def TestForeign() -> None:
    Source = (KCorpusPath / "P03-solidworks-baseline-a.SLDPRT").read_bytes()
    for Offset, Original, FieldValue in (
        (11494, b"\x02\x00", b"\x05\x00"),
        (11494, b"\x02\x00", b"\xfe\x7f"),
        (11496, b"\x00", b"\x01"),
        (11577, b"\x02\x00\x00\x00", b"\xe7\x03\x00\x00"),
    ):
        Changed = ChangeSupport(Source, Offset, Original, FieldValue)
        for IncludeBrep in (True, False):
            Document = OpenDocument(
                Changed,
                source_format="solidworks.sldprt",
                strict=True,
                include_brep=IncludeBrep,
            )
            (SketchValue,) = Document.sketches
            assert SketchValue.support_plane_id == "sldprt:plane:2"
            assert (
                SketchValue.attributes["support_plane_source"]
                == KStreamOrderSupportSource
            )
            assert SketchValue.provenance is not None
            assert all(
                SpanValue.record_kind != "sketch-support-reference"
                for SpanValue in SketchValue.provenance.spans
            )


# a contradictory axis on the real local record still fails before any fallback
def TestBadAxis() -> None:
    Source = (KCorpusPath / "P03-solidworks-baseline-a.SLDPRT").read_bytes()
    Changed = ChangeSupport(Source, 11587, b"\x03\x00\x00\x00", b"\x01\x00\x00\x00")
    for IncludeBrep in (True, False):
        with RaisesError(
            ArchiveError, match="invalid owned SOLIDWORKS principal sketch reference"
        ):
            _ = OpenDocument(
                Changed,
                source_format="solidworks.sldprt",
                strict=True,
                include_brep=IncludeBrep,
            )

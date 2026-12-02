from pathlib import Path as FilePath
from pytest import MonkeyPatch as PatchScope

from convert import open_document as OpenDocument
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry, PointGeometry
from tests.Convert.Solidworks.SketchDimensionRecords.AnnularSketchOwnershipTests import (
    KAnnularSource,
    ReadAnnularCli,
)


# the saved annulus owns one centre point and one fixation for both rings
def AssertCentre(Document: CadDocument) -> None:
    (SketchValue,) = Document.sketches
    (Relation,) = tuple(
        Entry for Entry in SketchValue.constraints if Entry.kind == "fixed"
    )
    (Reference,) = Relation.references
    (Centre,) = tuple(
        Entity for Entity in SketchValue.entities if Entity.id == Reference.entity_id
    )
    Geometry = Centre.geometry
    assert isinstance(Geometry, PointGeometry)
    assert (Geometry.point.x, Geometry.point.y) == (5.371, -7.193)
    assert Centre.construction and Centre.fixed
    assert Centre.attributes["native_point_id"] == (0, 2)
    assert Relation.parameter_id is None and not Relation.suppressed
    assert Relation.attributes["native_logical_type"] == 17
    assert Relation.provenance is not None
    assert len(Relation.provenance.spans) == 1
    Circles = tuple(
        Entity
        for Entity in SketchValue.entities
        if isinstance(Entity.geometry, CircleGeometry)
    )
    assert len(Circles) == 2
    assert all(
        Entity.attributes["solidworks.center_sketch_entity_id"] == Centre.id
        and not Entity.fixed
        for Entity in Circles
    )
    assert len(SketchValue.closed_profile_entity_ids) == 2


# public full and design reads retain the same source point across json and subprocess boundaries
def TestAnnCentre(TmpPath: FilePath, MonkeyPatch: PatchScope) -> None:
    Archive = KAnnularSource.read_bytes()
    for IncludeBrep in (True, False):
        Document = OpenDocument(
            Archive,
            source_format="solidworks.sldprt",
            strict=True,
            include_brep=IncludeBrep,
        )
        AssertCentre(Document)
        AssertCentre(CadDocument.from_json(Document.to_json()))
    AssertCentre(ReadAnnularCli(TmpPath, MonkeyPatch))

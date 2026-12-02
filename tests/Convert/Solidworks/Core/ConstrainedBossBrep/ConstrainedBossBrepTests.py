from math import isclose as IsClose
from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert import extract_brep as ExtractBrep
from convert.adapters.solidworks.Container.Container import (
    SldprtArchive,
    SldprtFormatError,
)
from convert.adapters.solidworks.Container.Format import KPartitionStream
from interchange.brep.Topology.BrepModel import BrepModel
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Enums.EnumFeatures import BooleanOp
from tests.Convert.Solidworks.Core.ConstrainedBossBrep.SourceOrderFixture import (
    NativeGeometry,
    ReadBossPart,
    SourceFixture,
)
from tests.Convert.Solidworks.Core.SolidworksLocalBodyTests import ShellMeasures


# unordered geometric edges allow regenerated topology to allocate independent identifiers
def AssertGeometry(Model: BrepModel, Geometry: NativeGeometry) -> None:
    assert [
        len(Model.bodies),
        len(Model.faces),
        len(Model.edges),
        len(Model.vertices),
    ] == (Geometry["body_face_edge_vertex_counts"])
    (Shell,) = Model.shells
    (Region,) = Model.regions
    assert Shell.closed and Region.solid
    assert len(Model.loops) == 6 and len(Model.coedges) == 24
    Vertices = {
        Value.id: (Value.point.x, Value.point.y, Value.point.z)
        for Value in Model.vertices
    }
    Observed = Geometry["vertices_mm"]
    assert set(Vertices.values()) == {tuple(Point) for Point in Observed}
    assert {
        frozenset(
            (Vertices[EdgeItem.start_vertex_id], Vertices[EdgeItem.end_vertex_id])
        )
        for EdgeItem in Model.edges
    } == {
        frozenset((tuple(Observed[LeftPoint]), tuple(Observed[Right])))
        for LeftPoint, Right in Geometry["linear_edge_vertex_indices"]
    }
    Volume, FaceArea, Center = ShellMeasures(Model)
    assert IsClose(Volume, Geometry["volume_mm3"], rel_tol=1e-12)
    assert IsClose(FaceArea, Geometry["area_mm2"], rel_tol=1e-12)
    assert all(
        IsClose(Actual, Expected, rel_tol=1e-12)
        for Actual, Expected in zip(Center, Geometry["center_mm"], strict=True)
    )


# derived topology must preserve the same authored feature and sketch owners as the design view
def AssertOwners(FullRead: CadDocument, Design: CadDocument) -> None:
    assert FullRead.feature_timeline == Design.feature_timeline
    assert (
        FullRead.sketches == Design.sketches
        and FullRead.parameters == Design.parameters
    )
    assert Design.brep is None and not Design.brep_payloads
    (BossStep,) = (
        StepItem
        for StepItem in Design.feature_timeline
        if StepItem.operation is not None
    )
    (Sketch,) = Design.sketches
    (BodyItem,) = FullRead.bodies
    assert (BossStep.name, BossStep.operation, BossStep.sketch_id) == (
        "BlindBoss",
        BooleanOp.KCreate,
        Sketch.id,
    )
    assert (BodyItem.name, BodyItem.final_feature_id) == (BossStep.name, BossStep.id)
    (Origin,) = (
        StepItem for StepItem in Design.feature_timeline if StepItem.name == "Origin"
    )
    assert Origin.id == "sldprt:feature:5"
    assert Origin.input_feature_ids == ("sldprt:feature:2",)
    assert Origin.provenance is not None
    assert Origin.provenance.attributes["native_profile_state"] == 103
    assert tuple(SpanItem.record_kind for SpanItem in Origin.provenance.spans[-2:]) == (
        "origin-support-reference",
        "origin-profile-state",
    )
    AssertNormal(FullRead)
    AssertNormal(Design)
    assert len(Sketch.closed_profile_entity_ids[0]) == 4
    SavedRelations = tuple(
        Relation
        for Relation in Sketch.constraints
        if not Relation.attributes.get("inferred")
    )
    assert sorted(Relation.kind for Relation in SavedRelations) == [
        "coincident",
        "distance",
        "distance",
        "horizontal",
        "horizontal",
        "vertical",
        "vertical",
    ]
    assert {
        Relation.attributes["native_dimension_id"]
        for Relation in SavedRelations
        if Relation.parameter_id is not None
    } == {91, 92}
    assert {
        Parameter.name: Parameter.value.value for Parameter in Design.parameters
    } == {
        "width_mm": 40.0,
        "height_mm": 20.0,
        "depth_mm": 10.0,
    }


# the native direction reference must resolve to the owned sketch in each read mode
def AssertNormal(Document: CadDocument) -> None:
    (Sketch,) = Document.sketches
    (Direction,) = (
        SelectionItem
        for SelectionItem in Document.selections
        if SelectionItem.path[0].subelement == "N_Axis"
    )
    (AxisPath,) = Direction.path
    assert (AxisPath.entity_kind, AxisPath.entity_id) == ("sketch", Sketch.id)
    assert Direction.query["native_target_id"] == Sketch.attributes["native_object_id"]
    assert Direction.provenance is not None
    assert Direction.provenance.attributes["native_target_name"] == Sketch.name
    assert Direction.provenance.spans[0].record_kind == "direction-axis"


# the exact source order archive needs full derived geometry and a separate design only path
def TestSourceOrder() -> None:
    Candidate, Manifest = SourceFixture()
    Archive = SldprtArchive.from_bytes(Candidate)
    assert len(Archive.records) == Manifest["archive_stream_count"]
    assert KPartitionStream not in Archive.streams
    FullRead = ReadBossPart(Candidate)
    Design = ReadBossPart(Candidate, IncludeBrep=False)
    Model = FullRead.brep
    assert Model is not None and not FullRead.brep_payloads
    assert not Model.validate(frozenset(BodyItem.id for BodyItem in FullRead.bodies))
    assert Model.bodies[0].design_body_id == FullRead.bodies[0].id
    AssertGeometry(Model, Manifest["native_geometry"])
    AssertOwners(FullRead, Design)


# a synthesized body cannot stand in for extracted native payload bytes
def TestNoRawCache(TmpPath: FilePath) -> None:
    Candidate, _ = SourceFixture()
    with RaisesError(SldprtFormatError, match="no readable Parasolid payload"):
        _ = ExtractBrep(Candidate, TmpPath, source_format="solidworks.sldprt")
    assert not tuple(TmpPath.iterdir())

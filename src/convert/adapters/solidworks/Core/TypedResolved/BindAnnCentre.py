from collections.abc import Mapping
from dataclasses import replace as ReplaceValue

from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeSpan import NativeNodeSpan
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
from convert.adapters.solidworks.Core.TypedResolved.ReadAnnChains import IsSameMeasure
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from convert.adapters.solidworks.Core.TypedResolved.TypedProvenance import (
    TypedProvenance,
)
from interchange.Core.Common import FreezeMapping
from interchange.Enums.EnumGeometry import GeometryKind
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import PointGeometry
from interchange.geometry.Models.Sketch import (
    ConstraintRef,
    Sketch,
    SketchEntity,
    SketchRelation,
)
from interchange.geometry.Models.VectorPlane import PlaneVector


# point operands are local to the same unblocked sketch array
def LocalPointSlot(Handle: ArchiveNode) -> int:
    Fields = Handle.FieldsValue
    if Fields.get("f1c") != -1 or Fields.get("f08") != 0:
        raise ValueError("annular centre requires a local point handle")
    return LineIndex(Fields, "idx", "f18", 0x777F)


# the physical point row supplies its own coordinate without relying on markers
def ReadPointValue(Point: object) -> PointGeometry:
    Position = NativeRecord(NativeRecord(Point).get("pos"))
    return PointGeometry(
        PlaneVector(
            RequireScalar(Position.get("x")) * 1000,
            RequireScalar(Position.get("y")) * 1000,
        )
    )


# the external peer must use the current part and its own sketch point ghost
def ReadOriginComp(LinkValue: NativeLink, Point: Mapping[str, object]) -> ArchiveNode:
    External = RequireNative(Point.get("ext"), "sgExtEnt_c")
    Wrapper = RequireNative(External.FieldsValue.get("f08"), "moSketchExtRef_w")
    Component = RequireNative(Wrapper.FieldsValue.get("f58"), "moCompSketchEntHandle_c")
    Fields = Component.FieldsValue
    Local = RequireNative(Fields.get("f58"), "moUnitComponent_c").FieldsValue
    PartValue = LinkValue.ConfigValue.RootValue
    if (
        Local.get("owner") is not PartValue
        or Local.get("has_ext") != 0
        or Fields.get("f100") != 1
    ):
        raise ValueError("annular Origin peer is outside the actual local part")
    Ghosts = NativeRecord(PartValue.FieldsValue.get("fd90"))
    Records = tuple(
        NativeRecord(Entry.get("o")) for Entry in NativeRows(Ghosts.get("objects"))
    )
    GhostId = Fields.get("f20")
    (Ghost,) = (Record for Record in Records if Record.get("f08") == GhostId)
    if Ghosts.get("n") != len(Records) or Ghost.get("f0c") != 20:
        raise ValueError(
            "annular Origin peer has no matching sketch-point ghost or feature"
        )
    return Component


# a point handle selects its datum only inside the actual origin feature
def ReadOriginPoint(
    LinkValue: NativeLink, Component: ArchiveNode, Centre: PointGeometry
) -> tuple[ArchiveNode, int, int]:
    Fields = Component.FieldsValue
    OriginId = NativeRecord(Fields.get("ff0")).get("f00")
    if type(OriginId) is not int:
        raise ValueError("annular Origin peer lacks its feature identity")
    Origin = RequireNative(
        IndexFeatures(LinkValue)[OriginId], "moOriginProfileFeature_c"
    )
    OriginSketch = RequireNative(Origin.FieldsValue.get("pd_f80"), "sgSketch")
    OriginRows = NativeRows(OriginSketch.FieldsValue.get("points"))
    OriginHandle = RequireNative(Fields.get("f0f8"), "sgPointHandle")
    OriginSlot = LocalPointSlot(OriginHandle)
    if OriginSlot >= len(OriginRows):
        raise ValueError("annular Origin peer point slot is outside the datum sketch")
    OriginPoint = NativeRecord(OriginRows[OriginSlot].get("point"))
    if (
        OriginPoint.get("fe4") != 1
        or OriginPoint.get("ext") is not None
        or ReadPointValue(OriginPoint) != Centre
    ):
        raise ValueError("annular Origin peer did not reach the actual datum point")
    return Origin, OriginId, OriginSlot


# the selected marker keeps its identity when it becomes a typed origin peer
def BindOriginPeer(
    LinkValue: NativeLink,
    SketchValue: Sketch,
    ProxyRow: object,
    Centre: PointGeometry,
    SlotValue: int,
) -> SketchEntity:
    PointRow = NativeRecord(ProxyRow)
    Point = NativeRecord(PointRow.get("point"))
    if PointRow.get("kind") != 1 or Point.get("fe4") != 6 or Point.get("f20") != 1:
        raise ValueError("annular coincidence does not reach the active external peer")
    Component = ReadOriginComp(LinkValue, Point)
    Origin, OriginId, OriginSlot = ReadOriginPoint(LinkValue, Component, Centre)
    if ReadPointValue(Point) != Centre:
        raise ValueError("annular Origin peer did not reach the actual datum point")
    Creation = Point.get("f0c")
    (PeerValue,) = (
        Entity
        for Entity in SketchValue.entities
        if Entity.attributes.get("object_index") == Creation
        and Entity.kind == GeometryKind.NATIVE
    )
    if type(Creation) is not int or Creation <= 0:
        raise ValueError("annular Origin peer lacks its authored point identity")
    return ReplaceValue(
        PeerValue,
        kind=GeometryKind.KPoint,
        geometry=Centre,
        construction=True,
        fixed=True,
        provenance=TypedProvenance(
            NativeNodeSpan(LinkValue, Component), f"{SlotValue}:{Creation}"
        ),
        attributes=FreezeMapping(
            {
                **PeerValue.attributes,
                "native_point_id": (SlotValue, Creation),
                "native_origin_feature_id": OriginId,
                "native_origin_point_slot": OriginSlot,
                "native_origin_ghost_id": Component.FieldsValue.get("f20"),
                "native_origin_owner": NativeNodeSpan(LinkValue, Origin),
            }
        ),
    )


# both arc centre selectors must reach a single live point with one relation use
def ReadCentrePoint(
    Fields: Mapping[str, object], Points: tuple[Mapping[str, object], ...]
) -> tuple[int, int, PointGeometry]:
    FirstArc, SecondArc = NativeRows(Fields.get("arcs"))
    FirstSlot, SecondSlot = (
        LineIndex(NativeRecord(ArcRow.get("arc")), "fdc_s", "fdc", 65535)
        for ArcRow in (FirstArc, SecondArc)
    )
    if FirstSlot != SecondSlot or FirstSlot >= len(Points):
        raise ValueError("annular arcs must share an actual centre")
    PointRow = Points[FirstSlot]
    Point = NativeRecord(PointRow.get("point"))
    Creation = Point.get("f0c")
    if (
        PointRow.get("kind") != 0
        or Point.get("ext") is not None
        or Point.get("fec") != 2
        or Point.get("f20") != 1
        or type(Creation) is not int
        or Creation <= 0
    ):
        raise ValueError("annular centre point does not own both arcs and one relation")
    return FirstSlot, Creation, ReadPointValue(Point)


# a typed point updates only the matching public marker and keeps its existing id
def BindLocalPoint(
    SketchValue: Sketch,
    SlotValue: int,
    Creation: int,
    Geometry: PointGeometry,
    IsFixed: bool,
) -> SketchEntity:
    (Original,) = (
        Entity
        for Entity in SketchValue.entities
        if Entity.attributes.get("object_index") == Creation
        and isinstance(Entity.geometry, PointGeometry)
    )
    OriginalGeometry = Original.geometry
    if not isinstance(OriginalGeometry, PointGeometry) or not (
        IsSameMeasure(OriginalGeometry.point.x, Geometry.point.x)
        and IsSameMeasure(OriginalGeometry.point.y, Geometry.point.y)
    ):
        raise ValueError("annular centre disagrees with its public point")
    return ReplaceValue(
        Original,
        geometry=Geometry,
        construction=True,
        fixed=IsFixed,
        attributes=FreezeMapping(
            {**Original.attributes, "native_point_id": (SlotValue, Creation)}
        ),
    )


# the logical record determines fixation and the order of its actual local handles
def ReadCentreRule(
    Fields: Mapping[str, object], SlotValue: int, PointCount: int
) -> tuple[bool, int, tuple[int, ...], tuple[ArchiveNode, ...]]:
    Dimensions = NativeRecord(Fields.get("dims"))
    Unary = NativeRows(Dimensions.get("log_g1"))
    Binary = NativeRows(Dimensions.get("log_g2"))
    if len(Unary) + len(Binary) != 1 or Dimensions.get("log_g3"):
        raise ValueError("annular centre has an unsupported logical owner roster")
    (RelationRow,) = Unary or Binary
    Logical = NativeRecord(RelationRow.get("d"))
    KindValue = 17 if Unary else 9
    if (
        Logical.get("f80") != KindValue
        or Logical.get("f68") != 0
        or Logical.get("f54") != 0
        or Logical.get("f28") is not None
        or Logical.get("f50") != -1
    ):
        raise ValueError("annular centre has an unsupported logical relation")
    Handles = tuple(
        RequireNative(Logical.get(FieldName), "sgPointHandle")
        for FieldName in (("h1",) if Unary else ("h1", "h2"))
    )
    Slots = tuple(LocalPointSlot(Handle) for Handle in Handles)
    if (
        SlotValue not in Slots
        or len(set(Slots)) != len(Handles)
        or max(Slots) >= PointCount
    ):
        raise ValueError(
            "annular centre relation does not bind the actual point operands"
        )
    if Binary and any(
        Logical.get(Field) is not None for Field in ("ext1", "ext2", "ext3")
    ):
        raise ValueError("annular shared centre uses alternate coincidence operands")
    return bool(Unary), KindValue, Slots, Handles


# proven operand spans preserve the source identity of the single logical relation
def MakeCentreRule(
    LinkValue: NativeLink,
    Identity: str,
    IsFixed: bool,
    KindValue: int,
    Slots: tuple[int, ...],
    Handles: tuple[ArchiveNode, ...],
    Operands: Mapping[int, str],
) -> SketchRelation:
    Owners = tuple(NativeNodeSpan(LinkValue, Handle) for Handle in Handles)
    Evidence = tuple(TypedProvenance(Owner, Identity) for Owner in Owners)
    First, *Other = Evidence
    if First is None or any(Proof is None for Proof in Other):
        raise ValueError("annular centre relation lacks typed operand provenance")
    return SketchRelation(
        Identity,
        "fixed" if IsFixed else "coincident",
        tuple(ConstraintRef(Operands[PointSlot]) for PointSlot in Slots),
        provenance=ReplaceValue(
            First,
            spans=tuple(
                SourceSpan
                for Proof in Evidence
                if Proof is not None
                for SourceSpan in Proof.spans
            ),
        ),
        attributes=FreezeMapping(
            {"native_logical_type": KindValue, "native_operand_slots": Slots}
        ),
    )


# the actual circle records name the shared centre without adding constraints
def BindRingMut(
    SketchValue: Sketch, Centre: SketchEntity, Entities: dict[str, SketchEntity]
) -> None:
    for (CircleId,) in SketchValue.closed_profile_entity_ids:
        (Circle,) = (Entity for Entity in SketchValue.entities if Entity.id == CircleId)
        Entities[Circle.id] = ReplaceValue(
            Circle,
            attributes=FreezeMapping(
                {**Circle.attributes, "solidworks.center_sketch_entity_id": Centre.id}
            ),
        )


# the sketch exposes one centre relationship without changing its closed profiles
def BindCentre(
    SketchValue: Sketch, LinkValue: NativeLink, NativeSketch: ArchiveNode
) -> Sketch:
    Fields = NativeSketch.FieldsValue
    Points = NativeRows(Fields.get("points"))
    SlotValue, Creation, Geometry = ReadCentrePoint(Fields, Points)
    IsFixed, KindValue, Slots, Handles = ReadCentreRule(Fields, SlotValue, len(Points))
    Centre = BindLocalPoint(SketchValue, SlotValue, Creation, Geometry, IsFixed)
    Entities = {Centre.id: Centre}
    Operands = {SlotValue: Centre.id}
    if not IsFixed:
        (ExternalSlot,) = set(Slots) - {SlotValue}
        PeerValue = BindOriginPeer(
            LinkValue, SketchValue, Points[ExternalSlot], Geometry, ExternalSlot
        )
        Entities[PeerValue.id] = PeerValue
        Operands[ExternalSlot] = PeerValue.id
    Identity = f"{SketchValue.id}:centre:{Creation}"
    Relation = MakeCentreRule(
        LinkValue, Identity, IsFixed, KindValue, Slots, Handles, Operands
    )
    BindRingMut(SketchValue, Centre, Entities)
    return ReplaceValue(
        SketchValue,
        entities=tuple(
            Entities.get(Entity.id, Entity) for Entity in SketchValue.entities
        ),
        constraints=(*SketchValue.constraints, Relation),
    )


# an unsupported centre graph preserves the independently qualified contour and radial projection
def BindAnnCentre(
    Document: CadDocument, LinkValue: NativeLink, NativeSketch: ArchiveNode
) -> CadDocument:
    (SketchValue,) = Document.sketches
    try:
        SketchValue = BindCentre(SketchValue, LinkValue, NativeSketch)
    except (KeyError, TypeError, ValueError):
        return Document
    return ReplaceValue(Document, sketches=(SketchValue,))

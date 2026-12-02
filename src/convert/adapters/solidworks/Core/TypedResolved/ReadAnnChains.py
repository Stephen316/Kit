# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections.abc import Mapping
from math import hypot as Hypot, isclose as IsClose

from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from interchange.geometry.Models.Sketch import Sketch, SketchEntity


# geometry and value dimensions store the same length through different computations
def IsSameMeasure(First: float, Right: float) -> bool:
    return IsClose(First, Right, rel_tol=0.0, abs_tol=1e-9)


# ordinary circle states require a live shared centre and a distinct seam
def ReadCircleArc(
    RowValue: Mapping[str, object],
    Points: tuple[Mapping[str, object], ...],
    Sketch: Sketch,
) -> tuple[int, int, int, SketchEntity]:
    ArcValue = NativeRecord(RowValue.get("arc"))
    MemberValue = ArcValue.get("f08")
    if (
        RowValue.get("flags") != 0
        or ArcValue.get("f54") != 4
        or ArcValue.get("f38") != 1
        or ArcValue.get("fd0") != 1
        or ArcValue.get("fd8") != 1
        or ArcValue.get("ext") is not None
        or type(MemberValue) is not int
        or MemberValue <= 0
    ):
        raise ValueError("annular member is outside the live ordinary circle state")
    SeamIndex = LineIndex(ArcValue, "fc8_s", "fc8", 65535)
    Centre = LineIndex(ArcValue, "fdc_s", "fdc", 65535)
    if (
        SeamIndex != LineIndex(ArcValue, "fcc_s", "fcc", 65535)
        or SeamIndex == Centre
        or max(SeamIndex, Centre) >= len(Points)
    ):
        raise ValueError("annular arc does not close on a live seam")
    Position = NativeRecord(NativeRecord(Points[Centre].get("point")).get("pos"))
    Endpoint = NativeRecord(NativeRecord(Points[SeamIndex].get("point")).get("pos"))
    CentreX = RequireScalar(Position.get("x"))
    CentreY = RequireScalar(Position.get("y"))
    Radius = Hypot(
        RequireScalar(Endpoint.get("x")) - CentreX,
        RequireScalar(Endpoint.get("y")) - CentreY,
    )
    (Entity,) = (
        EntityValue
        for EntityValue in Sketch.entities
        if EntityValue.attributes.get("object_index") == MemberValue
        and isinstance(EntityValue.geometry, CircleGeometry)
    )
    Geometry = Entity.geometry
    if (
        not isinstance(Geometry, CircleGeometry)
        or not IsSameMeasure(Geometry.center.x, CentreX * 1000)
        or not IsSameMeasure(Geometry.center.y, CentreY * 1000)
        or Radius <= 0
        or not IsSameMeasure(Geometry.radius, Radius * 1000)
    ):
        raise ValueError("public geometry differs from the profile's live circle")
    return MemberValue, Centre, SeamIndex, Entity


# member and slot pairs tie every closed chain to a distinct arc of the same sketch
def ReadAnnChains(
    Profile: ArchiveNode, SketchValue: ArchiveNode, Sketch: Sketch
) -> tuple[SketchEntity, ...]:
    Fields = SketchValue.FieldsValue
    ArcRows = NativeRows(Fields.get("arcs"))
    Points = NativeRows(Fields.get("points"))
    if (
        len(ArcRows) != 2
        or Fields.get("narcs") != 2
        or Fields.get("npoints") != len(Points)
        or any(
            Fields.get(RecordName)
            for RecordName in (
                "lines",
                "texts",
                "hatches",
                "ellipses",
                "parabolas",
                "splines",
                "planes",
                "cylinders",
                "spheres",
                "cones",
                "parametric",
                "blocks",
            )
        )
    ):
        raise ValueError("the profile does not own exactly two ordinary arcs")
    Members: list[int] = []
    Centres: list[int] = []
    Seams: list[int] = []
    Circles: list[SketchEntity] = []
    for RowValue in ArcRows:
        Identifier, Centre, SeamIndex, Entity = ReadCircleArc(RowValue, Points, Sketch)
        Members.append(Identifier)
        Centres.append(Centre)
        Seams.append(SeamIndex)
        Circles.append(Entity)
    if len(set(Members)) != 2 or len(set(Seams)) != 2 or len(set(Centres)) != 1:
        raise ValueError(
            "annular circles do not own distinct seams and one shared centre"
        )

    return ReadChainOrder(Profile, Members, Circles)


# separate native member and slot records choose the chain order of the same two circles
def ReadChainOrder(
    Profile: ArchiveNode, Members: list[int], Circles: list[SketchEntity]
) -> tuple[SketchEntity, ...]:
    ChainFields = NativeRecord(Profile.FieldsValue.get("d5c0"))
    Chains = NativeRows(ChainFields.get("f2a8"))
    if ChainFields.get("n2a8") != 2 or len(Chains) != 2:
        raise ValueError("annular profile does not own two closed chains")
    Slots: list[int] = []
    for RowValue in Chains:
        Chain = RequireNative(RowValue.get("chain"), "moSketchChain_c").FieldsValue
        (MemberPair,) = NativeRows(NativeRecord(Chain.get("f08")).get("items"))
        (Local,) = NativeRows(NativeRecord(Chain.get("f60")).get("items"))
        Index = Local.get("v")
        if (
            type(Index) is not int
            or Index not in (0, 1)
            or MemberPair.get("v") != Members[Index]
        ):
            raise ValueError("annular chain member and local arc slot disagree")
        Slots.append(Index)
    if len(set(Slots)) != 2:
        raise ValueError("annular chains do not reach distinct circular members")
    return tuple(Circles[Index] for Index in Slots)

# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections.abc import Mapping

from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
from convert.adapters.solidworks.Core.TypedResolved.ReadAnnChains import IsSameMeasure
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from interchange.geometry.Models.Sketch import SketchEntity


# a radius is publishable only when its typed value row picks exactly the owned arc
def ReadRadiusOwner(
    RowValue: Mapping[str, object],
    ArcRows: tuple[Mapping[str, object], ...],
    ByMember: dict[object, SketchEntity],
) -> tuple[int, ArchiveNode, ArchiveNode, SketchEntity]:
    Dimension = RequireNative(RowValue.get("d"), "sgCircleDim")
    Fields = Dimension.FieldsValue
    Active = RequireNative(Fields.get("h1"), "sgArcHandle").FieldsValue
    Inactive = RequireNative(Fields.get("h2"), "sgEntHandle").FieldsValue
    Parameter = RequireNative(Fields.get("f28"), "moLengthParameter_c")
    ArcSlot = LineIndex(Active, "idx", "f18", 0x777F)
    DriverId = Fields.get("f50")
    if (
        Fields.get("f80") != 3
        or Fields.get("f68") != 0
        or Parameter.FieldsValue.get("f68") != 0
        or Active.get("f1c") != -1
        or Active.get("f08") != 0
        or Inactive.get("idx") != 0x777F
        or Inactive.get("f18") != -2
        or Inactive.get("f1c") != -1
        or Inactive.get("f08") != 0
        or ArcSlot not in (0, 1)
        or type(DriverId) is not int
        or DriverId <= 0
    ):
        raise ValueError("annular driver is not an ordinary active radius")
    Circle = ByMember[NativeRecord(ArcRows[ArcSlot].get("arc")).get("f08")]
    Measure = RequireScalar(Parameter.FieldsValue.get("f58")) * 1000
    Geometry = Circle.geometry
    if not isinstance(Geometry, CircleGeometry) or not IsSameMeasure(
        Measure, Geometry.radius
    ):
        raise ValueError("annular radius value differs from its owned arc")
    return DriverId, Dimension, Parameter, Circle


# display and value handles preserve the arc bound to each named radius
def ReadAnnTargets(
    SketchValue: ArchiveNode, Circles: tuple[SketchEntity, ...]
) -> dict[str, tuple[ArchiveNode, ArchiveNode, SketchEntity]]:
    ArcRows = NativeRows(SketchValue.FieldsValue.get("arcs"))
    ByMember = {Circle.attributes.get("object_index"): Circle for Circle in Circles}
    Dimensions = NativeRecord(SketchValue.FieldsValue.get("dims"))
    ValueRows = NativeRows(Dimensions.get("val_g1"))
    Displays = RequireNative(Dimensions.get("f118"), "suObList")
    Shown = NativeRows(Displays.FieldsValue.get("items"))
    if (
        len(ValueRows) != 2
        or len(Shown) != 2
        or any(Dimensions.get(Other) for Other in ("val_g2", "val_g3", "offset_dims"))
    ):
        raise ValueError("annular profile does not own exactly two radius drivers")
    Targets: dict[str, tuple[ArchiveNode, ArchiveNode, SketchEntity]] = {}
    RowsSeen: set[int] = set()
    DriverIds: set[int] = set()
    for DisplayRow in Shown:
        Display = RequireNative(DisplayRow.get("o"), "moDisplayRadialDim_c")
        (HandleRow,) = NativeRows(Display.FieldsValue.get("f850"))
        Handle = RequireNative(HandleRow.get("o"), "moSkDimHandleRadial_c").FieldsValue
        ValueRow = Handle.get("ff8")
        if (
            Handle.get("ff0") is not SketchValue
            or type(ValueRow) is not int
            or ValueRow not in (0, 1)
        ):
            raise ValueError("annular display does not reach its own sketch value row")
        RowsSeen.add(ValueRow)
        DriverId, Dimension, Parameter, Circle = ReadRadiusOwner(
            ValueRows[ValueRow], ArcRows, ByMember
        )
        if DriverId in DriverIds:
            raise ValueError("annular radius driver identifier is repeated")
        DriverIds.add(DriverId)
        Targets[ReadNativeName(Parameter)] = (Dimension, Parameter, Circle)
    if (
        len(RowsSeen) != 2
        or len(Targets) != 2
        or len({Target[2].id for Target in Targets.values()}) != 2
    ):
        raise ValueError("annular radius drivers do not own distinct arcs")
    return Targets

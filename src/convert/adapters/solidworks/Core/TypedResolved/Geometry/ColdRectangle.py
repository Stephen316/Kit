from re import IGNORECASE as IgnoreCase, compile as CompileRegex

from convert.Geometry.Extrude.Polygon.PolygonExtrude import BuildPrism
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Native import NativeModel
from convert.adapters.solidworks.Core.TypedResolved.Geometry.RectPrismLoop import (
    RectPrismLoop,
)
from interchange.brep.Topology.BrepModel import BrepModel
from interchange.geometry.Models.Sketch import Sketch
from interchange.geometry.Models.Transform import Transform
from interchange.geometry.Models.VectorSpace import SpaceVector

# present native geometry stations may carry unsupported authoritative topology
KCacheStation = CompileRegex(
    r"Contents[/\\]Config-[0-9]+-(?:Ghost)?Partition", IgnoreCase
)


# a cold terminal blind boss may derive its editable prism only without native cache stations
def ColdRectangle(
    Archive: SldprtArchive,
    Model: NativeModel,
    Sketches: tuple[Sketch, ...],
    BodyId: str,
) -> BrepModel | None:
    if (
        len(Model.sketches) != 1
        or len(Model.operations) != 1
        or len(Sketches) != 1
        or any(KCacheStation.fullmatch(Record.name) for Record in Archive.records)
    ):
        return None
    (NativeSketch,) = Model.sketches
    (SketchValue,) = Sketches
    (Operation,) = Model.operations
    Rectangle = NativeSketch.rectangle
    DepthValue = Operation.length_mm
    if (
        not Operation.creates_base_body
        or Rectangle is None
        or not Rectangle.IsTerminalBaseBoss
        or Operation.profile_id != NativeSketch.object_id
        or SketchValue.attributes.get("native_object_id") != NativeSketch.object_id
        or Operation.termination_code != 0
        or Operation.direction_code not in (0, 1)
        or DepthValue is None
    ):
        return None
    Lines = RectPrismLoop(SketchValue, NativeSketch.native_stream)
    if not Lines:
        return None
    XAxis, YAxis, ZAxis = Rectangle.Directions
    FrameValue = Transform(
        SpaceVector(*(Value * 1000 for Value in Rectangle.Datum.Geometry.PointMetres)),
        SpaceVector(*XAxis),
        SpaceVector(*YAxis),
        SpaceVector(*ZAxis),
    )
    Lower, Upper = (-DepthValue, 0.0) if Operation.direction_code else (0.0, DepthValue)
    try:
        Result, _, _, _ = BuildPrism(BodyId, FrameValue, Lines, Lower, Upper)
    except (ValueError, OverflowError):
        return None
    return Result

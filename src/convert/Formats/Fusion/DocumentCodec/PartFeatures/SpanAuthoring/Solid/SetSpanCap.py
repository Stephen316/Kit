from dataclasses import replace as ReplaceValue

from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanPlan import (
    SpanPlan,
)


# cap carriers need the original binary64 station without a second unit conversion
def SetSpanCap(
    EntryValue: EllipseNode | PlaneNode | PointNode, PlanValue: SpanPlan
) -> EllipseNode | PlaneNode | PointNode:
    Position = (
        EntryValue.PositionCm
        if isinstance(EntryValue, PointNode)
        else EntryValue.OriginCm
    )
    if Position[2] == 0:
        return EntryValue
    Station = PlanValue.LowerCm if Position[2] < 0 else PlanValue.UpperCm
    if isinstance(EntryValue, PointNode):
        return ReplaceValue(EntryValue, PositionCm=(*Position[:2], Station))
    if isinstance(EntryValue, PlaneNode):
        Across, Depth = PlanValue.Cylinder.BasePoint[:2]
        return ReplaceValue(EntryValue, OriginCm=(Across / 10, Depth / 10, Station))
    return ReplaceValue(EntryValue, OriginCm=(*Position[:2], Station))

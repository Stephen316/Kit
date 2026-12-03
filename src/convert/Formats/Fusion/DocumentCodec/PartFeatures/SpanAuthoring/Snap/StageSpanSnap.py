from dataclasses import replace as ReplaceValue

from convert.Formats.Fusion.BrepCodec.Journal.Attributes.SketchAttrib import (
    SketchAttrib,
)
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.FaceNode import FaceNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Snap.MakeSnapTag import (
    MakeSnapTag,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.SetSpanCap import (
    SetSpanCap,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.SpanTags import (
    SpanTags,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanPlan import (
    SpanPlan,
)


# saved topology must retain every physical label and both independent sheet links
def StageSpanSnap(
    State: GeometryState, PlanValue: SpanPlan, TagsValue: SpanTags
) -> GeometryState:
    Records = list(State.Entities)
    for Index, EntryValue in enumerate(State.Entities):
        if isinstance(EntryValue, (EllipseNode, PlaneNode, PointNode)):
            Records[Index] = SetSpanCap(EntryValue, PlanValue)
        if not isinstance(EntryValue, (FaceNode, CoedgeNode, EdgeNode)):
            continue
        Attribute = MakeSnapTag(State.Entities, Index, TagsValue)
        if Attribute is None:
            continue
        if EntryValue.Prefix.Attribute != -1:
            raise ValueError("Generated snapshot role already owns an attribute")
        Records[Index] = ReplaceValue(
            EntryValue, Prefix=ReplaceValue(EntryValue.Prefix, Attribute=len(Records))
        )
        Records.append(Attribute)
    if (
        sum(isinstance(Record, TagAttrib) for Record in Records) != 5
        or sum(isinstance(Record, SketchAttrib) for Record in Records) != 4
    ):
        raise ValueError("Generated snapshot must label the solid and both sheet roots")
    return ReplaceValue(State, Entities=tuple(Records))

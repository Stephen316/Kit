from convert.Formats.Fusion.BrepCodec.Journal.Attributes.AttribLinks import AttribLinks
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.SketchAttrib import (
    SketchAttrib,
)
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.FaceNode import FaceNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.JournalEntity import KJournalEntity
from convert.Formats.Fusion.BrepCodec.Models.FeatureTag import FeatureTag
from convert.Formats.Fusion.BrepCodec.Models.SketchLink import SketchLink
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.SpanTags import (
    SpanTags,
)


# body labels and sketch links require disjoint physical and sheet owner roles
def MakeSnapTag(
    Records: tuple[KJournalEntity, ...], Index: int, TagsValue: SpanTags
) -> TagAttrib | SketchAttrib | None:
    Owner = Records[Index]
    Links = AttribLinks(-1, -1, Index)
    LeadOp = TagsValue.Operations[:1]
    if isinstance(Owner, FaceNode):
        Surface = Records[Owner.Surface]
        if isinstance(Surface, ConeNode):
            return TagAttrib(
                Links,
                tuple(
                    FeatureTag(TagsValue.SideLabel, (Operation,))
                    for Operation in TagsValue.Operations
                ),
            )
        if isinstance(Surface, PlaneNode) and Surface.OriginCm[2] != 0:
            Label = "1" if Surface.OriginCm[2] < 0 else "2"
            return TagAttrib(Links, (FeatureTag(Label, LeadOp),))
    if isinstance(Owner, (EdgeNode, CoedgeNode)):
        EdgeValue = Owner if isinstance(Owner, EdgeNode) else Records[Owner.EdgeRef]
        if not isinstance(EdgeValue, EdgeNode):
            raise ValueError("Span snapshot has an invalid circular edge use")
        Curve = Records[EdgeValue.CurveRef]
        if not isinstance(Curve, EllipseNode):
            raise ValueError("Span snapshot requires circular rim carriers")
        if Curve.OriginCm[2] == 0:
            Direction = int(isinstance(Owner, EdgeNode))
            return SketchAttrib(
                Links, SketchLink(TagsValue.SketchId, 0, Direction, 1, 1)
            )
        if isinstance(Owner, EdgeNode):
            return TagAttrib(Links, (FeatureTag("-1", LeadOp),))
    return None

from dataclasses import replace as ReplaceValue

from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.JournalModel import JournalModel
from convert.Formats.Fusion.BrepCodec.Journal.JournalEntity import KJournalEntity
from convert.Formats.Fusion.BrepCodec.Models.FeatureTag import FeatureTag
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.SetSpanCap import (
    SetSpanCap,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.SpanTags import (
    SpanTags,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanPlan import (
    SpanPlan,
)


# both physical rims need the same two side attribution without changing operation ownership
def StageSpanHist(
    Journal: JournalModel, PlanValue: SpanPlan, TagsValue: SpanTags
) -> JournalModel:
    Across, Depth = PlanValue.Cylinder.BasePoint[:2]
    Entries: list[KJournalEntity] = []
    Sides: list[bool] = []
    for EntryValue in Journal.Entities:
        if isinstance(EntryValue, (EllipseNode, PlaneNode, PointNode)):
            EntryValue = SetSpanCap(EntryValue, PlanValue)
        elif isinstance(EntryValue, ConeNode):
            EntryValue = ReplaceValue(
                EntryValue, OriginCm=(Across / 10, Depth / 10, 0.0)
            )
        elif isinstance(EntryValue, TagAttrib):
            Owner = Journal.Entities[EntryValue.Links.OwnerRef]
            if isinstance(Owner, EdgeNode):
                Curve = Journal.Entities[Owner.CurveRef]
                if not isinstance(Curve, EllipseNode) or Curve.OriginCm[2] == 0:
                    raise ValueError(
                        "Generated span requires two labeled physical circular rims"
                    )
                Lower = Curve.OriginCm[2] < 0
                Expected = f"-{TagsValue.SketchId}" if Lower else "-1"
                LeadOp = TagsValue.Operations[:1]
                if EntryValue.Groups != (FeatureTag(Expected, LeadOp),):
                    raise ValueError("Generated circular rim ownership disagrees")
                Sides.append(Lower)
                EntryValue = ReplaceValue(
                    EntryValue, Groups=(FeatureTag("-1", LeadOp),)
                )
        Entries.append(EntryValue)
    if sorted(Sides) != [False, True]:
        raise ValueError(
            "Generated circular journal lacks two independent physical rim labels"
        )
    return ReplaceValue(Journal, Entities=tuple(Entries))

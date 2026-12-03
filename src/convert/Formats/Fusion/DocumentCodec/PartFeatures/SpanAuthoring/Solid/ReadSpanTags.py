from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.FaceNode import FaceNode
from convert.Formats.Fusion.BrepCodec.Journal.JournalModel import JournalModel
from convert.Formats.Fusion.DocumentCodec.Model.DesignResult import DesignResult
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.SpanTags import (
    SpanTags,
)
from convert.Formats.Fusion.DocumentCodec.Values.ReadObjects import ReadInteger


# the saved body must reference the actual generated side operations and selected curve
def ReadSpanTags(Design: DesignResult, Journal: JournalModel) -> SpanTags:
    (Sketch,) = (
        Record
        for Record in Design.Records
        if Record.IsPrimary and Record.ObjectId == Design.Roles["f1_curve0"]
    )
    Metadata = {Field.FieldName: Field.Value for Field in Sketch.Frame.Metadata or ()}
    if Metadata.get("crv_secondary_id") != 0:
        raise ValueError("Span authoring requires one unsplit generated sketch circle")
    Records = Journal.Entities
    (SideTag,) = (
        Record
        for Record in Records
        if isinstance(Record, TagAttrib)
        and isinstance(FaceValue := Records[Record.Links.OwnerRef], FaceNode)
        and isinstance(Records[FaceValue.Surface], ConeNode)
    )
    FirstTag, SecondTag = SideTag.Groups
    (First,), (Second,) = FirstTag.OperationIds, SecondTag.OperationIds
    if First == Second or FirstTag.PrimaryId != SecondTag.PrimaryId:
        raise ValueError("Span authoring requires distinct reciprocal side operations")
    return SpanTags(
        ReadInteger(Metadata["crv_primary_id"]), (First, Second), FirstTag.PrimaryId
    )

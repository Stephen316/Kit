from dataclasses import replace as ReplaceValue

from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas
from convert.Formats.Fusion.DocumentCodec.Materials.Model.FinishSpec import FinishSpec
from convert.Formats.Fusion.DocumentCodec.Materials.PlanMaterial import FinishSchema
from convert.Formats.Fusion.DocumentCodec.Materials.ReadMatValue import ReadMatValue
from convert.Formats.Fusion.DocumentCodec.Materials.SchemaFields import SchemaFields
from convert.Formats.Fusion.DocumentCodec.Materials.Vocabulary.ReadMatSchema import (
    ReadMatSchema,
)
from convert.Formats.Fusion.DocumentCodec.Model.AuthorState import AuthorState
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Graph.DraftSpan import (
    DraftSpan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Materials.StageFinishMut import (
    StageFinishMut,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanPlan import (
    SpanPlan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SymSpanRequest import (
    SymSpanRequest,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)
from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue


# authored spans have no intrinsic color so the target opaque schema supplies the default
def DraftDirectSpan(
    PlanValue: SpanPlan, Request: SpanRequest | SymSpanRequest
) -> AuthorState:
    Effective = Request.Material
    if Effective.Finish != FinishSpec():
        raise ValueError("Direct modern span requires the default opaque finish")
    Schemas = ReadMatSchema()
    Indexed = IndexSchemas(Schemas)
    SchemaName, FinishLocal = FinishSchema(Effective.Finish, Indexed)
    FieldValue = SchemaFields(SchemaName, Indexed).get("opaque_albedo")
    if FinishLocal != "Opaque" or FieldValue is None:
        raise ValueError("Direct modern span requires the Fusion opaque color schema")
    DefaultColor = ReadMatValue(FieldValue)
    if not isinstance(DefaultColor, ColorValue):
        raise ValueError("Direct modern span requires a typed opaque default color")
    Intrinsic = ReplaceValue(
        Effective,
        Color=DefaultColor,
        Finish=FinishSpec(NameValue=Effective.NameValue + " Intrinsic"),
    )
    IntrinsicPlan = ReplaceValue(
        PlanValue, SpecValue=ReplaceValue(PlanValue.SpecValue, Material=Intrinsic)
    )
    Author = DraftSpan(IntrinsicPlan, Request)
    StageFinishMut(Author, Effective, Schemas)
    return Author

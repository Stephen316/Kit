from uuid import uuid4 as MakeUuid

from convert.Formats.Fusion.DocumentCodec.CheckDocSpec import CheckDocSpec
from convert.Formats.Fusion.DocumentCodec.Defaults.BaseDefaults import BaseDefaults
from convert.Formats.Fusion.DocumentCodec.Defaults.ExtrudeDefaults import (
    ExtrudeDefaults,
)
from convert.Formats.Fusion.DocumentCodec.Defaults.SketchDefaults import SketchDefaults
from convert.Formats.Fusion.DocumentCodec.Foundation.AddCollectMut import AddCollectMut
from convert.Formats.Fusion.DocumentCodec.Foundation.AddComputeMut import AddComputeMut
from convert.Formats.Fusion.DocumentCodec.Foundation.AddGeometryMut import (
    AddGeometryMut,
)
from convert.Formats.Fusion.DocumentCodec.Foundation.AddRootsMut import AddRootsMut
from convert.Formats.Fusion.DocumentCodec.Foundation.AddUnitsMut import AddUnitsMut
from convert.Formats.Fusion.DocumentCodec.Foundation.LinkCompMut import LinkCompMut
from convert.Formats.Fusion.DocumentCodec.Foundation.LinkRootsMut import LinkRootsMut
from convert.Formats.Fusion.DocumentCodec.Model.AuthorState import AuthorState
from convert.Formats.Fusion.DocumentCodec.Model.CreateAuthor import CreateAuthor
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Design.AddPartMut import (
    AddPartMut,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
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
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Vocabulary.FeatureDefaults import (
    FeatureDefaults,
)


# direct collection ownership keeps the native parameter inventory equal to feature intent
def DraftSpan(
    PlanValue: SpanPlan, Request: SpanRequest | SymSpanRequest
) -> AuthorState:
    SpecValue = PlanValue.SpecValue
    CheckDocSpec(SpecValue)
    Author = CreateAuthor(SpecValue, str(MakeUuid()))
    Author.Defaults.update(BaseDefaults())
    AddRootsMut(Author)
    AddCollectMut(Author, DirectOwned=True)
    for Builder in (
        AddComputeMut,
        AddGeometryMut,
        AddUnitsMut,
        LinkCompMut,
        LinkRootsMut,
    ):
        Builder(Author)
    for Defaults in (SketchDefaults, ExtrudeDefaults, FeatureDefaults):
        Author.Defaults.update(Defaults())
    AddPartMut(Author)
    BindSpanValsMut(Author, PlanValue, Request)
    return Author


# independently authored extent values retain the exact native literal and reciprocal records
def BindSpanValsMut(
    Author: AuthorState,
    PlanValue: SpanPlan,
    Request: SpanRequest | SymSpanRequest,
) -> None:
    Drivers: tuple[tuple[str, float, str], ...] = ()
    if isinstance(Request, SymSpanRequest):
        ModeValue = 1 if Request.SideMode == "symmetric_full" else 2
        Author.Change("f1_feature", symmetricMeasurementType=ModeValue)
    else:
        Drivers = (
            ("f1_against", -PlanValue.LowerCm, Request.AgainstExpression),
            ("f1_side_taper", 0.0, Request.SecondTaperExpression),
        )
    for RoleName, Value, Expression in (
        ("f1_along", EvaluatePlainMm(Request.AlongExpression), Request.AlongExpression),
        ("f1_taper", 0.0, Request.TaperExpression),
        *Drivers,
    ):
        Author.Change(RoleName, value=Value)
        Author.Change(RoleName + "_parameter", value=Value, expression=Expression)

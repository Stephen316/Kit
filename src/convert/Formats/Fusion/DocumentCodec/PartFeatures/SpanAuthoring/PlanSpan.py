from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Model.CircleCurve import (
    CircleCurve,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Model.ExtrudeSpec import (
    ExtrudeSpec,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanPlan import (
    SpanPlan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)
from convert.Formats.Fusion.GeometryCodec.CylinderBody import CylinderBody


# equal or unsupported extent semantics must fail before any candidate is prepared
def PlanSpan(Request: SpanRequest) -> SpanPlan:
    AlongCm = EvaluatePlainMm(Request.AlongExpression)
    AgainstCm = EvaluatePlainMm(Request.AgainstExpression)
    AlongMm, AgainstMm = AlongCm * 10, AgainstCm * 10
    if AlongMm == AgainstMm:
        raise ValueError("Circular TwoSides requires unequal evaluated distances")
    if (
        Request.TaperExpression != "0.0 deg"
        or Request.SecondTaperExpression != "0.0 deg"
    ):
        raise ValueError(
            "Circular TwoSides requires two explicit zero-degree taper literals"
        )
    Center = Request.CenterMm
    Cylinder = CylinderBody(
        Request.RadiusMm, AlongMm + AgainstMm, (*Center, -AgainstMm)
    )
    Profile = (CircleCurve(Center, Request.RadiusMm),)
    Feature = ExtrudeSpec(
        Profile,
        AlongMm,
        Extent="two",
        AgainstMm=AgainstMm,
        SketchName=Request.SketchName,
        FeatureName=Request.FeatureName,
    )
    SpecValue = DocumentSpec(
        Request.Title,
        "length",
        AlongMm,
        ProfileKind="part",
        BodyName=Request.BodyName,
        Material=Request.Material,
        Features=(Feature,),
    )
    return SpanPlan(SpecValue, Cylinder, -AgainstCm, AlongCm)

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
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SymSpanRequest import (
    SymSpanRequest,
)
from convert.Formats.Fusion.GeometryCodec.CylinderBody import CylinderBody


# the part builder solves total length while the symmetric feature retains its own measurement mode
def PlanSymSpan(Request: SymSpanRequest) -> SpanPlan:
    AlongCm = EvaluatePlainMm(Request.AlongExpression)
    if Request.TaperExpression != "0.0 deg":
        raise ValueError(
            "Circular symmetric span requires the exact zero taper literal"
        )
    if Request.SideMode not in ("symmetric_full", "symmetric_half"):
        raise ValueError("Unsupported circular symmetric measurement mode")
    Station = AlongCm / 2 if Request.SideMode == "symmetric_full" else AlongCm
    Height = Station * 20
    Center = Request.CenterMm
    Cylinder = CylinderBody(Request.RadiusMm, Height, (*Center, -Station * 10))
    Feature = ExtrudeSpec(
        (CircleCurve(Center, Request.RadiusMm),),
        Height,
        Extent="symmetric",
        SketchName=Request.SketchName,
        FeatureName=Request.FeatureName,
    )
    return SpanPlan(
        DocumentSpec(
            Request.Title,
            "length",
            Height,
            ProfileKind="part",
            BodyName=Request.BodyName,
            Material=Request.Material,
            Features=(Feature,),
        ),
        Cylinder,
        -Station,
        Station,
    )

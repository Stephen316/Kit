from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.HasTextureState import (
    HasTextureState,
    PointBits,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import (
    ReadSpanProof,
)
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# distance only native saves cache the preceding analytic box independently of saved geometry
def CheckPriorBox(
    Payload: bytes, Digest: str, Previous: SpanRequest
) -> tuple[str, ...]:
    Graph = BuildGraph(ReadSpanProof(Payload, Digest))
    if not HasTextureState(Graph, SelectExtrusion(Graph).BodyNode):
        raise ValueError("Fusion direct driver save has no witnessed mapping")
    WoodMapping = Graph.OneClass("ProceduralWoodTextureMapping")
    Bounds = ObjectFields(WoodMapping.Fields["textureMappingBoundingBox"])
    CenterX, CenterY = (Value / 10.0 for Value in Previous.CenterMm)
    Radius = Previous.RadiusMm / 10.0
    Expected = (
        (
            CenterX - Radius,
            CenterY - Radius,
            -EvaluatePlainMm(Previous.AgainstExpression),
        ),
        (CenterX + Radius, CenterY + Radius, EvaluatePlainMm(Previous.AlongExpression)),
    )
    Actual = (PointBits(Bounds["min"]), PointBits(Bounds["max"]))
    if Actual != tuple(tuple(Value.hex() for Value in Corner) for Corner in Expected):
        raise ValueError(
            "Fusion direct driver save cache differs from preceding analytic bounds"
        )
    return PointBits(WoodMapping.Fields["origin"])

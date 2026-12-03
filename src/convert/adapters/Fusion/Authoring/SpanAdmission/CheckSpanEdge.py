from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from interchange.document.Models.DocumentModel import CadDocument


# strict wire validation proves both result edge directions before projection keeps its inverse
def CheckSpanEdge(Model: CadDocument, Projection: CadDocument) -> None:
    BodyIdentity = {Model.bodies[0].id: Projection.bodies[0].id}
    Requested = Model.feature_timeline[-1]
    Produced = Projection.feature_timeline[-1]
    MappedOutputs = tuple(
        BodyIdentity[Identity] for Identity in Requested.OutputBodyIds
    )
    NativeOutputs = tuple(
        BodyValue.id
        for BodyValue in Projection.bodies
        if BodyValue.final_feature_id == Produced.id
    )
    CheckSpanShape(NativeOutputs, MappedOutputs, "extrusion result body relation")

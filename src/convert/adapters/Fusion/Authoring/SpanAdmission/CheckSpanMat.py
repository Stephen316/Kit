from dataclasses import replace as ReplaceValue

from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from interchange.document.Models.DocumentModel import CadDocument


# the one body must reference precisely the corresponding logical material and effective color
def CheckSpanMat(Model: CadDocument, Projection: CadDocument) -> None:
    (Requested,) = Model.materials
    (Produced,) = Projection.materials
    (SourceBody,) = Model.bodies
    (TargetBody,) = Projection.bodies
    if SourceBody.material_id != Requested.id or TargetBody.material_id != Produced.id:
        raise ValueError("Fusion span body and material correspondence is not unique")
    CheckSpanShape(
        Requested,
        ReplaceValue(Produced, EntityId=Requested.id),
        "body physical material and effective color",
    )

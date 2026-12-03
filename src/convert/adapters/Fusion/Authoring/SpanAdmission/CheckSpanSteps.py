from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
from interchange.Features.FeatureDistExt import DistanceExtrude
from interchange.Features.FeatureStep import FeatureStep
from interchange.geometry.Models.Transform import KAxisZ


# rebuilding both history records verifies direction and operation and ownership links
def CheckSpanSteps(
    Document: CadDocument, Native: bool, *, SideMode: str = "two_sided"
) -> None:
    SketchValue = Document.sketches[0]
    SketchStep, Extrusion = Document.feature_timeline
    Along, Taper, *Additional = Document.parameters
    Against: str | None = None
    Second = Taper.id
    if SideMode == "two_sided":
        Against, Second = (Parameter.id for Parameter in Additional)
    Expected = (
        FeatureStep(
            SketchStep.id,
            SketchValue.name,
            FeatureKind.KReference,
            0,
            sketch_id=SketchValue.id,
        ),
        FeatureStep(
            Extrusion.id,
            Extrusion.name,
            FeatureKind.KExtrusion,
            1,
            (SketchStep.id,),
            SketchValue.id,
            tuple(Parameter.id for Parameter in Document.parameters),
            BooleanOp.KCreate,
            DistanceExtrude(
                Along.id,
                KAxisZ,
                SideMode=SideMode,
                AgainstParameterId=Against,
                TaperParameterId=Taper.id,
                SecondTaperId=Second,
            ),
            OutputBodyIds=() if Native else (Document.bodies[0].id,),
        ),
    )
    CheckSpanShape(Document.feature_timeline, Expected, "ordered feature history")

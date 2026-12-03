from interchange.document.Models.DocumentModel import CadDocument
from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
from interchange.Features.FeatureDistExt import DistanceExtrude
from interchange.Features.FeatureStep import FeatureStep
from interchange.geometry.Models.SupportPlane import SupportPlane
from interchange.geometry.Models.Transform import Transform
from interchange.geometry.Models.VectorSpace import SpaceVector
from interchange.materials.MaterialRecord import MaterialRecord
from interchange.Records.RecordConfig import Configuration
from interchange.Records.RecordSource import CadSource
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanBody import MakeSpanBody
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanParams import MakeSpanParams
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanSketch import MakeSpanSketch


# a complete independent graph exercises preparation without starting with exported fusion metadata
def MakeSpanModel() -> CadDocument:
    Support = SupportPlane("plane", "XY", Transform())
    Sketch = MakeSpanSketch(Support.id)
    Material = MaterialRecord(
        "copper", "Custom copper tone", 1385.0, (0.25, 0.5, 0.75, 1.0)
    )
    Geometry, Solid = MakeSpanBody("extrusion", Material.id)
    Parameters = MakeSpanParams(Solid.final_feature_id)
    SketchStep = FeatureStep(
        "reference", Sketch.name, FeatureKind.KReference, 0, sketch_id=Sketch.id
    )
    Extrusion = FeatureStep(
        Solid.final_feature_id,
        "Unequal owned distances",
        FeatureKind.KExtrusion,
        1,
        (SketchStep.id,),
        Sketch.id,
        tuple(Value.id for Value in Parameters),
        BooleanOp.KCreate,
        DistanceExtrude(
            "along",
            SpaceVector(0, 0, 1),
            "two_sided",
            "against",
            TaperParameterId="taper",
            SecondTaperId="second",
        ),
        OutputBodyIds=(Solid.id,),
    )
    Document = CadDocument(
        CadSource("interchange.json", "", ""),
        (Configuration("default", "Preparation probe", True),),
        Parameters,
        (Support,),
        (Sketch,),
        (),
        (SketchStep, Extrusion),
        (Solid,),
        brep=Geometry,
        materials=(Material,),
    )
    Document.AssertValid()
    return Document

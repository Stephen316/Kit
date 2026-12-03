from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.Formats.Fusion.DocumentCodec.Materials.CheckMaterial import CheckMaterial
from convert.Formats.Fusion.DocumentCodec.Materials.Model.MaterialSpec import (
    MaterialSpec,
)
from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue
from convert.Geometry.Extrude.Circular.CircularExtrude import BuildCircular
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureBody import DesignBody
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from interchange.geometry.Models.Transform import KTransformIdentity
from interchange.materials.MaterialRecord import MaterialRecord
from interchange.Records.RecordTopology import TopologyCounts


# a model without supplied boundary geometry still requires reconstructable solid and metric evidence
def CheckSpanBody(
    Document: CadDocument,
    Profile: CircleGeometry,
    AlongMm: float,
    AgainstMm: float,
    Native: bool,
) -> MaterialSpec:
    BodyValue = Document.bodies[0]
    Material = Document.materials[0]
    Geometry, Volume, AreaValue, Bounds = BuildCircular(
        BodyValue.id,
        KTransformIdentity,
        Profile,
        -AgainstMm,
        AlongMm,
        Profile.radius,
        Profile.radius,
    )
    Counts = TopologyCounts(
        1,
        len(Geometry.shells),
        len(Geometry.faces),
        len(Geometry.edges),
        len(Geometry.vertices),
        Volume,
        AreaValue,
        Bounds,
        True,
    )
    CheckSpanShape(
        BodyValue,
        DesignBody(
            BodyValue.id,
            BodyValue.name,
            Document.feature_timeline[-1].id,
            Counts,
            Material.id,
            attributes={"creation_index": 1} if Native else {},
        ),
        "solid topology, metrics or body ownership",
    )
    if Native or Document.brep is not None:
        CheckSpanShape(Document.brep, Geometry, "analytic B-rep")
    RedValue, GreenValue, BlueValue, AlphaValue = Material.ColorValue
    Channels = (RedValue, GreenValue, BlueValue, AlphaValue)
    CheckSpanShape(
        Material,
        MaterialRecord(Material.id, Material.name, Material.Density, Channels),
        "physical material and appearance",
    )
    SpecValue = MaterialSpec(
        NameValue=Material.name,
        Density=float(Material.Density),
        Color=ColorValue(
            float(RedValue), float(GreenValue), float(BlueValue), float(AlphaValue)
        ),
    )
    CheckMaterial(SpecValue)
    return SpecValue

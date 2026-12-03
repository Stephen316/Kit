from convert.Geometry.Extrude.Circular.CircularExtrude import BuildCircular
from interchange.brep.Topology.BrepModel import BrepModel
from interchange.Features.FeatureBody import DesignBody
from interchange.geometry.Models.Transform import Transform
from interchange.Records.RecordTopology import TopologyCounts
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanParams import (
    KAgainstMm,
    KAlongMm,
)
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanSketch import KSpanCircle


# neutral fixture topology is authored analytically from the model lengths instead of replaying a saved solid
def MakeSpanBody(FeatureId: str, MaterialId: str) -> tuple[BrepModel, DesignBody]:
    Geometry, Volume, AreaValue, Bounds = BuildCircular(
        "cylinder",
        Transform(),
        KSpanCircle,
        -KAgainstMm,
        KAlongMm,
        KSpanCircle.radius,
        KSpanCircle.radius,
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
    return Geometry, DesignBody(
        "cylinder", "Prepared copper profile", FeatureId, Counts, MaterialId
    )

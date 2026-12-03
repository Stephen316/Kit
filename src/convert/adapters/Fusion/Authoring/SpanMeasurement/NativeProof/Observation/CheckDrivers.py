from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofMap,
    RequireProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckParameters import (
    CheckParameters,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# native owned parameters and independent geometry carriers must both preserve evaluated literal bits
def CheckDrivers(
    Observed: dict[str, object], Request: SpanRequest
) -> tuple[float, float]:
    Along = EvaluatePlainMm(Request.AlongExpression)
    Against = EvaluatePlainMm(Request.AgainstExpression)
    CheckParameters(Observed["parameters"], Request, Along, Against)
    LiteralMeasure = ProofMap(
        Observed["literal_measurement"],
        {
            "actual",
            "expected",
            "expected_expressions",
            "checks",
            "exact",
        },
        "literal measurement",
    )
    Actual = ProofMap(
        LiteralMeasure["actual"],
        {"driver_cm", "driver_expression", "cap_cm"},
        "literal observations",
    )
    RequireProof(
        Actual["driver_cm"] == {"d1": Along.hex(), "d3": Against.hex()},
        "literal values",
    )
    RequireProof(
        Actual["driver_expression"]
        == {"d1": Request.AlongExpression, "d3": Request.AgainstExpression},
        "driver literal observations",
    )
    Expected = [(-Against).hex(), Along.hex()]
    RequireProof(
        Actual["cap_cm"]
        == {
            Carrier: Expected
            for Carrier in (
                "planar_face_origins",
                "rim_curve_centers",
                "seam_vertex_positions",
                "body_bounds",
            )
        },
        "native cap carrier bits",
    )
    return -Against, Along

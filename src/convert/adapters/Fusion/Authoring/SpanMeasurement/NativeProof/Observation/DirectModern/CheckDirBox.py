from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckParameters import (
    CheckParameters,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckApiBox import (
    CheckApiBox,
    ReadPoints,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckDirMass import (
    CheckDirMass,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofList,
    ProofMap,
    ProofObject,
    RequireProof,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# direct geometry reports distinguish model dimensions from both computed api boxes
def CheckDirBox(Observed: dict[str, object], Request: SpanRequest) -> None:
    Along = EvaluatePlainMm(Request.AlongExpression)
    Against = EvaluatePlainMm(Request.AgainstExpression)
    CheckParameters(Observed["parameters"], Request, Along, Against)
    CenterX, CenterY = (Value / 10.0 for Value in Request.CenterMm)
    Radius = Request.RadiusMm / 10.0
    Lower = -Against
    Upper = Along
    Expected = (
        (CenterX - Radius, CenterY - Radius, Lower),
        (CenterX + Radius, CenterY + Radius, Upper),
    )
    Scale = (2 * Radius, 2 * Radius, Upper - Lower)
    Channels = ProofMap(
        Observed["independent_geometry_channels"],
        {
            "bbox_cm_hex",
            "precise_bbox_cm_hex",
            "cap_plane_origins_cm_hex",
            "rim_centers_cm_hex",
            "rim_radii_cm_hex",
            "seam_point_carriers_cm_hex",
            "very_high_physical_properties",
        },
        "direct native geometry",
    )
    Ordinary = CheckApiBox(
        Channels["bbox_cm_hex"], Expected, Scale, "ordinary body bounds"
    )
    _ = CheckApiBox(
        Channels["precise_bbox_cm_hex"], Expected, Scale, "precise body bounds"
    )
    CheckBoxLink(Observed, Ordinary)
    CheckCarriers(Channels, (CenterX, CenterY), Radius, (Lower, Upper))
    CheckLiteral(Observed, Request, (Along, Against), Ordinary)
    CheckDirMass(
        Observed, Channels["very_high_physical_properties"], Request, (Lower, Upper)
    )


# repeated native observations must agree on exactly which raw ordinary box was measured
def CheckBoxLink(
    Observed: dict[str, object], Ordinary: tuple[tuple[str, ...], ...]
) -> None:
    (RawBody,) = ProofList(Observed["bodies"], 1, "direct result body")
    BodyValue = ProofObject(RawBody, "direct result body")
    Readings = tuple(
        tuple(
            ProofFloat(Value, "ordinary body bounds").hex()
            for Value in ProofList(BodyValue[Field], 3, "ordinary body bounds")
        )
        for Field in ("min_cm", "max_cm")
    )
    RequireProof(Readings == Ordinary, "ordinary body bounds observation link")


# exact cap and rim geometry remains a separate requirement from the derived boxes
def CheckCarriers(
    Channels: dict[str, object],
    Center: tuple[float, float],
    Radius: float,
    Stations: tuple[float, float],
) -> None:
    CapPoints = tuple(
        tuple(Value.hex() for Value in (*Center, Station)) for Station in Stations
    )
    SeamPoints = tuple(
        ((Center[0] - Radius).hex(), Center[1].hex(), Station.hex())
        for Station in Stations
    )
    for NameValue, Expected in (
        ("cap_plane_origins_cm_hex", CapPoints),
        ("rim_centers_cm_hex", CapPoints),
        ("seam_point_carriers_cm_hex", SeamPoints),
    ):
        RequireProof(ReadPoints(Channels[NameValue], NameValue) == Expected, NameValue)
    RequireProof(
        Channels["rim_radii_cm_hex"] == [Radius.hex(), Radius.hex()],
        "exact native rim radii",
    )


# authored driver and cap bits never inherit the bounding box measurement budget
def CheckLiteral(
    Observed: dict[str, object],
    Request: SpanRequest,
    Distances: tuple[float, float],
    Ordinary: tuple[tuple[str, ...], ...],
) -> None:
    Literal = ProofObject(Observed["literal_measurement"], "direct literal measurement")
    Actual = ProofMap(
        Literal.get("actual"),
        {"driver_cm", "driver_expression", "cap_cm"},
        "direct literal observations",
    )
    Along, Against = Distances
    RequireProof(
        Actual["driver_cm"] == {"d1": Along.hex(), "d3": Against.hex()}
        and Actual["driver_expression"]
        == {
            "d1": Request.AlongExpression,
            "d3": Request.AgainstExpression,
        },
        "direct native driver bits and expression",
    )
    Carriers = ProofMap(
        Actual["cap_cm"],
        {
            "planar_face_origins",
            "rim_curve_centers",
            "seam_vertex_positions",
            "body_bounds",
        },
        "direct cap measurements",
    )
    for NameValue in (
        "planar_face_origins",
        "rim_curve_centers",
        "seam_vertex_positions",
    ):
        RequireProof(Carriers[NameValue] == [(-Against).hex(), Along.hex()], NameValue)
    RequireProof(
        Carriers["body_bounds"] == [Point[2] for Point in Ordinary],
        "direct literal ordinary bounds observation link",
    )

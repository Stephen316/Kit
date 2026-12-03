from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckMeasures import (
    CheckMeasures,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofInt,
    ProofList,
    ProofMap,
    RequireProof,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# three finite coordinates are needed before native metric comparison can preserve their exact bits
def ReadCoords(Value: object, Label: str) -> tuple[float, ...]:
    return tuple(
        ProofFloat(ItemValue, Label) for ItemValue in ProofList(Value, 3, Label)
    )


# the native body must be solid with exact authored extents and observed finite solver metrics
def CheckBody(
    Value: object,
    Request: SpanRequest,
    Stations: tuple[float, float],
) -> tuple[dict[str, object], tuple[str, ...]]:
    BodyValue = ProofMap(
        Value,
        {
            "name",
            "solid",
            "volume_cm3",
            "area_cm2",
            "center_cm",
            "min_cm",
            "max_cm",
            "faces",
            "edges",
            "vertices",
            "surface_types",
            "material",
            "appearance",
            "mass_kg",
            "density_kg_per_cm3",
            "appearance_rgba",
        },
        "native result body",
    )
    RequireProof(
        BodyValue["name"] == Request.BodyName and BodyValue["solid"] is True,
        "native solid result",
    )
    Counts = tuple(
        ProofInt(BodyValue[NameValue], NameValue)
        for NameValue in ("faces", "edges", "vertices")
    )
    Types = tuple(
        ProofInt(ItemValue, "surface type")
        for ItemValue in ProofList(BodyValue["surface_types"], 3, "surface types")
    )
    RequireProof(
        Counts == (3, 2, 2) and sorted(Types) == [0, 0, 1], "native cylinder topology"
    )
    Center = ReadCoords(BodyValue["center_cm"], "native center of mass")
    Lower = ReadCoords(BodyValue["min_cm"], "native lower bounds")
    Upper = ReadCoords(BodyValue["max_cm"], "native upper bounds")
    CenterX, CenterY = (ItemValue / 10.0 for ItemValue in Request.CenterMm)
    Radius = Request.RadiusMm / 10.0
    Expected = (
        CenterX - Radius,
        CenterY - Radius,
        Stations[0],
        CenterX + Radius,
        CenterY + Radius,
        Stations[1],
    )
    RequireProof(
        tuple(ItemValue.hex() for ItemValue in Lower + Upper)
        == tuple(ItemValue.hex() for ItemValue in Expected),
        "exact native body bounds",
    )
    RequireProof(
        all(
            Minimum < CenterValue < Maximum
            for Minimum, CenterValue, Maximum in zip(Lower, Center, Upper, strict=True)
        ),
        "native center within bounds",
    )
    Metrics = tuple(
        ProofFloat(BodyValue[NameValue], NameValue)
        for NameValue in ("volume_cm3", "area_cm2", "mass_kg", "density_kg_per_cm3")
    )
    RequireProof(
        all(ItemValue > 0.0 for ItemValue in Metrics), "positive native body metrics"
    )
    CheckMeasures(
        Metrics, Center, (CenterX, CenterY), Stations, Radius, Request.Material.Density
    )
    return BodyValue, tuple(ItemValue.hex() for ItemValue in Metrics + Center)

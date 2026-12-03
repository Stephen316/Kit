from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckBody import (
    ReadCoords,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckMeasures import (
    CheckMeasures,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofList,
    ProofObject,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# both observed mass property channels independently satisfy the existing model based contract
def CheckDirMass(
    Observed: dict[str, object],
    Physical: object,
    Request: SpanRequest,
    Stations: tuple[float, float],
) -> None:
    (RawBody,) = ProofList(Observed["bodies"], 1, "direct result body")
    CenterX, CenterY = (Value / 10.0 for Value in Request.CenterMm)
    for Value in (RawBody, Physical):
        Measure = ProofObject(Value, "direct body measurement")
        Metrics = tuple(
            ProofFloat(Measure[NameValue], NameValue)
            for NameValue in (
                "volume_cm3",
                "area_cm2",
                "mass_kg",
                "density_kg_per_cm3",
            )
        )
        CheckMeasures(
            Metrics,
            ReadCoords(Measure["center_cm"], "direct center of mass"),
            (CenterX, CenterY),
            Stations,
            Request.RadiusMm / 10.0,
            Request.Material.Density,
        )

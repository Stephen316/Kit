from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckAssets import (
    CheckAssets,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckBody import (
    CheckBody,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckDrivers import (
    CheckDrivers,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckHistory import (
    CheckHistory,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofList,
    ProofMap,
    ProofText,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# the raw app facts are compared against known states instead of trusting reported check flags
def ReadObservation(Value: object, Request: SpanRequest) -> tuple[tuple[str, ...], str]:
    Observed = ProofMap(
        Value,
        {
            "bodies",
            "parameters",
            "timeline",
            "sketches",
            "profiles",
            "parametric",
            "user_parameter_count",
            "literal_measurement",
            "native_scene",
            "frozen_finish_inventory_comparison",
            "public_scope_checks",
        },
        "native observation",
    )
    Scene = ProofMap(
        Observed["native_scene"],
        {
            "document_display_name",
            "root_component_name",
            "parameter_created_by",
            "feature_parameter_bindings",
            "feature_name",
            "feature_body_names",
            "body_appearance_source",
            "face_appearances",
            "physical_material",
            "appearance_inheritance",
            "document_appearance_inventory",
            "document_material_inventory",
            "appearance",
        },
        "native scene",
    )
    _ = ProofText(Scene["document_display_name"], "native open document name")
    _ = ProofText(Scene["root_component_name"], "native root component name")
    Stations = CheckDrivers(Observed, Request)
    CheckHistory(Observed, Scene, Request)
    BodyValue, Metrics = CheckBody(
        ProofList(Observed["bodies"], 1, "result bodies")[0], Request, Stations
    )
    return Metrics, CheckAssets(BodyValue, Scene, Request)

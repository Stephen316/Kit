from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofInt,
    ProofList,
    ProofMap,
    RequireProof,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# a body is attributable to the named parametric feature only when timeline and backlinks agree
def CheckHistory(
    Observed: dict[str, object], Scene: dict[str, object], Request: SpanRequest
) -> None:
    RequireProof(Observed["parametric"] is True, "parametric design")
    RequireProof(
        ProofInt(Observed["user_parameter_count"], "user parameter count") == 0,
        "native user parameters",
    )
    RequireProof(
        [
            ProofInt(Value, "profile count")
            for Value in ProofList(Observed["profiles"], 1, "profile")
        ]
        == [1],
        "native selected profile",
    )
    Steps = ProofList(Observed["timeline"], 2, "native timeline")
    ExtrudeType = "adsk::fusion::ExtrudeFeature"
    Expected = (
        (Request.SketchName, "adsk::fusion::Sketch"),
        (Request.FeatureName, ExtrudeType),
    )
    for Value, (NameValue, KindValue) in zip(Steps, Expected, strict=True):
        RowValue = ProofMap(
            Value, {"name", "type", "health", "message", "suppressed"}, "timeline item"
        )
        RequireProof(
            RowValue["name"] == NameValue
            and RowValue["type"] == KindValue
            and ProofInt(RowValue["health"], "feature health") == 0
            and RowValue["message"] == ""
            and RowValue["suppressed"] is False,
            "native timeline health",
        )
    Sketch = ProofMap(
        ProofList(Observed["sketches"], 1, "native sketches")[0],
        {
            "name",
            "profiles",
            "curves",
            "dimensions",
            "constraints",
            "fully_constrained",
        },
        "span sketch",
    )
    RequireProof(
        Sketch["name"] == Request.SketchName and Sketch["fully_constrained"] is False,
        "span sketch",
    )
    Counts = tuple(
        ProofInt(Sketch[NameValue], NameValue)
        for NameValue in ("profiles", "curves", "dimensions", "constraints")
    )
    RequireProof(Counts == (1, 1, 0, 0), "span sketch topology")
    Roles = ("d1", "d2", "d3", "d4")
    Owner = {"name": Request.FeatureName, "object_type": ExtrudeType}
    RequireProof(
        Scene["parameter_created_by"] == dict.fromkeys(Roles, Owner),
        "native owner backlinks",
    )
    RequireProof(
        Scene["feature_parameter_bindings"]
        == {RoleName: RoleName for RoleName in Roles},
        "native feature drivers",
    )
    RequireProof(
        Scene["feature_name"] == Request.FeatureName
        and Scene["feature_body_names"] == [Request.BodyName],
        "native result body reciprocity",
    )

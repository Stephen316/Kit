from OperationFields import Require, Retained
from ReadOffsetOwner import ReadOffsetOwner


def Observe(raw, reopened):
    from convert import open_document

    document = open_document(raw, source_format="solidworks.sldprt", strict=True,
                             include_brep=False, include_tessellation=False)
    feature, = [f for f in document.feature_timeline if f.name == "RecipeFeature"]
    span, = [s for s in feature.provenance.spans if s.record_kind == "feature-record"
             and s.stream == "Contents/Config-0-ResolvedFeatures"]
    native, = [f for f in reopened["feature_tree"] if f["name"] == feature.name]
    Require(not native["suppressed"] and not native["error_code"] and not native["warning"],
            "unreliable typed offset operation")
    truth = native["operation"]
    typed = ReadOffsetOwner(raw, feature.name, span)
    Require(typed is not None, "complete typed offset owner unavailable")
    Require(typed == ReadOffsetOwner(raw, feature.name, span), "nondeterministic typed offset")
    Require(truth["kind"] == "extrude" and truth["from_type"] == 3
            and bool(typed["value"]) is truth["offset_reverse"]
            and typed["depth_metres"] == truth["depth1_m"]
            and typed["parameter_metres"] == truth["offset_m"], "typed offset differs from native")
    return dict(fields={
        "depth1_m@RecipeFeature": dict(value=typed["depth_metres"], unit="m", offset=typed["depth_offset"]),
        "offset_reverse@RecipeFeature": dict(value=bool(typed["value"]), unit="bool",
                                               offset=typed["offset"], owner=typed),
        "offset_m@RecipeFeature": dict(value=typed["parameter_metres"], unit="m",
                                        offset=typed["parameter_offset"])})


def Decode(row):
    from InferenceGrid.Authoring.Mirror.VerifyRetained import Offline

    return Retained(row, observer=lambda raw, reopened: Offline(Observe, raw, reopened))

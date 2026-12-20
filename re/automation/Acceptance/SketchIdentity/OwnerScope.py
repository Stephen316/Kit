def check_scope(scope, source, features):
    if not isinstance(scope, dict) or scope.get("source") != source:
        raise ValueError("owner scope lacks its direct API source")
    status = scope.get("status")
    expected = {"status", "source"}
    if status == "observed":
        expected |= {"feature_name", "feature_type"}
        name, kind = scope.get("feature_name"), scope.get("feature_type")
        if not isinstance(name, str) or not name or not isinstance(kind, str) or not kind or (features is not None and features.get(name) != kind):
            raise ValueError("owner feature is absent or contradicts the document inventory")
    elif status == "api_error":
        expected |= {"stage", "error_class", "hresult"}
        if scope.get("stage") not in {"get_sketch", "query_feature", "feature_metadata"} or not isinstance(scope.get("error_class"), str) or not scope["error_class"] or type(scope.get("hresult")) is not int:
            raise ValueError("owner API error lacks typed diagnostics")
    elif status not in {"missing_sketch", "feature_interface_unavailable", "feature_metadata_unavailable", "unsupported_entity"}:
        raise ValueError("owner scope status is unknown")
    if set(scope) != expected or (status == "unsupported_entity") != (source == "unsupported"):
        raise ValueError("owner scope contains fabricated fields")


def check_owners(identity, returned=()):
    version = identity["schema"]
    if version in {"kit-sketch-identity/1", "kit-sketch-identity/2"}:
        for sketch in identity["sketches"]:
            for relation in sketch["relations"]:
                if "current_observation" in relation or "definition_observation" in relation:
                    raise ValueError("legacy inventory cannot claim ordered observations")
    if version == "kit-sketch-identity/1":
        def reject(value):
            if isinstance(value, dict):
                if "owner_scope" in value or "document_scope" in value:
                    raise ValueError("legacy inventory cannot claim owner scope")
                for child in value.values():
                    reject(child)
            elif isinstance(value, list):
                for child in value:
                    reject(child)
        reject(identity)
        reject(list(returned))
        return
    if version not in {"kit-sketch-identity/2", "kit-sketch-identity/3"} or identity.get("document_scope") != "containing_result.source_sha256":
        raise ValueError("owner inventory document scope missing")
    features = {}
    for feature in identity["features"]:
        name, kind = feature["name"], feature["type"]
        if not isinstance(name, str) or not name or name in features or not isinstance(kind, str) or not kind:
            raise ValueError("owner feature inventory ambiguous")
        features[name] = kind

    def entity(value, roster=None, feature_roster=features):
        domain = value["domain"]
        if domain not in {"point", "segment", "external_or_unsupported"}:
            raise ValueError("unknown scoped entity domain")
        source = "unsupported" if domain == "external_or_unsupported" else "ISketch" + ("Point" if domain == "point" else "Segment") + ".GetSketch/QueryInterface:IFeature"
        scope = value["owner_scope"]
        check_scope(scope, source, feature_roster)
        if roster is not None and (scope["status"] != "observed" or scope["feature_name"] != roster):
            raise ValueError("roster membership lacks directly observed owner")
        if domain != "external_or_unsupported":
            pair = value["id"]
            if not isinstance(pair, list) or len(pair) != 2 or any(type(item) is not int for item in pair):
                raise ValueError("scoped native ID is not a typed pair")
            if domain == "segment" and type(value["type"]) is not int:
                raise ValueError("scoped segment type missing")

    def profile(value, roster=None):
        kind = value["kind"]
        if kind in {"contour", "region"}:
            scope = value["owner_scope"]
            check_scope(scope, "ISketch" + kind.title() + ".Sketch/QueryInterface:IFeature", features)
            if roster is not None and (scope["status"] != "observed" or scope["feature_name"] != roster):
                raise ValueError("profile lacks directly observed roster owner")
            for segment in value.get("segments", []):
                entity(segment, roster)

    for sketch in identity["sketches"]:
        name = sketch["owner"]
        check_scope(sketch["owner_scope"], "ISketch/QueryInterface:IFeature", features)
        scope = sketch["owner_scope"]
        if scope["status"] != "observed" or scope["feature_name"] != name:
            raise ValueError("sketch traversal and direct owner disagree")
        for point in sketch["points"]:
            entity(point, name)
        for segment in sketch["segments"]:
            entity(segment["entity"], name)
            if segment["endpoint_status"] == "observed":
                entity(segment["start"], name)
                entity(segment["end"], name)
        for relation in sketch["relations"]:
            if version == "kit-sketch-identity/3":
                for key, stage in (("current_observation", "GetEntities"), ("definition_observation", "GetDefinitionEntities2")):
                    observation = relation[key]
                    status = observation.get("status")
                    fields = {"status", "stage", "items"}
                    if status == "api_error":
                        fields |= {"error_class", "hresult"}
                        if not isinstance(observation.get("error_class"), str) or not observation["error_class"] or type(observation.get("hresult")) is not int:
                            raise ValueError("operand call error lacks diagnostics")
                    if (status not in {"observed", "null_result", "unexpected_result", "api_error"}
                        or set(observation) != fields or observation.get("stage") not in ({stage, stage + ".enumerate"} if status == "api_error" else {stage})
                        or not isinstance(observation.get("items"), list) or (status != "observed" and observation["items"])):
                        raise ValueError("invalid operand observation")
                    for operand in observation["items"]:
                        if operand.get("domain") == "observation_gap":
                            if (set(operand) != {"domain", "stage", "error_class", "hresult"} or operand["stage"] != stage + ".entity"
                                or not isinstance(operand["error_class"], str) or not operand["error_class"] or type(operand["hresult"]) is not int):
                                raise ValueError("invalid ordered entity gap")
                        else:
                            entity(operand)
                if relation["operands"] != relation["current_observation"]["items"]:
                    raise ValueError("current operand compatibility view differs")
            else:
                for operand in relation["operands"]:
                    entity(operand)
        for value in [*sketch["contours"], *sketch["regions"]]:
            profile(value, name)
    for feature in identity["features"]:
        selected = feature.get("selected_profile")
        if selected is not None:
            for value in selected["selections"]:
                profile(value)
    for row in returned:
        for key in ("returned_entity", "returned_start", "returned_end"):
            entity(row[key], feature_roster=None)

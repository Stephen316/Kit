from collections import Counter
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SketchIdentity"))
from Verify import check_inventory, entity_key
from OwnerScope import check_owners


def canonical(value):
    if isinstance(value, dict):
        return {key: canonical(item) for key, item in sorted(value.items()) if key not in {"token", "process_id"}}
    if isinstance(value, list):
        return [canonical(item) for item in value]
    return value


def native_graph(identity):
    check_inventory(identity)
    check_owners(identity)
    sketches = {}
    counts = Counter(sketches=len(identity["sketches"]), features=len(identity["features"]))
    for sketch in identity["sketches"]:
        points = {entity_key(point) for point in sketch["points"]}
        segments = {entity_key(row["entity"]) for row in sketch["segments"]}
        roster = [*sketch["points"], *(row["entity"] for row in sketch["segments"])]
        def operands_for(items, prefix):
            operands = []
            for operand in items:
                if operand["domain"] in {"point", "segment"}:
                    key = entity_key(operand)
                    candidates = [item for item in roster if item["domain"] == operand["domain"] and item["id"] == operand["id"]]
                    scope = operand.get("owner_scope", {})
                    sketch_scope = sketch.get("owner_scope", {})
                    same_scope = (identity["schema"] in {"kit-sketch-identity/2", "kit-sketch-identity/3"}
                                  and operand.get("owner_association") != "synthesized_origin"
                                  and scope.get("status") == "observed" and sketch_scope.get("status") == "observed"
                                  and scope.get("feature_name") == sketch_scope.get("feature_name")
                                  and scope.get("feature_type") == sketch_scope.get("feature_type"))
                    if len(candidates) == 1 and same_scope and entity_key(candidates[0]) == key:
                        operands.append(("same_scope_id_candidate", *key))
                        counts[prefix + "local_id_pair_candidates"] += 1
                    else:
                        reason = ("ambiguous_id" if len(candidates) > 1 else "outside_local_roster" if not candidates else "owner_unavailable_or_different")
                        operands.append((reason, *key, json.dumps(canonical(scope), sort_keys=True), operand.get("owner_association", "")))
                        counts[prefix + "unresolved_relation_operands"] += 1
                        counts[prefix + reason + "_relation_operands"] += 1
                else:
                    operands.append((operand["domain"], operand.get("stage", ""), operand.get("error_class", ""), operand.get("hresult", 0)))
                    counts[prefix + "unresolved_relation_operands"] += 1
            return operands
        relations = []
        for relation in sketch["relations"]:
            operands = operands_for(relation["operands"], "")
            definition = relation.get("definition_observation") if identity["schema"] == "kit-sketch-identity/3" else None
            if identity["schema"] == "kit-sketch-identity/3":
                for name in ("current", "definition"):
                    counts[name + "_observation_" + relation[name + "_observation"]["status"]] += 1
            definition_view = {"status": "not_recorded"} if definition is None else {
                "status": definition["status"], "stage": definition["stage"],
                "operands": operands_for(definition["items"], "definition_")}
            if definition is not None and definition["status"] == "api_error":
                definition_view.update(error_class=definition["error_class"], hresult=definition["hresult"])
            parameter = relation["parameter"]
            counts["display_parameter_joins"] += parameter["status"] == "observed"
            relations.append({"type": relation["type"], "entity_types": relation["entity_types"],
                              "operands": operands, "current_observation": canonical({key: value for key, value in (relation["current_observation"] if identity["schema"] == "kit-sketch-identity/3" else {"status": "not_recorded"}).items() if key != "items"}),
                              "definition_observation": definition_view, "parameter": canonical(parameter)})
        contours = [sorted(entity_key(entity) for entity in contour["segments"]) for contour in sketch["contours"]]
        sketches[sketch["owner"]] = {
            "points": sorted(points),
            "segments": sorted((entity_key(row["entity"]), entity_key(row["start"]), entity_key(row["end"]))
                               for row in sketch["segments"] if row["endpoint_status"] == "observed"),
            "unsupported_segments": sorted((canonical(row) for row in sketch["segments"] if row["endpoint_status"] != "observed"), key=lambda row: json.dumps(row, sort_keys=True)),
            "relations": sorted(relations, key=lambda row: json.dumps(row, sort_keys=True)),
            "contours": sorted(contours),
            "regions": sorted((canonical(region) for region in sketch["regions"]), key=lambda row: json.dumps(row, sort_keys=True)),
        }
        for name in ("points", "segments", "relations", "contours", "regions"):
            counts[name] += len(sketch[name])
        counts["line_endpoints"] += sum(row["endpoint_status"] == "observed" for row in sketch["segments"]) * 2
        counts["contour_memberships"] += sum(len(row["segments"]) for row in sketch["contours"])
        counts["region_edges_without_entity_ids"] += sum(len(row["edges"]) for row in sketch["regions"])
    features = {feature["name"]: canonical(feature) for feature in identity["features"]}
    if len(features) != len(identity["features"]):
        raise ValueError("feature owner names repeated")
    counts["explicit_profile_selections"] = sum(len(feature["selected_profile"]["selections"]) for feature in identity["features"] if feature["selected_profile"] is not None)
    counts["features_without_explicit_selection"] = sum(feature["selected_profile"] is not None and feature["selected_profile"]["status"] == "no_explicit_contour_selection" for feature in identity["features"])
    return {"sketches": sketches, "features": features}, dict(sorted(counts.items()))

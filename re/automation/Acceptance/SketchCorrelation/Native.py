from collections import Counter
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SketchIdentity"))
from Verify import check_inventory, entity_key


def canonical(value):
    if isinstance(value, dict):
        return {key: canonical(item) for key, item in sorted(value.items()) if key not in {"token", "process_id"}}
    if isinstance(value, list):
        return [canonical(item) for item in value]
    return value


def native_graph(identity):
    check_inventory(identity)
    sketches = {}
    counts = Counter(sketches=len(identity["sketches"]), features=len(identity["features"]))
    for sketch in identity["sketches"]:
        points = {entity_key(point) for point in sketch["points"]}
        segments = {entity_key(row["entity"]) for row in sketch["segments"]}
        relations = []
        for relation in sketch["relations"]:
            operands = []
            for operand in relation["operands"]:
                if operand["domain"] in {"point", "segment"}:
                    key = entity_key(operand)
                    if key not in (points if key[0] == "point" else segments):
                        operands.append(("outside_local_roster", *key))
                        counts["unresolved_relation_operands"] += 1
                        counts["out_of_roster_relation_operands"] += 1
                    else:
                        operands.append(key)
                        counts["local_id_pair_candidates"] += 1
                else:
                    operands.append(("external_or_unsupported",))
                    counts["unresolved_relation_operands"] += 1
            parameter = relation["parameter"]
            counts["display_parameter_joins"] += parameter["status"] == "observed"
            relations.append({"type": relation["type"], "entity_types": relation["entity_types"],
                              "operands": operands, "parameter": canonical(parameter)})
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

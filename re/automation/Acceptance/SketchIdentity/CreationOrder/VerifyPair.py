from collections import Counter
from hashlib import sha256
from math import isclose, isfinite
from pathlib import Path

from Acceptance.SketchIdentity.CreationOrder.Contract import check_request, planned_sequence


def near(actual, expected):
    if type(actual) not in (int, float) or not isfinite(actual) or not isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-6):
        raise ValueError("creation-order measurement differs from intended geometry")


def verify_pair(output, request, results):
    check_request(request)
    if not isinstance(results, list) or len(results) != 2:
        raise ValueError("creation-order requires exactly two independent outputs")
    samples = []
    for index, result in enumerate(results):
        name = "CreationOrder" + ("A" if index == 0 else "B") + ".SLDPRT"
        path = output / name
        if result["sample"] != ("A" if index == 0 else "B") or result["file"] != name or path.is_symlink() or path.resolve(strict=True).parent != output.resolve(strict=True):
            raise ValueError("creation-order output roster or containment differs")
        if sha256(path.read_bytes()).hexdigest() != result["source_sha256"]:
            raise ValueError("creation-order saved output changed")
        if result["planned_sequence"] != planned_sequence(index == 1, index == 1 and request["reverse_second"]):
            raise ValueError("creation-order planned calls differ")
        returned = result["author_returned_identity"]
        if [row["logical_edge"] for row in returned] != [row["logical_edge"] for row in result["planned_sequence"]]:
            raise ValueError("creation-order API return roster differs")
        for row in returned:
            for key, domain in (("returned_entity", "segment"), ("returned_start", "point"), ("returned_end", "point")):
                entity = row[key]
                if entity["domain"] != domain or not isinstance(entity["id"], list) or len(entity["id"]) != 2 or any(type(value) is not int for value in entity["id"]):
                    raise ValueError("creation-order API return lacks typed native identity")
        identity = result["identity"]
        features = {}
        for feature in identity["features"]:
            if feature["name"] in features:
                raise ValueError("creation-order feature identity is ambiguous")
            features[feature["name"]] = feature
        authored = [row for row in identity["sketches"] if row["owner"] == "RectangleSketch"
                    and features.get(row["owner"], {}).get("type") == "ProfileFeature"]
        origins = [row for row in identity["sketches"]
                   if features.get(row["owner"], {}).get("type") == "OriginProfileFeature"]
        if len(authored) != 1 or len(authored[0]["segments"]) != 4 or len(origins) != 1 or len(identity["sketches"]) != 2:
            raise ValueError("creation-order reopened native owner identities differ")
        origin = origins[0]
        if len(origin["points"]) != 1 or origin["segments"] or origin["contours"] or origin["relations"] or origin["regions"]:
            raise ValueError("creation-order built-in origin inventory differs")
        measured = result["measurements"]
        if measured["body_count"] != 1 or measured["equations"] != [] or len(measured["sketches"]) != 1:
            raise ValueError("creation-order unexpected body or sketch inventory")
        near(measured["volume_mm3"], 11316)
        if len(measured["center_of_mass_mm"]) != 3:
            raise ValueError("creation-order center of mass missing")
        for actual, expected in zip(measured["center_of_mass_mm"], [33.5, 28.5, 6], strict=True):
            near(actual, expected)
        sketch = measured["sketches"][0]
        if sketch["name"] != "RectangleSketch" or sketch["fully_defined"] is not True or sketch["constraint_status"] != 3 or len(sketch["entities"]) != 4:
            raise ValueError("creation-order sketch differs from constrained line loop")
        if any(row["type"] != 0 or row["construction"] is not False for row in sketch["entities"]):
            raise ValueError("creation-order contains unsupported entities")
        near(sketch["section_area_mm2"], 943)
        if Counter(row["type"] for row in sketch["relations"]) != Counter({1: 2, 4: 2, 5: 2, 9: 4, 17: 1}):
            raise ValueError("creation-order authored relation inventory differs")
        dimensions = {}
        for feature in measured["feature_tree"]:
            if feature["error_code"] != 0 or feature["warning"] or feature["suppressed"]:
                raise ValueError("creation-order feature warning or error")
            for dimension in feature["dimensions"]:
                key = feature["name"], dimension["name"]
                if key in dimensions or dimension["driven_state"] != 2:
                    raise ValueError("creation-order duplicate or nondriving dimension")
                dimensions[key] = dimension["system_value"]
        expected = {("RectangleSketch", "width_mm"): .041, ("RectangleSketch", "height_mm"): .023, ("BlindBoss", "depth_mm"): .012}
        if dimensions.keys() != expected.keys():
            raise ValueError("creation-order authored dimension roster differs")
        for key in expected:
            near(dimensions[key], expected[key])
        samples.append({"path": str(path), "sha256": result["source_sha256"], "role": "authoring-control", "recipe": "P03CreationOrder"})
    if samples[0]["sha256"] == samples[1]["sha256"]:
        raise ValueError("creation-order outputs unexpectedly identical")
    return samples

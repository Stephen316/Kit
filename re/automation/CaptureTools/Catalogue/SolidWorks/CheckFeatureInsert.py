# SPDX-License-Identifier: MIT

from math import isclose, isfinite


def CheckProjectedParents(operation, observed):
    def owner(name, kind):
        rows = [f for f in observed["feature_tree"] if f["name"] == name]
        if len(rows) != 1 or rows[0]["type"] != kind or rows[0]["suppressed"] is not False:
            raise ValueError(f"projection owner missing, ambiguous or inactive: {name}")
        return rows[0]

    def parents(row, expected):
        actual = row.get("parents")
        if not isinstance(actual, list) or len(actual) != len(expected) or set(actual) != expected:
            raise ValueError(f"projection parents differ for {row['name']}")

    # The measured block controls expose the sketch support in both parent inventories.
    source, = [s["name"] for s in operation["selections"] if s["kind"] == "feature"]
    sketches = {}
    for step in operation["setup"]:
        name = step["name"]
        if step["kind"] == "plane":
            parents(owner(name, "RefPlane"), {step["from"]})
        elif step["kind"] in ("polyline_sketch", "rectangle_sketch"):
            sketches[name] = step["plane"]
            parents(owner(name, "ProfileFeature"), {step["plane"]})
    if source not in sketches:
        raise ValueError("projection source is not an authored sketch")
    owner("SeedFeature", "Extrusion")
    expected = {source, sketches[source], "SeedFeature"}
    parents(owner("RecipeFeature", operation["type"]), expected)
    parents(observed["inserted_feature"], expected)


def CheckFeatureInsert(case, observed):
    operation = case["options"]["program"]["operation"]
    feature = observed["inserted_feature"]
    if (feature["name"], feature["type"], feature["error_code"], feature["warning"], feature["suppressed"]) != (
        "RecipeFeature", operation["type"], 0, False, False,
    ):
        raise ValueError("SOLIDWORKS inserted feature failed its identity or rebuild check")
    if (operation["owner"], operation["member"]) == ("IModelDoc2", "InsertProjectedSketch2"):
        if case["options"]["program"]["seed"]["kind"] != "block":
            raise ValueError("unsupported projected sketch seed")
        CheckProjectedParents(operation, observed)
    definitions = feature["definition"]
    if definitions.keys() != operation["readback"].keys():
        raise ValueError("SOLIDWORKS inserted definition readback roster differs")
    for name, argument in operation["readback"].items():
        expected = operation["arguments"][argument] if isinstance(argument, str) else argument
        if (operation["owner"] == "IFeatureManager"
                and operation["member"] == "InsertRuledSurfaceFromEdge2"
                and name == "Type" and argument == "Type"):
            if type(expected) is not int or expected not in range(5):
                raise ValueError("SOLIDWORKS ruled surface insertion type is invalid")
            expected += 1
        actual = definitions[name]
        equal = actual == expected and type(actual) is type(expected)
        if type(expected) is float:
            equal = type(actual) in (float, int) and isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-10)
        if not equal:
            raise ValueError(f"SOLIDWORKS inserted definition differs at {name}: {actual!r} != {expected!r}")
    surface_faces = observed["surface_face_counts"]
    solid_faces = observed["solid_face_counts"]
    solids = operation.get("solid_bodies", 1)
    volume = observed["volume_mm3"]
    valid_volume = volume is None if solids == 0 else volume is not None and isfinite(volume) and volume > 0
    if (observed["body_count"] != solids or observed["body_fault_count"] != 0 or len(solid_faces) != solids
            or len(surface_faces) != operation["surface_bodies"] or not (solid_faces or surface_faces)
            or any(count <= 0 for count in [*solid_faces, *surface_faces]) or not valid_volume):
        raise ValueError("SOLIDWORKS inserted feature has invalid body measurements")

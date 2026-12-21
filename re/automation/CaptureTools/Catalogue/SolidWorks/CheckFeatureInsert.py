# SPDX-License-Identifier: MIT

from math import isclose, isfinite


def CheckProjectionOperands(operation, evidence):
    source, = [s["name"] for s in operation["selections"] if s["kind"] == "feature"]
    normal, = [s["normal"] for s in operation["selections"] if s["kind"] == "face"]
    expected = dict(source=source, sketch_self=1, sketch_match=1, face_count=1, face_owner="SeedFeature",
                    face_self=1, face_match=1, face_opposite=0, persistent_match=1,
                    persistent_opposite=0, resolve_status=0, resolved_match=1)
    if not isinstance(evidence, dict) or evidence.keys() != expected.keys() | {"face_normal"}:
        raise ValueError("projected sketch and face evidence missing or malformed")
    for key, value in expected.items():
        if type(evidence[key]) is not type(value) or evidence[key] != value:
            raise ValueError(f"projected operand differs at {key}")
    actual = evidence["face_normal"]
    if (not isinstance(actual, list) or len(actual) != 3 or len(normal) != 3
            or any(type(v) not in (int, float) or not isfinite(v) or abs(v - n) >= 1e-8
                   for v, n in zip(actual, normal))):
        raise ValueError("projected face normal differs")


def CheckProjectionLifecycle(operation, observed, *, required):
    readings = [observed["baseline"], observed["fresh_reopen"]["measurements"],
                observed["unchanged_rebuild"], *observed["reopened_files"].values()]
    if not required and not any("projection_operands" in row for row in readings):
        return
    for row in readings:
        CheckProjectionOperands(operation, row.get("projection_operands"))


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
        if "projection_operands" in observed:
            CheckProjectionOperands(operation, observed["projection_operands"])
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

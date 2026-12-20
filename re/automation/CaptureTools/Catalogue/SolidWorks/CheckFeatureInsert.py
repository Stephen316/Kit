# SPDX-License-Identifier: MIT

from math import isclose, isfinite


def CheckFeatureInsert(case, observed):
    operation = case["options"]["program"]["operation"]
    feature = observed["inserted_feature"]
    if (feature["name"], feature["type"], feature["error_code"], feature["warning"], feature["suppressed"]) != (
        "RecipeFeature", operation["type"], 0, False, False,
    ):
        raise ValueError("SOLIDWORKS inserted feature failed its identity or rebuild check")
    definitions = feature["definition"]
    if definitions.keys() != operation["readback"].keys():
        raise ValueError("SOLIDWORKS inserted definition readback roster differs")
    for name, argument in operation["readback"].items():
        expected = operation["arguments"][argument]
        actual = definitions[name]
        equal = actual == expected and type(actual) is type(expected)
        if type(expected) is float:
            equal = type(actual) in (float, int) and isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-10)
        if not equal:
            raise ValueError(f"SOLIDWORKS inserted definition differs at {name}: {actual!r} != {expected!r}")
    surface_faces = observed["surface_face_counts"]
    solid_faces = observed["solid_face_counts"]
    if (observed["body_count"] != 1 or observed["body_fault_count"] != 0 or len(solid_faces) != 1 or solid_faces[0] <= 0
            or not isfinite(observed["volume_mm3"]) or observed["volume_mm3"] <= 0
            or len(surface_faces) != operation["surface_bodies"] or any(count <= 0 for count in surface_faces)):
        raise ValueError("SOLIDWORKS inserted feature has invalid body measurements")

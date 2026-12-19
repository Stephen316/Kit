# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isfinite

from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckSupportPlane(normal, origin, expected_normal, expected_origin):
    if not (Vector(normal, expected_normal) or Vector(normal, [-x for x in expected_normal])):
        raise ValueError(f"sketch support plane normal differs: {normal!r}")
    if (not isinstance(origin, list) or len(origin) != 3
            or any(type(x) not in (int, float) or not isfinite(x) for x in origin)
            or not Near(sum((a-b)*n for a,b,n in zip(origin, expected_origin, expected_normal)), 0)):
        raise ValueError(f"sketch support plane offset differs: origin {origin!r} mm")


def CheckFaceSupport(owner, sketch):
    if owner["type"] != "ProfileFeature" or "SeedFeature" not in owner["parents"]:
        raise ValueError("face sketch support parent differs")
    support = sketch["support"]
    if support["owner_equality"] != 1:
        raise ValueError("face sketch support is not owned by the seed feature")
    if not Vector(support["normal"], [0, 0, 1]) or not Near(support["area_mm2"], 800):
        raise ValueError("face sketch support face normal or area differs")
    plane = support["plane_params_m"]
    if (not isinstance(plane, list) or len(plane) != 6
            or any(type(x) not in (int, float) or not isfinite(x) for x in plane)):
        raise ValueError("face sketch support plane parameters are invalid")
    CheckSupportPlane(plane[:3], [x*1000 for x in plane[3:]], [0, 0, 1], [0, 0, 10])


def CheckStandaloneSupport(owner, features, sketch, spatial):
    if sketch.get("is_3d", False) is not spatial:
        raise ValueError("standalone sketch dimensionality differs")
    if spatial:
        if (owner["type"] != "3DProfileFeature" or sketch.get("support_type") != 0
                or sketch.get("support_name") is not None or sketch.get("model_to_sketch_transform") is not None):
            raise ValueError("spatial sketch unexpectedly has a planar support")
        return
    parents = [feature["name"] for feature in features
               if feature["name"] in owner["parents"] and feature["type"] == "RefPlane"]
    if (owner["type"] != "ProfileFeature" or sketch.get("support_type") != 4 or len(parents) != 1
            or sketch.get("support_name") not in (None, parents[0])):
        raise ValueError(f"standalone sketch datum-plane ownership differs: {parents!r}")
    frame = sketch.get("model_to_sketch_transform")
    if (not isinstance(frame, list) or len(frame) != 16
            or any(type(x) not in (int, float) or not isfinite(x) for x in frame)
            or not Near(frame[12], 1)):
        raise ValueError("standalone sketch frame is invalid")
    CheckSupportPlane(frame[2:9:3], [0, 0, frame[11]*1000], [0, 0, 1], [0, 0, 0])

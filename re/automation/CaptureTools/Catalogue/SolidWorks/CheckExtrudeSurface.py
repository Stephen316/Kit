# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckExtrudeSurface(case, observed):
    expected=ExpectedRecipe(case); body=observed["surface"]
    if (observed["body_count"]!=0 or observed["surface_body_count"]!=1 or body["face_count"]!=1 or body["edge_count"]!=4
            or not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or not Near(body["area_mm2"],expected["surface_area_mm2"])
            or body["face_owner_equality"]!=1):
        raise ValueError("surface extrusion topology or area differs")
    normal=body["normal"]; plane=body["plane_params_m"]
    if (not (Vector(normal,[0,1,0]) or Vector(normal,[0,-1,0])) or not isinstance(plane,list) or len(plane)!=6
            or not (Vector(plane[:3],[0,1,0]) or Vector(plane[:3],[0,-1,0])) or not Near(plane[4],0)):
        raise ValueError("extruded surface is not on XZ")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SurfaceProfile","ExtrudedSurfaceFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("surface extrusion feature tree differs")
    owner=next(item for item in features if item["name"]=="ExtrudedSurfaceFeature")
    if owner["type"]!="ExtruRefSurface" or "SurfaceProfile" not in owner["parents"]:
        raise ValueError("surface extrusion profile parent differs")
    profile=body["profile"]; lines=profile["entities"]
    if (profile["fully_defined"] is not True or type(profile["frame_flip"]) is not bool or len(lines)!=1 or lines[0]["kind"]!="line" or lines[0]["construction"] is not False
            or not ((Vector(lines[0]["start_mm"],[0,0,0]) and Vector(lines[0]["end_mm"],[40,0,0])) or
                    (Vector(lines[0]["end_mm"],[0,0,0]) and Vector(lines[0]["start_mm"],[40,0,0])))):
        raise ValueError("surface extrusion open profile differs")
    for first,last in [([0,0,0],[40,0,0]),([40,0,0],[40,0,10]),([40,0,10],[0,0,10]),([0,0,10],[0,0,0])]:
        matches=[edge for edge in body["edges"] if edge["coedge_count"]==1 and len(edge["endpoints_mm"])==2 and
                 ((Vector(edge["endpoints_mm"][0],first) and Vector(edge["endpoints_mm"][1],last)) or
                  (Vector(edge["endpoints_mm"][1],first) and Vector(edge["endpoints_mm"][0],last)))]
        if len(matches)!=1: raise ValueError("surface extrusion boundary differs")
    native=observed["surface_extrusion"]
    if (not Near(native["depth_m"],.010) or native["end_condition"]!=0 or native["reverse"] is not profile["frame_flip"]
            or any(native[name] is not False for name in ("both_directions","draft1","draft2","cap1","cap2"))):
        raise ValueError("surface extrusion depth, direction, caps or draft differs")
    if observed["units_code"]!=5: raise ValueError("surface extrusion display units differ")

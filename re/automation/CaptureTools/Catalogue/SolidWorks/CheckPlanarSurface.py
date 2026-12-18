# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckPlanarSurface(case, observed):
    expected=ExpectedRecipe(case); width=case["parameters"]["width_mm"]; body=observed["surface"]
    if (observed["body_count"]!=0 or observed["surface_body_count"]!=1 or body["face_count"]!=1 or body["edge_count"]!=4
            or not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or not Near(body["area_mm2"],expected["surface_area_mm2"])
            or body["face_owner_equality"]!=1):
        raise ValueError("planar surface topology or area differs")
    normal=body["normal"]; plane=body["plane_params_m"]
    if (not (Vector(normal,[0,0,1]) or Vector(normal,[0,0,-1])) or not isinstance(plane,list) or len(plane)!=6
            or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5],0)):
        raise ValueError("planar surface is not on XY")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SurfaceProfile","PlanarSurfaceFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("planar surface feature tree differs")
    owner=next(item for item in features if item["name"]=="PlanarSurfaceFeature")
    if owner["type"]!="PlanarSurface" or "SurfaceProfile" not in owner["parents"]:
        raise ValueError("planar surface profile parent differs")
    profile=body["profile"]; lines=profile["entities"]
    if (profile["fully_defined"] is not True or not Near(profile["width_mm"],width) or profile["width_driven_state"]!=2 or len(lines)!=4):
        raise ValueError("planar surface width driver or profile differs")
    expected_edges=[([0,0,0],[width,0,0]),([width,0,0],[width,20,0]),([width,20,0],[0,20,0]),([0,20,0],[0,0,0])]
    for first,last in expected_edges:
        profiles=[line for line in lines if line["kind"]=="line" and line["construction"] is False and
                  ((Vector(line["start_mm"],first) and Vector(line["end_mm"],last)) or
                   (Vector(line["end_mm"],first) and Vector(line["start_mm"],last)))]
        boundaries=[edge for edge in body["edges"] if edge["coedge_count"]==1 and len(edge["endpoints_mm"])==2 and
                    ((Vector(edge["endpoints_mm"][0],first) and Vector(edge["endpoints_mm"][1],last)) or
                     (Vector(edge["endpoints_mm"][1],first) and Vector(edge["endpoints_mm"][0],last)))]
        if len(profiles)!=1 or len(boundaries)!=1: raise ValueError("planar surface boundary differs")
    boundaries=observed["planar_boundaries"]
    if len(boundaries)!=1 or not (boundaries[0]["profile_equality"]==1 or boundaries[0]["sketch_equality"]==1):
        raise ValueError("planar surface native profile selection differs")
    if observed["units_code"]!=5: raise ValueError("planar surface display units differ")

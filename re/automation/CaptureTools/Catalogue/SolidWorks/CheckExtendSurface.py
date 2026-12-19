# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckExtendSurface(case, observed):
    expected=ExpectedRecipe(case); distance=case["parameters"]["distance_mm"]; body=observed["sheet_body"]
    if (observed["body_count"]!=0 or observed["surface_body_count"]!=1 or body["face_count"]!=1 or body["edge_count"]!=4
            or not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or not Near(body["area_mm2"],expected["surface_area_mm2"]) or body["face_owner"] not in ("ExtendSurfaceFeature","SeedSurface")):
        raise ValueError("extended surface topology or area differs")
    plane=body["plane_params_m"]
    if (not (Vector(body["normal"],[0,0,1]) or Vector(body["normal"],[0,0,-1])) or not isinstance(plane,list) or len(plane)!=6
            or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5],0)):
        raise ValueError("extended surface is not on XY")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedSurface","ExtendSurfaceFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("surface extension feature tree differs")
    seed=next(item for item in features if item["name"]=="SeedSurface"); owner=next(item for item in features if item["name"]=="ExtendSurfaceFeature")
    if (seed["type"]!="PlanarSurface" or "SeedProfile" not in seed["parents"] or
            owner["type"]!="ExtendRefSurface" or "SeedSurface" not in owner["parents"]):
        raise ValueError("surface extension feature or seed parent differs")
    profile=observed["seed_profile"]; lines=profile["entities"]
    if profile["fully_defined"] is not True or len(lines)!=4: raise ValueError("surface extension seed profile differs")
    for first,last in [([0,0,0],[40,0,0]),([40,0,0],[40,20,0]),([40,20,0],[0,20,0]),([0,20,0],[0,0,0])]:
        matches=[line for line in lines if line["kind"]=="line" and line["construction"] is False and
                 ((Vector(line["start_mm"],first) and Vector(line["end_mm"],last)) or
                  (Vector(line["end_mm"],first) and Vector(line["start_mm"],last)))]
        if len(matches)!=1: raise ValueError("surface extension seed sketch differs")
    width=40+distance
    for first,last in [([0,0,0],[width,0,0]),([width,0,0],[width,20,0]),([width,20,0],[0,20,0]),([0,20,0],[0,0,0])]:
        matches=[edge for edge in body["edges"] if edge["coedge_count"]==1 and len(edge["endpoints_mm"])==2 and
                 ((Vector(edge["endpoints_mm"][0],first) and Vector(edge["endpoints_mm"][1],last)) or
                  (Vector(edge["endpoints_mm"][1],first) and Vector(edge["endpoints_mm"][0],last)))]
        if len(matches)!=1: raise ValueError("surface extension result boundary differs")
    native=observed["extend_surface"]; items=native["items"]
    if not Near(native["distance_m"]*1000,distance) or native["type"]!=1 or native["end_condition"]!=0 or len(items)!=1:
        raise ValueError("surface extension mode, distance or source count differs")
    item=items[0]; ends=item["endpoints_mm"]
    if (item["seed_owner_equality"]!=1 or not Vector(item["seed_bounds_mm"],[0,0,0,40,20,0]) or not Near(item["seed_area_mm2"],800)
            or len(ends)!=2 or not ((Vector(ends[0],[40,0,0]) and Vector(ends[1],[40,20,0])) or (Vector(ends[1],[40,0,0]) and Vector(ends[0],[40,20,0])))):
        raise ValueError("surface extension source edge differs")
    if observed["units_code"]!=5: raise ValueError("surface extension display units differ")

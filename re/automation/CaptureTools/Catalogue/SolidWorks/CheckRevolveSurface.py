# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckRevolveSurface(case, observed):
    expected=ExpectedRecipe(case); body=observed["surface"]
    if (observed["body_count"]!=0 or observed["surface_body_count"]!=1 or body["face_count"]!=1
            or not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or not Near(body["area_mm2"],expected["surface_area_mm2"])
            or body["face_owner_equality"]!=1 or not Near(body["radius_mm"],10)):
        raise ValueError("revolved surface geometry differs")
    axis=body["axis_direction"]; point=body["axis_point_mm"]
    if (not (Vector(axis,[0,0,1]) or Vector(axis,[0,0,-1])) or not isinstance(point,list) or len(point)!=3
            or not Near(point[0],0) or not Near(point[1],0)):
        raise ValueError("revolved surface axis differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SurfaceProfile","RevolvedSurfaceFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("surface revolution feature tree differs")
    owner=next(item for item in features if item["name"]=="RevolvedSurfaceFeature")
    if owner["type"]!="RevolvRefSurf" or "SurfaceProfile" not in owner["parents"]:
        raise ValueError("surface revolution profile parent differs")
    profile=body["profile"]; lines=profile["entities"]
    if profile["fully_defined"] is not True or len(lines)!=2: raise ValueError("surface revolution profile differs")
    for first,last,construction in (([10,0,0],[10,0,10],False),([0,0,0],[0,0,10],True)):
        matches=[line for line in lines if line["kind"]=="line" and line["construction"] is construction and
                 ((Vector(line["start_mm"],first) and Vector(line["end_mm"],last)) or
                  (Vector(line["end_mm"],first) and Vector(line["start_mm"],last)))]
        if len(matches)!=1: raise ValueError("surface revolution profile or axis differs")
    circles=body["circles"]
    if len(circles)!=2: raise ValueError("surface revolution boundary count differs")
    for z in (0,10):
        matches=[circle for circle in circles if circle["coedge_count"]==1 and Vector(circle["center_mm"],[0,0,z]) and Near(circle["radius_mm"],10)
                 and (Vector(circle["axis"],[0,0,1]) or Vector(circle["axis"],[0,0,-1]))]
        if len(matches)!=1: raise ValueError("surface revolution circular boundary differs")
    native=observed["surface_revolution"]
    if not Near(native["angle_rad"],2*pi) or native["type"]!=0 or native["reverse"] is not False:
        raise ValueError("surface revolution settings differ")
    if observed["units_code"]!=5: raise ValueError("surface revolution display units differ")

# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import sqrt

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckLoftPair(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]; boundary=expected["semantic"]["operation_kind"]=="boundary_pair"
    if (observed["body_count"]!=expected["body_count"] or observed["surface_body_count"]!=expected["surface_body_count"] or observed["units_code"]!=5):
        raise ValueError("loft body census or units differ")
    if method!="surface" and not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"]):
        raise ValueError("loft solid mass or bounds differ")
    geometry=observed["loft_geometry"]
    if (not Vector(geometry["bounds_mm"],sum(expected["bounds_mm"],[])) or geometry["all_planar"] is not True
            or geometry["face_count"]!={"boss":6,"cut":11,"surface":1}[method]):
        raise ValueError("loft face geometry differs")
    if method=="surface" and not Near(geometry["area_mm2"],20*sqrt(200)):
        raise ValueError("loft surface area differs")
    if method=="boss": vertices=[[x,y,z] for z,lo,hi in ((0,0,20),(10,5,15)) for x in (lo,hi) for y in (lo,hi)]
    elif method=="cut": vertices=[[x,y,z] for x in (0,40) for y in (0,20) for z in (0,10)]+[[x,y,z] for z,xs,ys in ((10,(15,25),(5,15)),(4,(18,22),(8,12))) for x in xs for y in ys]
    else: vertices=[[0,0,0],[20,0,0],[0,10,10],[20,10,10]]
    actual=geometry["vertices_mm"]
    if len(actual)!=len(vertices) or any(sum(Vector(point,target) for point in actual)!=1 for target in vertices):
        raise ValueError("loft vertices differ")
    tree=observed["feature_tree"]; names=[item["name"] for item in tree]
    if (len(names)!=len(set(names)) or not {"LoftProfileA","LoftProfileB","LoftFeature","LoftPlane"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in tree)):
        raise ValueError("loft feature tree differs")
    owner=next(item for item in tree if item["name"]=="LoftFeature")
    types={"boss":"NetBlend","cut":"NetBlendCut"} if boundary else {"boss":"Blend","cut":"BlendCut","surface":"BlendRefSurface"}
    dependencies=observed.get("boundary_profile_dependencies",owner["parents"]) if boundary else owner["parents"]
    if (owner["type"]!=types[method]
            or not {"LoftProfileA","LoftProfileB"}<=set(dependencies)):
        raise ValueError("loft profile ownership differs")
    profiles=observed["loft_profiles"]
    if len(profiles)!=2: raise ValueError("loft profile census differs")
    if method=="boss": rectangles=[(0,0,20,20,0),(5,5,15,15,10)]
    elif method=="cut": rectangles=[(15,5,25,15,10),(18,8,22,12,4)]
    else: rectangles=None
    for index,profile in enumerate(profiles):
        segments=profile["segments"]
        if profile["fully_defined"] is not True or len(segments)!=(1 if method=="surface" else 4):
            raise ValueError("loft profile constraint or segment census differs")
        if method=="surface":
            a,b=([0,0,0],[20,0,0]) if index==0 else ([0,10,10],[20,10,10]); lines=[(a,b)]
        else:
            x0,y0,x1,y1,z=rectangles[index]
            points=[[x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z]];lines=list(zip(points,points[1:]+points[:1]))
        for a,b in lines:
            matches=[item for item in segments if item["kind"]=="line" and item["construction"] is False and
                     ((Vector(item["start_mm"],a) and Vector(item["end_mm"],b)) or (Vector(item["start_mm"],b) and Vector(item["end_mm"],a)))]
            if len(matches)!=1: raise ValueError("loft profile line differs")
    if method!="surface":
        native=observed["loft_controls"]
        if boundary:
            if native.get("definition_available") is False:
                raise ValueError(f"boundary native controls unavailable: {native['definition_attempts']}")
            if (native["profile_count"]!=2 or native["source_equalities"]!=[[1,0],[0,1]] or native["second_direction_count"]!=0
                    or native["thin"] is not False or native["tangencies"]!=[0,0]):
                raise ValueError(f"boundary solid source or controls differ: {native}")
        elif (native["profile_count"]!=2 or native["source_equalities"]!=[[1,0],[0,1]] or native["guide_count"]!=0
                or native["closed"] is not False or native["thin"] is not False or native["start_tangency"]!=0 or native["end_tangency"]!=0):
            raise ValueError("loft native source or controls differ")

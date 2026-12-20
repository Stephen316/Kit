# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckGuidedPattern(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("guided pattern solid differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    required={"SeedProfile","SeedFeature","PatternSeedProfile","PatternSeedFeature","GuidedPatternFeature"}
    if method=="sketch": required.add("PatternLocations")
    if method=="table": required.add("PatternCoordinateSystem")
    if (len(names)!=len(set(names)) or not required<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("guided pattern feature tree differs")
    owner=next(item for item in features if item["name"]=="GuidedPatternFeature")
    if (owner["type"]!={"curve":"CurvePattern","sketch":"SketchPattern","table":"TablePattern"}[method]
            or "PatternSeedFeature" not in owner["parents"]):
        raise ValueError("guided pattern seed feature differs")
    native=observed["pattern"]
    if native["kind"]!=method or native["source_count"]!=1 or native["source_equalities"]!=[1] or native["geometry_pattern"] is not False:
        raise ValueError("guided pattern native source differs")
    seed=observed["pattern_seed"]; profile=seed["profile"]; center=[10,10,10] if method=="sketch" else [5,5,10]
    seed_owner=next(item for item in features if item["name"]=="PatternSeedFeature")
    if (seed_owner["type"] not in ("ICE", "Boss" if method=="curve" else "Cut") or seed["type"] not in ("ICE", "Boss" if method=="curve" else "Cut") or not Near(seed["depth_m"],.003 if method=="curve" else .005)
            or seed["end_condition"]!=0 or seed["profile_fully_defined"] is not True or len(profile)!=1 or profile[0]["kind"]!="circle"
            or profile[0]["construction"] is not False or not Vector(profile[0]["center_mm"],center) or not Near(profile[0]["radius_mm"],2)):
        raise ValueError("guided pattern seed profile or extent differs")
    if method=="curve":
        ends=native["edge_endpoints_mm"]
        if (native["edge_equality"]!=1 or len(ends)!=2 or not ((Vector(ends[0],[0,0,10]) and Vector(ends[1],[40,0,10])) or
                (Vector(ends[1],[0,0,10]) and Vector(ends[0],[40,0,10]))) or native["count"]!=3 or not Near(native["spacing_m"],.015)
                or type(native["reverse"]) is not bool or native["reverse"]!=(ends[0][0]>ends[1][0]) or native["equal_spacing"] is not False
                or native["curve_method"]!=0 or native["alignment"]!=1 or native["second_direction"] is not False or native["body_pattern"] is not False
                or native["vary_sketch"] is not False or native["skipped_count"]!=0):
            raise ValueError("curve pattern direction or controls differ")
        centers=[(5,5),(20,5),(35,5)]
    elif method=="sketch":
        support=native["support"]; plane=support["plane_params_m"]; points=native["points_mm"]
        if ("PatternLocations" not in owner["parents"] or 1 not in native["sketch_equalities"] or native["centroid"] is not True
                or native["body_pattern"] is not False or native["locations_fully_defined"] is not True or len(points)!=2
                or any(sum(Vector(point,target) for point in points)!=1 for target in ([20,10,10],[30,10,10]))
                or support["owner_equality"]!=1 or not Vector(support["normal"],[0,0,1]) or not Near(support["area_mm2"],800-4*pi)
                or not isinstance(plane,list) or len(plane)!=6 or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5]*1000,10)):
            raise ValueError("sketch pattern locations or support differ")
        centers=[(10,10),(20,10),(30,10)]
    else:
        frame=native["frame"]
        if ("PatternCoordinateSystem" not in owner["parents"] or native["coordinate_equality"]!=1 or native["centroid"] is not True
                or native["point_count"]!=len(native["points_m"]) or not Vector(native["points_m"],[.015,.005,0,.025,.010,0]) or native["skipped_count"]!=0
                or not Vector(frame["origin_mm"],[0,0,0]) or not Vector(frame["x_axis"],[1,0,0])
                or not Vector(frame["y_axis"],[0,1,0]) or not Vector(frame["normal"],[0,0,1])):
            raise ValueError("table pattern coordinate frame or points differ")
        centers=[(5,5),(15,5),(25,10)]
    cylinders=observed["cylinders"]
    if len(cylinders)!=3: raise ValueError("guided pattern cylinder count differs")
    for x,y in centers:
        matches=[c for c in cylinders if Near(c["radius_mm"],2) and Near(c["area_mm2"],12*pi if method=="curve" else 20*pi)
                 and isinstance(c["axis_point_mm"],list) and len(c["axis_point_mm"])==3 and Near(c["axis_point_mm"][0],x) and Near(c["axis_point_mm"][1],y)
                 and (Vector(c["axis"],[0,0,1]) or Vector(c["axis"],[0,0,-1]))]
        if len(matches)!=1: raise ValueError("guided pattern instance location differs")
    if observed["units_code"]!=5: raise ValueError("guided pattern display units differ")

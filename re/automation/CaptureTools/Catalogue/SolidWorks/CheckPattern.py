# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isfinite, pi

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near


def CheckPattern(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]; count=2 if method=="mirror" else int(case["parameters"]["count"])
    bounds=expected["bounds_mm"][0]+expected["bounds_mm"][1]
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,bounds,expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("pattern result geometry differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    required={"SeedProfile","SeedFeature","PatternProfile","PatternSeedFeature","RecipeFeature", "PatternPlane" if method=="mirror" else "PatternAxis"}
    if (len(names)!=len(set(names)) or not required<=set(names)
            or any(f["suppressed"] is not False or f["error_code"]!=0 or f["warning"] is not False for f in features)):
        raise ValueError("pattern feature tree differs or has diagnostics")
    feature=next(f for f in features if f["name"]=="RecipeFeature")
    if method=="mirror":
        plane=next(f for f in features if f["name"]=="PatternPlane"); native=observed["pattern"]
        if (feature["type"]!="MirrorPattern" or not {"PatternSeedFeature","PatternPlane"}<=set(feature["parents"])
                or plane["type"]!="RefPlane" or "Right Plane" not in plane["parents"] or native["kind"]!="mirror"
                or native["geometry_pattern"] is not False or native["source_count"]!=1
                or native["source_names"]!=["PatternSeedFeature"] or native["source_equalities"]!=[1]
                or native["plane_type"]!=1 or native["plane_equality"] is not True or native["face_count"]!=0):
            raise ValueError("mirror pattern source or plane differs")
    else:
        CheckPatternAxis(method, feature, features, observed["pattern"], count)
    cylinders=observed["cylinders"]
    matching=[c for c in cylinders if Near(c["radius_mm"],expected["instance_radius_mm"])]
    if len(matching)!=count:
        raise ValueError("pattern cylindrical instance count differs")
    for center in expected["instance_centers_mm"]:
        found=[]
        for cylinder in matching:
            point=cylinder["axis_point_mm"]; direction=cylinder["axis_direction"]
            if (isinstance(point,list) and len(point)==3 and isinstance(direction,list) and len(direction)==3
                    and Near(point[0],center[0]) and Near(point[1],center[1]) and Near(direction[0],0)
                    and Near(direction[1],0) and Near(abs(direction[2]),1)):
                found.append(cylinder)
        if len(found)!=1:
            raise ValueError("pattern cylindrical instance position or axis differs")
    if observed["units_code"]!=5:
        raise ValueError("pattern display units differ")


def CheckPatternAxis(method, feature, features, native, count):
    axis=next(f for f in features if f["name"]=="PatternAxis")
    if (feature["type"]!=("LPattern" if method=="linear" else "CirPattern") or
            not {"PatternSeedFeature","PatternAxis"}<=set(feature["parents"]) or axis["type"]!="RefAxis" or
            not ({"Top Plane","Front Plane"} if method=="linear" else {"Top Plane","Right Plane"})<=set(axis["parents"])):
        raise ValueError("pattern feature or axis ownership differs")
    if (native["kind"]!=method or native["count"]!=count or native["geometry_pattern"] is not False
            or native["body_pattern"] is not False or native["vary_sketch"] is not False or native["skipped_count"]!=0
            or native["source_names"]!=["PatternSeedFeature"] or native["source_equalities"]!=[1] or native["axis_equality"]!=1):
        raise ValueError("native pattern type, count, scope or source differs")
    witness=native.get("axis_witness")
    if witness is not None and not isinstance(witness,dict):
        raise ValueError("pattern axis witness is incomplete")
    points=witness.get("endpoints_m") if witness is not None else native.get("axis_endpoints_m")
    if not isinstance(points,list) or len(points)!=6 or any(type(v) not in (int,float) or not isfinite(v) for v in points):
        raise ValueError("pattern axis endpoints are incomplete")
    axis_index=0 if method=="linear" else 2
    if any(not Near(points[j]*1000,0) for j in range(6) if j%3!=axis_index) or Near(points[axis_index],points[axis_index+3]):
        raise ValueError("pattern axis differs from the written world axis")
    if method=="linear":
        if (not Near(native["spacing_m"]*1000,15) or native["second_count"]!=1 or
                type(native["reverse"]) is not bool or native["reverse"]!=(points[3]<points[0])):
            raise ValueError("linear pattern direction or spacing differs")
    elif native["equal_spacing"] is not True or native["direction2"] is not False or not Near(native["spacing_rad"],2*pi):
        raise ValueError("circular pattern spacing differs")

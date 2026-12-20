# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckSweepSources import CheckSweepSources
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckCutSweep(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("sweep cut solid differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","SweepProfile","SweepPath","CutSweepFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("sweep cut feature tree differs")
    owner=next(item for item in features if item["name"]=="CutSweepFeature")
    if owner["type"]!="SweepCut" or not {"SeedFeature","SweepProfile","SweepPath"}<=set(owner["parents"]):
        raise ValueError("sweep cut source parents differ")
    profiles=observed["sweep_profiles"]; circles=profiles["profile"]; lines=profiles["path"]
    if (profiles["profile_fully_defined"] is not True or profiles["path_fully_defined"] is not True or len(circles)!=1
            or circles[0]["kind"]!="circle" or circles[0]["construction"] is not False
            or not Vector(circles[0]["center_mm"],[0,10,10]) or not Near(circles[0]["radius_mm"],2)
            or len(lines)!=1 or lines[0]["kind"]!="line" or lines[0]["construction"] is not False
            or not ((Vector(lines[0]["start_mm"],[0,10,10]) and Vector(lines[0]["end_mm"],[40,10,10])) or
                    (Vector(lines[0]["end_mm"],[0,10,10]) and Vector(lines[0]["start_mm"],[40,10,10])))):
        raise ValueError("sweep cut profile or path differs")
    native=observed["sweep"]; support=native["path_support"]; plane=support["plane_params_m"]
    CheckSweepSources(native)
    if native["circular_profile"] is not False or native["thin"] is not False or native.get("cut_option",1)!=1:
        raise ValueError(f"sweep cut profile mode differs: {native}")
    if native["twist_type"]!=0 or not Near(native["twist_angle"],0):
        raise ValueError(f"sweep cut twist differs: {native}")
    if 1 not in native["profile_equalities"]:
        raise ValueError(f"sweep cut native profile differs: {native['profile_equalities']}")
    if len(native["path_equalities"])!=1 or 1 not in native["path_equalities"][0]:
        raise ValueError(f"sweep cut native path differs: {native['path_equalities']}")
    if (support["owner_equality"]!=1 or not Vector(support["normal"],[0,0,1]) or not Near(support["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6
            or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5]*1000,10)):
        raise ValueError(f"sweep cut native support differs: {support}")
    cylinders=observed["cut_cylinders"]
    if len(cylinders)!=1: raise ValueError("sweep cut cylinder roster differs")
    cylinder=cylinders[0]; point=cylinder["axis_point_mm"]
    if (cylinder["owner_equality"]!=1 or not Near(cylinder["radius_mm"],2) or not Near(cylinder["area_mm2"],80*pi)
            or not (Vector(cylinder["axis"],[1,0,0]) or Vector(cylinder["axis"],[-1,0,0]))
            or not isinstance(point,list) or len(point)!=3 or not Near(point[1],10) or not Near(point[2],10)):
        raise ValueError("sweep cut semicylindrical face differs")
    if observed["units_code"]!=5: raise ValueError("sweep cut display units differ")

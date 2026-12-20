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
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckBossSweep(case, observed):
    expected=ExpectedRecipe(case); diameter=case["parameters"]["diameter_mm"]; radius=diameter/2; body=observed["result_body"]
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or body["face_count"]!=3
            or not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or not Vector(body["center_of_mass_mm"],expected["center_of_mass_mm"])
            or not Near(body["volume_mm3"],expected["volume_mm3"])):
        raise ValueError("sweep solid geometry differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SweepProfile","SweepPath","SweepFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("sweep feature tree differs")
    owner=next(item for item in features if item["name"]=="SweepFeature")
    if owner["type"]!="Sweep" or not {"SweepProfile","SweepPath"}<=set(owner["parents"]):
        raise ValueError("sweep profile or path parent differs")
    profiles=observed["sweep_profiles"]; circles=profiles["profile"]; lines=profiles["path"]
    if (profiles["profile_fully_defined"] is not True or profiles["path_fully_defined"] is not True
            or not Near(profiles["diameter_mm"],diameter) or profiles["diameter_driven_state"]!=2 or len(circles)!=1
            or circles[0]["kind"]!="circle" or circles[0]["construction"] is not False
            or not Vector(circles[0]["center_mm"],[0,0,0]) or not Near(circles[0]["radius_mm"],radius)
            or len(lines)!=1 or lines[0]["kind"]!="line" or lines[0]["construction"] is not False
            or not ((Vector(lines[0]["start_mm"],[0,0,0]) and Vector(lines[0]["end_mm"],[30,0,0])) or
                    (Vector(lines[0]["end_mm"],[0,0,0]) and Vector(lines[0]["start_mm"],[30,0,0])))):
        raise ValueError("sweep profile, path or diameter driver differs")
    native=observed["sweep"]
    CheckSweepSources(native)
    if (native["circular_profile"] is not False or native["thin"] is not False or native["twist_type"]!=0
            or not Near(native["twist_angle"],0) or 1 not in native["profile_equalities"]
            or len(native["path_equalities"])!=1 or 1 not in native["path_equalities"][0]):
        raise ValueError("sweep native profile, path or mode differs")
    faces=observed["sweep_faces"]; cylinders=[face for face in faces if face["kind"]=="cylinder"]
    if len(faces)!=3 or len(cylinders)!=1: raise ValueError("sweep face roster differs")
    cylinder=cylinders[0]; axis=cylinder["axis_point_mm"]
    if (cylinder["owner_equality"]!=1 or not Near(cylinder["radius_mm"],radius) or not Near(cylinder["area_mm2"],2*pi*radius*30)
            or not (Vector(cylinder["axis"],[1,0,0]) or Vector(cylinder["axis"],[-1,0,0]))
            or not isinstance(axis,list) or len(axis)!=3 or not Near(axis[1],0) or not Near(axis[2],0)):
        raise ValueError("sweep cylindrical face differs")
    for x,normal in ((0,[-1,0,0]),(30,[1,0,0])):
        matches=[face for face in faces if face["kind"]=="plane" and face["owner_equality"]==1 and Vector(face["normal"],normal)
                 and Near(face["area_mm2"],pi*radius**2) and len(face["plane_params_m"])==6 and Near(face["plane_params_m"][3]*1000,x)]
        if len(matches)!=1: raise ValueError("sweep end face differs")
    if observed["units_code"]!=5: raise ValueError("sweep display units differ")

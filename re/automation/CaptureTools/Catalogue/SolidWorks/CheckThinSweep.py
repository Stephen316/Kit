# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckSweepSources import CheckSweepSources
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckThinSweep(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("thin sweep solid differs")
    faces=observed["solid_faces"]
    if len(faces)!=6: raise ValueError("thin sweep face roster differs")
    for normal,coordinate,area in (([-1,0,0],0,10),([1,0,0],30,10),([0,-1,0],0,30),([0,1,0],10,30),([0,0,-1],0,300),([0,0,1],1,300)):
        index=next(i for i,v in enumerate(normal) if v)
        matches=[face for face in faces if Vector(face["normal"],normal) and Near(face["area_mm2"],area)
                 and isinstance(face["plane_params_m"],list) and len(face["plane_params_m"])==6 and Near(face["plane_params_m"][index+3]*1000,coordinate)]
        if len(matches)!=1: raise ValueError("thin sweep face geometry differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SweepProfile","SweepPath","ThinSweepFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("thin sweep feature tree differs")
    owner=next(item for item in features if item["name"]=="ThinSweepFeature")
    if owner["type"]!="Sweep" or not {"SweepProfile","SweepPath"}<=set(owner["parents"]):
        raise ValueError("thin sweep profile or path parent differs")
    profiles=observed["sweep_profiles"]
    if profiles["profile_fully_defined"] is not True or profiles["path_fully_defined"] is not True:
        raise ValueError("thin sweep profiles not fully defined")
    for key,first,last in (("profile",[0,0,0],[0,10,0]),("path",[0,0,0],[30,0,0])):
        lines=profiles[key]
        if (len(lines)!=1 or lines[0]["kind"]!="line" or lines[0]["construction"] is not False or
                not ((Vector(lines[0]["start_mm"],first) and Vector(lines[0]["end_mm"],last)) or
                     (Vector(lines[0]["end_mm"],first) and Vector(lines[0]["start_mm"],last)))):
            raise ValueError("thin sweep profile or path geometry differs")
    native=observed["sweep"]
    CheckSweepSources(native)
    if (native["circular_profile"] is not False or native["thin"] is not True or native["thin_type"]!=0 or not Near(native["thickness_m"],.001)
            or native["twist_type"]!=0 or not Near(native["twist_angle"],0)
            or 1 not in native["profile_equalities"] or len(native["path_equalities"])!=1 or 1 not in native["path_equalities"][0]):
        raise ValueError("thin sweep native profile, path or mode differs")
    if observed["units_code"]!=5: raise ValueError("thin sweep display units differ")

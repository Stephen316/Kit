# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckSweepSources import CheckSweepSources
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckSurfaceSweep(case, observed):
    expected=ExpectedRecipe(case); body=observed["surface"]
    if (observed["body_count"]!=0 or observed["surface_body_count"]!=1 or body["face_count"]!=1 or body["edge_count"]!=4
            or not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or not Near(body["area_mm2"],expected["surface_area_mm2"])
            or body["face_owner_equality"]!=1):
        raise ValueError("surface sweep topology or area differs")
    plane=body["plane_params_m"]
    if (not (Vector(body["normal"],[0,0,1]) or Vector(body["normal"],[0,0,-1])) or not isinstance(plane,list) or len(plane)!=6
            or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5],0)):
        raise ValueError("swept surface is not on XY")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SweepProfile","SweepPath","SurfaceSweepFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("surface sweep feature tree differs")
    owner=next(item for item in features if item["name"]=="SurfaceSweepFeature")
    if owner["type"]!="SweepRefSurface" or not {"SweepProfile","SweepPath"}<=set(owner["parents"]):
        raise ValueError("surface sweep profile or path parent differs")
    profiles=observed["sweep_profiles"]
    if profiles["profile_fully_defined"] is not True or profiles["path_fully_defined"] is not True:
        raise ValueError("surface sweep profiles not fully defined")
    for key,first,last in (("profile",[0,0,0],[0,10,0]),("path",[0,0,0],[30,0,0])):
        lines=profiles[key]
        if (len(lines)!=1 or lines[0]["kind"]!="line" or lines[0]["construction"] is not False or
                not ((Vector(lines[0]["start_mm"],first) and Vector(lines[0]["end_mm"],last)) or
                     (Vector(lines[0]["end_mm"],first) and Vector(lines[0]["start_mm"],last)))):
            raise ValueError("surface sweep profile or path geometry differs")
    native=observed["sweep"]
    CheckSweepSources(native)
    if (native["circular_profile"] is not False or native["twist_type"]!=0 or not Near(native["twist_angle"],0)
            or 1 not in native["profile_equalities"] or len(native["path_equalities"])!=1 or 1 not in native["path_equalities"][0]):
        raise ValueError("surface sweep native profile, path or mode differs")
    for first,last in [([0,0,0],[30,0,0]),([30,0,0],[30,10,0]),([30,10,0],[0,10,0]),([0,10,0],[0,0,0])]:
        matches=[edge for edge in body["edges"] if edge["coedge_count"]==1 and len(edge["endpoints_mm"])==2 and
                 ((Vector(edge["endpoints_mm"][0],first) and Vector(edge["endpoints_mm"][1],last)) or
                  (Vector(edge["endpoints_mm"][1],first) and Vector(edge["endpoints_mm"][0],last)))]
        if len(matches)!=1: raise ValueError("surface sweep boundary differs")
    if observed["units_code"]!=5: raise ValueError("surface sweep display units differ")

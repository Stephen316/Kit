# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckSquarePatch(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]
    if observed["body_count"]!=0 or observed["surface_body_count"]!=1 or observed["units_code"]!=5:
        raise ValueError("square patch body census or units differ")
    geometry=observed["patch_geometry"]; normal=geometry["normal"]; plane=geometry["plane_params_m"]
    if (not Vector(geometry["bounds_mm"],sum(expected["bounds_mm"],[])) or geometry["face_count"]!=1 or not Near(geometry["area_mm2"],400)
            or geometry["owner_equality"]!=1 or not (Vector(normal,[0,0,1]) or Vector(normal,[0,0,-1]))
            or not isinstance(plane,list) or len(plane)!=6 or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5],0)):
        raise ValueError("square patch planar geometry differs")
    points=[[0,0,0],[20,0,0],[20,20,0],[0,20,0]]; lines=list(zip(points,points[1:]+points[:1]))
    edges=geometry["edges"]
    if len(edges)!=4: raise ValueError("square patch edge census differs")
    for a,b in lines:
        matches=[edge for edge in edges if edge["coedge_count"]==1 and len(edge["endpoints_mm"])==2 and
                 ((Vector(edge["endpoints_mm"][0],a) and Vector(edge["endpoints_mm"][1],b)) or (Vector(edge["endpoints_mm"][0],b) and Vector(edge["endpoints_mm"][1],a)))]
        if len(matches)!=1: raise ValueError("square patch boundary differs")
    tree=observed["feature_tree"]; names=[item["name"] for item in tree]
    required=["PatchProfile"] if method=="filled" else ["PatchLine1","PatchLine2","PatchLine3","PatchLine4"]
    if (len(names)!=len(set(names)) or not set(required+["PatchFeature"])<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in tree)):
        raise ValueError("square patch feature tree differs")
    owner=next(item for item in tree if item["name"]=="PatchFeature")
    dependencies=observed.get("boundary_profile_dependencies",owner["parents"]) if method=="boundary" else owner["parents"]
    if not set(required)<=set(dependencies) or (method=="filled" and owner["type"]!="FillRefSurface"):
        raise ValueError("square patch source parents differ")
    profiles=observed["patch_profiles"]
    if len(profiles)!=len(required): raise ValueError("square patch profile census differs")
    for index,profile in enumerate(profiles):
        segments=profile["segments"]; target=lines if method=="filled" else [lines[index]]
        if profile["fully_defined"] is not True or len(segments)!=len(target): raise ValueError("square patch source sketch differs")
        for a,b in target:
            matches=[item for item in segments if item["kind"]=="line" and item["construction"] is False and
                     ((Vector(item["start_mm"],a) and Vector(item["end_mm"],b)) or (Vector(item["start_mm"],b) and Vector(item["end_mm"],a)))]
            if len(matches)!=1: raise ValueError("square patch source line differs")
    native=observed["patch_controls"]
    if native["kind"]!=method: raise ValueError("square patch native definition differs")
    if method=="filled":
        if (native["source_count"]!=1 or len(native["source_equalities"])!=1 or 1 not in native["source_equalities"][0]
                or native["contacts"]!=[0] or native["constraint_count"]!=0 or native["merge"] is not False or native["form_solid"] is not False):
            raise ValueError("filled surface boundary or contact differs")
    else:
        if native.get("definition_available") is False:
            raise ValueError(f"boundary native controls unavailable: {native['definition_attempts']}")
        if native["d1_count"]!=2 or native["d2_count"]!=2 or native["thin"] is not False:
            raise ValueError(f"boundary surface curve count differs: {native}")
        for key,indices in (("d1_equalities",{0,2}),("d2_equalities",{1,3})):
            rows=native[key]
            if len(rows)!=2 or any(len(row)!=4 or sum(value==1 for value in row)!=1 for row in rows):
                raise ValueError(f"boundary surface curve identity differs: {key}={rows}")
            if {next(index for index,value in enumerate(row) if value==1) for row in rows}!=indices:
                raise ValueError(f"boundary surface directions differ: {key}={rows}")

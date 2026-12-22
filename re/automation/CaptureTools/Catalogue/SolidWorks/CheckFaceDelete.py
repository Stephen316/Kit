# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import sqrt

from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckFaceDelete(case, observed):
    mode=case["options"]["program"]["operation"]["mode"]
    expected_option={"delete":0,"patch":1,"fill":2}[mode]
    delete=mode=="delete"; patch=mode=="patch"
    if observed["body_count"]!=(0 if delete else 1) or observed["surface_body_count"]!=(1 if delete else 0):
        raise ValueError("face delete body kind differs")
    if delete and (observed["volume_mm3"] is not None or observed["center_of_mass_mm"] is not None):
        raise ValueError("open surface unexpectedly has solid mass")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","RecipeFeature"}<=set(names)
            or any(f["suppressed"] is not False or f["warning"] is not False or f["error_code"]!=0 for f in features)):
        raise ValueError("face delete feature tree differs")
    if patch:
        chamfers=[f for f in features if f["name"]=="PatchChamfer"]
        if len(chamfers)!=1 or chamfers[0]["type"]!="Chamfer" or "SeedFeature" not in chamfers[0]["parents"]:
            raise ValueError("written chamfer feature or parent is missing")
    owner=next(f for f in features if f["name"]=="RecipeFeature"); native=observed["face_delete"]
    result=observed["face_result"]
    filled_with_default_readback=(mode=="fill" and native["options"]==0
            and observed["body_count"]==1 and observed["surface_body_count"]==0
            and result["boundary_edge_count"]==0)
    if (owner["type"]!="DelFace" or ("PatchChamfer" if patch else "SeedFeature") not in owner["parents"]
            or (native["options"]!=expected_option and not filled_with_default_readback) or len(native["sources"])!=1):
        raise ValueError("face delete feature mode or source differs")
    face=native["sources"][0]; plane=face["plane_params_m"]
    normal=[1/sqrt(2),1/sqrt(2),0] if patch else [0,0,1]
    if (face["owner_equality"]!=1 or not Vector(face["normal"],normal) or not Near(face["area_mm2"],20*sqrt(2) if patch else 800)
            or not isinstance(plane,list) or len(plane)!=6 or not (Vector(plane[:3],normal) or Vector(plane[:3],[-v for v in normal]))
            or not Near(sum(plane[i+3]*normal[i]*1000 for i in range(3)),58/sqrt(2) if patch else 10)):
        raise ValueError("face delete source geometry or owner differs")
    if patch:
        chamfer=observed["patch_chamfer"]; selected=chamfer["selected_edges_mm"]
        if (chamfer["kind"]!="chamfer" or chamfer["type"]!=2 or not Near(chamfer["distance1_m"],.002)
                or not Near(chamfer["distance2_m"],.002) or len(selected)!=1 or len(selected[0])!=2
                or not ((Vector(selected[0][0],[40,20,0]) and Vector(selected[0][1],[40,20,10]))
                     or (Vector(selected[0][1],[40,20,0]) and Vector(selected[0][0],[40,20,10])))):
            raise ValueError("patch source chamfer differs")
    if (not Vector(result["bounds_mm"],[0,0,0,40,20,10]) or result["face_count"]!=(5 if delete else 6)
            or result["edge_count"]!=12 or result["boundary_edge_count"]!=(4 if delete else 0)
            or not Near(result["surface_area_mm2"],2000 if delete else 2800)):
        raise ValueError("face delete topology or surface geometry differs")
    normals=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,-1]] + ([] if delete else [[0,0,1]])
    if len(result["face_normals"])!=len(normals) or any(sum(Vector(actual,n) for actual in result["face_normals"])!=1 for n in normals):
        raise ValueError("face delete result face orientation differs")
    if not delete and not CheckBody(result["solid"],None,[0,0,0,40,20,10],[20,10,5],8000):
        raise ValueError("face fill solid differs")
    if observed["units_code"]!=5: raise ValueError("face delete display units differ")

# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector
from CaptureTools.Catalogue.SolidWorks.CheckDraft import CheckDraftFace


def CheckFixedFillet(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]
    bounds=expected["bounds_mm"][0]+expected["bounds_mm"][1]
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,bounds,expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("fillet result geometry differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","RecipeFeature"}<=set(names)
            or any(f["suppressed"] is not False or f["error_code"]!=0 or f["warning"] is not False for f in features)):
        raise ValueError("fillet feature tree differs or has diagnostics")
    feature=next(f for f in features if f["name"]=="RecipeFeature"); native=observed["fillet"]
    if (feature["type"]!="Fillet" or "SeedFeature" not in feature["parents"] or native["kind"]!=method
            or native["type"]!={"asymmetric":0,"face":2,"full-round":3}[method] or native["profile_type"]!=0
            or native["asymmetric"] is not (method=="asymmetric") or native["tangent_propagation"] is not False):
        raise ValueError("native fillet feature or controls differ")
    if method!="full-round" and not Near(native["radius_m"]*1000,2):
        raise ValueError("native fillet first radius differs")
    if method=="asymmetric":
        if not Near(native["distance_m"]*1000,4) or native["face_sets"]!=[]:
            raise ValueError("asymmetric fillet second distance or scope differs")
        edges=native["selected_edges_mm"]
        if len(edges)!=1 or len(edges[0])!=2 or not (
                (Vector(edges[0][0],[40,20,0]) and Vector(edges[0][1],[40,20,10])) or
                (Vector(edges[0][1],[40,20,0]) and Vector(edges[0][0],[40,20,10]))):
            raise ValueError("asymmetric fillet source edge differs")
    else:
        if native["selected_edges_mm"]!=[]:
            raise ValueError("face fillet unexpectedly references edges")
        sets=native["face_sets"]
        mapping={1:(2,10),2:(1,20)} if method=="face" else {3:(2,0),4:(0,40),5:(2,10)}
        if len(sets)!=len(mapping) or {s["index"] for s in sets}!=set(mapping):
            raise ValueError("fillet source face set roster differs")
        for entry in sets:
            if len(entry["faces"])!=1:
                raise ValueError("fillet source face count differs")
            CheckDraftFace(entry["faces"][0],*mapping[entry["index"]])
    if observed["units_code"]!=5:
        raise ValueError("fillet display units differ")

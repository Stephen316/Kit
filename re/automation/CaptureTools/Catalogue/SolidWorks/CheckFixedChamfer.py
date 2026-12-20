# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from itertools import product

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector
from CaptureTools.Catalogue.SolidWorks.CheckDraft import CheckDraftFace
from CaptureTools.Catalogue.SolidWorks.CheckMirror import MirrorPoints


def ExpectedVertices(method, distance=2):
    corners=list(product((0,40),(0,20),(0,10)))
    if method in ("distance-distance","offset-face"):
        dx,dy=(2,3) if method=="distance-distance" else (distance,distance)
        corners=[p for p in corners if not (p[0]==40 and p[1]==20)]
        corners += [(40-dx,20,z) for z in (0,10)] + [(40,20-dy,z) for z in (0,10)]
    elif method=="vertex":
        corners.remove((40,20,10)); corners += [(38,20,10),(40,18,10),(40,20,8)]
    else:
        corners=[p for p in corners if not (p[1]==20 and p[2]==10)]
        corners += [(x,20-distance,10) for x in (0,40)] + [(x,20,10-distance) for x in (0,40)]
    return corners


def CheckFixedChamfer(case, observed):
    op=case["options"]["program"]["operation"]
    study=op.get("method")=="distance-distance" and op.get("capture_only") is True
    expected=ExpectedRecipe({"recipe":case["recipe"]} if study else case); method=expected["semantic"]["method"]
    body=observed["result_body"]; bounds=expected["bounds_mm"][0]+expected["bounds_mm"][1]
    if study:
        a,b=op["study_distances_mm"]
        removed=5*a*b; volume=8000-removed
        geometry=False
        for dx,dy in ((a,b),(b,a)):
            center=[(8000*20-removed*(40-dx/3))/volume,(8000*10-removed*(20-dy/3))/volume,5]
            corners=[p for p in product((0,40),(0,20),(0,10)) if not (p[0]==40 and p[1]==20)]
            corners += [(40-dx,20,z) for z in (0,10)] + [(40,20-dy,z) for z in (0,10)]
            geometry |= CheckBody(body,None,bounds,center,volume) and MirrorPoints(body["vertices_mm"],corners)
    else:
        geometry=CheckBody(body,None,bounds,expected["center_of_mass_mm"],expected["volume_mm3"]) and MirrorPoints(body["vertices_mm"],ExpectedVertices(method,case["parameters"].get("distance_mm",2)))
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or not geometry):
        raise ValueError("chamfer result geometry differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","RecipeFeature"}<=set(names)
            or any(f["suppressed"] is not False or f["error_code"]!=0 or f["warning"] is not False for f in features)):
        raise ValueError("chamfer feature tree differs or has diagnostics")
    feature=next(f for f in features if f["name"]=="RecipeFeature"); native=observed["chamfer"]
    if "SeedFeature" not in feature["parents"]:
        raise ValueError("chamfer lost its seed dependency")
    if method in ("distance-distance","vertex"):
        if feature["type"]!="Chamfer":
            raise ValueError("native chamfer feature differs")
        if method=="vertex":
            if (native["kind"]!="vertex" or native["type"]!=3 or not Vector(native["vertex_mm"],[40,20,10])
                    or not Near(native["distance1_m"]*1000,2) or not Near(native["distance2_m"]*1000,2)):
                raise ValueError("vertex chamfer source or distances differ")
        else:
            if (native["kind"]!="chamfer" or native["type"]!=2 or
                    sorted(round(native[key]*1000,6) for key in ("distance1_m","distance2_m"))!=sorted(op["study_distances_mm"] if study else [2,3])
                    or native["tangent_propagation"] is not False or native["equal_distance"] is not False
                    or type(native["flipped"]) is not bool or (not study and native["flipped"] is not False) or native["keep_features"] is not False):
                raise ValueError("distance chamfer definition differs")
    else:
        if (feature["type"] not in ("Fillet","Chamfer") or native["kind"]!=method or native["profile_type"]!=3
                or native["type"]!=(0 if method=="offset-face" else 2) or not Near(native["distance_m"]*1000,case["parameters"].get("distance_mm",2))
                or native["asymmetric"] is not False or native["tangent_propagation"] is not False):
            raise ValueError("face chamfer definition differs")
        if method=="face-face":
            if len(native["face_set1"])!=1 or len(native["face_set2"])!=1:
                raise ValueError("face chamfer source face roster differs")
            CheckDraftFace(native["face_set1"][0],2,10);CheckDraftFace(native["face_set2"][0],1,20)
    if method in ("distance-distance","offset-face"):
        edges=native["selected_edges_mm"]
        if len(edges)!=1 or len(edges[0])!=2 or not (
                (Vector(edges[0][0],[40,20,0]) and Vector(edges[0][1],[40,20,10])) or
                (Vector(edges[0][1],[40,20,0]) and Vector(edges[0][0],[40,20,10]))):
            raise ValueError("chamfer source edge differs")
    if observed["units_code"]!=5:
        raise ValueError("chamfer display units differ")

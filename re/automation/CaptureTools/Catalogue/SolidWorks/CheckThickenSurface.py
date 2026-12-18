# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckThickenSurface(case, observed):
    expected=ExpectedRecipe(case); thickness=case["parameters"]["thickness_mm"]
    if (observed["body_count"]!=1 or observed["surface_body_count"] not in (0,1)
            or not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("thicken solid geometry differs")
    retained=observed["retained_sheets"]
    if len(retained)!=observed["surface_body_count"] or any(sheet["visible"] is not False or not Vector(sheet["bounds_mm"],[0,0,0,40,20,0]) or not Near(sheet["area_mm2"],800) for sheet in retained):
        raise ValueError("thicken retained sheet differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedSurface","ThickenFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("thicken feature tree differs")
    seed=next(item for item in features if item["name"]=="SeedSurface"); owner=next(item for item in features if item["name"]=="ThickenFeature")
    if (seed["type"]!="PlanarSurface" or "SeedProfile" not in seed["parents"] or
            owner["type"]!="Thicken" or "SeedSurface" not in owner["parents"]):
        raise ValueError("thicken feature or seed parent differs")
    profile=observed["seed_profile"]; lines=profile["entities"]
    if profile["fully_defined"] is not True or len(lines)!=4: raise ValueError("thicken seed profile differs")
    for first,last in [([0,0,0],[40,0,0]),([40,0,0],[40,20,0]),([40,20,0],[0,20,0]),([0,20,0],[0,0,0])]:
        matches=[line for line in lines if line["kind"]=="line" and line["construction"] is False and
                 ((Vector(line["start_mm"],first) and Vector(line["end_mm"],last)) or
                  (Vector(line["end_mm"],first) and Vector(line["start_mm"],last)))]
        if len(matches)!=1: raise ValueError("thicken seed sketch differs")
    native=observed["thicken_surface"]; source=native["source"]; normal=source["normal"]; plane=source["plane_params_m"]
    if (not Near(native["thickness_m"]*1000,thickness) or native["boss"] is not True or native["fill_volume"] is not False
            or not (Vector(normal,[0,0,1]) or Vector(normal,[0,0,-1])) or native["side"]!=(0 if normal[2]>0 else 1)
            or source["owner_equality"]!=1 or not Vector(source["bounds_mm"],[0,0,0,40,20,0]) or not Near(source["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6 or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5],0)):
        raise ValueError("thicken native source, direction or thickness differs")
    if observed["units_code"]!=5: raise ValueError("thicken display units differ")

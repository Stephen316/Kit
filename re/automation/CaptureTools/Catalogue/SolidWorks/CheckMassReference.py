# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckMassReference(case, observed):
    expected=ExpectedRecipe(case); width=case["parameters"]["seed_width_mm"]
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("mass reference seed solid differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","MassCenter","MassReference"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("mass reference feature tree differs")
    center=next(item for item in features if item["name"]=="MassCenter")
    reference=next(item for item in features if item["name"]=="MassReference")
    if center["type"]!="CenterOfMass" or reference["type"] not in ("RefPoint","CenterOfMassRefPoint"):
        raise ValueError("mass center or reference feature type differs")
    point=observed["mass_reference"]
    if (not Vector(point["point_mm"],[width/2,10,5]) or not Near(point["width_mm"],width)
            or point["width_driven_state"]!=2 or observed["units_code"]!=5):
        raise ValueError("mass reference coordinates or width driver differ")

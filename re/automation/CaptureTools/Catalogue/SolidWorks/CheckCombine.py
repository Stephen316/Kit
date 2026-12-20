# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isclose, isfinite

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe


def Near(actual, expected):
    return type(actual) in (int,float) and isfinite(actual) and isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-6)


# a suppressed flat pattern suppresses the sketches and folder SolidWorks files beneath it, so those may be suppressed too
def FlatPatternMember(feature, features):
    return feature["type"] in ("FlatPattern","FoldUpDownSketchFolder") or (
        feature["type"]=="ProfileFeature" and (feature["name"].startswith(("Bounding-Box","Bend-Lines"))
        or any(parent["type"]=="FlatPattern" and parent["name"] in feature["parents"] for parent in features)))


def Vector(actual, expected):
    return isinstance(actual,list) and len(actual)==len(expected) and all(Near(a,b) for a,b in zip(actual,expected))


def PlaneNormal(actual, expected):
    return Vector(actual, expected) or Vector(actual, [-value for value in expected])


def CheckBody(body, name, bounds, center, volume):
    return (isinstance(body,dict) and (name is None or body.get("name")==name)
            and Vector(body.get("bounds_mm"),bounds) and Vector(body.get("center_of_mass_mm"),center)
            and Near(body.get("volume_mm3"),volume) and body.get("face_count",0)>=6)


def CheckCombine(case, observed):
    expected=ExpectedRecipe(case); method=case["options"]["program"]["operation"]["method"]
    if observed["body_count"]!=1 or observed["surface_body_count"]!=0:
        raise ValueError("combine body count differs")
    result=observed["result_body"]; bounds=expected["bounds_mm"][0]+expected["bounds_mm"][1]
    if not CheckBody(result,None,bounds,expected["center_of_mass_mm"],expected["volume_mm3"]):
        raise ValueError("combine result geometry differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"SeedProfileA","SeedProfileB","SeedFeatureA","SeedFeatureB","RecipeFeature"}<=set(names)
            or any(f["suppressed"] is not False or f["error_code"]!=0 or f["warning"] is not False for f in features)):
        raise ValueError("combine feature tree differs or has diagnostics")
    feature=next(f for f in features if f["name"]=="RecipeFeature")
    if feature["type"]!="CombineBodies" or not {"SeedFeatureA","SeedFeatureB"}<=set(feature["parents"]):
        raise ValueError("native combine feature or source parents differ")
    native=observed["combine"]
    if native["operation_type"]!={"add":0,"subtract":1,"common":2}[method]:
        raise ValueError("native combine operation differs")
    tools=native["tools"]; main=native["main"]
    sources=tools+([main] if main is not None else [])
    if (len(tools)!=(1 if method=="subtract" else 2) or (method=="subtract")!=(main is not None)
            or len(sources)!=2 or len({x["name"] for x in sources})!=2):
        raise ValueError("native combine source roster differs")
    by_name={body["name"]:body for body in sources}
    if (set(by_name)!={"BodyA","BodyB"}
            or not CheckBody(by_name["BodyA"],"BodyA",[0,0,0,40,20,10],[20,10,5],8000)
            or not CheckBody(by_name["BodyB"],"BodyB",[20,0,0,60,20,10],[40,10,5],8000)
            or (method=="subtract" and (main["name"]!="BodyA" or tools[0]["name"]!="BodyB"))):
        raise ValueError("native combine source geometry or subtract direction differs")
    if observed["units_code"]!=5:
        raise ValueError("combine display units differ")

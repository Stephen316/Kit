# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import PlaneNormal, Near, Vector
from CaptureTools.Catalogue.SolidWorks.CheckSheetBase import CheckSheetBase


def CheckSheetCrossBreak(case, observed, *, as_built=False):
    features=observed["feature_tree"]
    sketches=observed["cross_break"]["sketches"]
    if not isinstance(sketches,list) or len(sketches)!=1 or not sketches[0]:
        raise ValueError("cross-break sketch ownership differs")
    source=sketches[0][0].get("owner")
    if (not isinstance(source,str) or not source or source=="RecipeProfile"
            or any(segment.get("owner")!=source for segment in sketches[0])
            or not any(f["name"]==source and f["type"]=="ProfileFeature" and f["suppressed"] is False
                       and f["parents"]==["RecipeFeature"] for f in features)):
        raise ValueError("cross-break active profile differs")
    patterns=[f for f in features if f["type"]=="FlatPattern"]
    if len(patterns)!=1 or patterns[0]["suppressed"] is not True:
        raise ValueError("cross-break suppressed flat pattern differs")
    pattern=patterns[0]
    if not isinstance(pattern["parents"],list) or pattern["parents"].count("RecipeFeature")!=1:
        raise ValueError("cross-break flat pattern seed differs")
    derived=None
    for f in features:
        if f["type"]!="ProfileFeature" or f["suppressed"] is False or not f.get("parents"):
            continue
        if (derived is not None or f["name"]=="RecipeProfile" or f["suppressed"] is not True
                or f["parents"]!=[source,pattern["name"]]
                or pattern["parents"].count(source)!=1):
            raise ValueError("cross-break flat pattern sketch ownership differs")
        derived=f
    if not as_built and derived is None:
        raise ValueError("cross-break reopened flat pattern sketch is missing")
    CheckSheetBase(CompileRecipe({"recipe":"sm-base-flange"}), observed, derived_profile=derived)
    sheet=observed["sheet"]
    by_name={f["name"]:f for f in features}
    seed=by_name["RecipeFeature"]
    profile=by_name["RecipeProfile"]
    parameter=sheet["parameter_owner"]
    if (profile["type"]!="ProfileFeature" or "Front Plane" not in profile["parents"]
            or any(edge.get("owner")!="RecipeProfile" for edge in observed["profile"]["entities"])
            or by_name.get(parameter,{}).get("type")!="SheetMetal" or parameter not in seed["parents"]):
        raise ValueError("cross-break sheet source ownership differs")
    if sheet["auto_relief"] is not True or sheet["relief_type"]!=1:
        raise ValueError("cross-break sheet seed relief differs")
    owner=next((f for f in observed["feature_tree"] if f["name"]=="CrossBreakFeature"),None)
    if owner is None or owner["type"]!="CrossBreak" or not isinstance(owner.get("parents"),list):
        raise ValueError("cross-break feature or parent roster differs")
    parents=owner["parents"]
    if (any(not isinstance(name,str) or not name for name in parents) or len(set(parents))!=len(parents)
            or any(name not in by_name for name in parents) or (parents and "RecipeFeature" not in parents)):
        raise ValueError("cross-break feature or seed parent differs")
    cross=observed["cross_break"]; face=cross["face"]; plane=face["plane_params_m"]
    if (not Near(cross["angle_rad"],pi/180) or not Near(cross["radius_m"],.001) or type(cross["reverse"]) is not bool
            or type(face.get("owner_equality")) is not int or face["owner_equality"]!=1 or not Vector(face["normal"],[0,0,1]) or not Near(face["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6 or not PlaneNormal(plane[:3],[0,0,1]) or not Near(plane[5]*1000,1)):
        raise ValueError("cross-break native angle, radius or source face differs")
    diagonals=[[],[]]
    for segment in sketches[0]:
        if segment.get("kind")!="line" or segment.get("construction") is not True:
            raise ValueError("cross-break construction line differs")
        start,end=segment["start_mm"],segment["end_mm"]
        if len(start)!=3 or len(end)!=3 or not Near(start[2],1) or not Near(end[2],1):
            raise ValueError("cross-break sketch plane differs")
        a,b=sorted((start[0]/40,end[0]/40))
        if a < -1e-8 or b > 1+1e-8 or Near(a,b):
            raise ValueError("cross-break diagonal extent differs")
        matches=[i for i in range(2) if all(Near(y,20-x/2 if i else x/2) for x,y,z in (start,end))]
        if len(matches)!=1:
            raise ValueError("cross-break diagonal direction differs")
        diagonals[matches[0]].append((a,b))
    for intervals in diagonals:
        cursor=0.0
        for a,b in sorted(intervals):
            if not Near(a,cursor): raise ValueError("cross-break diagonal has gaps or overlaps")
            cursor=b
        if not Near(cursor,1): raise ValueError("cross-break diagonal is absent or incomplete")

def CheckCrossBreakContinuity(observed):
    def identity(reading):
        owner=next(f for f in reading["feature_tree"] if f["name"]=="CrossBreakFeature")
        return reading["cross_break"]["reverse"], sorted(owner["parents"])
    before=identity(observed["baseline"])
    for reading in (observed["fresh_reopen"]["measurements"], observed["unchanged_rebuild"],
                    *observed["reopened_files"].values()):
        if identity(reading)!=before:
            raise ValueError("cross-break direction or parent roster changed after reopen")

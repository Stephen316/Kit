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


def CheckSheetCrossBreak(case, observed):
    CheckSheetBase(CompileRecipe({"recipe":"sm-base-flange"}), observed)
    sheet=observed["sheet"]
    if sheet["auto_relief"] is not True or sheet["relief_type"]!=1:
        raise ValueError("cross-break sheet seed relief differs")
    owner=next((f for f in observed["feature_tree"] if f["name"]=="CrossBreakFeature"),None)
    if owner is None or owner["type"]!="CrossBreak" or not isinstance(owner.get("parents"),list):
        raise ValueError("cross-break feature or parent roster differs")
    parents=owner["parents"]
    if (any(not isinstance(name,str) or not name for name in parents) or len(set(parents))!=len(parents)
            or (parents and "RecipeFeature" not in parents)):
        raise ValueError("cross-break feature or seed parent differs")
    cross=observed["cross_break"]; face=cross["face"]; plane=face["plane_params_m"]
    if (not Near(cross["angle_rad"],pi/180) or not Near(cross["radius_m"],.001) or type(cross["reverse"]) is not bool
            or type(face.get("owner_equality")) is not int or face["owner_equality"]!=1 or not Vector(face["normal"],[0,0,1]) or not Near(face["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6 or not PlaneNormal(plane[:3],[0,0,1]) or not Near(plane[5]*1000,1)):
        raise ValueError("cross-break native angle, radius or source face differs")
    sketches=cross["sketches"]
    if not isinstance(sketches,list) or len(sketches)!=1: raise ValueError("cross-break sketch ownership differs")
    intervals=[]
    for segment in sketches[0]:
        if segment.get("kind")!="line": continue
        start,end=segment["start_mm"],segment["end_mm"]
        if (len(start)!=3 or len(end)!=3 or not Near(start[2],1) or not Near(end[2],1)
                or not Near(start[1],start[0]/2) or not Near(end[1],end[0]/2)): continue
        a,b=sorted((start[0]/40,end[0]/40))
        if a < -1e-8 or b > 1+1e-8 or Near(a,b): raise ValueError("cross-break diagonal extent differs")
        intervals.append((a,b))
    cursor=0.0
    for a,b in sorted(intervals):
        if not Near(a,cursor): raise ValueError("cross-break diagonal has gaps or overlaps")
        cursor=b
    if not intervals or not Near(cursor,1): raise ValueError("written cross-break diagonal is absent")

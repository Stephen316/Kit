# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import hypot, isfinite

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckCircularLoft(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]; thin=method=="thin"
    if observed["body_count"]!=1 or observed["surface_body_count"]!=0 or observed["units_code"]!=5:
        raise ValueError("circular loft body census or units differ")
    body=observed["result_body"]
    slack=LoftSlack(body,[(lambda z:10),(lambda z:11)] if thin else [(lambda z:10-z/2)])
    volume=expected["volume_mm3"]
    extent=max(high-low for low,high in zip(*expected["bounds_mm"]))
    relative_mass_tolerance=1e-4
    volume_limit=slack+volume*relative_mass_tolerance
    center_limit=volume_limit*extent/volume+1e-6
    center=observed["center_of_mass_mm"]
    measured=observed["volume_mm3"]
    if (not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or body["face_count"]!=(4 if thin else 3)
            or type(measured) not in (int,float) or not isfinite(measured) or abs(measured-volume)>volume_limit
            or not isinstance(center,list) or len(center)!=3
            or any(type(m) not in (int,float) or not isfinite(m) or abs(m-c)>center_limit for m,c in zip(center,expected["center_of_mass_mm"]))):
        raise ValueError("circular loft mass or bounds differ")
    tree=observed["feature_tree"]; names=[item["name"] for item in tree]
    required={"CircularProfileA","CircularProfileB","CircularLoftPlane","CircularLoftFeature"}
    if not thin: required.add("CircularCenterline")
    if (len(names)!=len(set(names)) or not required<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in tree)):
        raise ValueError("circular loft feature tree differs")
    owner=next(item for item in tree if item["name"]=="CircularLoftFeature")
    parents={"CircularProfileA","CircularProfileB"} | (set() if thin else {"CircularCenterline"})
    if owner["type"]!="Blend" or not parents<=set(owner["parents"]): raise ValueError("circular loft source parents differ")
    profiles=observed["circular_profiles"]
    if len(profiles)!=2: raise ValueError("circular loft profile count differs")
    for index,profile in enumerate(profiles):
        segments=profile["segments"]; radius=10 if thin or index==0 else 5
        if (profile["fully_defined"] is not True or len(segments)!=1 or segments[0]["kind"]!="circle" or segments[0]["construction"] is not False
                or not Vector(segments[0]["center_mm"],[0,0,index*10]) or not Near(segments[0]["radius_mm"],radius)):
            raise ValueError("circular loft source circle differs")
    native=observed["circular_controls"]
    if (native["profile_count"]!=2 or native["source_equalities"]!=[[1,0],[0,1]] or native["guide_count"]!=0
            or native["closed"] is not False or native["thin"] is not thin or native["start_tangency"]!=0 or native["end_tangency"]!=0
            or native["centerline_present"] is not (not thin)):
        raise ValueError("circular loft source or controls differ")
    if thin:
        if native["thin_type"]!=0 or not Near(native["thickness_m"],.001): raise ValueError("circular loft wall differs")
    else:
        if 1 not in native["centerline_equalities"]: raise ValueError("circular loft centerline owner differs")
        center=observed["centerline"]; lines=center["segments"]
        if (center["is_3d"] is not True or center["fully_defined"] is not True or len(lines)!=1 or lines[0]["kind"]!="line" or lines[0]["construction"] is not False
                or not ((Vector(lines[0]["start_mm"],[0,0,0]) and Vector(lines[0]["end_mm"],[0,0,10])) or (Vector(lines[0]["end_mm"],[0,0,0]) and Vector(lines[0]["start_mm"],[0,0,10])))):
            raise ValueError("circular loft centerline geometry differs")
    geom=observed["circular_geometry"]; kinds=geom["face_kinds"]; equalities=geom["face_owner_equalities"]
    if sorted(kinds)!=(sorted(["plane","plane","cylinder","cylinder"]) if thin else sorted(["plane","plane","cone"])) or equalities!=[1]*len(kinds):
        raise ValueError("circular loft face types or owners differ")
    targets=[(z,r) for z in (0,10) for r in (10,11)] if thin else [(0,10),(10,5)]
    circles=geom["circles"]
    if len(circles)!=len(targets): raise ValueError("circular loft edge census differs")
    for z,radius in targets:
        matches=[circle for circle in circles if Vector(circle["center_mm"],[0,0,z]) and Near(circle["radius_mm"],radius)
                 and (Vector(circle["axis"],[0,0,1]) or Vector(circle["axis"],[0,0,-1]))]
        if len(matches)!=1: raise ValueError("circular loft boundary circle differs")


# a loft face may be an approximating spline, so each curved face is sampled against its intended radius law and the largest
# deviation over the curved area bounds how far volume and centroid may move
def LoftSlack(body,laws):
    faces=body.get("curved_faces")
    if not isinstance(faces,list) or len(faces)!=len(laws):
        raise ValueError("circular loft curved face census differs")
    deviation=0; area=0
    for face in faces:
        points=face["points_mm"]
        face_area=face["area_mm2"]
        if (not points or any(len(point)!=3 or not all(isfinite(value) for value in point) for point in points)
                or not isfinite(face_area) or face_area<=0):
            raise ValueError("circular loft curved face measurements are invalid")
        error=min(max(abs(hypot(x,y)-law(z)) for x,y,z in points) for law in laws)
        if error>0.01:
            raise ValueError("circular loft surface strays from its radius law")
        deviation=max(deviation,error); area+=face_area
    return (deviation+1e-9)*area+1e-6

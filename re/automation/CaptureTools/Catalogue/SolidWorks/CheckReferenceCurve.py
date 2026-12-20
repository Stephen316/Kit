# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import atan2, cos, hypot, isfinite, pi, sin, sqrt
from hashlib import sha256
from pathlib import Path

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def VerifyCurveSnapshots(observed, directory):
    readings=[observed["baseline"],observed["fresh_reopen"]["measurements"],observed["unchanged_rebuild"]]
    readings.extend(reading for edit in observed["edits"] for reading in (edit["edited"],edit["restored"]))
    readings.extend(variant["reading"] for variant in observed["variants"])
    readings.extend(observed["reopened_files"].values())
    witnesses=[]
    for reading in readings:
        snapshot=reading.get("curve_segment_snapshot")
        if snapshot is None:
            continue
        save=snapshot["save"]
        name=save["file"]
        if Path(name).name!=name or Path(name).suffix!=".SLDPRT":
            raise ValueError("reference curve snapshot name differs")
        path=directory/"curve-witnesses"/name
        if path.resolve(strict=True)!=path or path.is_symlink() or path.parent.is_symlink():
            raise ValueError("reference curve snapshot path differs")
        content=path.read_bytes()
        if len(content)!=save["size_bytes"] or sha256(content).hexdigest()!=save["sha256"]:
            raise ValueError("reference curve snapshot bytes differ")
        witnesses.append({**save,"path":str(path)})
    if len({item["path"] for item in witnesses})!=len(witnesses):
        raise ValueError("reference curve snapshot repeated between measurements")
    return witnesses


def CheckReferenceCurve(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]
    if observed["body_count"]!=expected["body_count"] or observed["surface_body_count"]!=0 or observed["units_code"]!=5:
        raise ValueError("reference curve body census or units differ")
    if method in ("helix","composite","ref-points"):
        body=observed["result_body"]
        if (not Vector(body["bounds_mm"],sum(expected["bounds_mm"],[])) or not Vector(body["center_of_mass_mm"],expected["center_of_mass_mm"])
                or not Near(body["volume_mm3"],expected["volume_mm3"]) or body["face_count"]!=(3 if method=="helix" else 6)):
            raise ValueError("reference curve seed differs")
    tree=observed["feature_tree"]; names=[item["name"] for item in tree]
    if (len(names)!=len(set(names)) or "CurveFeature" not in names or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in tree)):
        raise ValueError("reference curve feature tree differs")
    owner=next(item for item in tree if item["name"]=="CurveFeature")
    if owner["type"]!={"xyz":"CurveInFile","helix":"Helix","spiral":"Helix","composite":"CompositeCurve","ref-points":"3DSplineCurve"}[method]:
        raise ValueError("reference curve native feature type differs")
    segments=observed["curve_segments"]
    snapshot=observed.get("curve_segment_snapshot")
    if snapshot is not None:
        save=snapshot["save"]
        if (snapshot["basis"]!="saved_current_native_state" or snapshot["open_status"]!={"errors":0,"warnings":0}
                or snapshot["feature_name"]!=owner["name"] or snapshot["feature_type"]!=owner["type"]
                or snapshot["source_native_segment_count"]!=observed["curve_native_segment_count"]
                or snapshot["native_segment_count"]!=len(segments) or observed["curve_segment_count"]!=len(segments)
                or (observed["curve_native_segment_count"] is not None and observed["curve_native_segment_count"]!=len(segments))
                or save["save_errors"]!=0 or save["save_warnings"]!=0):
            raise ValueError("reference curve snapshot identity or census differs")
    if method in ("composite","ref-points"):
        controls=observed["curve_controls"]; equalities=controls["source_equalities"]
        expected_count=3 if method=="composite" else 2
        if ("SeedFeature" not in owner["parents"] or controls["source_count"]!=expected_count or len(equalities)!=expected_count
                or any(not isinstance(row,list) or len(row)!=expected_count for row in equalities)
                or any(sum(row[index]==1 for row in equalities)!=1 for index in range(expected_count))
                or any(sum(value==1 for value in row)!=1 for row in equalities)):
            raise ValueError("reference curve source identity differs")
        if method=="ref-points" and (controls["closed"] is not False or equalities!=[[1,0],[0,1]]):
            raise ValueError("reference point curve order or closure differs")
        if not segments or any(len(segment["samples_mm"])!=161 for segment in segments):
            raise ValueError("reference curve segment census differs")
        if not Near(sum(segment["length_mm"] for segment in segments),100 if method=="composite" else sqrt(2000)):
            raise ValueError("reference curve length differs")
        endpoints=[]
        for segment in segments:
            points=segment["samples_mm"]; endpoints.extend((points[0],points[-1]))
            for point in points:
                if not isinstance(point,list) or len(point)!=3 or any(type(v) not in (int,float) or not isfinite(v) for v in point):
                    raise ValueError("reference curve sample is invalid")
                x,y,z=point
                if method=="composite":
                    on_path=(Near(y,0) and -1e-6<=x<=40+1e-6) or (Near(x,40) and -1e-6<=y<=20+1e-6) or (Near(y,20) and -1e-6<=x<=40+1e-6)
                else:
                    on_path=-1e-6<=x<=40+1e-6 and Near(y,x/2)
                if not Near(z,10) or not on_path: raise ValueError("reference curve measured geometry differs")
        targets=([0,0,10],[0,20,10]) if method=="composite" else ([0,0,10],[40,20,10])
        if any(not any(Vector(point,target) for point in endpoints) for target in targets):
            raise ValueError("reference curve endpoints differ")
        return
    if len(segments)!=1 or len(segments[0]["samples_mm"])!=161:
        raise ValueError("reference curve segment census differs")
    segment=segments[0]; samples=segment["samples_mm"]
    if any(not isinstance(point,list) or len(point)!=3 or any(type(v) not in (int,float) or not isfinite(v) for v in point) for point in samples):
        raise ValueError("reference curve sample is invalid")
    controls=observed["curve_controls"]
    if method=="xyz":
        points=[[0,0,0],[10,5,5],[20,0,10]]
        if controls["point_count"]!=9 or not Vector(controls["points_m"],[0,0,0,.010,.005,.005,.020,0,.010]):
            raise ValueError("reference curve source points differ")
        closest=segment["closest_mm"]
        if len(closest)!=3 or any(not Vector(actual,target) for actual,target in zip(closest,points)):
            raise ValueError("reference curve does not pass through each source point")
        return
    if "CurveProfile" not in owner["parents"]:
        raise ValueError("reference curve profile ownership differs")
    profile=observed["curve_profile"]; circle=profile["segments"]
    if (profile["fully_defined"] is not True or len(circle)!=1 or circle[0]["kind"]!="circle" or circle[0]["construction"] is not False
            or not Vector(circle[0]["center_mm"],[0,0,10 if method=="helix" else 0]) or not Near(circle[0]["radius_mm"],10 if method=="helix" else 5)):
        raise ValueError("reference curve circle differs")
    if (controls["defined_by"]!=(2 if method=="helix" else 3) or not Near(controls["pitch_m"],.002 if method=="helix" else .005)
            or not Near(controls["revolutions"],5 if method=="helix" else 3) or not Near(controls["start_angle"],0)
            or controls["reverse"] is not False or controls["clockwise"] is not True or controls["taper"] is not False or controls["variable_pitch"] is not False):
        raise ValueError("reference curve native controls differ")
    if method=="helix":
        if not Near(controls["height_m"],.010) or not Near(segment["length_mm"],5*sqrt((20*pi)**2+4)):
            raise ValueError("helix height or length differs")
        samples=sorted(samples,key=lambda point:point[2])
        if not Vector(samples[0],[10,0,10]) or not Vector(samples[-1],[10,0,20]): raise ValueError("helix endpoints differ")
        for x,y,z in samples:
            angle=-2*pi*(z-10)/2
            if not Near(x,10*cos(angle)) or not Near(y,10*sin(angle)): raise ValueError("helix measured geometry differs")
    else:
        samples=sorted(samples,key=lambda point:hypot(point[0],point[1]))
        if not Vector(samples[0],[5,0,0]) or not Vector(samples[-1],[20,0,0]): raise ValueError("spiral endpoints differ")
        for x,y,z in samples:
            radius=hypot(x,y); angle=-2*pi*(radius-5)/5
            if not Near(z,0) or not Near(x,radius*cos(angle)) or not Near(y,radius*sin(angle)): raise ValueError("spiral measured geometry differs")

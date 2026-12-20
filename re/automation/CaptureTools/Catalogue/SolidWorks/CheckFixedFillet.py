# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isfinite, pi, sqrt

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector
from CaptureTools.Catalogue.SolidWorks.CheckDraft import CheckDraftFace


def CheckFixedFillet(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]
    bounds=expected["bounds_mm"][0]+expected["bounds_mm"][1]
    if observed["body_count"]!=1 or observed["surface_body_count"]!=0:
        raise ValueError("fillet result geometry differs")
    if method!="asymmetric" and not CheckBody(observed["result_body"],None,bounds,expected["center_of_mass_mm"],expected["volume_mm3"]):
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
        CheckAsymmetricBody(observed["result_body"],observed,bounds)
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


def CheckAsymmetricBody(body,document,bounds):
    faces=body.get("curved_faces") if isinstance(body,dict) else None
    if not isinstance(faces,list) or len(faces)!=1 or not Vector(body.get("bounds_mm"),bounds) or body.get("face_count")!=7:
        raise ValueError("fillet result geometry differs")
    points=faces[0]["points_mm"]
    if not points or any(len(point)!=3 or any(type(v) not in (int,float) or not isfinite(v) for v in point) for point in points):
        raise ValueError("asymmetric fillet surface samples are invalid")
    xmin,ymin,zmin,xmax,ymax,zmax=bounds
    height=zmax-zmin
    distance=document["fillet"]["distance_m"]*1000
    radius=document["fillet"]["radius_m"]*1000
    tolerance=0.01
    best=None
    for ax,ay in ((distance,radius),(radius,distance)):
        cx,cy=xmax-ax,ymax-ay
        residual=max(abs(sqrt(((x-cx)/ax)**2+((y-cy)/ay)**2)-1)*max(ax,ay) for x,y,z in points)
        if best is None or residual<best[0]:
            best=(residual,ax,ay)
    residual,ax,ay=best
    if (residual>tolerance or not Near(min(z for x,y,z in points),zmin) or not Near(max(z for x,y,z in points),zmax)
            or any(not (xmax-ax-1e-6<=x<=xmax+1e-6 and ymax-ay-1e-6<=y<=ymax+1e-6) for x,y,z in points)
            or not any(Near(x,xmax-ax) and Near(y,ymax) for x,y,z in points)
            or not any(Near(x,xmax) and Near(y,ymax-ay) for x,y,z in points)):
        raise ValueError("asymmetric fillet surface is not the elliptical blend")
    area=ax*ay*(1-pi/4)
    region=[(ax*ay*(xmax-ax/2)-pi*ax*ay/4*(xmax-ax+4*ax/(3*pi)))/area,
            (ax*ay*(ymax-ay/2)-pi*ax*ay/4*(ymax-ay+4*ay/(3*pi)))/area,(zmin+zmax)/2]
    seed_volume=(xmax-xmin)*(ymax-ymin)*height
    seed_center=[(a+b)/2 for a,b in zip(bounds[:3],bounds[3:])]
    removed=area*height; volume=seed_volume-removed
    center=[(seed_volume*base-removed*c)/volume for base,c in zip(seed_center,region)]
    arc=pi*(3*(ax+ay)-sqrt((3*ax+ay)*(ax+3*ay)))/4
    curved_area=faces[0]["area_mm2"]
    if type(curved_area) not in (int,float) or not isfinite(curved_area) or abs(curved_area-arc*height)>tolerance*2*(arc+height):
        raise ValueError("asymmetric fillet surface area differs")
    slack=tolerance*arc*height
    diagonal=sqrt(sum((a-b)**2 for a,b in zip(bounds[:3],bounds[3:])))
    for measurement in (body,document):
        actual=measurement.get("volume_mm3"); mass=measurement.get("center_of_mass_mm")
        if (type(actual) not in (int,float) or not isfinite(actual) or abs(actual-volume)>slack
                or not isinstance(mass,list) or len(mass)!=3
                or any(type(m) not in (int,float) or not isfinite(m) or abs(m-c)>slack*diagonal/volume+1e-6 for m,c in zip(mass,center))):
            raise ValueError("fillet result geometry differs")

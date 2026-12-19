# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckOffsetSurface(case, observed):
    expected=ExpectedRecipe(case); distance=case["parameters"]["distance_mm"]
    if observed["body_count"]!=0 or observed["surface_body_count"]!=2 or len(observed["sheet_bodies"])!=2:
        raise ValueError("offset surface sheet-body count differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedSurface","OffsetSurfaceFeature"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("offset surface feature tree differs")
    seed=next(item for item in features if item["name"]=="SeedSurface"); owner=next(item for item in features if item["name"]=="OffsetSurfaceFeature")
    if (seed["type"]!="PlanarSurface" or "SeedProfile" not in seed["parents"] or
            owner["type"]!="OffsetRefSurface" or "SeedSurface" not in owner["parents"]):
        raise ValueError("offset surface feature or seed parent differs")
    profile=observed["seed_profile"]; lines=profile["entities"]
    if profile["fully_defined"] is not True or len(lines)!=4: raise ValueError("offset seed profile differs")
    for z,owner_name in ((0,"SeedSurface"),(distance,"OffsetSurfaceFeature")):
        bodies=[body for body in observed["sheet_bodies"] if Vector(body["bounds_mm"],[0,0,z,40,20,z])]
        if len(bodies)!=1: raise ValueError("offset sheet bounds differ")
        body=bodies[0]; plane=body["plane_params_m"]
        if (body["face_count"]!=1 or body["edge_count"]!=4 or not Near(body["area_mm2"],800) or body["face_owner"]!=owner_name
                or not (Vector(body["normal"],[0,0,1]) or Vector(body["normal"],[0,0,-1])) or not isinstance(plane,list) or len(plane)!=6
                or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5]*1000,z)):
            raise ValueError("offset sheet face differs")
        corners=[([0,0,z],[40,0,z]),([40,0,z],[40,20,z]),([40,20,z],[0,20,z]),([0,20,z],[0,0,z])]
        for first,last in corners:
            edges=[edge for edge in body["edges"] if edge["coedge_count"]==1 and len(edge["endpoints_mm"])==2 and
                   ((Vector(edge["endpoints_mm"][0],first) and Vector(edge["endpoints_mm"][1],last)) or
                    (Vector(edge["endpoints_mm"][1],first) and Vector(edge["endpoints_mm"][0],last)))]
            if len(edges)!=1: raise ValueError("offset surface boundary differs")
            if z==0:
                matches=[line for line in lines if line["kind"]=="line" and line["construction"] is False and
                         ((Vector(line["start_mm"],first) and Vector(line["end_mm"],last)) or
                          (Vector(line["end_mm"],first) and Vector(line["start_mm"],last)))]
                if len(matches)!=1: raise ValueError("offset seed sketch differs")
    native=observed["offset_surface"]; sources=native["sources"]
    if not Near(native["distance_m"]*1000,distance) or type(native["flip"]) is not bool or len(sources)!=1:
        raise ValueError("offset surface native distance or source count differs")
    source=sources[0]; normal=source["normal"]; plane=source["plane_params_m"]
    if (source["owner_equality"]!=1 or not Near(source["area_mm2"],800)
            or not (Vector(normal,[0,0,1]) or Vector(normal,[0,0,-1])) or not Near(normal[2]*(-1 if native["flip"] else 1),1)
            or not isinstance(plane,list) or len(plane)!=6 or not (Vector(plane[:3],[0,0,1]) or Vector(plane[:3],[0,0,-1])) or not Near(plane[5],0)):
        raise ValueError("offset surface source face or direction differs")
    if not Near(sum(body["area_mm2"] for body in observed["sheet_bodies"]),expected["surface_area_mm2"]) or observed["units_code"]!=5:
        raise ValueError("offset total area or display units differ")

# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from itertools import product

from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe
from CaptureTools.Catalogue.Recipes.ExpectedExtrude import ExpectedExtrude
from CaptureTools.Catalogue.Recipes.ExpectedFillet import ExpectedFillet
from CaptureTools.Catalogue.Recipes.ExpectedChamfer import ExpectedChamfer
from CaptureTools.Catalogue.Recipes.ExpectedHole import ExpectedHole
from CaptureTools.Catalogue.Recipes.ExpectedShell import ExpectedShell
from CaptureTools.Catalogue.Recipes.ExpectedMove import ExpectedMove
from CaptureTools.Catalogue.Recipes.ExpectedScale import ExpectedScale
from CaptureTools.Catalogue.Recipes.ExpectedDraft import ExpectedDraft
from CaptureTools.Catalogue.Recipes.ExpectedMirror import ExpectedMirror
from CaptureTools.Catalogue.Recipes.ExpectedRevolve import ExpectedRevolve

# an explicit right handed basis separates source sketch coordinates from vendor plane names
KRecipeAxes = {
    "XY": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "YZ": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
    "XZ": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
}


# independent physical predictions never turn a successful native call into an acceptance claim
def ExpectedRecipe(CaseValue):
    Normal = CompileRecipe(CaseValue)
    Options = Normal["options"]
    Program = Options["program"]
    Operation = Program["operation"]
    if Operation["kind"] == "sheet_fold_operation":
        from math import pi
        if Operation["mode"]=="unfold":
            Length=26+3*pi/4
            return {"body_count":1,"surface_body_count":0,"volume_mm3":40*Length,"center_of_mass_mm":[20,Length/2,.5],
                    "bounds_mm":[[0,0,0],[40,Length,1]],"semantic":{"operation_kind":"sheet_fold_operation","mode":"unfold"}}
        Area=26+3*pi/4; Delta=28/(9*pi); Bend=3*pi/4
        return {"body_count":1,"surface_body_count":0,"volume_mm3":40*Area,
                "center_of_mass_mm":[20,(162+8*19.5+Bend*(18+Delta))/Area,(9+8*6+Bend*(2-Delta))/Area],
                "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"sheet_fold_operation","mode":"fold"}}
    if Operation["kind"] in ("sheet_flat_pattern", "sheet_flat_config"):
        from math import pi
        Length=26+3*pi/4
        return {"body_count":1,"surface_body_count":0,"volume_mm3":40*Length,"center_of_mass_mm":[20,Length/2,.5],
                "bounds_mm":[[0,0,0],[40,Length,1]],"semantic":{"operation_kind":Operation["kind"]}}
    if Operation["kind"] == "sheet_edge_flange":
        from math import pi
        Area=26+3*pi/4; Delta=28/(9*pi); Bend=3*pi/4
        return {"body_count":1,"surface_body_count":0,"volume_mm3":40*Area,
                "center_of_mass_mm":[20,(162+8*19.5+Bend*(18+Delta))/Area,(9+8*6+Bend*(2-Delta))/Area],
                "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"sheet_edge_flange"}}
    if Operation["kind"] == "sheet_jog":
        from math import pi
        a=20-3*pi/8; bend=3*pi/4; b=40-a-2*bend-2
        return {"body_count":1,"surface_body_count":0,"volume_mm3":800,
                "center_of_mass_mm":[(a*a/2+bend*(2*a+3)+2*(a+1.5)+b*(a+3+b/2))/40,10,
                                     (a*.5+bend*6+2*3+b*5.5)/40],
                "bounds_mm":[[0,0,0],[a+3+b,20,6]],"semantic":{"operation_kind":"sheet_jog"}}
    if Operation["kind"] == "sheet_sketched_bend":
        from math import pi
        a=20-3*pi/8; bend=3*pi/4; delta=28/(9*pi)
        return {"body_count":1,"surface_body_count":0,"volume_mm3":800,
                "center_of_mass_mm":[(a*a/2+bend*(a+delta)+a*(a+1.5))/40,10,(a*.5+bend*(2-delta)+a*(2+a/2))/40],
                "bounds_mm":[[0,0,0],[a+2,20,a+2]],"semantic":{"operation_kind":"sheet_sketched_bend"}}
    if Operation["kind"] == "sheet_break_corner":
        Distance=Normal["parameters"]["distance_mm"]
        return {"body_count":1,"surface_body_count":0,"volume_mm3":800-2*Distance**2,"center_of_mass_mm":[20,10,.5],
                "bounds_mm":[[0,0,0],[40,20,1]],"semantic":{"operation_kind":"sheet_break_corner"}}
    if Operation["kind"] == "sheet_cross_break":
        return {"body_count":1,"surface_body_count":0,"volume_mm3":800,"center_of_mass_mm":[20,10,.5],
                "bounds_mm":[[0,0,0],[40,20,1]],"semantic":{"operation_kind":"sheet_cross_break"}}
    if Operation["kind"] == "sheet_convert":
        return {"body_count":1,"surface_body_count":0,"volume_mm3":800,"center_of_mass_mm":[20,10,.5],
                "bounds_mm":[[0,0,0],[40,20,1]],"semantic":{"operation_kind":"sheet_convert"}}
    if Operation["kind"] == "sheet_tab":
        return {"body_count":1,"surface_body_count":0,"volume_mm3":900,"center_of_mass_mm":[20500/900,10,.5],
                "bounds_mm":[[0,0,0],[50,20,1]],"semantic":{"operation_kind":"sheet_tab"}}
    if Operation["kind"] in ("sheet_base", "sheet_parameters"):
        Thickness=Normal["parameters"]["thickness_mm"]
        return {"body_count":1,"surface_body_count":0,"volume_mm3":800*Thickness,"center_of_mass_mm":[20,10,Thickness/2],
                "bounds_mm":[[0,0,0],[40,20,Thickness]],"semantic":{"operation_kind":Operation["kind"]}}
    if Operation["kind"] == "center_of_mass_reference":
        Width=Normal["parameters"]["seed_width_mm"]
        return {"body_count":1,"surface_body_count":0,"volume_mm3":Width*200,"center_of_mass_mm":[Width/2,10,5],
                "bounds_mm":[[0,0,0],[Width,20,10]],"semantic":{"operation_kind":"center_of_mass_reference"}}
    if Operation["kind"] == "circular_loft":
        from math import pi
        method=Operation["method"]
        if method=="thin": return {"body_count":1,"surface_body_count":0,"volume_mm3":210*pi,"center_of_mass_mm":[0,0,5],"bounds_mm":[[-11,-11,0],[11,11,10]],"semantic":{"operation_kind":"circular_loft","method":method}}
        return {"body_count":1,"surface_body_count":0,"volume_mm3":1750*pi/3,"center_of_mass_mm":[0,0,55/14],"bounds_mm":[[-10,-10,0],[10,10,10]],"semantic":{"operation_kind":"circular_loft","method":method}}
    if Operation["kind"] == "square_patch":
        return {"body_count":0,"surface_body_count":1,"volume_mm3":None,"center_of_mass_mm":None,"bounds_mm":[[0,0,0],[20,20,0]],"surface_area_mm2":400,"semantic":{"operation_kind":"square_patch","method":Operation["method"]}}
    if Operation["kind"] in ("loft_pair","boundary_pair"):
        from math import sqrt
        method=Operation["method"]
        if method=="boss": return {"body_count":1,"surface_body_count":0,"volume_mm3":7000/3,"center_of_mass_mm":[10,10,55/14],"bounds_mm":[[0,0,0],[20,20,10]],"semantic":{"operation_kind":Operation["kind"],"method":method}}
        if method=="cut": return {"body_count":1,"surface_body_count":0,"volume_mm3":7688,"center_of_mass_mm":[20,10,37564/7688],"bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":Operation["kind"],"method":method}}
        return {"body_count":0,"surface_body_count":1,"volume_mm3":None,"center_of_mass_mm":None,"bounds_mm":[[0,0,0],[20,10,10]],"surface_area_mm2":20*sqrt(200),"semantic":{"operation_kind":Operation["kind"],"method":method}}
    if Operation["kind"] == "reference_curve":
        from math import pi
        method=Operation["method"]
        if method in ("composite","ref-points"):
            return {"body_count":1,"surface_body_count":0,"volume_mm3":8000,"center_of_mass_mm":[20,10,5],"bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"reference_curve","method":method}}
        if method=="helix":
            return {"body_count":1,"surface_body_count":0,"volume_mm3":1000*pi,"center_of_mass_mm":[0,0,5],"bounds_mm":[[-10,-10,0],[10,10,10]],"semantic":{"operation_kind":"reference_curve","method":method}}
        return {"body_count":0,"surface_body_count":0,"volume_mm3":None,"center_of_mass_mm":None,"bounds_mm":[],"semantic":{"operation_kind":"reference_curve","method":method}}
    if Operation["kind"] == "guided_pattern":
        from math import pi
        method=Operation["method"]
        if method=="curve":
            added=36*pi; volume=8000+added; center=[20,(80000+added*5)/volume,(40000+added*11.5)/volume]
            return {"body_count":1,"surface_body_count":0,"volume_mm3":volume,"center_of_mass_mm":center,"bounds_mm":[[0,0,0],[40,20,13]],"semantic":{"operation_kind":"guided_pattern","method":method}}
        removed=60*pi; volume=8000-removed
        center=[20,10,(40000-removed*7.5)/volume] if method=="sketch" else [(160000-20*pi*45)/volume,(80000-20*pi*20)/volume,(40000-removed*7.5)/volume]
        return {"body_count":1,"surface_body_count":0,"volume_mm3":volume,"center_of_mass_mm":center,"bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"guided_pattern","method":method}}
    if Operation["kind"] == "sketch_block":
        return {"body_count":0,"surface_body_count":0,"volume_mm3":None,"center_of_mass_mm":None,
                "bounds_mm":[],"semantic":{"operation_kind":"sketch_block","mode":Operation["mode"]}}
    if Operation["kind"] == "cut_sweep":
        from math import pi
        Removed=80*pi; Volume=8000-Removed
        return {"body_count":1,"surface_body_count":0,"volume_mm3":Volume,
                "center_of_mass_mm":[20,10,(40000-Removed*(10-8/(3*pi)))/Volume],
                "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"cut_sweep"}}
    if Operation["kind"] == "thin_sweep":
        return {"body_count":1,"surface_body_count":0,"volume_mm3":300,"center_of_mass_mm":[15,5,.5],
                "bounds_mm":[[0,0,0],[30,10,1]],"semantic":{"operation_kind":"thin_sweep"}}
    if Operation["kind"] == "surface_sweep":
        return {"body_count":0,"surface_body_count":1,"volume_mm3":None,"center_of_mass_mm":None,
                "bounds_mm":[[0,0,0],[30,10,0]],"surface_area_mm2":300,"semantic":{"operation_kind":"surface_sweep"}}
    if Operation["kind"] == "boss_sweep":
        from math import pi
        Radius=Normal["parameters"]["diameter_mm"]/2
        return {"body_count":1,"surface_body_count":0,"volume_mm3":30*pi*Radius**2,"center_of_mass_mm":[15,0,0],
                "bounds_mm":[[0,-Radius,-Radius],[30,Radius,Radius]],"semantic":{"operation_kind":"boss_sweep"}}
    if Operation["kind"] == "revolve_surface":
        from math import pi
        return {"body_count":0,"surface_body_count":1,"volume_mm3":None,"center_of_mass_mm":None,
                "bounds_mm":[[-10,-10,0],[10,10,10]],"surface_area_mm2":200*pi,"semantic":{"operation_kind":"revolve_surface"}}
    if Operation["kind"] == "extrude_surface":
        return {"body_count":0,"surface_body_count":1,"volume_mm3":None,"center_of_mass_mm":None,
                "bounds_mm":[[0,0,0],[40,0,10]],"surface_area_mm2":400,"semantic":{"operation_kind":"extrude_surface"}}
    if Operation["kind"] == "thicken_surface":
        Thickness=Normal["parameters"]["thickness_mm"]
        return {"body_count":1,"volume_mm3":800*Thickness,"center_of_mass_mm":[20,10,Thickness/2],
                "bounds_mm":[[0,0,0],[40,20,Thickness]],"semantic":{"operation_kind":"thicken_surface"}}
    if Operation["kind"] == "extend_surface":
        Distance=Normal["parameters"]["distance_mm"]
        return {"body_count":0,"surface_body_count":1,"volume_mm3":None,"center_of_mass_mm":None,
                "bounds_mm":[[0,0,0],[40+Distance,20,0]],"surface_area_mm2":(40+Distance)*20,"semantic":{"operation_kind":"extend_surface"}}
    if Operation["kind"] == "offset_surface":
        Distance=Normal["parameters"]["distance_mm"]
        return {"body_count":0,"surface_body_count":2,"volume_mm3":None,"center_of_mass_mm":None,
                "bounds_mm":[[0,0,0],[40,20,Distance]],"surface_area_mm2":1600,"semantic":{"operation_kind":"offset_surface"}}
    if Operation["kind"] == "planar_surface":
        Width=Normal["parameters"]["width_mm"]
        return {"body_count":0,"surface_body_count":1,"volume_mm3":None,"center_of_mass_mm":None,
                "bounds_mm":[[0,0,0],[Width,20,0]],"surface_area_mm2":Width*20,"semantic":{"operation_kind":"planar_surface"}}
    if Operation["kind"] == "convert_face_edges":
        return {"body_count":1,"surface_body_count":0,"volume_mm3":8000,"center_of_mass_mm":[20,10,5],
                "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"convert_face_edges"}}
    if Operation["kind"] == "face_sketch":
        return {"body_count":1,"surface_body_count":0,"volume_mm3":8000,"center_of_mass_mm":[20,10,5],
                "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"face_sketch"}}
    if Operation["kind"] == "face_delete":
        Delete=Operation["mode"]=="delete"
        return {"body_count":0 if Delete else 1,"surface_body_count":1 if Delete else 0,
                "volume_mm3":None if Delete else 8000,"center_of_mass_mm":None if Delete else [20,10,5],
                "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"face_delete","mode":Operation["mode"]}}
    if Operation["kind"] == "face_edit":
        from CaptureTools.Catalogue.Recipes.ExpectedFaceEdit import ExpectedFaceEdit
        return ExpectedFaceEdit(Normal)
    if Operation["kind"] == "feature_pattern":
        from CaptureTools.Catalogue.Recipes.ExpectedPattern import ExpectedPattern
        return ExpectedPattern(Normal)
    if Operation["kind"] == "fixed_fillet":
        from CaptureTools.Catalogue.Recipes.ExpectedFixedFillet import ExpectedFixedFillet
        return ExpectedFixedFillet(Normal)
    if Operation["kind"] == "fixed_chamfer":
        from CaptureTools.Catalogue.Recipes.ExpectedFixedChamfer import ExpectedFixedChamfer
        return ExpectedFixedChamfer(Normal)
    if Operation["kind"] == "body_operation":
        from CaptureTools.Catalogue.Recipes.ExpectedBodyOps import ExpectedBodyOps
        return ExpectedBodyOps(Normal)
    if Operation["kind"] == "combine":
        from CaptureTools.Catalogue.Recipes.ExpectedCombine import ExpectedCombine
        return ExpectedCombine(Normal)
    if Operation["kind"] == "reference":
        from CaptureTools.Catalogue.Recipes.ReferenceProgram import ReferenceCase
        from CaptureTools.Catalogue.SolidWorks.Reference.ReferenceExpect import ReferenceExpect

        return ReferenceExpect(ReferenceCase(Normal))
    if Operation["kind"] == "sketch_relation":
        from CaptureTools.Catalogue.Recipes.ExpectedRelation import ExpectedRelation

        return ExpectedRelation(Normal)
    if Operation["kind"] == "sketch":
        from CaptureTools.Catalogue.Recipes.SketchGeometry import SketchGeometry

        return {
            "body_count": 0,
            "volume_mm3": None,
            "center_of_mass_mm": None,
            "bounds_mm": [],
            "sketch": SketchGeometry(Normal["recipe"], Normal["parameters"]),
            "semantic": {
                "operation_kind": "sketch",
                "effect": "none",
                "basis": Options["basis"],
            },
        }
    if Operation["kind"] == "mirror_body":
        Expected = ExpectedMirror(Program)
    elif Operation["kind"] == "draft_neutral":
        Expected = ExpectedDraft(Program)
    elif Operation["kind"] == "scale_body":
        Expected = ExpectedScale(Program)
    elif Operation["kind"] == "move_body":
        Expected = ExpectedMove(Program)
    elif Operation["kind"] == "shell":
        Expected = ExpectedShell(Program)
    elif Operation["kind"] == "simple_hole":
        Expected = ExpectedHole(Program)
    elif Operation["kind"] == "chamfer":
        Expected = ExpectedChamfer(Program)
    elif Operation["kind"] == "fillet":
        Expected = ExpectedFillet(Program)
    elif Operation["kind"] == "revolve":
        Expected = ExpectedRevolve(Program)
    else:
        Expected = ExpectedExtrude(Program, Options["direction"])
        Axes = KRecipeAxes[Options["basis"]]
        Center = Expected["center_of_mass_mm"]
        Expected["center_of_mass_mm"] = [
            sum(Center[Local] * Axes[Local][World] for Local in range(3))
            for World in range(3)
        ]
        Corners = product(*zip(*Expected["bounds_mm"], strict=True))
        Points = [
            [
                sum(Point[Local] * Axes[Local][World] for Local in range(3))
                for World in range(3)
            ]
            for Point in Corners
        ]
        Expected["bounds_mm"] = [
            [min(Point[Axis] for Point in Points) for Axis in range(3)],
            [max(Point[Axis] for Point in Points) for Axis in range(3)],
        ]
    Expected["semantic"] = {
        "profile_kind": Program["profile"]["kind"],
        "profile_support": Program["profile"]["support"],
        "operation_kind": Operation["kind"],
        "effect": Operation["effect"],
        "extent_kind": Operation["end"]["kind"],
        "basis": Options["basis"],
        "direction": Options["direction"],
        "start_offset_mm": (
            -Operation["start"]["offset_mm"]
            if Operation["start"]["reverse"]
            else Operation["start"]["offset_mm"]
        ),
        "thin_side": None if Operation["thin"] is None else Operation["thin"]["side"],
        "end_reference": (
            "EndPlane" if Operation["end"]["kind"] == "up_to_plane" else None
        ),
        "angles_deg": [Operation["angle1_deg"], Operation["angle2_deg"]],
    }
    if Operation["kind"] == "chamfer":
        Expected["semantic"]["chamfer_angle_deg"] = Operation["angle_deg"]
    return Expected

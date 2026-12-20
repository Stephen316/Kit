# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.


# native consumers receive explicit typed geometry extents owners and references instead of recipe switches
def RecipeProgram(CaseValue, Descriptor):
    if Descriptor["operation"] == "feature_insert":
        from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import insert_program

        return insert_program(CaseValue, Descriptor)
    if "document_kind" in Descriptor:
        return DocumentProgram(CaseValue, Descriptor)
    if Descriptor["operation"] in ("sheet_base", "sheet_parameters", "sheet_tab", "sheet_convert", "sheet_cross_break", "sheet_edge_flange", "sheet_flat_pattern", "sheet_flat_config", "sheet_fold_operation", "sheet_break_corner", "sheet_sketched_bend", "sheet_jog"):
        from CaptureTools.Catalogue.Recipes.SheetProgram import SheetProgram
        return SheetProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "sketch_block":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"block_rectangle","width_mm":10,"height_mm":5},
                "operation":{"kind":"sketch_block","mode":"instances" if CaseValue["recipe"]=="sk-block-instance" else "definition","effect":"none","feature_name":"Tab"},"bindings":{}}
    if Descriptor["operation"] == "thin_sweep":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"sweep_lines","profile_length_mm":10,"path_length_mm":30},
                "operation":{"kind":"thin_sweep","thickness_mm":1,"effect":"none","feature_name":"ThinSweepFeature"},"bindings":{}}
    if Descriptor["operation"] == "surface_sweep":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"sweep_lines","profile_length_mm":10,"path_length_mm":30},
                "operation":{"kind":"surface_sweep","effect":"none","feature_name":"SurfaceSweepFeature"},"bindings":{}}
    if Descriptor["operation"] == "boss_sweep":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"sweep_circle","diameter_mm":CaseValue["parameters"]["diameter_mm"],"path_length_mm":30},
                "operation":{"kind":"boss_sweep","effect":"none","feature_name":"SweepFeature"},
                "bindings":{"diameter_mm":{"owner":"SweepProfile","field":"profile.diameter_mm"}}}
    if Descriptor["operation"] == "revolve_surface":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"radial_line","radius_mm":10,"height_mm":10},
                "operation":{"kind":"revolve_surface","angle_deg":360,"effect":"none","feature_name":"RevolvedSurfaceFeature"},"bindings":{}}
    if Descriptor["operation"] == "extrude_surface":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"open_line","length_mm":40},
                "operation":{"kind":"extrude_surface","depth_mm":10,"effect":"none","feature_name":"ExtrudedSurfaceFeature"},"bindings":{}}
    if Descriptor["operation"] == "thicken_surface":
        from CaptureTools.Catalogue.Recipes.SurfaceThickenProgram import SurfaceThickenProgram
        return SurfaceThickenProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "extend_surface":
        from CaptureTools.Catalogue.Recipes.SurfaceExtendProgram import SurfaceExtendProgram
        return SurfaceExtendProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "offset_surface":
        from CaptureTools.Catalogue.Recipes.SurfaceOffsetProgram import SurfaceOffsetProgram
        return SurfaceOffsetProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "planar_surface":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"rectangle","width_mm":CaseValue["parameters"]["width_mm"],"height_mm":20},
                "operation":{"kind":"planar_surface","effect":"none","feature_name":"PlanarSurfaceFeature"},
                "bindings":{"width_mm":{"owner":"SurfaceProfile","field":"profile.width_mm"}}}
    if Descriptor["operation"] in ("face_edit", "face_delete", "face_sketch", "center_of_mass_reference", "convert_face_edges", "cut_sweep"):
        from CaptureTools.Catalogue.Recipes.FaceEditProgram import FaceEditProgram
        return FaceEditProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "circular_loft":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"loft_circles","recipe":CaseValue["recipe"]},
                "operation":{"kind":"circular_loft","method":CaseValue["recipe"].split("-",1)[1],"effect":"none","feature_name":"CircularLoftFeature"},"bindings":{}}
    if Descriptor["operation"] == "square_patch":
        return {"schema":1,"recipe_sha256":Descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"patch_square","recipe":CaseValue["recipe"]},
                "operation":{"kind":"square_patch","method":"filled" if CaseValue["recipe"]=="surface-filled" else "boundary","effect":"none","feature_name":"PatchFeature"},"bindings":{}}
    if Descriptor["operation"] in ("loft_pair","boundary_pair"):
        from CaptureTools.Catalogue.Recipes.LoftProgram import LoftProgram
        return LoftProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "reference_curve":
        from CaptureTools.Catalogue.Recipes.CurveProgram import CurveProgram
        return CurveProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "guided_pattern":
        from CaptureTools.Catalogue.Recipes.GuidedPatternProgram import GuidedPatternProgram
        return GuidedPatternProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "feature_pattern":
        from CaptureTools.Catalogue.Recipes.PatternProgram import PatternProgram
        return PatternProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "fixed_fillet":
        from CaptureTools.Catalogue.Recipes.FixedFilletProgram import FixedFilletProgram
        return FixedFilletProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "fixed_chamfer":
        from CaptureTools.Catalogue.Recipes.FixedChamferProgram import FixedChamferProgram
        return FixedChamferProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "body_operation":
        from CaptureTools.Catalogue.Recipes.BodyOpsProgram import BodyOpsProgram
        return BodyOpsProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "combine":
        from CaptureTools.Catalogue.Recipes.CombineProgram import CombineProgram
        return CombineProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "reference":
        from CaptureTools.Catalogue.Recipes.ReferenceProgram import ReferenceProgram

        return ReferenceProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "sketch_relation":
        from CaptureTools.Catalogue.Recipes.RelationProgram import RelationProgram

        return RelationProgram(CaseValue, Descriptor)
    if Descriptor["operation"] == "sketch":
        from CaptureTools.Catalogue.Recipes.SketchProgram import SketchProgram

        return SketchProgram(CaseValue, Descriptor)
    Parameters, Options = CaseValue["parameters"], CaseValue["options"]
    HoleHeight = Options.get("seed_height_mm", 10.0) if Descriptor["operation"] == "simple_hole" else 10.0
    Profile = {
        "kind": Descriptor["profile"],
        "support": "plane",
        "origin_mm": [0.0, 0.0, 0.0],
    }
    if Descriptor["operation"] == "mirror_body":
        Profile.update(width_mm=Parameters["seed_width_mm"], height_mm=20.0)
    elif Descriptor["operation"] in ("fillet", "chamfer", "shell", "move_body", "scale_body", "draft_neutral"):
        Profile.update(width_mm=40.0, height_mm=20.0)
    elif Profile["kind"] == "rectangle":
        Profile.update(
            width_mm=Parameters["width_mm"], height_mm=Parameters["height_mm"]
        )
    elif Profile["kind"] == "radial_rectangle":
        Profile.update(
            inner_radius_mm=Parameters["inner_radius_mm"],
            outer_radius_mm=Parameters["outer_radius_mm"],
            height_mm=Parameters["height_mm"],
        )
    elif Descriptor["operation"] == "simple_hole":
        Profile.update(support="seed_top_face", origin_mm=[10.0, 10.0, HoleHeight], diameter_mm=Parameters["diameter_mm"])
    elif Profile["kind"] == "circle":
        Profile.update(
            support="seed_top_face",
            origin_mm=[20.0, 10.0, 10.0],
            diameter_mm=Parameters["diameter_mm"],
        )
    elif Descriptor["operation"] == "revolve":
        Profile.update(
            axis="v",
            origin_mm=[Parameters["radius_mm"], 0.0, 0.0],
            radius_mm=Parameters["radius_mm"],
            length_mm=Parameters["height_mm"],
        )
    else:
        Profile.update(axis="u", length_mm=Parameters["length_mm"])
    Seed = None
    if Descriptor["seed"] == "block":
        Seed = {"kind": "block", "width_mm": 40.0, "depth_mm": 20.0, "height_mm": 10.0}
    elif Descriptor["seed"] == "cylinder":
        Seed = {"kind": "cylinder", "diameter_mm": 20.0, "height_mm": 10.0}
    if Descriptor["operation"] == "simple_hole":
        Seed["height_mm"] = HoleHeight
    if Descriptor["operation"] == "mirror_body":
        Seed["width_mm"] = Parameters["seed_width_mm"]
    Offset = Parameters.get("offset_mm", 0.0)
    Start = {
        "kind": "offset" if "offset_mm" in Parameters else "sketch_plane",
        "offset_mm": abs(Offset),
        "reverse": Offset < 0,
    }
    End = {
        "kind": Descriptor["extent"],
        "depth1_mm": Parameters.get("depth1_mm", Parameters.get("depth_mm", 0.0)),
        "depth2_mm": Parameters.get("depth2_mm", 0.0),
        "target_z_mm": Parameters.get("plane_z_mm", 0.0),
    }
    Thin = None
    if "thickness_mm" in Parameters and Descriptor["operation"] in ("extrude", "revolve"):
        Side = (
            "outward"
            if Descriptor["operation"] == "revolve"
            else "midplane" if Options["variant"] == "midplane-wall" else "+v"
        )
        Thin = {"thickness_mm": Parameters["thickness_mm"], "side": Side}
    Operation = {
        "kind": Descriptor["operation"],
        "effect": Descriptor["effect"],
        "feature_name": "RecipeFeature",
        "start": Start,
        "end": End,
        "angle1_deg": Parameters.get("angle1_deg", Parameters.get("angle_deg", 0.0)),
        "angle2_deg": Parameters.get("angle2_deg", 0.0),
        "thin": Thin,
    }
    if Descriptor["operation"] == "mirror_body":
        Operation.update(plane="YZ", merge=False, knit=False, mirror_features=False, scope_options=0,
            selector={"kind":"single_seed_body", "seed_owner":"SeedFeature", "body_name":"SeedBody", "plane_owner":"Right Plane"})
    if Descriptor["operation"] == "draft_neutral":
        Operation.update(angle_deg=Parameters["angle_deg"], inward=True,
            tangent_propagation=False, flip_direction=True, allow_reduced_angle=False,
            selector={"kind": "seed_bottom_and_four_sides", "seed_owner": "SeedFeature"})
    if Descriptor["operation"] == "scale_body":
        Operation.update(
            factor=Parameters["factor"],
            uniform=True,
            about="origin",
            selector={"kind": "single_seed_body", "seed_owner": "SeedFeature", "body_name": "SeedBody"},
        )
    if Descriptor["operation"] == "move_body":
        Operation.update(
            dx_mm=Parameters["dx_mm"],
            copy=False,
            rotation_deg=[0.0, 0.0, 0.0],
            selector={"kind": "single_seed_body", "seed_owner": "SeedFeature", "body_name": "SeedBody"},
        )
    if Descriptor["operation"] == "fillet":
        Operation.update(
            radius_mm=Parameters["radius_mm"],
            profile="circular",
            tangent_propagation=Options["variant"] != "tangent-chain-off",
            selector={"kind": "seed_max_uv_vertical", "seed_owner": "SeedFeature"},
        )
    if Descriptor["operation"] == "chamfer":
        Operation.update(
            distance_mm=Parameters["distance_mm"],
            angle_deg=45.0,
            tangent_propagation=False,
            flipped=False,
            selector={"kind": "seed_max_uv_vertical", "seed_owner": "SeedFeature"},
        )
    if Descriptor["operation"] == "shell":
        Operation.update(
            thickness_mm=Parameters["thickness_mm"],
            outward=False,
            selector={"kind": "seed_top_plane", "seed_owner": "SeedFeature"},
        )
    if Descriptor["operation"] == "simple_hole":
        Operation.update(
            diameter_mm=Parameters["diameter_mm"],
            bottom="flat",
            center_mm=[10.0, 10.0, HoleHeight],
            selector={"kind": "seed_top_plane", "seed_owner": "SeedFeature"},
        )
        End.update(kind="through_all" if Options["variant"] == "through-all" else "blind", depth1_mm=Options.get("hole_depth_mm",5.0))
    Bindings = {
        ParamName: {"owner": Owner, "field": Field}
        for ParamName, (Owner, Field) in Descriptor["native_fields"].items()
    }
    return {
        "schema": 1,
        "recipe_sha256": Descriptor["written_recipe_sha256"],
        "seed": Seed,
        "profile": Profile,
        "operation": Operation,
        "bindings": Bindings,
    }


def DocumentProgram(CaseValue, Descriptor):
    Parameters = CaseValue["parameters"]
    Kind = Descriptor["document_kind"]
    if Kind == "assembly":
        result = {"schema": 1, "document_kind": Kind, "components": [
            {"parameter": "first_component", "position_mm": [0.0, 0.0, 0.0]},
            {"parameter": "second_component", "position_mm": [Parameters["offset_mm"], 0.0, 5.0 if CaseValue["recipe"] == "assembly-coincident-face-qualification" else 0.0]},
        ]}
        if CaseValue["recipe"] == "assembly-concentric-face-qualification":
            result["components"][1]["position_mm"] = [-10.0, 0.0, Parameters["offset_mm"]]
        if "fixed" in Parameters:
            result["components"][0]["fixed"]=True
            result["components"][1]["fixed"]=Parameters["fixed"]["value"]
        return result
    FirstAngle = Parameters["orientation"]["value"] == "first_angle"
    return {"schema": 1, "document_kind": Kind, "model_parameter": "model", "sheets": [{
        "name": Parameters["sheet_name"]["value"], "width_m": 0.297, "height_m": 0.210,
        "scale": Parameters["scale"], "projection": Parameters["orientation"]["value"],
        "show_hidden": Parameters["show_hidden"]["value"], "views": [
            {"name": "Front", "orientation": "front", "position_m": [0.08, 0.12]},
            {"name": "Top", "orientation": "top", "position_m": [0.08, 0.19 if FirstAngle else 0.05]},
            {"name": "Right", "orientation": "right", "position_m": [0.02 if FirstAngle else 0.19, 0.12]},
        ]}] }

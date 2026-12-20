# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isclose

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckProgramOps import CheckProgramOps
from CaptureTools.Catalogue.SolidWorks.CheckProfile import CheckProfile
from CaptureTools.Catalogue.SolidWorks.CheckFillet import CheckFilletSeed


# written recipes require measured native semantics beyond coincident solid geometry
def CheckProgramShape(CaseValue, Observed, *, as_built=False, rebuilt_archive=None):
    if CaseValue["options"]["program"]["operation"]["kind"] == "feature_insert":
        from CaptureTools.Catalogue.SolidWorks.CheckFeatureInsert import CheckFeatureInsert
        return CheckFeatureInsert(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_fold_operation":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetFold import CheckSheetFold
        return CheckSheetFold(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_flat_config":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetFlatConfig import CheckSheetFlatConfig
        return CheckSheetFlatConfig(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_flat_pattern":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetFlatPattern import CheckSheetFlatPattern
        return CheckSheetFlatPattern(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_edge_flange":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetEdgeFlange import CheckSheetEdgeFlange
        return CheckSheetEdgeFlange(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "circular_loft":
        from CaptureTools.Catalogue.SolidWorks.CheckCircularLoft import CheckCircularLoft
        return CheckCircularLoft(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "square_patch":
        from CaptureTools.Catalogue.SolidWorks.CheckSquarePatch import CheckSquarePatch
        return CheckSquarePatch(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] in ("loft_pair","boundary_pair"):
        from CaptureTools.Catalogue.SolidWorks.CheckLoftPair import CheckLoftPair
        return CheckLoftPair(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "reference_curve":
        from CaptureTools.Catalogue.SolidWorks.CheckReferenceCurve import CheckReferenceCurve, CheckCurveSnapshotContinuity
        if "curve_segment_snapshot" in Observed:
            if rebuilt_archive is None:
                raise ValueError("saved curve snapshot lacks a direct rebuilt archive witness")
            CheckReferenceCurve(CaseValue, rebuilt_archive)
            CheckCurveSnapshotContinuity(Observed, rebuilt_archive)
        return CheckReferenceCurve(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "guided_pattern":
        from CaptureTools.Catalogue.SolidWorks.CheckGuidedPattern import CheckGuidedPattern
        return CheckGuidedPattern(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sketch_block":
        from CaptureTools.Catalogue.SolidWorks.CheckSketchBlock import CheckSketchBlock
        return CheckSketchBlock(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "cut_sweep":
        from CaptureTools.Catalogue.SolidWorks.CheckCutSweep import CheckCutSweep
        return CheckCutSweep(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "thin_sweep":
        from CaptureTools.Catalogue.SolidWorks.CheckThinSweep import CheckThinSweep
        return CheckThinSweep(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "surface_sweep":
        from CaptureTools.Catalogue.SolidWorks.CheckSurfaceSweep import CheckSurfaceSweep
        return CheckSurfaceSweep(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "boss_sweep":
        from CaptureTools.Catalogue.SolidWorks.CheckBossSweep import CheckBossSweep
        return CheckBossSweep(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "revolve_surface":
        from CaptureTools.Catalogue.SolidWorks.CheckRevolveSurface import CheckRevolveSurface
        return CheckRevolveSurface(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "extrude_surface":
        from CaptureTools.Catalogue.SolidWorks.CheckExtrudeSurface import CheckExtrudeSurface
        return CheckExtrudeSurface(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "thicken_surface":
        from CaptureTools.Catalogue.SolidWorks.CheckThickenSurface import CheckThickenSurface
        return CheckThickenSurface(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "extend_surface":
        from CaptureTools.Catalogue.SolidWorks.CheckExtendSurface import CheckExtendSurface
        return CheckExtendSurface(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "offset_surface":
        from CaptureTools.Catalogue.SolidWorks.CheckOffsetSurface import CheckOffsetSurface
        return CheckOffsetSurface(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "planar_surface":
        from CaptureTools.Catalogue.SolidWorks.CheckPlanarSurface import CheckPlanarSurface
        return CheckPlanarSurface(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "convert_face_edges":
        from CaptureTools.Catalogue.SolidWorks.CheckConvertFaceEdges import CheckConvertFaceEdges
        return CheckConvertFaceEdges(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "center_of_mass_reference":
        from CaptureTools.Catalogue.SolidWorks.CheckMassReference import CheckMassReference
        return CheckMassReference(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "face_sketch":
        from CaptureTools.Catalogue.SolidWorks.CheckFaceSketch import CheckFaceSketch
        return CheckFaceSketch(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_jog":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetJog import CheckSheetJog
        return CheckSheetJog(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_sketched_bend":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetSketchedBend import CheckSheetSketchedBend
        return CheckSheetSketchedBend(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_break_corner":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetBreakCorner import CheckSheetBreakCorner
        return CheckSheetBreakCorner(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_cross_break":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetCrossBreak import CheckSheetCrossBreak
        return CheckSheetCrossBreak(CaseValue, Observed, as_built=as_built)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_convert":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetConvert import CheckSheetConvert
        return CheckSheetConvert(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sheet_tab":
        from CaptureTools.Catalogue.SolidWorks.CheckSheetTab import CheckSheetTab
        return CheckSheetTab(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] in ("sheet_base", "sheet_parameters"):
        from CaptureTools.Catalogue.SolidWorks.CheckSheetBase import CheckSheetBase
        return CheckSheetBase(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "face_delete":
        from CaptureTools.Catalogue.SolidWorks.CheckFaceDelete import CheckFaceDelete
        return CheckFaceDelete(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "face_edit":
        from CaptureTools.Catalogue.SolidWorks.CheckFaceEdit import CheckFaceEdit
        return CheckFaceEdit(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "feature_pattern":
        from CaptureTools.Catalogue.SolidWorks.CheckPattern import CheckPattern
        return CheckPattern(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "fixed_fillet":
        from CaptureTools.Catalogue.SolidWorks.CheckFixedFillet import CheckFixedFillet
        return CheckFixedFillet(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "fixed_chamfer":
        from CaptureTools.Catalogue.SolidWorks.CheckFixedChamfer import CheckFixedChamfer
        return CheckFixedChamfer(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "body_operation":
        from CaptureTools.Catalogue.SolidWorks.CheckBodyOps import CheckBodyOps
        return CheckBodyOps(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "combine":
        from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckCombine
        return CheckCombine(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "reference":
        from CaptureTools.Catalogue.SolidWorks.Reference.CheckReference import CheckReference

        return CheckReference(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sketch_relation":
        from CaptureTools.Catalogue.SolidWorks.CheckRelation import CheckRelation

        return CheckRelation(CaseValue, Observed)
    if CaseValue["options"]["program"]["operation"]["kind"] == "sketch":
        from CaptureTools.Catalogue.SolidWorks.CheckSketch import CheckSketch

        return CheckSketch(CaseValue, Observed)
    Expected = ExpectedRecipe(CaseValue)
    Program = CaseValue["options"]["program"]
    Bounds = Expected["bounds_mm"]
    ExpectedBounds = Bounds[0] + Bounds[1]
    if (
        Observed["body_count"] != Expected["body_count"]
        or Observed["surface_body_count"] != 0
        or not isclose(
            Observed["volume_mm3"], Expected["volume_mm3"], rel_tol=1e-9, abs_tol=1e-6
        )
        or len(Observed["center_of_mass_mm"]) != 3
        or len(Observed["bounds_mm"]) != 6
        or any(
            not isclose(Actual, Target, rel_tol=1e-9, abs_tol=1e-6)
            for Actual, Target in zip(
                Observed["center_of_mass_mm"] + Observed["bounds_mm"],
                Expected["center_of_mass_mm"] + ExpectedBounds,
                strict=True,
            )
        )
    ):
        raise ValueError("SOLIDWORKS written recipe body measurements differ")
    Features = Observed["feature_tree"]
    if not Features or any(
        Feature["suppressed"] is not False
        or Feature["error_code"] != 0
        or Feature["warning"] is not False
        for Feature in Features
    ):
        raise ValueError("SOLIDWORKS written recipe has an unhealthy native feature")
    Names = [Feature["name"] for Feature in Features]
    Required = {"Origin", "RecipeFeature"}
    if Program["operation"]["kind"] not in ("fillet", "chamfer", "shell", "move_body", "scale_body", "draft_neutral", "mirror_body"):
        Required.add("RecipeProfile")
    if Program["seed"] is not None:
        Required |= {"SeedProfile", "SeedFeature"}
    if Program["operation"]["end"]["kind"] == "up_to_plane":
        Required.add("EndPlane")
    if len(Names) != len(set(Names)) or not Required <= set(Names):
        raise ValueError("SOLIDWORKS written recipe lacks native feature owners")
    CheckProfile(CaseValue, Observed)
    if Program["operation"]["kind"] in ("fillet", "chamfer", "simple_hole", "shell", "move_body", "scale_body", "draft_neutral", "mirror_body"):
        CheckFilletSeed(Program, Observed, ("SeedBody", "MirrorBody") if Program["operation"]["kind"] == "mirror_body" else ("SeedBody",))
    CheckProgramOps(CaseValue, Observed)
    Bindings = Observed["parameter_bindings"]
    if set(Bindings) != set(CaseValue["parameters"]):
        raise ValueError("SOLIDWORKS written recipe lacks driving parameter witnesses")
    for ParamName, ParamValue in CaseValue["parameters"].items():
        Binding = Bindings[ParamName]
        Contract = Program["bindings"][ParamName]
        if (
            Binding["owner"] != Contract["owner"]
            or Binding["field"] != Contract["field"]
            or not isclose(Binding["value"], ParamValue, rel_tol=1e-9, abs_tol=1e-7)
        ):
            raise ValueError("SOLIDWORKS native parameter owner or value differs")
    ExpectedUnits = 3 if CaseValue["options"]["variant"] == "units-inch" else 5
    if Observed["units_code"] != ExpectedUnits:
        raise ValueError("SOLIDWORKS written recipe display unit witness differs")

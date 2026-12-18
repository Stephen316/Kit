# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe
from CaptureTools.Catalogue.SolidWorks.CheckSheetEdgeFlange import CheckSheetEdgeFlange
from CaptureTools.Catalogue.SolidWorks.CheckSheetFlatPattern import CheckSheetFlatPattern


def CheckSheetFlatConfig(case, observed):
    CheckSheetFlatPattern(case, observed)
    configs=observed["configurations"]
    if (observed["configuration"]!="FlatDerived" or configs["names"]!=["BentBase","FlatDerived"]
            or configs["parent_name"]!="BentBase" or configs["parent_is_derived"] is not False
            or configs["derived_name"]!="FlatDerived" or configs["derived_is_derived"] is not True
            or configs["derived_parent"]!="BentBase" or configs["flat_suppressed"] is not False
            or configs["bent_suppressed"] is not True or configs["bent"]["configuration"]!="BentBase"):
        raise ValueError("flat configuration ancestry or state differs")
    CheckSheetEdgeFlange(CompileRecipe({"recipe":"sm-edge-flange"}),configs["bent"])

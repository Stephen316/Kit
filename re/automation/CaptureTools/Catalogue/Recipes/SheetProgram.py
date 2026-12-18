# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

def SheetProgram(case, descriptor):
    return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":None,
            "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
            "operation":{"kind":"sheet_base","thickness_mm":case["parameters"]["thickness_mm"],"radius_mm":1,"k_factor":.5,
                         "effect":"none","feature_name":"RecipeFeature"},
            "bindings":{"thickness_mm":{"owner":"RecipeFeature","field":"sheet.thickness"}}}

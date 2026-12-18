# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS={"loft-thin":"0744fa9a06bd847b4cc2e995a89e1e4a44c9336bf96f0df1c90d61da3f0bd94c",
      "loft-centerline":"32cce03eb73e9f4d7cc58352735bc79a39199993f8bc0b83f3c937ce31f6bca5"}
KCircularLoftBuilders={name:{"applications":("solidworks",),"modes":("qualification",),"profile":"loft_circles",
    "operation":"circular_loft","extent":"none","effect":"none","seed":None,"defaults":{},"units":{},"domains":{},"native_fields":{},
    "basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),
    "written_edit":None,"written_recipe_sha256":pin} for name,pin in PINS.items()}

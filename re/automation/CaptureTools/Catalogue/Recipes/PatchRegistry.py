# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS={"surface-filled":"4c86c2a01174737551a8feeb4cacf7b7fb67af56fb388f52fdfa4078acb4a1ff",
      "boundary-surface":"318aa7391a3761cdf311846c97173e6a5d5f2f3cdb2b7bf6f5ab2249a8cd6599"}
KPatchBuilders={name:{"applications":("solidworks",),"modes":("qualification",),"profile":"patch_square",
    "operation":"square_patch","extent":"none","effect":"none","seed":None,"defaults":{},"units":{},"domains":{},"native_fields":{},
    "basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),
    "written_edit":None,"written_recipe_sha256":pin} for name,pin in PINS.items()}

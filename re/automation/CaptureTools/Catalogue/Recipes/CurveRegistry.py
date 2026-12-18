# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS={"curve-helix":"6064e80c45afc9e84f11b9d65ceac5e3b44da5dcaf6cae66dc57f32afcbe6364",
      "curve-spiral":"a9a31895b4135b69cb114090bfe51d505f2780ccf7afb3833bd071abb4acdcc3",
      "curve-xyz":"efc37ad0db29ef2ad35904b7ad3c4b510d63971ddfb90d38c89d3945ee310ac5"}
KCurveBuilders={name:{"applications":("solidworks",),"modes":("qualification",),"profile":"curve_source",
    "operation":"reference_curve","extent":"none","effect":"keeps" if name=="curve-helix" else "none",
    "seed":"cylinder" if name=="curve-helix" else None,"defaults":{},"units":{},"domains":{},"native_fields":{},
    "basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":("variable-pitch","tapered") if name=="curve-helix" else (),
    "written_edit":None,"written_recipe_sha256":pin} for name,pin in PINS.items()}

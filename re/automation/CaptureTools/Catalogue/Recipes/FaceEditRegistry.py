# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS={"move-face":"dce1f4518c399cd0e1d24623288b99fc9a5b3253cebd261c5a3ba8b264a92caf",
      "offset-face":"89c1e8588057e031ca8309e767b52bd026f4c4fa7a5ccfc929b0dc8361d71394"}
KFaceEditBuilders={name:{"applications":("solidworks",),"modes":("qualification",),"profile":"face_seed",
    "operation":"face_edit","extent":"none","effect":"adds","seed":"block",
    "defaults":{("dx_mm" if name=="move-face" else "distance_mm"):(5 if name=="move-face" else 2)},
    "units":{("dx_mm" if name=="move-face" else "distance_mm"):"mm"},
    "domains":{("dx_mm" if name=="move-face" else "distance_mm"):(1.0,10.0)},
    "native_fields":{("dx_mm" if name=="move-face" else "distance_mm"):("RecipeFeature","face.distance")},
    "basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),
    "written_edit":(("dx_mm",8) if name=="move-face" else ("distance_mm",3)),"written_recipe_sha256":pin} for name,pin in PINS.items()}

# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS={"pattern-linear":"d220dc004c988262da12223bea6f50ca9777841a44db3643e1d16301d77d8f44",
      "pattern-circular":"5fa1095ede779e8c895d12d3004c7098d4635b32a6fc765fd7746f4236c2a961"}
KPatternBuilders={name:{"applications":("solidworks",),"modes":("qualification",),"profile":"pattern_seed",
    "operation":"feature_pattern","extent":"none","effect":"adds" if name=="pattern-linear" else "removes",
    "seed":"block" if name=="pattern-linear" else "cylinder","defaults":{"count":3 if name=="pattern-linear" else 4},
    "units":{"count":"count"},"domains":{"count":(2,3) if name=="pattern-linear" else (3,4)},
    "native_fields":{"count":("RecipeFeature","count")},"basis":("XY",),"direction":(1,),
    "supported_variants":(),"unsupported_variants":("two-directions","skip-instance"),
    "written_edit":("count",2 if name=="pattern-linear" else 3),"written_recipe_sha256":pin} for name,pin in PINS.items()}

KPatternBuilders["pattern-mirror"]={"applications":("solidworks",),"modes":("qualification",),"profile":"pattern_seed",
    "operation":"feature_pattern","extent":"none","effect":"adds","seed":"block","defaults":{},"units":{},"domains":{},
    "native_fields":{},"basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),
    "written_edit":None,"written_recipe_sha256":"7044d36a715367d94404e007463841b5799f5c07b4330d31c28aff4f268d5a13"}

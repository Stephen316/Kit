# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS={"loft-boss":"0c646b6d3b2b6a298963ff56d653770154f1f42e678a27a4104969d54e6b2dc8",
      "loft-cut":"fea660905eb7606746851c82ef05b1db2aaa7365e947019be5d5c6e5cc00232d",
      "loft-surface":"51b8006556c54a027601f897824e328aef1b2663dc14d574d0abb00fef7d4f41"}
KLoftBuilders={name:{"applications":("solidworks",),"modes":("qualification",),"profile":"loft_profiles",
    "operation":"loft_pair","extent":"none","effect":"removes" if name=="loft-cut" else "none",
    "seed":"block" if name=="loft-cut" else None,"defaults":{},"units":{},"domains":{},"native_fields":{},
    "basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),
    "written_edit":None,"written_recipe_sha256":pin} for name,pin in PINS.items()}

for _name,_pin in {"boundary-boss":"488b29db835a92600039978ba5e2f06f7b25b0b14588662e71cfead1ab95df91",
                   "boundary-cut":"2b48ce1e4f14007cdfc72241c93f64efea00c3c2c310b3025c559aa600043e36"}.items():
    KLoftBuilders[_name]={"applications":("solidworks",),"modes":("qualification",),"profile":"loft_profiles",
        "operation":"boundary_pair","extent":"none","effect":"removes" if _name=="boundary-cut" else "none",
        "seed":"block" if _name=="boundary-cut" else None,"defaults":{},"units":{},"domains":{},"native_fields":{},
        "basis":("XY",),"direction":(1,),"supported_variants":(),"unsupported_variants":(),"written_edit":None,"written_recipe_sha256":_pin}

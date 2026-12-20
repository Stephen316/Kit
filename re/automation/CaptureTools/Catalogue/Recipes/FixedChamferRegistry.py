# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS = {'chamfer-distance-distance': 'f9954594b1331781940b35829f7d3ee59951aa2a92d0c6b3304b4bb7cf955c7f', 'chamfer-vertex': '1e2928e1ed2682b39b4aa11cb5bcd40fc22a525096f6cd111d9264267285e2db', 'chamfer-offset-face': 'a2e9f55c8bf67850073cb515808177a60082b6cc6b7f038ec99614419bd4cbce', 'chamfer-face-face': '588a3dca0ee09101990f01ef0dabe30642ec646965a1af316722efb8db2e783c'}
KFixedChamferBuilders = {name: {
    "applications": ("solidworks",), "modes": ("qualification",), "profile": "block_seed", "operation": "fixed_chamfer",
    "extent": "none", "effect": "removes", "seed": "block", "defaults": {}, "units": {}, "domains": {}, "native_fields": {},
    "basis": ("XY",), "direction": (1,), "supported_variants": (), "unsupported_variants": ("alternate-chamfer",),
    "written_edit": None, "written_recipe_sha256": pin,
} for name,pin in PINS.items()}

for name in ("chamfer-face-face", "chamfer-offset-face"):
 KFixedChamferBuilders[name].update(
    defaults={"distance_mm": 2.0}, units={"distance_mm": "mm"},
    domains={"distance_mm": (0.5, 4.0)},
    native_fields={"distance_mm": ("RecipeFeature", "face_chamfer.distance")},
    written_edit=None,
)

KChamferStudyPairs = {'chamfer-distance-study-first': [4, 2], 'chamfer-distance-study-second': [3, 1]}
KFixedChamferBuilders['chamfer-distance-study-first'] = {**KFixedChamferBuilders["chamfer-distance-distance"], "written_recipe_sha256": 'f1a8473ebee8bb1c82b04472c964043a7eea216b6002c93ce779f6d7dedf4e1c'}
KFixedChamferBuilders['chamfer-distance-study-second'] = {**KFixedChamferBuilders["chamfer-distance-distance"], "written_recipe_sha256": 'a315111164536f40bd925184cfa167485317e30d93f2056507b80ecf57b10d43'}

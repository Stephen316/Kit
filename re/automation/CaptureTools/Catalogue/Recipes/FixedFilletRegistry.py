# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS = {'fillet-face': '2957cca10799db61ee69333296c0f9c97414b74410ed742c320695264f940299', 'fillet-full-round': '8de61702bfc71a6e43e09a3baeebe47eb8af03849c359cffdefb02c30cce332f', 'fillet-asymmetric': 'fbe0993ef43205afeaade2d8fc0741a4cdf2698e673d60509f6f4612810e8650'}
KFixedFilletBuilders = {name: {
    "applications": ("solidworks",), "modes": ("qualification",), "profile": "block_seed", "operation": "fixed_fillet",
    "extent": "none", "effect": "removes", "seed": "block", "defaults": {}, "units": {}, "domains": {}, "native_fields": {},
    "basis": ("XY",), "direction": (1,), "supported_variants": (), "unsupported_variants": (),
    "written_edit": None, "written_recipe_sha256": pin,
} for name,pin in PINS.items()}

# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS = {"delete-body": "d83e26cdaa80e54bfd7adc4160a5c0452be49177a4afeb9efe01ae22fbc3f37e",
        "copy-body": "5b281808c9c533fcac920a997fc7f3b0b0774463a05f9d4c0dfa2dcc45652f34"}
KBodyOpsBuilders = {name: {
    "applications": ("solidworks",), "modes": ("qualification",), "profile": "body_seed",
    "operation": "body_operation", "extent": "none", "effect": "removes" if name=="delete-body" else "adds",
    "seed": "two_blocks" if name=="delete-body" else "block", "defaults": {}, "units": {}, "domains": {}, "native_fields": {},
    "basis": ("XY",), "direction": (1,), "supported_variants": (), "unsupported_variants": (),
    "written_edit": None, "written_recipe_sha256": pin,
} for name,pin in PINS.items()}

KBodyOpsBuilders["split-body"] = {
    "applications": ("solidworks",), "modes": ("qualification",), "profile": "body_seed",
    "operation": "body_operation", "extent": "none", "effect": "keeps", "seed": "block",
    "defaults": {"split_x_mm":20}, "units": {"split_x_mm":"mm"}, "domains": {"split_x_mm":(5.0,35.0)},
    "native_fields": {"split_x_mm":("SplitPlane","split_x_mm")}, "basis": ("XY",), "direction": (1,),
    "supported_variants": (), "unsupported_variants": (), "written_edit": ("split_x_mm",10),
    "written_recipe_sha256": "0d58df03d9d0def503825963a410ea77c8d72a552a93929d6d96aded945b1fbf",
}

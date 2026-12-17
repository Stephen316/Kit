# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.RelationPins import KRelationPins

KRelationBuilders = {
    Recipe: {
        "applications": ("solidworks",),
        "modes": ("qualification",),
        "profile": "relation_geometry",
        "operation": "sketch_relation",
        "extent": "none",
        "effect": "keeps" if Recipe == "rel-normal" else "none",
        "seed": "block" if Recipe == "rel-normal" else None,
        "defaults": {},
        "units": {},
        "domains": {},
        "native_fields": {},
        "basis": ("XY",),
        "direction": (1,),
        "supported_variants": ("units-inch",),
        "unsupported_variants": (),
        "written_edit": None,
        "written_recipe_sha256": Pin,
    }
    for Recipe, Pin in KRelationPins.items()
}

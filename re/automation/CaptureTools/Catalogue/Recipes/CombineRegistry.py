# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

PINS = {
    "combine-add": "1cdf378ec79705cdeefba69d33fd14e1c7a4dbf9a65d9edf1a0204783ca14542",
    "combine-subtract": "f82292aa7ec6db42e8da66c550160bad275d6d6ba9089821a9d27da12c8071db",
    "combine-common": "37b43336f3006e870c9b2385d733231d5fdbb5c52ac352d906134408fd1fb6e3",
}
KCombineBuilders = {name: {
    "applications": ("solidworks",), "modes": ("qualification",), "profile": "two_blocks",
    "operation": "combine", "extent": "none", "effect": "removes", "seed": "two_blocks",
    "defaults": {}, "units": {}, "domains": {}, "native_fields": {}, "basis": ("XY",), "direction": (1,),
    "supported_variants": (), "unsupported_variants": ("keep-tools", "new-component"),
    "written_edit": None, "written_recipe_sha256": pin,
} for name,pin in PINS.items()}

# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.RelationKinds import KRelationKinds


def ExpectedRelation(CaseValue):
    Solid = CaseValue["recipe"] == "rel-normal"
    return {
        "body_count": 1 if Solid else 0,
        "volume_mm3": 8000 if Solid else None,
        "center_of_mass_mm": [20, 10, 5] if Solid else None,
        "bounds_mm": [[0, 0, 0], [40, 20, 10]] if Solid else [],
        "semantic": {
            "operation_kind": "sketch_relation",
            "relation_type": KRelationKinds[CaseValue["recipe"]],
            "basis": "XY",
            "effect": "keeps" if Solid else "none",
        },
    }

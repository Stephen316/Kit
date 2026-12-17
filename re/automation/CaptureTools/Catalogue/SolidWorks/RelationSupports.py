# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.SolidWorks.CheckSketch import Near, VectorNear
from CaptureTools.Catalogue.SolidWorks.RelationGeometry import AtLine, Require


def CheckRelSupport(Recipe, Profile, Operands):
    Fixes = [Relation for Relation in Profile["relations"] if Relation["type"] == 17]
    RequiredFix = {
        "rel-coincident": "line",
        "rel-midpoint": "line",
        "rel-parallel": "line",
        "rel-perpendicular": "line",
        "rel-collinear": "line",
        "rel-tangent": "circle",
        "rel-concentric": "circle",
        "rel-symmetric": "line",
        "rel-equal-curvature": "arc",
        "rel-fixed": "line",
    }.get(Recipe)
    if RequiredFix:
        Candidates = [Item for Item in Operands if Item["kind"] == RequiredFix]
        if Recipe in ("rel-parallel", "rel-perpendicular", "rel-collinear"):
            Candidates = [
                Item
                for Item in Candidates
                if AtLine(
                    Item,
                    [0, 0, 0],
                    (
                        [20, 10, 0]
                        if Recipe == "rel-parallel"
                        else [10, 0, 0] if Recipe == "rel-collinear" else [20, 0, 0]
                    ),
                )
            ]
        if Recipe == "rel-concentric":
            Candidates = [Item for Item in Candidates if Near(Item["radius_mm"], 10)]
        Require(
            len(Candidates) == 1
            and any(Relation["entities"] == Candidates for Relation in Fixes),
            "fixed reference lost its fixing relation",
        )
    Starts = {
        "rel-horizontal": [[0, 0, 0]],
        "rel-vertical": [[0, 0, 0]],
        "rel-along-axis": [[0, 0, 0]],
        "rel-normal": [[20, 10, 10]],
        "rel-parallel": [[0, 10, 0]],
        "rel-perpendicular": [[10, 0, 0]],
        "rel-equal": [[0, 0, 0], [0, 10, 0]],
        "rel-symmetric": [[5, 5, 0]],
    }.get(Recipe, [])
    for Start in Starts:
        Require(
            any(
                len(Relation["entities"]) == 1
                and Relation["entities"][0]["kind"] == "point"
                and VectorNear(Relation["entities"][0]["position_mm"], Start)
                for Relation in Fixes
            ),
            "fixed operand point lost its fixing relation",
        )
    if Recipe == "rel-tangent":
        Line = next(Item for Item in Operands if Item["kind"] == "line")
        Require(
            any(
                Relation["type"] == 4 and Relation["entities"] == [Line]
                for Relation in Profile["relations"]
            ),
            "tangent line lost its horizontal relation",
        )

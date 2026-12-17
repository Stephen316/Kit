# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isfinite

from CaptureTools.Catalogue.Recipes.ExpectedRelation import ExpectedRelation
from CaptureTools.Catalogue.Recipes.RelationKinds import KRelationKinds
from CaptureTools.Catalogue.SolidWorks.CheckSketch import Near, VectorNear
from CaptureTools.Catalogue.SolidWorks.RelationGeometry import CheckRelationGeo, Require
from CaptureTools.Catalogue.SolidWorks.RelationSupports import CheckRelSupport


def CheckRelation(CaseValue, Observed):
    Require(
        isinstance(Observed, dict)
        and {
            "body_count",
            "surface_body_count",
            "volume_mm3",
            "center_of_mass_mm",
            "feature_tree",
            "sketches",
            "parameter_bindings",
            "units_code",
        }
        <= set(Observed),
        "measurement record is incomplete",
    )
    Recipe = CaseValue["recipe"]
    Expected = ExpectedRelation(CaseValue)
    Require(
        Observed["body_count"] == Expected["body_count"]
        and Observed["surface_body_count"] == 0,
        "body roster differs",
    )
    if Recipe == "rel-normal":
        Require(
            Near(Observed["volume_mm3"], 8000)
            and VectorNear(Observed["center_of_mass_mm"], [20, 10, 5])
            and VectorNear(Observed["bounds_mm"], [0, 0, 0, 40, 20, 10]),
            "seed mass or bounds differ",
        )
    else:
        Require(
            Observed["volume_mm3"] is None and Observed["center_of_mass_mm"] is None,
            "standalone relation contains mass",
        )
    Features = Observed["feature_tree"]
    Names = [Feature["name"] for Feature in Features]
    Required = {"Origin", "Front Plane", "Top Plane", "Right Plane", "RecipeProfile"}
    if Recipe == "rel-normal":
        Required |= {"SeedProfile", "SeedFeature"}
    if Recipe == "rel-pierce":
        Required.add("PierceSupport")
    Require(
        len(Names) == len(set(Names)) and Required <= set(Names),
        "feature owners differ",
    )
    Require(
        all(
            Feature["suppressed"] is False
            and Feature["error_code"] == 0
            and Feature["warning"] is False
            for Feature in Features
        ),
        "feature diagnostics are unhealthy",
    )
    Sketches = Observed["sketches"]
    ExpectedNames = {"RecipeProfile"} | (
        {"SeedProfile"}
        if Recipe == "rel-normal"
        else {"PierceSupport"} if Recipe == "rel-pierce" else set()
    )
    Require(
        len(Sketches) == len(ExpectedNames)
        and {Sketch["name"] for Sketch in Sketches} == ExpectedNames,
        "sketch roster differs",
    )
    Segments = []
    Points = []
    for Sketch in Sketches:
        ThreeD = (
            Sketch["name"] == "RecipeProfile"
            and Recipe in ("rel-normal", "rel-along-axis")
        ) or Sketch["name"] == "PierceSupport"
        Require(
            Sketch["is_3d"] is ThreeD
            and Sketch["support_name"] == (None if ThreeD else "Front Plane")
            and Sketch["support_type"] == (0 if ThreeD else 4),
            "sketch support differs",
        )
        Require(
            Sketch["constraint_status"] in (2, 3)
            and Sketch["fully_defined"] is (Sketch["constraint_status"] == 3),
            "sketch solution is unhealthy",
        )
        Require(
            Sketch["invalid_relation_counts"] == [0, 0, 0],
            "sketch has dangling, overdefining or broken relations",
        )
        for Entity in Sketch["entities"]:
            Require(
                Entity["owner"] == Sketch["name"]
                and type(Entity["length_mm"]) in (int, float)
                and isfinite(Entity["length_mm"])
                and Entity["length_mm"] > 0,
                "entity owner or length differs",
            )
        Segments.extend(Sketch["entities"])
        Points.extend(Sketch["points"])
    Profile = next(Sketch for Sketch in Sketches if Sketch["name"] == "RecipeProfile")
    ExpectedKinds = {
        "rel-coincident": ["line"],
        "rel-horizontal": ["line"],
        "rel-vertical": ["line"],
        "rel-parallel": ["line", "line"],
        "rel-perpendicular": ["line", "line"],
        "rel-tangent": ["circle", "line"],
        "rel-concentric": ["circle", "circle"],
        "rel-equal": ["line", "line"],
        "rel-collinear": ["line", "line"],
        "rel-midpoint": ["line"],
        "rel-symmetric": ["line"],
        "rel-fixed": ["line"],
        "rel-pierce": [],
        "rel-normal": ["line"],
        "rel-equal-curvature": ["arc", "spline"],
        "rel-along-axis": ["line"],
    }[Recipe]
    Require(
        sorted(Entity["kind"] for Entity in Profile["entities"])
        == sorted(ExpectedKinds),
        "profile entity roster differs",
    )
    Require(
        all(
            Entity["construction"] is (Recipe == "rel-symmetric")
            for Entity in Profile["entities"]
        ),
        "construction flags differ",
    )
    Relations = [
        Relation
        for Relation in Profile["relations"]
        if Relation["type"] == KRelationKinds[Recipe]
    ]
    Require(len(Relations) == 1, "requested native relation is missing or repeated")
    Relation = Relations[0]
    Operands = Relation["entities"]
    ExpectedOperands = ExpectedKinds + (
        ["point"]
        if Recipe in ("rel-coincident", "rel-midpoint", "rel-pierce")
        else (
            ["point", "point"]
            if Recipe == "rel-symmetric"
            else ["face"] if Recipe == "rel-normal" else []
        )
    )
    if Recipe == "rel-pierce":
        ExpectedOperands.append("line")
    Require(
        sorted(Entity["kind"] for Entity in Operands) == sorted(ExpectedOperands),
        "relation operand roster differs",
    )
    Require(
        isinstance(Relation["entity_types"], list)
        and len(Relation["entity_types"]) == len(Operands),
        "native operand types are missing",
    )
    Identities = []
    for Operand in Operands:
        if Operand["kind"] == "face":
            continue
        Identity = Operand["kind"], Operand["owner"], tuple(Operand["id"])
        Require(Identity not in Identities, "relation repeats an operand")
        Identities.append(Identity)
        Candidates = Points if Operand["kind"] == "point" else Segments
        Matches = [
            Entity
            for Entity in Candidates
            if Entity["kind"] == Operand["kind"]
            and Entity["owner"] == Operand["owner"]
            and Entity["id"] == Operand["id"]
        ]
        Require(
            len(Matches) == 1 and Matches[0] == Operand,
            "relation operand does not match its measured owner",
        )
        Require(
            Operand["owner"]
            == (
                "PierceSupport"
                if Recipe == "rel-pierce" and Operand["kind"] == "line"
                else "RecipeProfile"
            ),
            "relation references another sketch",
        )
    CheckRelationGeo(Recipe, Operands)
    CheckRelSupport(Recipe, Profile, Operands)
    if Recipe == "rel-pierce":
        Support = next(
            Sketch for Sketch in Sketches if Sketch["name"] == "PierceSupport"
        )
        Require(
            len(Support["entities"]) == 1
            and any(
                Relation["type"] == 17 and Relation["entities"] == Support["entities"]
                for Relation in Support["relations"]
            ),
            "pierce support lost its fixing relation",
        )
    if Recipe == "rel-equal":
        Owner = next(
            Feature for Feature in Features if Feature["name"] == "RecipeProfile"
        )
        Drivers = [
            Dimension
            for Dimension in Owner["dimensions"]
            if Dimension["name"] == "reference_length_mm"
        ]
        Require(
            len(Drivers) == 1
            and Drivers[0]["driven_state"] == 2
            and Near(Drivers[0]["system_value"], 0.02),
            "equal reference dimension differs",
        )
    Require(Observed["parameter_bindings"] == {}, "invented written driving controls")
    Require(
        Observed["units_code"]
        == (3 if CaseValue["options"]["variant"] == "units-inch" else 5),
        "display units differ",
    )

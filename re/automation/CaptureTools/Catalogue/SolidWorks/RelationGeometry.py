# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import hypot

from CaptureTools.Catalogue.SolidWorks.CheckSketch import Near, VectorNear


def Require(Value, Message):
    if not Value:
        raise ValueError("SOLIDWORKS relation " + Message)


def Direction(Line):
    Require(
        Line["kind"] == "line" and Line["length_mm"] > 1e-6,
        "line is missing or degenerate",
    )
    return [
        Second - First
        for First, Second in zip(Line["start_mm"], Line["end_mm"], strict=True)
    ]


def AtLine(Line, First, Second):
    return (
        VectorNear(Line["start_mm"], First) and VectorNear(Line["end_mm"], Second)
    ) or (VectorNear(Line["end_mm"], First) and VectorNear(Line["start_mm"], Second))


def Parallel(First, Second):
    Cross = [
        First[1] * Second[2] - First[2] * Second[1],
        First[2] * Second[0] - First[0] * Second[2],
        First[0] * Second[1] - First[1] * Second[0],
    ]
    return hypot(*Cross) <= 1e-8 * hypot(*First) * hypot(*Second)


def CheckRelationGeo(Recipe, Operands):
    Lines = [Item for Item in Operands if Item["kind"] == "line"]
    Points = [Item["position_mm"] for Item in Operands if Item["kind"] == "point"]
    Circles = [Item for Item in Operands if Item["kind"] == "circle"]
    if Recipe in ("rel-horizontal", "rel-vertical", "rel-along-axis", "rel-normal"):
        Line = Lines[0]
        Delta = Direction(Line)
        Axis = (
            [1, 0, 0]
            if Recipe == "rel-horizontal"
            else [0, 1, 0] if Recipe == "rel-vertical" else [0, 0, 1]
        )
        Require(Parallel(Delta, Axis), "solved line direction differs")
        Start = [20, 10, 10] if Recipe == "rel-normal" else [0, 0, 0]
        Require(
            any(VectorNear(End, Start) for End in (Line["start_mm"], Line["end_mm"])),
            "line lost its fixed start",
        )
        if Recipe == "rel-normal":
            Face = next(Item for Item in Operands if Item["kind"] == "face")
            Require(
                VectorNear(Face["normal"], [0, 0, 1]),
                "normal relation references the wrong face",
            )
            Vertices = Face["vertices_mm"]
            Corners = [[0, 0, 10], [40, 0, 10], [40, 20, 10], [0, 20, 10]]
            Require(
                len(Vertices) == 8
                and all(
                    any(VectorNear(Point, Corner) for Corner in Corners)
                    for Point in Vertices
                )
                and all(
                    any(VectorNear(Point, Corner) for Point in Vertices)
                    for Corner in Corners
                ),
                "normal relation top face differs",
            )
    elif Recipe in ("rel-coincident", "rel-midpoint", "rel-pierce"):
        if Recipe == "rel-pierce":
            Require(
                AtLine(Lines[0], [10, 10, -5], [10, 10, 5])
                and VectorNear(Points[0], [10, 10, 0]),
                "pierce support or solved point differs",
            )
        else:
            Require(
                AtLine(Lines[0], [0, 0, 0], [20, 0, 0]),
                "point relation reference line differs",
            )
            Require(
                Near(Points[0][1], 0) and Near(Points[0][2], 0),
                "point does not lie on reference line",
            )
            if Recipe == "rel-midpoint":
                Require(VectorNear(Points[0], [10, 0, 0]), "midpoint solution differs")
    elif Recipe in ("rel-parallel", "rel-perpendicular", "rel-collinear"):
        Reference = [0, 0, 0], (
            [20, 10, 0]
            if Recipe == "rel-parallel"
            else [10, 0, 0] if Recipe == "rel-collinear" else [20, 0, 0]
        )
        Fixed = [Index for Index, Line in enumerate(Lines) if AtLine(Line, *Reference)]
        Require(len(Fixed) == 1, "fixed reference line differs")
        Delta = Direction(Lines[1 - Fixed[0]])
        Require(
            Parallel(
                Delta,
                (
                    [2, 1, 0]
                    if Recipe == "rel-parallel"
                    else [0, 1, 0] if Recipe == "rel-perpendicular" else [1, 0, 0]
                ),
            ),
            "paired line direction differs",
        )
        if Recipe == "rel-collinear":
            Require(
                all(
                    Near(Point[1], 0) and Near(Point[2], 0)
                    for Point in (
                        Lines[1 - Fixed[0]]["start_mm"],
                        Lines[1 - Fixed[0]]["end_mm"],
                    )
                ),
                "collinear support differs",
            )
    elif Recipe == "rel-fixed":
        Require(AtLine(Lines[0], [3, 4, 0], [13, 4, 0]), "fixed coordinates changed")
    elif Recipe in ("rel-tangent", "rel-concentric"):
        Require(
            any(
                VectorNear(Circle["center_mm"], [0, 0, 0])
                and Near(Circle["radius_mm"], 10)
                for Circle in Circles
            ),
            "fixed circle differs",
        )
        if Recipe == "rel-tangent":
            Require(
                Parallel(Direction(Lines[0]), [1, 0, 0])
                and all(
                    Near(Point[1], 10) and Near(Point[2], 0)
                    for Point in (Lines[0]["start_mm"], Lines[0]["end_mm"])
                ),
                "tangent line solution differs",
            )
        else:
            Require(
                all(VectorNear(Circle["center_mm"], [0, 0, 0]) for Circle in Circles)
                and sorted(round(Circle["radius_mm"], 6) for Circle in Circles)
                == [5, 10],
                "concentric circle solution differs",
            )
    elif Recipe == "rel-equal":
        Require(
            all(Near(Line["length_mm"], 20) for Line in Lines),
            "equal lengths differ from driving reference",
        )
    elif Recipe == "rel-symmetric":
        Require(
            AtLine(Lines[0], [0, -10, 0], [0, 10, 0])
            and Lines[0]["construction"] is True,
            "symmetry axis differs",
        )
        Require(
            len(Points) == 2
            and all(
                any(VectorNear(Point, Expected) for Point in Points)
                for Expected in ([5, 5, 0], [-5, 5, 0])
            ),
            "symmetric point solution differs",
        )
    elif Recipe == "rel-equal-curvature":
        Arc = next(Item for Item in Operands if Item["kind"] == "arc")
        Spline = next(Item for Item in Operands if Item["kind"] == "spline")
        Require(
            VectorNear(Arc["center_mm"], [0, 10, 0])
            and Near(Arc["radius_mm"], 10)
            and any(VectorNear(Arc[End], [0, 0, 0]) for End in ("start_mm", "end_mm")),
            "curvature reference arc differs",
        )
        Joint = [
            End for End in Spline["ends"] if VectorNear(End["position_mm"], [0, 0, 0])
        ]
        Require(
            len(Joint) == 1
            and Near(Joint[0]["curvature_per_mm"], 0.1)
            and Parallel(Joint[0]["tangent_local"], [1, 0, 0]),
            "spline joint curvature or tangent differs",
        )
    else:
        raise ValueError("unbound relation geometry verifier")

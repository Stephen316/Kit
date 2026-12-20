# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import hypot, isclose, isfinite, pi
from json import dumps

from CaptureTools.Catalogue.Recipes.SketchGeometry import SketchGeometry
from CaptureTools.Catalogue.SolidWorks.CheckSketchSupport import CheckStandaloneSupport


def Near(Actual, Expected):
    return (
        type(Actual) in (int, float)
        and isfinite(Actual)
        and isclose(Actual, Expected, rel_tol=1e-9, abs_tol=1e-6)
    )


def VectorNear(Actual, Expected):
    return (
        isinstance(Actual, list)
        and len(Actual) == len(Expected)
        and all(Near(A, B) for A, B in zip(Actual, Expected))
    )


def MatchParabolaLength(Actual, Expected):
    Length = Actual["length_mm"]
    Target = Expected["length_mm"]
    if Near(Length, Target):
        return True
    if type(Length) not in (int, float) or not isfinite(Length) or not isclose(Length, Target, rel_tol=1e-4, abs_tol=1e-6):
        return False
    Evidence = Actual.get("length_diagnostic", {})
    if Evidence.get("status") != "diagnostic":
        return False
    Start, End = Evidence["interval"]
    DomainStart, DomainEnd = Evidence["curve_interval"]
    if (not all(isfinite(Value) for Value in (Start, End, DomainStart, DomainEnd))
            or not DomainStart <= Start < End <= DomainEnd
            or Evidence["interval_source"] not in ("curve_domain", "verified_segment_endpoints")):
        return False
    if Evidence["interval_source"] == "curve_domain" and [Start, End] != [DomainStart, DomainEnd]:
        return False
    Nodes = (0.1834346424956498, 0.5255324099163290, 0.7966664774136267, 0.9602898564975363)
    Weights = (0.3626837833783620, 0.3137066458778873, 0.2223810344533745, 0.1012285362903763)
    Samples = Evidence["samples"]
    if len(Samples) != 48 or any(Sample["panels"] not in (2, 4) for Sample in Samples):
        return False
    Integrals = []
    for Panels, Field in ((2, "two_panel_mm"), (4, "four_panel_mm")):
        Half = (End-Start)/(2*Panels)
        Rows = [Sample for Sample in Samples if Sample["panels"] == Panels]
        Grid = [(Start+Half*(2*Panel+1+Sign*Node), Half*Weight)
                for Panel in range(Panels) for Node, Weight in zip(Nodes, Weights) for Sign in (-1, 1)]
        if len(Rows) != len(Grid):
            return False
        Integral = 0
        for Sample, (Parameter, Weight) in zip(Rows, Grid):
            Derivative = Sample["derivative_m"]
            Point = Sample["point_m"]
            if (not Start < Sample["parameter"] < End
                    or not isclose(Sample["parameter"], Parameter, rel_tol=1e-12, abs_tol=1e-15)
                    or not isclose(Sample["weight"], Weight, rel_tol=1e-12)
                    or len(Derivative) != 3 or len(Point) != 3
                    or not all(isfinite(Value) for Value in Derivative + Point)):
                return False
            Speed = hypot(*Derivative)
            if Speed <= 0:
                return False
            Integral += Weight*Speed*1000
        if not Near(Evidence[Field], Integral):
            return False
        Integrals.append(Integral)
    return (Near(Integrals[0], Integrals[1]) and Near(Integrals[1], Target)
            and Near(Evidence["difference_mm"], abs(Integrals[0]-Integrals[1])))


def MatchEntity(Actual, Expected):
    if Expected["kind"] == "spline":
        Fit = Actual.get("fit_points_mm", [])
        Closest = Actual.get("closest_points_mm", [])
        return (Actual.get("kind") == "spline" and Actual.get("construction") is False
                and type(Actual.get("length_mm")) in (int,float) and isfinite(Actual["length_mm"]) and Actual["length_mm"] > 0
                and len(Fit) == len(Closest) == len(Expected["fit_points_mm"])
                and all(VectorNear(F, E) and VectorNear(C, E) for F, C, E in zip(Fit, Closest, Expected["fit_points_mm"])))
    if (
        Actual["kind"] != Expected["kind"]
        or Actual["construction"] is not Expected["construction"]
        or not (
            (Expected["kind"] == "parabola" and MatchParabolaLength(Actual, Expected))
            or (Expected["kind"] != "parabola" and Near(Actual["length_mm"], Expected["length_mm"]))
            # native elliptical curve length is a numerical integral
            or (Expected["kind"] == "ellipse" and isclose(Actual["length_mm"], Expected["length_mm"], rel_tol=1e-7))
        )
    ):
        return False
    if Expected["kind"] in ("ellipse", "parabola"):
        Fields = ("center_mm", "major_mm", "minor_mm") if Expected["kind"] == "ellipse" else ("apex_mm", "focus_mm")
        if not all(VectorNear(Actual.get(Name), Expected[Name]) for Name in Fields):
            return False
        if "start_mm" not in Expected:
            return True
        return (VectorNear(Actual.get("start_mm"), Expected["start_mm"]) and VectorNear(Actual.get("end_mm"), Expected["end_mm"])) or (
            VectorNear(Actual.get("end_mm"), Expected["start_mm"]) and VectorNear(Actual.get("start_mm"), Expected["end_mm"]))
    if Expected["kind"] == "line":
        return (
            VectorNear(Actual["start_mm"], Expected["start_mm"])
            and VectorNear(Actual["end_mm"], Expected["end_mm"])
        ) or (
            VectorNear(Actual["end_mm"], Expected["start_mm"])
            and VectorNear(Actual["start_mm"], Expected["end_mm"])
        )
    if not VectorNear(Actual["center_mm"], Expected["center_mm"]) or not Near(
        Actual["radius_mm"], Expected["radius_mm"]
    ):
        return False
    if Expected["kind"] == "circle":
        return True
    if "midpoint_mm" in Expected and not VectorNear(Actual.get("midpoint_mm"), Expected["midpoint_mm"]):
        return False
    return (
        VectorNear(Actual["start_mm"], Expected["start_mm"])
        and VectorNear(Actual["end_mm"], Expected["end_mm"])
    ) or (
        VectorNear(Actual["end_mm"], Expected["start_mm"])
        and VectorNear(Actual["start_mm"], Expected["end_mm"])
    )


def CheckFixedConic(Sketch, Entity, Measured, RequirePointIds=False):
    ShapePoints = ("focus", "apex") if Entity["kind"] == "parabola" else ("center", "major", "minor")
    Roles = (*ShapePoints, "start", "end")
    if RequirePointIds or any(Role + "_id" in Measured for Role in Roles):
        ById = {}
        for Role in Roles:
            Index = tuple(Measured[Role + "_id"])
            Position = Measured[Role + "_mm"]
            if Index in ById and not VectorNear(Position, ById[Index]):
                raise ValueError("fixed conic point identity has inconsistent positions")
            ById[Index] = Position
        Defining = list(ById.items())
    else:
        Defining = [(None, Entity[Role + "_mm"]) for Role in Roles]
    Origin = [0, 0, 0]
    Records = {tuple(Point["id"]): Point["position_mm"] for Point in Sketch["point_records"]}
    Held = set()
    for Relation in Sketch["relations"]:
        Operands = Relation["entities"]
        if Relation["type"] == 17 and len(Operands) == 1:
            Point = Operands[0]
            Position = Point.get("point_local_mm")
            Index = tuple(Point["id"])
            if Index not in Held and Index in Records and VectorNear(Position, Records[Index]):
                Match = next((I for I, (OwnerId, Target) in enumerate(Defining)
                              if OwnerId in (None, Index) and not VectorNear(Target, Origin)
                              and VectorNear(Position, Target)), None)
                if Match is not None:
                    Held.add(Index)
                    Defining.pop(Match)
                    continue
        if Relation["type"] == 9 and len(Operands) == 2:
            PointIds = [tuple(Point["id"]) for Point in Operands if VectorNear(Point.get("point_local_mm"), Origin)]
            Anchored = [Index for Index in PointIds if Index in Records and VectorNear(Records[Index], Origin)]
            if len(PointIds) == 2 and len(Anchored) == 1 and Anchored[0] not in Held:
                Match = next((I for I, (OwnerId, Target) in enumerate(Defining)
                              if OwnerId in (None, Anchored[0]) and VectorNear(Target, Origin)), None)
                if Match is not None:
                    Held.add(Anchored[0])
                    Defining.pop(Match)
                    continue
        raise ValueError("fixed conic relation does not bind its defining points")
    if Defining:
        raise ValueError("fixed conic is missing a held defining point")


def CheckTangentJoin(sketch):
    def identity(item):
        pair = item.get("id")
        if not isinstance(pair, list) or len(pair) != 2 or any(type(i) is not int for i in pair):
            raise ValueError("invalid tangent sketch identity")
        return tuple(pair)

    line, arc = (next(e for e in sketch["entities"] if e["kind"] == kind) for kind in ("line", "arc"))
    for relation in sketch["relations"]:
        if (type(relation["type"]) is not int or any(type(t) is not int for t in relation["entity_types"])
                or len(relation["entity_types"]) != len(relation["entities"])):
            raise ValueError("invalid tangent relation roster")
    tangents = [r for r in sketch["relations"] if r["type"] == 6]
    if len(tangents) != 1 or len(tangents[0]["entities"]) != 2:
        raise ValueError("expected one line and arc tangency")
    operands = tangents[0]["entities"]
    if (any(type(e.get("segment_type")) is not int or "point_local_mm" in e for e in operands)
            or {(e["segment_type"], identity(e)) for e in operands} != {(0, identity(line)), (1, identity(arc))}
            or tangents[0]["entity_types"] != [3 + e["segment_type"] for e in operands]):
        raise ValueError("tangent relation does not own the authored line and arc")

    points = {}
    for point in sketch["point_records"]:
        key = identity(point)
        if key in points:
            raise ValueError("repeated tangent sketch point")
        points[key] = point["position_mm"]
    ends = []
    for segment, kind in ((line, 0), (arc, 1)):
        if type(segment["type"]) is not int or segment["type"] != kind:
            raise ValueError("tangent segment type differs")
        pair = []
        for side in ("start", "end"):
            key = identity({"id": segment.get(side + "_id")})
            if key not in points or not VectorNear(points[key], segment[side + "_mm"]):
                raise ValueError("tangent endpoint differs from point inventory")
            pair.append(key)
        ends.append(pair)
    joins = [(a, b) for a in ends[0] for b in ends[1] if VectorNear(points[a], points[b])]
    if len(joins) != 1:
        raise ValueError("tangent junction is ambiguous")
    a, b = joins[0]
    for relation in sketch["relations"]:
        for kind, item in zip(relation["entity_types"], relation["entities"], strict=True):
            if kind == 2 and (identity(item) not in points or "segment_type" in item
                              or not VectorNear(item.get("point_local_mm"), points[identity(item)])):
                raise ValueError("tangent relation point differs from point inventory")
    if a == b:
        return
    coincidences = [r for r in sketch["relations"] if r["type"] == 9
                    and r["entity_types"] == [2, 2] and len(r["entities"]) == 2
                    and all("point_local_mm" in item for item in r["entities"])
                    and {identity(item) for item in r["entities"]} == {a, b}]
    if len(coincidences) != 1:
        raise ValueError("distinct tangent endpoints lack an explicit coincidence")


def CheckSpatialEndpoints(Sketch):
    Relations = Sketch["relations"]
    for Entity in Sketch["entities"]:
        for Side in ("start", "end"):
            PointId = Entity[Side+"_id"]
            AtOrigin = VectorNear(Entity[Side+"_mm"], [0, 0, 0])
            if not any(
                any(Operand.get("id") == PointId and "point_local_mm" in Operand for Operand in Relation["entities"])
                and ((Relation["type"] == 17 and len(Relation["entities"]) == 1)
                     or (AtOrigin and Relation["type"] == 9 and len(Relation["entities"]) == 2
                         and all(VectorNear(Operand.get("point_local_mm"), [0, 0, 0]) for Operand in Relation["entities"])))
                for Relation in Relations
            ):
                raise ValueError(f"spatial sketch endpoint {PointId!r} lacks its native holding relation")


def LineLoops(lines):
    remaining = list(lines)
    loops = []
    while remaining:
        first = remaining.pop()
        points = [first["start_mm"], first["end_mm"]]
        ids = [first["id"]]
        while not VectorNear(points[-1], points[0]):
            matches = [(index, other) for index, edge in enumerate(remaining)
                       for side, other in (("start_mm", "end_mm"), ("end_mm", "start_mm"))
                       if VectorNear(edge[side], points[-1])]
            if len(matches) != 1:
                return []
            index, other = matches[0]
            edge = remaining.pop(index)
            points.append(edge[other])
            ids.append(edge["id"])
        if len(ids) < 3 or any(VectorNear(a, b) for i, a in enumerate(points[:-1]) for b in points[i+1:-1]):
            return []
        loops.append((ids, points))
    return loops


def CheckRegions(Sketch, Expected):
    count = Sketch["region_count"]
    area = Sketch["section_area_mm2"]
    expected_count = Expected["region_count"]
    expected_area = Expected["area_mm2"]
    loops = []
    if count != expected_count and expected_count == 1 and all(e["kind"] == "line" for e in Sketch["entities"]):
        boundary = [e for e in Sketch["entities"] if not e["construction"]]
        construction = [e for e in Sketch["entities"] if e["construction"]]
        loops = LineLoops(boundary)
        if len(loops) == 1:
            _, points = loops[0]
            chords = [e for e in construction if all(
                any(VectorNear(e[side], point) for point in points[:-1]) for side in ("start_mm", "end_mm")
            ) and not any(
                (VectorNear(e["start_mm"], a) and VectorNear(e["end_mm"], b))
                or (VectorNear(e["start_mm"], b) and VectorNear(e["end_mm"], a))
                for a,b in zip(points, points[1:])
            )]
            loop_area = abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points, points[1:])))/2
            if count == expected_count + len(chords) and Near(loop_area, expected_area) and Near(area, loop_area):
                return
    area_matches = area is None if expected_area is None else Near(area, expected_area) or (
        type(area) in (int, float) and any(e["kind"] == "ellipse" for e in Expected["entities"])
        and isclose(area, expected_area, rel_tol=1e-3)
    )
    if count != expected_count or not area_matches:
        raise ValueError(f"standalone sketch regions {count}/{expected_count}, area {area}/{expected_area} mm?, matched loops {loops!r}")


def CheckPatternCircles(Sketch):
    # The linear spacing line can share the seed circle's local ID.
    def CircleId(Entity, TypeKey):
        Id = Entity.get("id")
        if (type(Entity.get(TypeKey)) is not int or Entity[TypeKey] != 1
                or not isinstance(Id, list) or len(Id) != 2 or any(type(N) is not int for N in Id)):
            raise ValueError("invalid native pattern circle reference")
        return tuple(Id)

    Circles = [CircleId(E, "type") for E in Sketch["entities"] if E["kind"] == "circle"]
    if not Circles or len(set(Circles)) != len(Circles):
        raise ValueError("ambiguous native pattern circle identity")
    Related = set()
    for Relation in Sketch["relations"]:
        if Relation["type"] != 57:
            continue
        # swSketchRelationEntityType_Arc is 4, while swSketchARC is 1.
        Types = Relation.get("entity_types")
        if (Types != [4, 4] or any(type(T) is not int for T in Types)
                or len(Relation["entities"]) != 2):
            raise ValueError("pattern relation requires two native arc operands")
        Pair = {CircleId(E, "segment_type") for E in Relation["entities"]}
        if len(Pair) != 2 or not Pair.issubset(Circles):
            raise ValueError("pattern relation requires distinct observed circles")
        Related.update(Pair)
    if Related != set(Circles):
        raise ValueError("sketch pattern relation does not bind every circle")


def CheckSketch(CaseValue, Observed):
    from CaptureTools.Catalogue.SolidWorks.SketchControlMeasures import CheckControls
    CheckControls(CaseValue["recipe"], Observed, CaseValue["parameters"])
    Expected = SketchGeometry(CaseValue["recipe"], CaseValue["parameters"])
    if (
        Observed["body_count"] != 0
        or Observed["surface_body_count"] != 0
        or Observed["volume_mm3"] is not None
        or Observed["center_of_mass_mm"] is not None
    ):
        raise ValueError("standalone sketch unexpectedly contains bodies or mass")
    Features = Observed["feature_tree"]
    Names = [Feature["name"] for Feature in Features]
    if (len(Names) != len(set(Names)) or "RecipeProfile" not in Names
            or sum(Feature["type"] == "OriginProfileFeature" for Feature in Features) != 1
            or sum(Feature["type"] == "RefPlane" for Feature in Features) < 3):
        raise ValueError("standalone sketch lacks its native document owners")
    if any(
        Feature["suppressed"] is not False
        or Feature["error_code"] != 0
        or Feature["warning"] is not False
        for Feature in Features
    ):
        raise ValueError("standalone sketch has native feature diagnostics")
    if len(Observed["sketches"]) != 1:
        raise ValueError("standalone sketch owner is ambiguous")
    Sketch = Observed["sketches"][0]
    Owner = next(Feature for Feature in Features if Feature["name"] == "RecipeProfile")
    Spatial = CaseValue["recipe"] == "sketch-3d"
    if Sketch["name"] != Owner["name"]:
        raise ValueError("standalone sketch owner differs")
    CheckStandaloneSupport(Owner, Features, Sketch, Spatial)
    if Sketch["fully_defined"] is not True or Sketch["constraint_status"] != 3:
        raise ValueError(f"standalone sketch constraint status differs: {Sketch['constraint_status']}")
    Remaining = list(Sketch["entities"])
    for Entity in Expected["entities"]:
        Matches = [
            Index
            for Index, Actual in enumerate(Remaining)
            if MatchEntity(Actual, Entity)
        ]
        if len(Matches) != 1:
            raise ValueError("standalone sketch geometry differs or repeats")
        Remaining.pop(Matches[0])
    if Remaining:
        raise ValueError("standalone sketch contains unexpected geometry")
    CheckRegions(Sketch, Expected)
    if Expected["points_mm"]:
        if len(Sketch["points_mm"]) != len(Expected["points_mm"]) or not all(
            any(VectorNear(Point, Actual) for Actual in Sketch["points_mm"])
            for Point in Expected["points_mm"]
        ):
            raise ValueError("standalone sketch point positions differ")
    if not Sketch["relations"] or any(
        not Relation["entities"] for Relation in Sketch["relations"]
    ):
        raise ValueError("standalone sketch lacks native relation operands")
    Types = [Relation["type"] for Relation in Sketch["relations"]]
    Required = {
        "line": {2, 9, 17},
        "midpoint-line": {4, 12},
        "centerpoint-arc": {9, 25, 26},
        "tangent-arc": {6, 17, 25},
    }.get(CaseValue["recipe"], set())
    if not Required <= set(Types):
        raise ValueError("standalone sketch lost a required native geometric relation")
    first = Expected["entities"][0] if Expected["entities"] else {}
    if first.get("kind") == "parabola" or (first.get("kind") == "ellipse" and "start_mm" in first):
        RequirePointIds = CaseValue["recipe"] in ("partial-ellipse-major", "partial-ellipse-seam")
        CheckFixedConic(Sketch, first, Sketch["entities"][0], RequirePointIds)
    elif Spatial:
        CheckSpatialEndpoints(Sketch)
    elif (
        not CaseValue["parameters"]
        and CaseValue["recipe"] not in ("tangent-arc", "dim-tolerance", "dim-ordinate", "sk-mirror", "sk-dynamic-mirror", "sk-circular-pattern")
        and not {dumps(E["id"], sort_keys=True) for E in Sketch["entities"]}
        <= {dumps(E["id"], sort_keys=True) for R in Sketch["relations"] if R["type"] == 17 for E in R["entities"]}
    ):
        raise ValueError("fixed written geometry lost its native fixing constraints")
    if CaseValue["recipe"] in ("sk-rectangle-circles-independent", "sk-rectangle-circles-lines"):
        if any(Relation["type"] == 57 for Relation in Sketch["relations"]):
            raise ValueError("independent circles acquired a native pattern relation")
    if CaseValue["recipe"] in ("sk-circular-pattern", "sk-linear-pattern"):
        CheckPatternCircles(Sketch)
    if CaseValue["recipe"] in ("sk-mirror", "sk-dynamic-mirror"):
        Axis = next(E for E in Sketch["entities"] if E["construction"])
        Points = {}
        for Entity in Sketch["entities"]:
            if not Entity["construction"]:
                for Side in ("start", "end"):
                    Position = Entity[Side+"_mm"]
                    Points[tuple(Position)] = dumps(Entity[Side+"_id"], sort_keys=True)
        AxisId = dumps(Axis["id"], sort_keys=True)
        for First, Second in (((5,0,0),(-5,0,0)), ((15,10,0),(-15,10,0))):
            Found = [[Id for Position, Id in Points.items() if all(abs(A - B) < 1e-6 for A, B in zip(Position, Target))] for Target in (First, Second)]
            if any(len(Ids) != 1 for Ids in Found):
                raise ValueError("mirror endpoints differ from the written geometry")
            ExpectedIds = sorted(Ids[0] for Ids in Found)
            Matches = [R for R in Sketch["relations"] if R["type"] == 11
                and sorted(dumps(E["id"], sort_keys=True) for E in R["entities"] if "point_local_mm" in E) == ExpectedIds
                and [dumps(E["id"], sort_keys=True) for E in R["entities"] if "segment_type" in E] == [AxisId]
                and len(R["entities"]) == 3]
            if len(Matches) != 1:
                raise ValueError("mirror relation does not bind the exact endpoints and axis")
    if CaseValue["recipe"] == "tangent-arc":
        CheckTangentJoin(Sketch)
    Bindings = Observed["parameter_bindings"]
    if set(Bindings) != set(CaseValue["parameters"]):
        raise ValueError("standalone sketch driving dimension roster differs")
    for Name, Value in CaseValue["parameters"].items():
        Binding = Bindings[Name]
        Drivers = [
            Dimension for Dimension in Owner["dimensions"] if Dimension["full_name"] == Binding["full_name"]
        ]
        if (
            Binding["owner"] != "RecipeProfile"
            or Binding["field"] != "profile." + Name
            or Binding["driven_state"] != 2
            or not Near(Binding["value"], Value)
            or not Drivers
            or (len(Drivers) > 1 and any(D["is_linked"] is not True or D["linked_text"] != Drivers[0]["linked_text"] for D in Drivers))
            or any(D["driven_state"] != 2 or not Near(D["system_value"] * (180 / pi if Name.endswith("_deg") else 1000), Value) for D in Drivers)
        ):
            raise ValueError("standalone sketch lost an owned driving dimension")
    if CaseValue["recipe"] == "dim-arc-length":
        Values = [D for D in Owner["dimensions"] if D["name"] == "arc_length_mm"]
        if len(Values) != 1 or Values[0]["dimension_type"] != 4 or Values[0]["driven_state"] != 2:
            raise ValueError("native arc length driving dimension differs")
        Arc = Sketch["entities"][0]
        Attached = Values[0]["attachments"]
        Segments = [dumps(E["id"], sort_keys=True) for E in Attached if "segment_type" in E]
        Points = [dumps(E["id"], sort_keys=True) for E in Attached if "point_local_mm" in E]
        if Segments != [dumps(Arc["id"], sort_keys=True)] or sorted(Points) != sorted(dumps(Arc[Name], sort_keys=True) for Name in ("start_id","end_id")) or len(Attached) != 3:
            raise ValueError("arc-length dimension attachments differ")
    if CaseValue["recipe"] == "dim-ordinate":
        Points = Sketch["point_records"]
        Expected = [[0,0,0],[10,0,0],[25,0,0]]
        if len(Points) != 3 or any(sum(VectorNear(P["position_mm"], ExpectedValue) for P in Points) != 1 for ExpectedValue in Expected):
            raise ValueError("ordinate point identities differ")
        ExpectedIds = {dumps(next(P["id"] for P in Points if VectorNear(P["position_mm"], Position)), sort_keys=True): Position[0] for Position in Expected}
        # sketch ordinates report the group type and attach each member to the datum and its own point; the datum member is
        # driven at zero and the others drive the points the horizontal relations leave free
        Authored = [D for D in Owner["dimensions"] if not D["name"].startswith("KitFinalize_")]
        Ordinate = [D for D in Authored if D["dimension_type"] in (1,7)]
        if len(Ordinate) != 3 or len(Authored) != 3:
            raise ValueError("horizontal ordinate dimension roster differs")
        Datum = dumps(next(P["id"] for P in Points if VectorNear(P["position_mm"], Expected[0])), sort_keys=True)
        Seen = set()
        for D in Ordinate:
            Ids = [dumps(E["id"], sort_keys=True) for E in D["attachments"] if "point_local_mm" in E]
            Own = [Id for Id in Ids if Id != Datum] or [Datum]
            if len(Ids) != 2 or Datum not in Ids or len(Own) != 1 or Own[0] not in ExpectedIds or Own[0] in Seen:
                raise ValueError("ordinate dimension point attachment differs")
            Seen.add(Own[0]); Value = ExpectedIds[Own[0]]
            if not Near(D["system_value"]*1000, Value) or (Value and D["driven_state"] != 2) or (not Value and D["driven_state"] not in (0,1)):
                raise ValueError("ordinate reference dimension value or state differs")
    if CaseValue["recipe"] == "dim-driven":
        Diagonals = [D for D in Owner["dimensions"] if D["name"] == "diagonal_mm"]
        if len(Diagonals) != 1:
            raise ValueError("driven diagonal dimension is absent or ambiguous")
        D = Diagonals[0]
        ExpectedDiagonal = (CaseValue["parameters"]["width_mm"]**2 + CaseValue["parameters"]["height_mm"]**2)**0.5
        if D["driven_state"] != 1 or D["dimension_type"] != 2 or not Near(D["system_value"]*1000, ExpectedDiagonal):
            raise ValueError("driven diagonal state, type or value differs")
        Points = []
        for Entity in Sketch["entities"]:
            for Side in ("start", "end"):
                if any(VectorNear(Entity[Side+"_mm"], Point) for Point in ([0,0,0], [CaseValue["parameters"]["width_mm"], CaseValue["parameters"]["height_mm"],0])):
                    Points.append(dumps(Entity[Side+"_id"], sort_keys=True))
        Actual = [dumps(E["id"], sort_keys=True) for E in D["attachments"] if "point_local_mm" in E]
        if len(set(Points)) != 2 or sorted(Actual) != sorted(set(Points)):
            raise ValueError("driven diagonal attachments differ")
    if CaseValue["recipe"] == "dim-linked":
        Linked = [D for D in Owner["dimensions"] if D["is_linked"] and D["linked_text"] == "SharedSketchLength"]
        if len(Linked) != 2 or len({dumps(sorted(dumps(E["id"], sort_keys=True) for E in D["attachments"])) for D in Linked}) != 2 or any(D["driven_state"] != 2 or D["dimension_type"] not in (2,11) or not Near(D["system_value"]*1000, CaseValue["parameters"]["len_mm"]) for D in Linked):
            raise ValueError("linked dimensions differ")
        Ends = {dumps(sorted([dumps(E["start_id"], sort_keys=True), dumps(E["end_id"], sort_keys=True)])): dumps(E["id"], sort_keys=True) for E in Sketch["entities"]}
        Attached = [dumps(E["id"], sort_keys=True) for D in Linked for E in D["attachments"] if "segment_type" in E]
        if not Attached:
            Attached = [Ends.get(dumps(sorted(dumps(E["id"], sort_keys=True) for E in D["attachments"] if "point_local_mm" in E))) for D in Linked]
        Segments = [dumps(E["id"], sort_keys=True) for E in Sketch["entities"]]
        if len(Attached) != 2 or sorted(Attached) != sorted(Segments):
            raise ValueError("linked dimensions do not own both separate lines")
    if CaseValue["recipe"] == "dim-tolerance":
        Matches = [D for D in Owner["dimensions"] if D["name"] == "tolerance_length_mm"]
        if len(Matches) != 1:
            raise ValueError("toleranced dimension is absent or ambiguous")
        D = Matches[0]; T = D.get("tolerance", {})
        if D["driven_state"] != 2 or D["dimension_type"] not in (2,11) or not Near(D["system_value"]*1000, 30):
            raise ValueError("symmetric tolerance dimension state differs")
        maximum = T.get("maximum_m", float("nan"))
        minimum_available = T.get("minimum_status") == 0
        if (T.get("type") != 4 or T.get("maximum_status") != 0 or T.get("minimum_status") not in (0, 1)
                or not Near(maximum*1000, .1)
                or minimum_available and not Near(T.get("minimum_m", float("nan"))*1000, -.1)
                or T.get("symmetric_magnitude_m", maximum) != maximum):
            raise ValueError(f"symmetric tolerance native bounds differ: {T}")
        Line = Sketch["entities"][0]
        Attached = D["attachments"]
        SegmentIds = [E["id"] for E in Attached if "segment_type" in E]
        PointIds = [E["id"] for E in Attached if "point_local_mm" in E]
        if not (
            (len(Attached) == 1 and SegmentIds == [Line["id"]])
            or (len(Attached) == 2 and sorted(PointIds) == sorted([Line["start_id"], Line["end_id"]]))
        ):
            raise ValueError("toleranced dimension owns a different line")
    if CaseValue["recipe"] == "sk-path":
        Paths = Sketch.get("paths", [])
        ExpectedIds = sorted(dumps(Entity["id"], sort_keys=True) for Entity in Sketch["entities"])
        if (len(Paths) != 1 or Paths[0]["member_count"] != 4
                or len(set(ExpectedIds)) != 4
                or sorted(dumps(Id, sort_keys=True) for Id in Paths[0]["member_ids"]) != ExpectedIds):
            raise ValueError("native sketch path membership differs")
    DimensionRequirements = {"dim-angular": ("angle_deg", 3, "line"), "dim-radius": ("radius_mm", 5, "arc"), "sk-fillet": ("radius_mm", 5, "arc")}
    if CaseValue["recipe"] in DimensionRequirements:
        Name, Type, Kind = DimensionRequirements[CaseValue["recipe"]]
        Dimension, = [D for D in Owner["dimensions"] if D["name"] == Name]
        if Dimension["dimension_type"] != Type:
            raise ValueError("native dimension type differs")
        Actual = Dimension["attachments"]
        Segments = [Entity for Entity in Sketch["entities"] if Entity["kind"] == Kind and not Entity["construction"]]
        Ids = lambda Rows: sorted(dumps(Row["id"], sort_keys=True) for Row in Rows if "segment_type" in Row)
        if len(Actual) != len(Segments) or Ids(Actual) != Ids([dict(Entity,segment_type=Entity["type"]) for Entity in Segments]):
            raise ValueError("native dimension attachment identities differ")
    if Observed["units_code"] != (
        3 if CaseValue["options"]["variant"] == "units-inch" else 5
    ):
        raise ValueError("standalone sketch display units differ")

"""Prove journal-head, active and saved revolve orientation and trim correspondence offline."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import atan2, cos, dist, hypot, remainder, sin, tau
from pathlib import Path
import sys

checkout = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(checkout / "src"), str(checkout / "re/Fusion/Study")]

from convert.adapters.Fusion.Native.Circular.DualSides.ReadDualLive import ReadDualLive
from convert.adapters.Fusion.Native.Circular.DualSnapshots.BodyClosure import BodyClosure
from convert.adapters.Fusion.Native.Circular.DualSnapshots.CanonicalBody import CanonicalBody
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.FaceNode import FaceNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.LoopNode import LoopNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.StraightNode import StraightNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.VertexNode import VertexNode
from convert.Formats.Fusion.BrepCodec.Journal.Materialize import Materialize
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.CheckGeometry import CheckGeometry
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import GeometryState
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from interchange.brep.Curves.BrepCurves import CircleCurve, LineCurve
from interchange.brep.Surfaces.BrepSurfaces import CylinderSurface, PlaneSurface
from ProjectNeutral import project, xyz
from ReadProof import close, only, require
from RunProof import rows_from

# The tolerances bound independent double-precision world geometry and angles.
LENGTH_MM = 1e-7
ANGLE_RAD = 1e-9
DIRECTION = 1e-9


def add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def mul(a, factor):
    return tuple(x * factor for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def unit(a):
    length = hypot(*a)
    require(length > DIRECTION, "Cannot qualify a degenerate carrier direction")
    return mul(a, 1 / length)


def direction(a, b):
    require(abs(hypot(*a) - 1) <= DIRECTION and abs(hypot(*b) - 1) <= DIRECTION
            and hypot(*cross(a, b)) <= DIRECTION, "Native carrier direction is not parallel")
    return 1 if dot(a, b) > 0 else -1


def near(value, expected, tolerance, diagnostic):
    require(abs(value - expected) <= tolerance, diagnostic)


def evaluate_circle(center, major, axis, theta):
    return add(center, add(mul(major, cos(theta)), mul(cross(axis, major), sin(theta))))


def point(state, index):
    vertex = state.Entities[index]
    require(isinstance(vertex, VertexNode), "Native trim endpoint is not a vertex")
    value = state.Entities[vertex.PointRef]
    require(isinstance(value, PointNode), "Native trim endpoint has no spatial point")
    return mul(value.PositionCm, 10)


def prove_straight(native, projected, bounds, expected):
    target = xyz(projected.origin)
    tangent = xyz(projected.direction)
    native_origin = mul(native.OriginCm, 10)
    delta = sub(native_origin, target)
    shift = dot(delta, tangent)
    sign = direction(native.DirectionVector, tangent)
    require(hypot(*sub(delta, mul(tangent, shift))) <= LENGTH_MM,
            "Native straight carrier lies outside the analytic line")
    require(native.LowerBound is None and native.UpperBound is None, "Unexpected native straight carrier limits")
    converted = tuple(shift + sign * 10 * parameter for parameter in bounds)
    for value, reference in zip(converted, expected, strict=True):
        near(value, reference, LENGTH_MM, "Native straight trim endpoint parameter disagrees with the analytic trim")
    return [add(native_origin, mul(native.DirectionVector, parameter * 10))
            for parameter in bounds]


def prove_orbit(native, projected, bounds, expected):
    center = xyz(projected.center)
    axis = xyz(projected.axis)
    origin = mul(native.OriginCm, 10)
    major = mul(native.MajorAxisCm, 10)
    ref = xyz(projected.reference_direction)
    tangent = cross(axis, ref)
    require(dist(origin, center) <= LENGTH_MM and abs(hypot(*major) - projected.radius) <= LENGTH_MM
            and abs(native.EllipseRatio - 1) <= ANGLE_RAD
            and abs(dot(unit(major), native.Normal)) <= DIRECTION
            and native.LowerBound is None and native.UpperBound is None,
            "Native orbit center, radius, or circular carrier differs")
    sign = direction(native.Normal, axis)
    shift = atan2(dot(major, tangent), dot(major, ref))
    converted = tuple(shift + sign * parameter for parameter in bounds)
    near(converted[1] - converted[0], expected[1] - expected[0], ANGLE_RAD,
         "Native orbit has a different directed span or extra revolution")
    for value, reference in zip(converted, expected, strict=True):
        require(abs(remainder(value - reference, tau)) <= ANGLE_RAD,
                "Native orbit phase disagrees with the analytic trim")
    return [evaluate_circle(origin, major, native.Normal, parameter) for parameter in bounds]


def prove_edge(state, index, edge, curve, ids):
    source = state.Entities[index]
    require(isinstance(source, EdgeNode), "Mapped native trim is not an EDGE")
    carrier = state.Entities[source.CurveRef]
    endpoints = (source.StartVertex, source.EndVertex)
    same = tuple(ids[part] for part in endpoints) == (edge.start_vertex_id, edge.end_vertex_id)
    expected = (edge.start_parameter, edge.end_parameter)
    if not same:
        require(tuple(ids[part] for part in endpoints) == (edge.end_vertex_id, edge.start_vertex_id),
                "Native trim endpoints disagree with their oriented map")
        expected = expected[::-1]
    require(source.Convexity == "unknown" and source.StartParam < source.EndParam,
            "Native EDGE flags exceed the witnessed strictly ordered trim representation")
    bounds = (source.StartParam, source.EndParam)
    if source.Reversed:
        bounds = tuple(-value for value in bounds)
    if isinstance(carrier, StraightNode) and isinstance(curve, LineCurve):
        evaluated = prove_straight(carrier, curve, bounds, expected)
    elif isinstance(carrier, EllipseNode) and isinstance(curve, CircleCurve):
        evaluated = prove_orbit(carrier, curve, bounds, expected)
    else:
        raise ValueError("Mapped native trim has another analytic carrier type")
    require(all(dist(value, point(state, index)) <= LENGTH_MM for value, index in zip(evaluated, endpoints, strict=True)),
            "Evaluated native carrier does not reach its own endpoint")
    return "line" if isinstance(carrier, StraightNode) else "circle"


def path_ring(state, index, maps):
    face = state.Entities[index]
    loop = state.Entities[face.FirstLoop]
    require(isinstance(face, FaceNode) and isinstance(loop, LoopNode) and loop.OwnerFace == index
            and loop.NextLoop == -1, "Native FACE lacks one reciprocal trimming loop")
    oriented, indices = [], []
    cursor = loop.FirstCoedge
    while cursor not in indices:
        use = state.Entities[cursor]
        require(isinstance(use, CoedgeNode) and use.OwnerLoop == face.FirstLoop and use.Pcurve == -1
                and state.Entities[use.NextCoedge].PriorCoedge == cursor, "Native coedge ring or pcurve ownership differs")
        partner = state.Entities[use.Partner]
        require(isinstance(partner, CoedgeNode) and use.Partner >= 0 and partner.Partner == cursor
                and partner.EdgeRef == use.EdgeRef and partner.OwnerLoop != use.OwnerLoop
                and partner.Reversed != use.Reversed, "Native paired coedges are not oppositely oriented")
        edge = state.Entities[use.EdgeRef]
        start, end = maps["vertices"][edge.StartVertex], maps["vertices"][edge.EndVertex]
        oriented.append((maps["edges"][use.EdgeRef], end, start) if use.Reversed
                        else (maps["edges"][use.EdgeRef], start, end))
        indices.append(cursor)
        cursor = use.NextCoedge
    require(cursor == loop.FirstCoedge and len(indices) == 4 and len({edge for edge, _, _ in oriented}) == 4,
            "Native coedge traversal does not close one four-use loop")
    require(all(pair[2] == next_pair[1] for pair, next_pair in zip(oriented, oriented[1:] + oriented[:1], strict=True)),
            "Native directed loop endpoints are not joined")
    return tuple(oriented), indices


def neutral_ring(loop, coedges, edges):
    oriented = []
    require(loop.outer and len(loop.coedge_ids) == 4, "Analytic face lacks one outer four-use loop")
    for identity in loop.coedge_ids:
        use = coedges[identity]
        edge = edges[use.edge_id]
        require(not use.pcurve_id, "Analytic face has unexplained stored pcurve")
        start, end = edge.start_vertex_id, edge.end_vertex_id
        oriented.append((edge.id, end, start) if use.reversed else (edge.id, start, end))
    return tuple(oriented)


def prove_plane(native, projected, native_sense, projected_sense):
    require(not native.ReversedV, "Native plane has an unwitnessed reversed parameter frame")
    require(abs(hypot(*native.Normal) - 1) <= DIRECTION
            and abs(hypot(*native.ReferenceAxis) - 1) <= DIRECTION
            and abs(dot(native.Normal, native.ReferenceAxis)) <= DIRECTION, "Native plane chart basis is not orthonormal")
    require(direction(native.Normal, xyz(projected.normal)) * native_sense == projected_sense,
            "Native plane face outward normal disagrees")
    near(dot(sub(mul(native.OriginCm, 10), xyz(projected.origin)), native.Normal), 0, LENGTH_MM,
         "Native plane does not coincide with the analytic support")


def prove_cylinder(native, projected, native_sense, projected_sense):
    axis = xyz(projected.axis)
    direction(native.AxisVector, axis)
    major = mul(native.MajorAxisCm, 10)
    radius = hypot(*major)
    displaced = sub(mul(native.OriginCm, 10), xyz(projected.origin))
    require(hypot(*cross(displaced, axis)) <= LENGTH_MM
            and abs(dot(unit(major), native.AxisVector)) <= DIRECTION
            and abs(radius - projected.radius) <= LENGTH_MM
            and abs(native.UScaleCm * 10 - projected.radius) <= LENGTH_MM
            and native.EllipseRatio == 1 and native.SineAngle == 0
            and native.CosineAngle in (-1.0, 1.0) and not native.Reversed
            and native.EllipseLower is None and native.EllipseUpper is None,
            "Native cylinder chart or analytic axis and radius disagree")
    require(native.CosineAngle * native_sense == projected_sense,
            "Native cylindrical face inward or outward sense disagrees")


def prove_support(native, projected, face, expected):
    require(all(getattr(native, name) is None for name in ("ULower", "UUpper", "VLower", "VUpper")),
            "Native face has unwitnessed independent UV limits")
    native_sense = -1 if face.Reversed else 1
    projected_sense = 1 if expected.same_sense else -1
    if isinstance(native, PlaneNode) and isinstance(projected, PlaneSurface):
        prove_plane(native, projected, native_sense, projected_sense)
        return "plane"
    if isinstance(native, ConeNode) and isinstance(projected, CylinderSurface):
        prove_cylinder(native, projected, native_sense, projected_sense)
        return "cylinder"
    raise ValueError("Native face carrier differs from the analytic boundary")


def prove_containment(surface, curve, endpoints):
    if isinstance(surface, PlaneSurface):
        origin, axis = xyz(surface.origin), xyz(surface.normal)
        require(all(abs(dot(sub(endpoint, origin), axis)) <= LENGTH_MM for endpoint in endpoints),
                "Trim endpoints lie outside their associated plane")
        if isinstance(curve, CircleCurve):
            direction(xyz(curve.axis), axis)
            near(dot(sub(xyz(curve.center), origin), axis), 0, LENGTH_MM, "Entire circular trim does not lie on this plane")
    else:
        origin, axis = xyz(surface.origin), xyz(surface.axis)
        require(all(abs(hypot(*cross(sub(endpoint, origin), axis)) - surface.radius) <= LENGTH_MM for endpoint in endpoints),
                "Trim endpoints lie outside their associated cylinder")
        if isinstance(curve, CircleCurve):
            direction(xyz(curve.axis), axis)
            near(hypot(*cross(sub(xyz(curve.center), origin), axis)), 0, LENGTH_MM, "Orbit center leaves its cylinder axis")
            near(curve.radius, surface.radius, LENGTH_MM, "Orbit radius differs from its cylinder")
        else:
            direction(xyz(curve.direction), axis)


def verify_state(state, root, graph, maps):
    brep = graph["brep"]
    positions = {item.id: xyz(item.point) for item in brep.vertices}
    curves = {item.id: item for item in brep.curves}
    edges = {item.id: item for item in brep.edges}
    surfaces = {item.id: item for item in brep.surfaces}
    faces = {item.id: item for item in brep.faces}
    loops = {item.id: item for item in brep.loops}
    coedges = {item.id: item for item in brep.coedges}
    closure = set(BodyClosure(state, root))
    for label, model, base in (("vertices", positions, VertexNode), ("edges", edges, EdgeNode), ("faces", faces, FaceNode)):
        mapping = maps[label]
        require(set(mapping) == {ordinal for ordinal in closure if isinstance(state.Entities[ordinal], base)}
                and set(mapping.values()) == set(model), f"Selected BODY {label} do not match the analytic map")
    for ordinal, identity in maps["vertices"].items():
        require(dist(point(state, ordinal), positions[identity]) <= LENGTH_MM, "Native BODY vertex is displaced")
    trim_types = {}
    for ordinal, identity in maps["edges"].items():
        edge = edges[identity]
        trim_types[ordinal] = prove_edge(state, ordinal, edge, curves[edge.curve_id], maps["vertices"])
    face_rows, used = {}, set()
    for ordinal, identity in maps["faces"].items():
        target = faces[identity]
        face = state.Entities[ordinal]
        surface = surfaces[target.surface_id]
        carrier = prove_support(state.Entities[face.Surface], surface, face, target)
        source, uses = path_ring(state, ordinal, maps)
        expected = neutral_ring(loops[only(target.loop_ids, "neutral trim loop")], coedges, edges)
        require(any(source == expected[k:] + expected[:k] for k in range(len(expected))),
                "Native directed coedge loop disagrees with the outward analytic cycle")
        require(not used.intersection(uses), "Native trimming loops share a coedge")
        used.update(uses)
        for identity, start, end in source:
            prove_containment(surface, curves[edges[identity].curve_id], (positions[start], positions[end]))
        face_rows[ordinal] = {"carrier": carrier, "coedges": uses, "neutral_cycle": source}
    require(used == {ordinal for ordinal in closure if isinstance(state.Entities[ordinal], CoedgeNode)},
            "Unaccounted native solid trim coedge")
    return {"trim_types": trim_types, "faces": face_rows}


def transfer_maps(source, source_root, target, target_root, maps):
    require(CanonicalBody(source, source_root) == CanonicalBody(target, target_root),
            "Native BODY revision differs before exact trim comparison")
    first = BodyClosure(source, source_root, True)
    second = BodyClosure(target, target_root, True)
    ordinal_map = dict(zip(first, second, strict=True))
    return {name: {ordinal_map[ordinal]: identity for ordinal, identity in values.items()}
            for name, values in maps.items()}


def prove_archive(payload):
    graph, _, _, active_maps = project(payload)
    model = ReadDocument(payload)
    history = model.Bodies[0].History
    leading = GeometryState(replace(history.Header, RootCount=2, Flags=2, Scale=10.0),
                            history.Stamp, history.Entities[:history.ActiveCount])
    CheckGeometry(leading)
    chain = Materialize(history)
    ancestor = only((state for state in chain
                     if state.StateId == history.States[history.Stream.InitialNode].StateId),
                    "pre-revolve ancestor")
    require(len(chain) == 2 and chain[0].StateId == history.Stream.CurrentStateId
            and chain[1] == ancestor and ancestor.Versions == ((0, 0),),
            "The historical ancestor contains geometry outside the witnessed NewBody scope")
    active = ReadDualLive(history, history.Stream.CurrentStateId)
    saved = model.Snapshots[0].Snapshot
    root = only((i for i, body in enumerate(active.Entities) if isinstance(body, BodyNode)), "active solid")
    first = only((i for i, body in enumerate(leading.Entities) if isinstance(body, BodyNode)), "leading table solid")
    last = only((i for i, body in enumerate(saved.Entities) if isinstance(body, BodyNode)
                 and CanonicalBody(saved, i) == CanonicalBody(active, root)), "saved solid")
    variants = {"journal_head_table": (leading, first), "journal_active_view": (active, root), "saved_solid": (saved, last)}
    evidence = {}
    for label, (state, body) in variants.items():
        maps = transfer_maps(active, root, state, body, active_maps)
        evidence[label] = verify_state(state, body, graph, maps)
    ancestor_row = {"state_id": ancestor.StateId, "geometry_records": 0, "body_records": 0}
    return graph, model, last, transfer_maps(active, root, saved, last, active_maps), evidence, ancestor_row


def encode_control(model, transform):
    snapshot = model.Snapshots[0]
    state = snapshot.Snapshot
    altered = transform(list(state.Entities))
    changed = replace(state, Entities=tuple(altered))
    archive = EmitParsed(replace(model, Snapshots=(replace(snapshot, Snapshot=changed),)))
    return archive, ReadDocument(archive).Snapshots[0].Snapshot


def mutate(values, index, **changes):
    values[index] = replace(values[index], **changes)
    return values


def reverse_uses(values, positions):
    for index in positions:
        use = values[index]
        mutate(values, index, PriorCoedge=use.NextCoedge, NextCoedge=use.PriorCoedge, Reversed=not use.Reversed)
    return values


def controls(baseline):
    graph, model, root, maps, states, _ = prove_archive(baseline)
    src = model.Snapshots[0].Snapshot.Entities
    plane = next(i for i in maps["faces"] if isinstance(src[src[i].Surface], PlaneNode))
    cylinder = next(i for i in maps["faces"] if isinstance(src[src[i].Surface], ConeNode))
    line = next(i for i in maps["edges"] if isinstance(src[src[i].CurveRef], StraightNode))
    circle = next(i for i in maps["edges"] if isinstance(src[src[i].CurveRef], EllipseNode))
    uses = [offset for face in states["saved_solid"]["faces"].values() for offset in face["coedges"]]
    position = src[next(iter(maps["vertices"]))].PointRef
    cases = (
        ("flipped_plane_face_sense", lambda values: mutate(values, plane, Reversed=not values[plane].Reversed),
         "Native plane face outward normal disagrees"),
        ("flipped_cylinder_chart_sense", lambda values: mutate(values, src[cylinder].Surface,
                                                            CosineAngle=-src[src[cylinder].Surface].CosineAngle),
         "Native cylindrical face inward or outward sense disagrees"),
        ("coherently_reversed_face_loops", lambda values: reverse_uses(values, uses),
         "Native directed coedge loop disagrees with the outward analytic cycle"),
        ("displaced_trim_vertex", lambda values: mutate(values, position, PositionCm=add(src[position].PositionCm, (0.02, 0, 0))),
         "Native BODY vertex is displaced"),
        ("moved_line_trim_parameter", lambda values: mutate(values, line, StartParam=src[line].StartParam + 0.02),
         "Native straight trim endpoint parameter disagrees with the analytic trim"),
        ("loop_endpoints_equal_but_extra_arc_turn", lambda values: mutate(values, circle, EndParam=src[circle].EndParam + tau),
         "Native orbit has a different directed span or extra revolution"),
    )
    outcomes = []
    for case, transform, reason in cases:
        archive, saved = encode_control(model, transform)
        try:
            verify_state(saved, root, graph, maps)
        except ValueError as error:
            require(str(error) == reason, f"{case} refused at an unrelated boundary: {error}")
            outcomes.append({"case": case, "reason": reason, "archive_sha256": sha256(archive).hexdigest()})
        else:
            raise ValueError(f"{case} crossed the native trim proof boundary")
    return outcomes


def summarize_views(evidence):
    result = {}
    for label, state in evidence.items():
        kinds = tuple(state["trim_types"].values())
        faces = tuple(state["faces"].values())
        result[label] = {
            "line_trims": kinds.count("line"), "circular_trims": kinds.count("circle"),
            "plane_face_loops": sum(face["carrier"] == "plane" for face in faces),
            "cylindrical_face_loops": sum(face["carrier"] == "cylinder" for face in faces),
            "directed_coedge_uses": sum(len(face["coedges"]) for face in faces),
            "complete_ordinal_correlation_sha256": sha256(
                json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--discovery-only", action="store_true")
    args = parser.parse_args()
    campaign = checkout / "re/Fusion/UnequalAxis20261127"
    rows = []
    for path, case, observation, phase, payload, _, _ in rows_from(campaign):
        holdout = case["id"].startswith("holdout")
        if holdout and args.discovery_only:
            continue
        graph, _, _, _, evidence, ancestor = prove_archive(payload)
        body, = graph["bodies"]
        volume, area = body.topology.volume, body.topology.surface_area
        require(close((volume / 1000, area / 100), (observation["volume_cm3"], observation["area_cm2"])),
                "Trim-compatible shape disagrees with independent archived native area or volume")
        rows.append({"archive": path.name, "archive_sha256": sha256(payload).hexdigest(), "holdout": holdout,
                     "stage": phase, "archived_volume_and_area_match": True,
                     "rollback_predecessor": ancestor, "solid_views": summarize_views(evidence)})
    checks = controls((campaign / "Native/baseline.f3d").read_bytes())
    totals = {
        "archives": len(rows), "holdout_archives": sum(row["holdout"] for row in rows),
        "pre_revolve_ancestors_without_body": sum(row["rollback_predecessor"]["body_records"] == 0 for row in rows),
        "solid_views": sum(len(row["solid_views"]) for row in rows),
        "edge_trims": sum(state["line_trims"] + state["circular_trims"]
                          for row in rows for state in row["solid_views"].values()),
        "oriented_face_loops": sum(state["plane_face_loops"] + state["cylindrical_face_loops"]
                                   for row in rows for state in row["solid_views"].values()),
        "directed_coedge_uses": sum(state["directed_coedge_uses"]
                                   for row in rows for state in row["solid_views"].values()),
        "encoded_refusals": len(checks),
    }
    report = {
        "proof_source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "totals": totals, "rows": rows, "encoded_controls": checks,
        "confidence": {
            "directed_solid_face_loop_equivalence": "confirmed in witnessed archive family",
            "whole_line_and_circular_trim_reparameterization": "confirmed in witnessed archive family",
            "cone_cosine_sign_for_cylindrical_face_orientation": "confirmed for zero sine and nonreversed charts in this family",
        },
        "remaining": [
            "The witnessed solid uses unbounded plane and zero-sine cylinder carriers, with no stored pcurves or finite surface UV limits. Native handling of explicit pcurve encodings, trimmed parametric carrier bounds, or a reversed surface chart is not established.",
            "The true pre-revolve state contains only the ASM header. The three solid views describe the resulting body and do not imply three historical revisions.",
            "The two saved sheets, persistent subelement topology across different saves, and general nonrectangular revolves need separate proof.",
            "This is source evidence. Strict production projection, editable target reconstruction and native output acceptance remain open.",
        ],
    }
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    main()

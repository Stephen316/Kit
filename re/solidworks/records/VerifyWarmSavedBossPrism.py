import argparse
from collections import Counter
import json
from math import dist, isfinite, sqrt
from pathlib import Path
import subprocess
import sys

from VerifySavedBodyOwnership import PARTITION, ROOT, check, digest, inputs, package_cases, sdk, topology


LINEAR_TOLERANCE = 1e-8
ANGULAR_TOLERANCE = 1e-10


def xyz(value):
    return value.x, value.y, value.z


def sub(left, right):
    return tuple(a - b for a, b in zip(left, right, strict=True))


def scale(vector, factor):
    return tuple(value * factor for value in vector)


def dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def cross(left, right):
    x, y, z = left
    u, v, w = right
    return y * w - z * v, z * u - x * w, x * v - y * u


def unit(vector):
    length = sqrt(dot(vector, vector))
    check(isfinite(length) and length > 0, "Degenerate or nonfinite direction")
    return scale(vector, 1 / length)


def near(left, right, tolerance=LINEAR_TOLERANCE):
    return dist(left, right) <= tolerance


def centroid(points):
    return tuple(sum(values) / len(points) for values in zip(*points, strict=True))


def orient(points, interior):
    normal = unit(cross(sub(points[1], points[0]), sub(points[2], points[0])))
    separation = dot(normal, sub(centroid(points), interior))
    check(abs(separation) > LINEAR_TOLERANCE, "Ambiguous face orientation")
    return normal if separation > 0 else scale(normal, -1)


def rectangle(source):
    profile, terminal = source["typed_profile_geometry"], source["terminal_close"]
    corners = [tuple(point) for point in profile["corner_slots"]]
    segments = [tuple(map(tuple, edge)) for edge in profile["line_endpoints_m"]]
    check(len(corners) == len(set(corners)) == len(segments) == 4, "Expected four distinct profile corners and segments")
    check(all(isfinite(coordinate) for corner in corners for coordinate in corner), "Nonfinite profile points")
    edge_roster = {frozenset(segment) for segment in segments}
    check(len(edge_roster) == 4 and all(len(edge) == 2 and edge <= set(corners) for edge in edge_roster),
          "Invalid profile segment owners")
    adjacency = {corner: set().union(*(edge - {corner} for edge in edge_roster if corner in edge))
                 for corner in corners}
    check(all(len(neighbors) == 2 for neighbors in adjacency.values()), "Profile segments do not form a ring")
    first = min(corners)
    second = min(adjacency[first])
    third, = adjacency[second] - {first}
    fourth, = adjacency[third] - {second}
    order = first, second, third, fourth
    check(len(set(order)) == 4 and fourth in adjacency[first], "Disconnected rectangular profile")
    along, across = sub(second, first), sub(fourth, first)
    check(abs(dot(unit(along), unit(across))) <= ANGULAR_TOLERANCE
          and near(sub(third, fourth), along, LINEAR_TOLERANCE / 1000)
          and near(sub(third, second), across, LINEAR_TOLERANCE / 1000), "Nonrectangular profile")
    depth, direction = terminal["depth_m"], terminal["direction"]
    check(isfinite(depth) and depth > 0 and direction in (0, 1), "Unsupported signed blind extent")
    origin = profile["origin_m"]
    u, v, n = profile["axes"]
    check(near(cross(u, v), n, ANGULAR_TOLERANCE)
          and all(abs(dot(axis, axis) - 1) <= ANGULAR_TOLERANCE for axis in (u, v, n)),
          "Support frame is not right-handed orthonormal")
    signed_depth = depth * (-1 if direction else 1)

    def world(point, extent):
        x, y = point
        return tuple(1000 * (value + x * vx + y * vy + extent * nz)
                     for value, vx, vy, nz in zip(origin, u, v, n, strict=True))

    points = tuple(world(point, extent) for extent in (0, signed_depth) for point in order)
    check(all(isfinite(coordinate) for point in points for coordinate in point), "Nonfinite transformed corners")
    center = centroid(points)
    faces = {"start_cap": (0, 1, 2, 3), "end_cap": (4, 5, 6, 7)}
    for index in range(4):
        next_index = (index + 1) % 4
        faces[f"wall_{index}"] = (index, next_index, next_index + 4, index + 4)
    oriented_faces = {}
    for role, indices in faces.items():
        ring = tuple(points[index] for index in indices)
        normal = orient(ring, center)
        oriented_faces[role] = (cyclic_roster(indices), normal, dot(normal, ring[0]))
    volume = sqrt(dot(along, along) * dot(across, across)) * depth * 1000**3
    return points, oriented_faces, volume, center


def cyclic_roster(indices):
    return frozenset(frozenset((index, next_index))
                     for index, next_index in zip(indices, indices[1:] + indices[:1], strict=True))


def point_slot(point, expected):
    match = [index for index, target in enumerate(expected) if near(point, target)]
    check(len(match) == 1, "Saved point has no unique authored prism corner")
    return match[0]


def endpoints(rows, expected):
    return frozenset(frozenset(point_slot(row[key], expected) for key in ("start_mm", "end_mm")) for row in rows)


def verify_native_measurement(observed, expected, faces, volume, center):
    geometry = observed["geometry"]
    for key, count in (("faces", 6), ("edges", 12), ("vertices_mm", 8)):
        check(len(geometry[key]) == count, "Native measurement topology count differs")
    check(abs(observed["volume_mm3"] - volume) <= LINEAR_TOLERANCE
          and near(observed["center_mm"], center), "Native mass differs from the authored prism")
    check({point_slot(point, expected) for point in geometry["vertices_mm"]} == set(range(8)),
          "Native measured vertex slots are incomplete")
    expected_edges = set().union(*(face[0] for face in faces.values()))
    check(all(edge["kind"] == "line" for edge in geometry["edges"])
          and endpoints(geometry["edges"], expected) == expected_edges, "Native measured edges differ")
    by_edges = {shape[0]: (role, shape[1], shape[2]) for role, shape in faces.items()}
    roles = set()
    for face in geometry["faces"]:
        check(face["kind"] == "plane" and len(face["loops"]) == 1 and len(face["loops"][0]) == 4,
              "Unexpected native measured face type or trimming")
        measured_roster = endpoints(face["loops"][0], expected)
        check(measured_roster in by_edges, "Native measured face edge incidence differs")
        role, outward, offset = by_edges[measured_roster]
        measured = unit(face["normal"])
        sign = 1 if dot(measured, outward) > 0 else -1
        # Native COM captures the support plane; the serialized face and shell carry sense.
        check(near(scale(measured, sign), outward, ANGULAR_TOLERANCE)
              and abs(sign * face["offset_mm"] - offset) <= LINEAR_TOLERANCE,
              "Native measured support plane differs")
        roles.add(role)
    check(roles == set(faces), "Native measured face roles are incomplete")


def verify_shell_model(model, expected, faces):
    from convert.adapters.solidworks.Core.Partition.PartMassRings import ReadMassRings
    from interchange.brep.Curves.BrepCurves import LineCurve
    from interchange.brep.Surfaces.BrepSurfaces import PlaneSurface
    from interchange.geometry.Models.Transform import KTransformIdentity

    check(len(model.bodies) == len(model.regions) == len(model.shells) == len(model.shell_uses) == 1,
          "Expected one complete saved solid")
    body, region, shell, shell_use = (rows[0] for rows in
                                    (model.bodies, model.regions, model.shells, model.shell_uses))
    check(body.region_ids == (region.id,) and not body.wire_ids and not body.vertex_ids
          and not model.wires and body.transform == KTransformIdentity, "Body does not own one untransformed region")
    check(len(model.vertices) == 8 and len(model.edges) == len(model.curves) == 12
          and len(model.faces) == len(model.face_uses) == len(model.surfaces) == len(model.loops) == 6
          and len(model.coedges) == 24 and not model.pcurves, "Unexpected saved prism roster")
    points = {row.id: xyz(row.point) for row in model.vertices}
    slots = {key: point_slot(point, expected) for key, point in points.items()}
    check(len(slots) == 8 and set(slots.values()) == set(range(8)), "Incomplete authored corner correspondence")
    curves = {row.id: row for row in model.curves}
    edges = Counter()
    for edge in model.edges:
        curve = curves[edge.curve_id]
        check(isinstance(curve, LineCurve) and not edge.degenerate, "Unsupported saved prism edge carrier")
        origin, direction = xyz(curve.origin), xyz(curve.direction)
        check(abs(dot(direction, direction) - 1) <= ANGULAR_TOLERANCE
              and all(isfinite(parameter) and near(points[vertex], tuple(
                  offset + parameter * axis for offset, axis in zip(origin, direction, strict=True)))
                  for vertex, parameter in ((edge.start_vertex_id, edge.start_parameter),
                                            (edge.end_vertex_id, edge.end_parameter))),
              "Saved edge parameter endpoints do not lie on their line carrier")
        edges[frozenset((slots[edge.start_vertex_id], slots[edge.end_vertex_id]))] += 1
    check(edges == Counter(set().union(*(face[0] for face in faces.values()))), "Saved straight edge roster differs")

    # ReadMassRings checks shell ownership, cyclic trim, and both uses of every edge.
    rings = ReadMassRings(model)
    source_faces = {row.id: row for row in model.faces}
    planes = {row.id: row for row in model.surfaces}
    loops = {row.id: row for row in model.loops}
    expected_by_edges = {shape[0]: (role, shape[1], shape[2]) for role, shape in faces.items()}
    role_ids = {}
    for use, ring_vectors in zip(model.face_uses, rings, strict=True):
        face = source_faces[use.face_id]
        plane = planes[face.surface_id]
        check(isinstance(plane, PlaneSurface) and len(face.loop_ids) == 1
              and loops[face.loop_ids[0]].outer and len(ring_vectors) == 4, "Saved face is not a single planar outer quadrangle")
        ring = tuple(xyz(point) for point in ring_vectors)
        ring_slots = tuple(point_slot(point, expected) for point in ring)
        actual_roster = cyclic_roster(ring_slots)
        check(actual_roster in expected_by_edges, "Saved face trim edge incidence differs")
        role, outward, offset = expected_by_edges[actual_roster]
        plane_normal = unit(xyz(plane.normal))
        sign = 1 if face.same_sense != (use.reversed != shell_use.reversed) else -1
        pole = scale(plane_normal, sign)
        ring_normal = unit(cross(sub(ring[1], ring[0]), sub(ring[2], ring[0])))
        check(near(pole, outward, ANGULAR_TOLERANCE) and near(ring_normal, outward, ANGULAR_TOLERANCE)
              and abs(dot(outward, xyz(plane.origin)) - offset) <= LINEAR_TOLERANCE
              and all(abs(dot(outward, point) - offset) <= LINEAR_TOLERANCE for point in ring),
              "Saved oriented face and trim differ from the authored boundary")
        check(role not in role_ids, "Saved shell duplicates a face role")
        role_ids[role] = face.id
    check(set(role_ids) == set(faces), "Saved shell does not cover all authored face roles")
    return role_ids


def verify_case(cache, document, source, physical, native=None):
    from convert.adapters.solidworks.Container.Archive import ArchiveError
    from convert.Geometry.Parasolid import DecodeBrepModel, NativeId

    try:
        shape = rectangle(source["compact_contour_probe"])
        expected, faces, volume, center = shape
        roles = verify_shell_model(document.brep, expected, faces)
        check(physical is not None, "No unique typed active partition owner")
        packet = physical["active_partition"]
        model = document.brep
        attached = [value for value in document.brep_payloads
                    if value.source_stream == PARTITION and value.kind == "partition"]
        check(packet["stream_sha256"] == digest(cache) and len(attached) == 1
              and attached[0].sha256 == packet["payload_sha256"], "Exact active partition digest differs")
        payload_data = attached[0].data
        check(payload_data is not None and digest(payload_data) == packet["payload_sha256"]
              and DecodeBrepModel(payload_data) == model, "Public shell differs from the selected physical payload")
        ordinals = packet["owned_ordinals"]
        check(ordinals["body"] == [packet["body"]] and packet["solid_region"] in ordinals["region"]
              and packet["solid_shell"] in ordinals["shell"], "Typed active body does not own its solid region and shell")
        # #121 ReadIndex normalizes a short wire ordinal by subtracting one. Public IDs keep it.
        for kind, records in (("face", model.faces), ("edge", model.edges), ("vertex", model.vertices),
                              ("loop", model.loops), ("coedge", model.coedges),
                              ("surface", model.surfaces), ("curve", model.curves)):
            expected_ids = {NativeId(kind, ordinal + 1) for ordinal in ordinals[kind]}
            check({record.id for record in records} == expected_ids,
                  f"Public {kind} roster differs from the typed physical body's wire ordinals")
        atom, producer = physical["configuration_atom"]["atom_id"], physical["configuration_atom"]["producer_id_fields"]
        operation = source["compact_contour_probe"]
        transfer = operation["terminal_transfer"]
        source_producer = operation["terminal_operation"]["native_feature_id"]
        check(transfer["configuration_atom"] == source["configuration_atom"]["object"]
              and source_producer == source["configuration_atom"]["producer_id_fields"]
              and (atom, producer) == (transfer["native_atom"], source_producer)
              and packet["marks"] == source["active_partition"]["marks"], "Typed active owner or marks differ")
        same_observed_stamps = (packet["owned_timestamp"] == source["active_partition"]["owned_timestamp"]
                                and physical["configuration_atom"]["match_words"]
                                == source["configuration_atom"]["match_words"])
        check(same_observed_stamps, "Observed body timestamp or configuration stamps differ")
        if native is not None:
            verify_native_measurement(native, expected, faces, volume, center)
    except (ArchiveError, KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError) as error:
        return {"geometry_and_owner_match": False, "reason": str(error)}
    return {"geometry_and_owner_match": True, "source_volume_mm3": volume, "source_center_mm": center,
            "physical_body_ordinal": packet["body"] + 1, "physical_solid_region_ordinal": packet["solid_region"] + 1,
            "physical_solid_shell_ordinal": packet["solid_shell"] + 1, "public_face_roles": roles,
            "physical_partition_sha256": packet["stream_sha256"],
            "body_timestamp": packet["owned_timestamp"], "marks": packet["marks"],
            "configuration_stamps": physical["configuration_atom"]["match_words"],
            "native_surface_measurements_checked": native is not None}


def compare_congruent_cache(cohort, owners):
    from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive

    host_label, foreign_label = "Probe1Restored", "Probe2Restored"
    host, observed, _ = cohort[host_label]
    original = SldprtArchive.from_bytes(host)
    foreign = SldprtArchive.from_bytes(cohort[foreign_label][0])
    replacement = foreign.require(PARTITION)
    check(digest(replacement) != digest(original.require(PARTITION)), "Congruent partition bytes unexpectedly agree")
    streams = original.streams
    streams[PARTITION] = replacement
    variant = BuildSldprt(streams, Template=host)
    check(SldprtArchive.from_bytes(variant).streams == streams, "Swap changed a member outside the active partition")
    document = sdk(variant)
    outcome = verify_case(replacement, document, owners[host_label], owners[foreign_label], observed)
    public = topology(document)
    check(outcome["geometry_and_owner_match"] and public["kernel_design_body_id"] == ""
          and public["design_topology"] == [0, 0, 0] and public["design_volume_mm3"] is None,
          "Congruent substitution did not exercise the lineage limit and unchanged public refusal")
    return {
        "host_source_sha256": digest(host),
        "replacement_source_sha256": digest(cohort[foreign_label][0]),
        "host_partition_sha256": owners[host_label]["active_partition"]["stream_sha256"],
        "replacement_partition_sha256": digest(replacement),
        "swapped_archive_sha256": digest(variant),
        "comparison": outcome,
        "public": public,
    }


def main():
    parser = argparse.ArgumentParser(description="Compare saved rectangular Boss partitions to typed design and native observations")
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, default=ROOT)
    args = parser.parse_args()
    cohort = inputs(args.audit)
    typed = subprocess.check_output(
        [sys.executable, "-B", str(Path(__file__).with_name("VerifySavedBodyOwnership.py").resolve()),
         "--typed-only", "--with-ordinals", "--audit", str(args.audit), "--reader", str(args.reader)],
        timeout=120,
    )
    owners = json.loads(typed)
    sys.path.insert(0, str(ROOT / "src"))
    report = package_cases(cohort, args.fixtures, owners, warm_check=verify_case)
    print(json.dumps({
        "analytic_warm_comparison": report["analytic_warm_comparison"],
        "congruent_cache_contrast": compare_congruent_cache(cohort, owners),
        "p04_linked_controls": report["p04_linked_controls"],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

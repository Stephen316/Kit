# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

import argparse
from hashlib import sha256
import json
from math import atan2, cos, dist, hypot, isclose, pi, sin, tau
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "re/automation"))

from InferenceGrid.MeasureBodies import near
from convert import open_document
from convert.adapters.solidworks.Container.Archive import ArchiveError
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Adapter import NativePartModel
from convert.adapters.solidworks.Resolved.Circular.Part import OpenCircular
from interchange.brep.Curves.BrepCurves import CircleCurve, LineCurve
from interchange.brep.Surfaces.BrepSurfaces import CylinderSurface, PlaneSurface

D19 = "re/solidworks/v2026/corpus/curves-discovery/D19Annulus.SLDPRT"
D19_HASH = "2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439"
P02 = "re/automation/PairedCaptures/P02/solidworks-4a9e35f34a39"
P02_RECEIPT_HASH = "f96892773ceadb4fa608395af20bb1dcee8690d7bb100865cc16c0920ec60b2a"
P05 = "re/automation/PairedCaptures/P05/solidworks-c3d4361662e0"
P05_RECEIPT_HASH = "2961ec805b28ae02d8e84494079da804339d61aa6f925b286367fd24954634bd"
TOLERANCE_MM = 1e-8


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, expected):
    content = path.read_bytes()
    check(sha256(content).hexdigest() == expected, f"{path.name}: immutable digest differs")
    return content


def cohort(root, folder, receipt_hash):
    path = root / folder
    receipt = json.loads(pinned(path / "receipt.json", receipt_hash))
    measurements = json.loads(pinned(path / receipt["measurements"], receipt["measurement_receipt_sha256"]))
    check(receipt["errors"] == 0 and not measurements["errors"], "historical capture failed")
    observations = measurements["observations"]
    before, after = (observations["healthy_control_" + stage] for stage in ("before", "after"))
    check(before["native_sha256"] == after["native_sha256"]
          and before["body_count"] == after["body_count"] == 1
          and before["open_status"] == after["open_status"] == {"errors": 0, "warnings": 0}
          and near(before["volume_mm3"], after["volume_mm3"], 1e-8)
          and dist(before["center_of_mass_mm"], after["center_of_mass_mm"]) < TOLERANCE_MM,
          "historical controls do not bracket a healthy measurement")
    check(receipt["native_files"] == measurements["saves"], "native save receipts disagree")
    for row in receipt["native_files"]:
        data = pinned(path / row["file"], row["sha256"])
        check(len(data) == row["size_bytes"] and row["save_errors"] == row["save_warnings"] == 0,
              "saved file reports a failed native save")
        observed = observations["reopened_files"][row["file"]]
        check(observed["open_status"] == {"errors": 0, "warnings": 0}, "archived native reopen failed")
        yield row, data, observed


def sdk(data, include_brep):
    return open_document(data, source_format="solidworks.sldprt",
                         include_brep=include_brep, include_tessellation=False)


def vec(value):
    return value.x, value.y, value.z


def near_point(left, right):
    return dist(left, right) < TOLERANCE_MM


def principal_axis(value):
    return near_point((value.x, value.y, abs(value.z)), (0, 0, 1))


def signed_sector(brep, center, radii, z_values, angle):
    vertices = [vec(vertex.point) for vertex in brep.vertices]
    azimuths = []
    for x, y, _ in vertices:
        candidate = atan2(y - center[1], x - center[0])
        if not any(abs((candidate - ray + pi) % tau - pi) < 1e-8 for ray in azimuths):
            azimuths.append(candidate)
    check(len(azimuths) == 2, "sector endpoints do not identify two rays")
    first, second = sorted(azimuths)
    if not isclose(second - first, angle, rel_tol=0, abs_tol=1e-8):
        first, second = second, first + tau
    check(isclose(second - first, angle, rel_tol=0, abs_tol=1e-8),
          "sector endpoint rays disagree with arc intervals")
    expected = [(center[0] + r * cos(t), center[1] + r * sin(t), z)
                for r in radii for t in (first, second) for z in z_values]
    check(len(vertices) == len(expected) and all(sum(near_point(v, p) for v in vertices) == 1 for p in expected),
          "sector vertices do not close both cap rectangles")
    return first, second


def annulus(document):
    brep = document.brep
    check(brep is not None and len(brep.bodies) == len(brep.regions) == len(brep.shells) == 1
          and brep.regions[0].solid and brep.shells[0].closed and not brep.wires
          and not brep.validate(frozenset(body.id for body in document.bodies)),
          "expected one validated closed analytic solid")
    cylinders = [surface for surface in brep.surfaces if isinstance(surface, CylinderSurface)]
    caps = [surface for surface in brep.surfaces
            if isinstance(surface, PlaneSurface) and principal_axis(surface.normal)]
    check(len(cylinders) == len(caps) == 2 and len(brep.faces) == len(brep.surfaces),
          "expected two cylindrical sides and two horizontal caps")
    circles = {curve.id: curve for curve in brep.curves if isinstance(curve, CircleCurve)}
    line_ids = {curve.id for curve in brep.curves if isinstance(curve, LineCurve)}
    rims = [edge for edge in brep.edges if edge.curve_id in circles]
    check(len(rims) == len(circles) == 4 and len(brep.curves) == len(brep.edges)
          and len(circles) + len(line_ids) == len(brep.curves), "unexpected rim or seam carriers")
    angles = [edge.end_parameter - edge.start_parameter for edge in rims]
    angle = angles[0]
    check(0 < angle <= tau + 1e-9 and all(isclose(a, angle, rel_tol=0, abs_tol=1e-9) for a in angles),
          "annular rim sweep intervals disagree")
    inner, outer = sorted(side.radius for side in cylinders)
    low, high = sorted(cap.origin.z for cap in caps)
    x, y, _ = vec(cylinders[0].origin)
    check(0 < inner < outer and low < high
          and all(principal_axis(side.axis) and hypot(side.origin.x - x, side.origin.y - y) < TOLERANCE_MM
                  for side in cylinders), "annular sides do not share a vertical axis")
    check(all(sum(near(curve.radius, radius, TOLERANCE_MM)
                  and near_point(vec(curve.center), (x, y, z))
                  and principal_axis(curve.axis) for curve in circles.values()) == 1
              for radius in (inner, outer) for z in (low, high)), "rims disagree with their cylindrical and cap carriers")

    coedges = {use.id: use.edge_id for use in brep.coedges}
    loops = {loop.id: tuple(coedges[use] for use in loop.coedge_ids) for loop in brep.loops}
    boundaries = {face.surface_id: [edge for loop in face.loop_ids for edge in loops[loop]] for face in brep.faces}
    check(set(boundaries) == {surface.id for surface in brep.surfaces}, "faces do not own distinct surfaces")
    for rim in rims:
        curve = circles[rim.curve_id]
        owners = {surface for surface, edges in boundaries.items() if rim.id in edges}
        expected_owners = {side.id for side in cylinders if near(side.radius, curve.radius, TOLERANCE_MM)}
        expected_owners |= {cap.id for cap in caps if near(cap.origin.z, curve.center.z, TOLERANCE_MM)}
        check(owners == expected_owners and len(owners) == 2
              and all(boundaries[owner].count(rim.id) == 1 for owner in owners),
              "rim is not shared by the corresponding cylinder and cap")

    if isclose(angle, tau, rel_tol=0, abs_tol=1e-9):
        check(len(brep.faces) == 4 and not line_ids
              and all(edge.start_vertex_id == edge.end_vertex_id for edge in rims),
              "full annulus does not close across its four rims")
        interval = None
        centroid = x, y, (low + high) / 2
    else:
        check(angle < pi and len(brep.faces) == 6 and len(line_ids) == 8
              and all(edge.start_vertex_id != edge.end_vertex_id for edge in rims),
              "expected a sector below half turn with two radial closing faces")
        start, end = interval = signed_sector(brep, (x, y), (inner, outer), (low, high), angle)
        end_planes = [surface for surface in brep.surfaces
                      if isinstance(surface, PlaneSurface) and not principal_axis(surface.normal)]
        check(len(end_planes) == 2, "sector does not own two end planes")
        straight_edges = {edge.id for edge in brep.edges if edge.curve_id in line_ids}
        for plane in end_planes:
            normal = vec(plane.normal)
            check(abs(normal[2]) < TOLERANCE_MM
                  and abs((plane.origin.x - x) * normal[0] + (plane.origin.y - y) * normal[1]) < TOLERANCE_MM
                  and len(boundaries[plane.id]) == 4
                  and all(edge in straight_edges for edge in boundaries[plane.id]),
                  "sector end is not a radial plane with a straight perimeter")
        check(all(sum(abs(plane.normal.x * cos(ray) + plane.normal.y * sin(ray)) < TOLERANCE_MM
                      for plane in end_planes) == 1 for ray in interval),
              "sector end planes do not align with the observed boundary rays")
        radial_moment = 2 * (outer**3 - inner**3) / (3 * angle * (outer**2 - inner**2))
        centroid = x + radial_moment * (sin(end) - sin(start)), y + radial_moment * (cos(start) - cos(end)), (low + high) / 2
    return {"radii_mm": [inner, outer], "cap_heights_mm": [low, high], "sweep_radians": angle,
            "sector_interval_radians": interval, "volume_mm3": (outer**2 - inner**2) * (high - low) * angle / 2,
            "centroid_mm": centroid, "face_count": len(brep.faces), "edge_count": len(brep.edges)}


def source_observation(data, document):
    archive = SldprtArchive.from_bytes(data)
    model = NativePartModel(archive, None)
    return {
        "operation": [(row.name, row.kind, row.axis_source_kind, row.axis_source_id) for row in model.operations],
        "public_definition": type(document.feature_timeline[-1].definition).__name__,
        "public_parameters": {row.id: row.value.value for row in document.parameters},
        "source_scalars": [(row.name, row.value_offset, row.value, row.role)
                           for row in model.scalars if row.name in {p.name for p in document.parameters}],
        "source_constraints": [[(str(rule.kind), rule.parameter_id) for rule in row.constraints]
                               for row in document.sketches],
        "source_entities": [[(str(row.kind), row.construction) for row in sketch.entities]
                            for sketch in document.sketches],
        "design_body_volume_mm3": [row.topology.volume for row in document.bodies],
        "diagnostics": [row.code for row in document.diagnostics],
    }


def discovery(root):
    data = pinned(root / D19, D19_HASH)
    document = sdk(data, True)
    report = source_observation(data, document)
    check(report["operation"] == [("CurveBoss", "join", None, None)]
          and report["source_entities"] == [[("point", True), ("circle", True), ("circle", True)]],
          "D19 frozen SDK source boundary changed")
    shape = annulus(document)
    source = {offset: value for _, offset, value, _ in report["source_scalars"]}
    check(len(source) == 3 and all(any(near(1000 * v, expected, TOLERANCE_MM) for v in source.values())
                                   for expected in (*shape["radii_mm"], shape["cap_heights_mm"][1])),
          "D19 independent partition and source scalars disagree")
    archive = SldprtArchive.from_bytes(data)
    try:
        OpenCircular(archive.require("Contents/Config-0"), archive.require("Contents/Config-0-ResolvedFeatures"), 19000)
    except ArchiveError as error:
        report["typed_circle_refusal"] = str(error)
    else:
        raise ValueError("D19 frozen typed circle entry no longer refuses")
    p02 = []
    for row, control, measured in cohort(root, P02, P02_RECEIPT_HASH):
        read = sdk(control, True)
        check(measured["body_count"] == 0 and not read.bodies and read.brep is None
              and len(read.sketches) == 1
              and sum(str(member.kind) == "circle" and not member.construction
                      for member in read.sketches[0].entities) == 1,
              "P02 single-circle negative control differs")
        p02.append({"file": row["file"], "sha256": row["sha256"]})
    return {"D19": {"sha256": D19_HASH, "partition": shape, "source": report}, "P02_controls": p02}


def held_out(root):
    result = []
    for row, data, measured in cohort(root, P05, P05_RECEIPT_HASH):
        full = sdk(data, True)
        design = sdk(data, False)
        shape = annulus(full)
        check(measured["body_count"] == 1 and near(shape["volume_mm3"], measured["volume_mm3"], 1e-8)
              and near_point(shape["centroid_mm"], measured["center_of_mass_mm"]),
              f"{row['file']}: analytic partition differs from independent native measurements")
        (revolve,) = [feature for feature in measured["feature_tree"] if feature["name"] == "Revolution"]
        operation = revolve["operation"]
        check(near(shape["sweep_radians"], operation["angle_rad"], 1e-9), "native sweep and partition disagree")
        interface = source_observation(data, design)
        check(interface["source_entities"] == source_observation(data, full)["source_entities"]
              and len(design.sketches) == 1 and design.brep is None
              and sum(str(entity.kind) == "line" and not entity.construction
                      for entity in design.sketches[0].entities) == 4, "P05 meridian topology differs")
        (profile,) = [feature for feature in measured["feature_tree"] if feature["name"] == "AnnulusProfile"]
        dimension_rows = [
            (feature, dimension) for feature in (profile, revolve) for dimension in feature["dimensions"]
        ]
        native_dimensions = {dimension["name"]: dimension["system_value"] for _, dimension in dimension_rows}
        check(set(native_dimensions) == {"inner_radius_mm", "outer_radius_mm", "height_mm", "angle_deg"},
              "native driver roster differs")
        check(len(dimension_rows) == len(native_dimensions)
              and all(dimension["driven_state"] == 2 and dimension["full_name"].split("@")[:2]
                      == [dimension["name"], feature["name"]] for feature, dimension in dimension_rows),
              "native driver is unqualified or not driving")
        check(all(near(interface["public_parameters"].get(
            f"sldprt:parameter:{34 if key == 'angle_deg' else 26}:{key}"),
            value * (180 / pi if key == "angle_deg" else 1000), 1e-8)
                  for key, value in native_dimensions.items()), "public driver values differ from native readback")
        (native_sketch,) = measured["sketches"]
        (construction_axis,) = [entity for entity in native_sketch["entities"] if entity["construction"]]
        check(native_sketch["name"] == profile["name"] and native_sketch["fully_defined"]
              and native_sketch["region_count"] == 1
              and near_point(construction_axis["start_world_mm"], (0, 0, 0))
              and near_point(construction_axis["end_world_mm"], (0, 0, 20))
              and any([row["id"] for row in relation["entities"]] == [construction_axis["id"]]
                      for relation in native_sketch["relations"]),
              "native sketch readback lacks the construction line and its unary relation")
        result.append({"file": row["file"], "sha256": row["sha256"], "partition": shape,
                       "native": {"volume_mm3": measured["volume_mm3"], "centroid_mm": measured["center_of_mass_mm"],
                                  "revolution": operation, "driver_system_values": native_dimensions,
                                  "construction_axis": construction_axis},
                       "source": interface})
    return result


def main():
    parser = argparse.ArgumentParser(description="Verify annular source distinctions and analytic partitions")
    parser.add_argument("--inputs-from", type=Path, default=ROOT, help="checkout with the exact receipt-pinned inputs")
    parser.add_argument("--partition", choices=("discovery", "holdout"), required=True)
    arguments = parser.parse_args()
    action = discovery if arguments.partition == "discovery" else held_out
    print(json.dumps(action(arguments.inputs_from), sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

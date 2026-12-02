"""Verify the independently generated two-circle geometry block without CAD."""

import argparse
from hashlib import sha256
import json
from math import dist, isclose
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[3] / "src")]

from SketchGeometry import AnnularGeometry, write_annular_geometry
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import ArchiveError, ContainerMo
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Definition import ArchiveWriter
from convert.adapters.solidworks.Container.Format import KResolvedFeaturesStream
from convert.adapters.solidworks.Sketch.CircularMembers import CircularCursor, ReadPoints
from convert.adapters.solidworks.Sketch.Members import ReadMember, ReadPointSlot

SOURCE = "2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439"
RESOLVED = "f060ce51f18646089b001ec2842be6e90868bc439602a678f9881f8274809690"
CLASS_SEED = 186
START = 6049
END = 6786


def digest(blob):
    return sha256(blob).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inspect_geometry(blob, start, ordinary_class=None):
    classes = {} if ordinary_class is None else {ordinary_class: "sgArcHandle"}
    cursor = CircularCursor(ArchiveCursor(blob, start, CLASS_SEED, classes, {}))
    points = ReadPoints(cursor)
    require(not cursor.PointReferences, "generated points must have no external proxies")
    for point in points:
        detail = CircularCursor(ArchiveCursor(blob, point["span"][0], CLASS_SEED, classes, {}))
        require(detail.ReadInts("<H") == (0,), "expected an ordinary inline point")
        ReadMember(detail)
        require(detail.ReadInts("<H") == (0x1E,), "expected the ordinary 2D point state")
        position_start = detail.Offset
        require(detail.ReadPoint(2) == point["xy_m"], "point position range differs")
        point["position_span"] = [position_start - start, detail.Offset - start]
        require(detail.ReadInts("<2H") == ((0 if point["slot"] == 0 else 2), 2),
                "ordinary point type or permanence event count differs")
    require(cursor.ReadInts("<4i") == (0, 0, 0, 2), "expected two arcs and no other primary curves")
    arcs = []
    for arc_slot in range(2):
        begin = cursor.Offset
        require(cursor.ReadInts("<H") == (0,), "expected an ordinary inline arc")
        mark, creation, flags, flags_two, relations, external = ReadMember(cursor)
        endpoints_offset = cursor.Offset - start
        first, last = ReadPointSlot(cursor), ReadPointSlot(cursor)
        segment_flags = cursor.ReadInts("<2H")
        (scale,) = cursor.ReadPoint(1)
        (orientation,) = cursor.ReadInts("<i")
        center = ReadPointSlot(cursor)
        require((mark, creation, flags, flags_two, relations, external) ==
                (arc_slot + 1, arc_slot + 1, 4, 0, 1, 0)
                and first == last and 0 <= center < len(points) and 0 <= first < len(points) and first != center
                and (segment_flags, scale, orientation) == ((1, 0), -1.0, 1)
                and cursor.ReadInts("<4i") == (-2, -2, -2, -2),
                "ordinary full arc fields or owner differ")
        (handle,) = points[first]["arc_adjacency"]
        require(cursor.Handles[handle] == (arc_slot, -1, 0), "seam handle targets another arc")
        arcs.append({
            "id": creation, "span_relative": [begin - start, cursor.Offset - start],
            "endpoints_offset_relative": endpoints_offset,
            "center_slot": center, "seam_slot": first, "adjacency_object": handle,
            "radius_m": dist(points[center]["xy_m"], points[first]["xy_m"]),
        })
    require(cursor.ReadInts("<8i") == (0,) * 8, "expected no remaining geometry groups")
    require([arc["center_slot"] for arc in arcs] == [0, 0] and [arc["seam_slot"] for arc in arcs] == [1, 2]
            and len({arc["adjacency_object"] for arc in arcs}) == 2
            and not points[0]["arc_adjacency"] and [row["id"] for row in points] == [2, 1, 3]
            and [row["references"] for row in points] == [1, 0, 0]
            and len(cursor.Handles) == 2, "annular point and resolved arc ownership differ")
    for point in points:
        point["span"] = [index - start for index in point["span"]]
    return {"points": points, "arcs": arcs, "end": cursor.Offset - start, "next_index": cursor.NextIndex}


def generate(geometry, existing_class=None):
    writer = ArchiveWriter()
    writer.SetNextIndex(CLASS_SEED)
    if existing_class is not None:
        writer.classes["sgArcHandle"] = existing_class
    write_annular_geometry(writer, KConfigGen, geometry)
    blob = writer.build()
    report = inspect_geometry(blob, 0, existing_class)
    require(report["end"] == len(blob) and report["next_index"] == writer.next_index,
            "typed reader and writer did not close the same archive boundary")
    require(report["points"][0]["xy_m"] == geometry.center_m, "centre differs from model input")
    for arc, radius in zip(report["arcs"], (geometry.outer_radius_m, geometry.inner_radius_m), strict=True):
        require(isclose(arc["radius_m"], radius, rel_tol=1e-14, abs_tol=0.0),
                "decoded seam radius differs from model input")
    return blob, report


def sample(blob, report):
    return {"bytes": len(blob), "sha256": digest(blob), "geometry": report}


def verify(source):
    source_bytes = source.read_bytes()
    require(digest(source_bytes) == SOURCE, "unexpected D19 discovery archive digest")
    archive = SldprtArchive.from_bytes(source_bytes)
    resolved = archive.require(KResolvedFeaturesStream)
    require(digest(resolved) == RESOLVED and ContainerMo(archive.streams) == KConfigGen,
            "unexpected D19 resolved stream")
    # These are the separately authored input from D19's discovery recipe, not decoded geometry.
    d19 = AnnularGeometry((5.371 * 0.001, -7.193 * 0.001), 23.719 * 0.001, 11.137 * 0.001)
    generated, owned = generate(d19)
    require(inspect_geometry(resolved, START) == owned
            and START + owned["end"] == END and resolved[START:END] == generated,
            "model-generated block differs physically from D19")

    inner, inner_geometry = generate(AnnularGeometry(d19.center_m, d19.outer_radius_m, 0.0085))
    outer, outer_geometry = generate(AnnularGeometry(d19.center_m, 0.02675, d19.inner_radius_m))
    shifted, shifted_geometry = generate(AnnularGeometry((-0.013, 0.004125), d19.outer_radius_m, d19.inner_radius_m))
    for changed, expected_slots in ((inner, {2}), (outer, {1}), (shifted, {0, 1, 2})):
        require(len(changed) == len(generated), "coordinate edit unexpectedly changed allocation size")
        offsets = {index for index, (old, new) in enumerate(zip(generated, changed, strict=True)) if old != new}
        actual_slots = set()
        for point in owned["points"]:
            first, last = point["span"]
            hit = {index for index in offsets if first <= index < last}
            if hit:
                coordinates = set(range(*point["position_span"]))
                require(hit <= coordinates, "geometry edit changed a non-coordinate field")
                actual_slots.add(point["slot"])
                offsets -= hit
        require(not offsets and actual_slots == expected_slots, "coordinate edits escaped their actual owned points")

    remapped, remapped_geometry = generate(AnnularGeometry((0.002125, -0.00375), 0.0105, 0.0047), 170)
    require(remapped_geometry["next_index"] == CLASS_SEED + 2 and
            [row["adjacency_object"] for row in remapped_geometry["arcs"]] == [186, 187],
            "existing class reference did not allocate two distinct objects")
    try:
        invalid = bytearray(inner)
        invalid[inner_geometry["arcs"][1]["endpoints_offset_relative"]] = 1
        inspect_geometry(invalid, 0)
    except (ArchiveError, ValueError):
        pass
    else:
        raise ValueError("altered seam ownership was accepted")
    return {
        "scope": "annular-sketch-geometry-arrays-only",
        "source_sha256": SOURCE, "resolved_sha256": RESOLVED, "source_span": [START, END],
        "source_block_exact": True, "source_block": sample(generated, owned),
        "contrasts": {
            "inner_radius": sample(inner, inner_geometry), "outer_radius": sample(outer, outer_geometry),
            "translated_center": sample(shifted, shifted_geometry),
            "existing_archive_class": sample(remapped, remapped_geometry),
        },
        "full_native_part_generated": False,
        "native_application_observations": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.source), sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()

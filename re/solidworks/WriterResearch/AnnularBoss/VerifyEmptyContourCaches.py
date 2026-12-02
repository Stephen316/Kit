"""Verify exact empty cache framing and keep D19 body-ring sense separate."""

import argparse
import json
from math import isclose, tau
from pathlib import Path
from struct import pack_into
import subprocess
import sys

from VerifyContourChains import CONTROLS, D19_END, resolved_from
from VerifyRadialValues import DISCOVERY_MODEL, reject
from VerifySketchGeometry import RESOLVED, SOURCE, digest, require
from EmptyContourCaches import (
    LIST_CLASS, ORDINARY_PROFILE_BODY_TYPE, PROFILE_CONTOUR_STATE, SKETCH_CLASS,
    AnnularCacheState, write_empty_profile_caches, write_empty_sketch_regions,
)
from ContourChains import PROFILE_CLASS
from PartArchive import PartArchiveWriter
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import KClassRefKind
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor

SOURCE_FULL_PINS = {
    "d473920ac5c13776b74b408430a01466aaffa284c073caf55017985e7359bce1",
    "009615a2aeb0d764f93d7e2043b6987428da6cc83052d8e1a26ee2a9456214ad",
}


def read_sketch_tail(resolved, start, next_object, list_class):
    cursor = ArchiveCursor(resolved, start, next_object, {list_class: LIST_CLASS}, {})
    _, _, region = cursor.TakePointer((LIST_CLASS,), KClassRefKind, CompactOnly=True)
    require(cursor.ReadInts("<2H") == (0, 0), "expected an empty region list and silhouette group")
    require(cursor.ReadInts("<7i") == (0,) * 7, "expected empty block, loop and slot managers")
    return region, cursor.Offset


def read_profile_caches(resolved, start):
    cursor = ArchiveCursor(resolved, start, 1, {}, {})
    require(cursor.ReadInts("<iB") == (ORDINARY_PROFILE_BODY_TYPE, 1),
            "expected the ordinary profile's absent embedded body")
    require(cursor.ReadInts("<iHI") == (0, 0, 0), "expected empty body map, owner array and data")
    require(cursor.ReadInts("<IH") == (PROFILE_CONTOUR_STATE, 0), "expected empty profile contour list")
    return cursor.Offset


def write_caches(model, next_object, list_class, sketch_object, profile_object):
    writer = PartArchiveWriter()
    writer.SetNextIndex(next_object)
    writer.classes[LIST_CLASS] = list_class
    writer.objects.update({sketch_object: SKETCH_CLASS, profile_object: PROFILE_CLASS})
    state = AnnularCacheState(model)
    profile = ArchiveNode(RuntimeClass(PROFILE_CLASS, 1), {"pd_f80": model})
    write_empty_sketch_regions(writer, KConfigGen, model, sketch_object, state)
    return writer, profile, state


def compare(name, source, typed, body_start, model):
    start, end = typed["sketch_tail"]
    require(typed["region_type"] == LIST_CLASS and typed["region_fields"] == {"n": 0, "items": []}
            and not typed["populated_region_and_trim_objects"] and typed["after_chain"] == body_start,
            f"{name}: typed region is populated or not linked to the known profile chain")
    require(typed["managers"] == {
        "nsilhouettes": 0, "f580": {"n": 0, "blocks": [], "m": 0, "map": [], "f40": {"n": 0, "items": []}},
        "f598": {"n": 0, "loops": []}, "f588": {"f10": 0, "n": 0, "slots": []}, "f134": 0,
    } and typed["profile_caches"] == {
        "ca30": {"f10": 3, "f198": {"empty": 1}, "n238": 0, "f238": [],
                 "f168": {"n": 0, "items": []}, "f188": {"elem": 0}},
        "f3e0": 100000, "f3e8": {"n": 0, "items": []},
    }, f"{name}: typed derived state is outside the empty branch")
    # The existing list class is shared with the earlier display list. Its
    # compact allocation slot can vary even when the remaining fields match.
    list_class = int.from_bytes(source[start:start + 2], "little") & 0x7FFF
    region, actual_end = read_sketch_tail(source, start, typed["region_list_object"], list_class)
    require((region, actual_end) == (typed["region_list_object"], end), f"{name}: region boundary differs")
    writer, profile, state = write_caches(model, region, list_class, typed["sketch_object"], typed["profile_object"])
    section = writer.build()
    require(section == source[start:end] and writer.objects[region] == LIST_CLASS,
            f"{name}: generated sketch tail differs")
    write_empty_profile_caches(writer, KConfigGen, model, profile, typed["profile_object"], state)
    body = writer.build()[len(section):]
    profile_end = read_profile_caches(source, body_start)
    require(body == source[body_start:profile_end], f"{name}: generated profile cache differs")
    return {
        "sketch_tail": {"span": [start, end], "sha256": digest(section), "region_list_object": region},
        "profile_caches": {"span": [body_start, profile_end], "sha256": digest(body)},
        "chain_objects": typed["chain_objects"],
    }


def body_rings(path):
    document = path.read_bytes()
    source_pin = digest(document)
    require(source_pin in SOURCE_FULL_PINS, "unexpected D19 full-source disclosure")
    model = json.loads(document)["brep"]
    indexed = {key: {row["id"]: row for row in model[key]["$tuple"]}
               for key in ("faces", "surfaces", "loops", "coedges", "edges", "curves")}
    caps, walls, edges = [], [], {}
    for face in indexed["faces"].values():
        surface = indexed["surfaces"][face["surface_id"]]
        rings = []
        for loop_id in face["loop_ids"]["$tuple"]:
            loop = indexed["loops"][loop_id]
            coedge_id, = loop["coedge_ids"]["$tuple"]
            coedge = indexed["coedges"][coedge_id]
            edge = indexed["edges"][coedge["edge_id"]]
            curve = indexed["curves"][edge["curve_id"]]
            require(curve["$type"] == "CircleCurve" and curve["axis"]["z"] == 1
                    and edge["start_vertex_id"] == edge["end_vertex_id"]
                    and isclose(edge["end_parameter"] - edge["start_parameter"], tau),
                    "D19 body rim is not a closed positive-axis circle")
            sign = -1 if coedge["reversed"] else 1
            rings.append({"outer": loop["outer"], "radius_mm": curve["radius"],
                          "station_mm": curve["center"]["z"], "traversal_about_z": sign})
            edges.setdefault(edge["id"], []).append(sign)
        if surface["$type"] == "PlaneSurface":
            normal = surface["normal"]["z"] * (1 if face["same_sense"] else -1)
            require(rings[0]["outer"] is True and rings[1]["outer"] is False
                    and rings[0]["radius_mm"] > rings[1]["radius_mm"]
                    and [ring["traversal_about_z"] * normal for ring in rings] == [1, -1],
                    "D19 cap rings do not have opposite traversal about the effective normal")
            caps.append({"normal_z": normal, "rings": rings})
        else:
            require(surface["$type"] == "CylinderSurface", "unexpected body carrier")
            walls.append((rings[0]["radius_mm"], face["same_sense"]))
    require(len(caps) == len(walls) == 2 and len(edges) == 4
            and all(sorted(pair) == [-1, 1] for pair in edges.values())
            and sorted(walls) == [(11.137, True), (23.719, False)],
            "D19 walls or reciprocal cap/wall orientations differ")
    return caps, source_pin


def adversarial(model):
    writer, profile, state = write_caches(model, 410, 88, 385, 383)
    tail = writer.build()
    for relative, reason in ((2, "empty region list"), (18, "empty block, loop")):
        broken = bytearray(tail)
        pack_into("<H", broken, relative, 1)
        reject(lambda: read_sketch_tail(broken, 0, 410, 88), reason)
    foreign = AnnularGeometry(model.center_m, model.outer_radius_m, model.inner_radius_m)
    for cache, reason in (
        (AnnularCacheState(foreign), "actual annular sketch"),
        (AnnularCacheState(model, regions=(foreign.arcs[0],)), "populated region"),
        (AnnularCacheState(model, loops=(model.arcs[1],)), "populated region"),
        (AnnularCacheState(model, trims=(model.arcs[1],)), "populated region"),
        (AnnularCacheState(model, embedded_body=b"x"), "populated region"),
    ):
        reject(lambda: write_empty_profile_caches(writer, KConfigGen, model, profile, 383, cache), reason)
    reject(lambda: write_empty_sketch_regions(writer, KConfigGen, model, 384, state), "allocated sketch")
    reject(lambda: write_empty_profile_caches(writer, KConfigGen, model, profile, 384, state), "allocated profile")
    require(writer.build() == tail and writer.next_index == 411, "invalid state changed the archive writer")
    write_empty_profile_caches(writer, KConfigGen, model, profile, 383, state)
    body = writer.build()[len(tail):]
    for relative, reason in ((4, "absent embedded body"), (19, "empty profile contour")):
        broken = bytearray(body)
        broken[relative] ^= 1
        reject(lambda: read_profile_caches(broken, 0), reason)
    return digest(tail), digest(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "circle", "disjoint", "reader", "full-disclosure"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    source_paths = (args.source, args.circle, args.disjoint)
    inputs = [("D19Annulus", SOURCE, RESOLVED, D19_END)] + [
        (name, entry[0], entry[1], entry[3]) for name, entry in CONTROLS.items()
    ]
    sources = [resolved_from(path, pin, stream) for path, (_, pin, stream, _) in zip(source_paths, inputs, strict=True)]
    body_observations, source_pin = body_rings(args.full_disclosure)
    inspector = Path(__file__).with_name("InspectRegionOwners121.py")
    typed = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", str(inspector), str(args.reader), *(str(path) for path in source_paths)],
        timeout=45,
    ))
    cases = {}
    for (name, pin, _, body_start), source, observation in zip(inputs, sources, typed["cases"], strict=True):
        require(observation["sha256"] == pin, "typed report does not identify this source")
        cases[name] = compare(name, source, observation, body_start, DISCOVERY_MODEL)
    resized = AnnularGeometry((-0.013175, 0.0089375), 0.016375, 0.009125)
    moved_tail, moved_body = adversarial(resized)
    require(moved_body == cases["D19Annulus"]["profile_caches"]["sha256"], "changed radii altered empty profile caches")
    print(json.dumps({
        "scope": "annular-empty-caches", "reader_revision": typed["revision"],
        "cases": cases, "relocated_tail_sha256": moved_tail, "separate_body_cap_rings": body_observations,
        "full_source_disclosure_sha256": source_pin, "populated_sketch_or_profile_trim_generated": False,
        "native_application_observations": False,
    }, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()

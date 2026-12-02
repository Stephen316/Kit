"""Verify annular radial parents against disclosed, independently typed archive owners."""

import argparse
from dataclasses import replace
import json
from math import ulp
from pathlib import Path
from struct import calcsize, pack
import subprocess
import sys

from VerifyBlindBossRecords import writer_at
from Display.Opening import EncodeDisplayOpen
from DisplayBaseHead import KBaseHeadFormat
from DisplayMasks import DisplayPrefs
from DisplayStyle import EncodeDefaultStyle
from FixedCentre import DISPLAY_HANDLE, POINT_HANDLE, FixedCentre
from OriginSketch import KObjectList, KSketchClass
from RadialPresentation import (
    AnnularLabelIntent, RadialDraft, RadialLabel, presentation_fields, radial_placement, write_radial_parents,
    write_sketch_through_radial,
)
from RadialValues import RADIAL_CLASS, make_parameter, RadialDriver
from SketchGeometry import AnnularGeometry
from VerifyContourChains import CONTROLS, resolved_from
from VerifyPrimaryChooser import CURVE_MANIFEST, EXTRA_CONTROLS
from VerifyFixedCentre import POINT_CLASS_SEED
from VerifyRadialValues import DISCOVERY_MODEL, SOURCE_NAME_CLASS, new_object, reject
from VerifySketchGeometry import CLASS_SEED, RESOLVED, SOURCE, START, digest, require
from VerifyTerminalSequence import ORTHOGONAL
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeString, ReadTag
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Sketch.DimHandle import ReadDimHandle

DRAFT = RadialDraft(DisplayPrefs(design_intent=True, inward_tolerance_rounding=False, remove_zero=False,
                                 uppercase_dimension=False), (1, 1), 0, True, False, 1, 2, 2, True)


def xyz(values):
    return tuple(values[axis] for axis in "xyz")


def values_for(geometry):
    return tuple(ArchiveNode(RuntimeClass(RADIAL_CLASS, 1), {
        "arc_owner": arc, "f28": make_parameter(RadialDriver(arc, f"D{slot}"), arc.radius_m),
    }) for slot, arc in enumerate(geometry.arcs, 1))


def differing_runs(left, right):
    runs = []
    for index, (first, second) in enumerate(zip(left, right, strict=True)):
        if first != second:
            if runs and runs[-1][1] == index:
                runs[-1][1] += 1
            else:
                runs.append([index, index + 1])
    return runs


def compare_fields(name, raw, row):
    fields = row["fields"]
    world = xyz(fields["text"])
    x, y, z = world
    local = {"D17TopCircle": (x, -z, y), "D18RightCircle": (-z, y, x)}.get(name, world)
    diameter = fields["f7f8"] == "<MOD-DIAM>"
    center = xyz(fields["f958"])[:2]
    require(fields["f7f8"] in ("R", "<MOD-DIAM>") and fields["f958"] == fields["f988"]
            and fields["f950"] == row["driver"] and fields["cached"] == pack("<d", row["driver"]).hex()
            and fields["f2b0"] == [{"v": 200}] and fields["f8c0"] == 4,
            "typed parent does not own its actual driver cache and annotation state")
    inline, place, cache, close = presentation_fields(center, local, world, row["driver"], DRAFT, fields["ff80"],
                                                       diameter=diameter)
    _, handle_end, _ = row["handle"]
    favorite, favorite_end, _ = row["favorite"]
    start = row["span"][0]
    body = start + ReadTag(raw, start).size
    require(raw[body:row["handle"][0]] == EncodeDisplayOpen(KConfigGen, 200, fields["f58"]) + EncodeDefaultStyle() + inline,
            "radial prototype or spatial authored text differs physically")
    require(raw[handle_end + len(place):favorite] == cache, "radial reference-norm or driving length cache differs")
    padding = calcsize(KBaseHeadFormat) + calcsize("<9dI")
    saved_close = raw[favorite_end:row["span"][1]]
    require(close[:padding] == saved_close[:padding] and close[padding + 4:] == saved_close[padding + 4:],
            "radial style, explicit selected leader or subtype fields differ")
    saved_place = raw[handle_end:handle_end + len(place)]
    first = calcsize("<3H") + len(EncodeString(fields["f7f8"])) + 3 * len(EncodeString(""))
    last = first + calcsize("<22di7H")
    require(place[:first] == saved_place[:first] and place[first + 40:last] == saved_place[first + 40:last],
            "radial placement differs outside its identified binary64 arithmetic fields")
    direction, ratio, setback, normal = radial_placement(center, local, row["driver"], diameter=diameter)
    predicted = (*direction, ratio, setback, *direction)
    captured = (*xyz(fields["f880"]), fields["f8a8"], fields["f8b0"], *xyz(fields["fa38"]))
    deltas = tuple(int(round(abs(a - b) / ulp(a))) for a, b in zip(predicted, captured, strict=True))
    require(max(deltas) <= 16 and normal == fields["fad0"], "radial arithmetic differs beyond bounded source precision")
    return {"span": row["span"], "driver": row["driver"], "name": fields["f7f8"], "leader": fields["ff80"],
            "normal_offset": local[2], "source_arithmetic_deltas_ulp": deltas,
            "placement_byte_differences": [[handle_end + low, handle_end + high]
                                            for low, high in differing_runs(saved_place, place)],
            "ignored_matrix_word": [favorite_end + padding, saved_close[padding:padding + 4].hex()]}


def compare_annulus(raw, typed):
    start, stop = typed["span"]
    sketch = typed["sketch"]
    list_class = ReadTag(raw, start).index
    writer = writer_at(typed["list_object"], {KObjectList: list_class}, {sketch: KSketchClass})
    values = values_for(DISCOVERY_MODEL)
    labels = tuple(RadialLabel(DISCOVERY_MODEL, values[row["slot"]], xyz(row["fields"]["text"]), row["fields"]["ff80"])
                   for row in typed["displays"])
    owner = write_radial_parents(writer, KConfigGen, DISCOVERY_MODEL, sketch, values, labels, DRAFT)
    saved, generated = raw[start:stop], writer.build()
    require(len(saved) == len(generated), f"U1 generated {len(generated)} of {len(saved)} bytes")
    differences = [[start + low, start + high] for low, high in differing_runs(saved, generated)]
    expected = [[8444, 8446], [9505, 9506], [9521, 9522], [9529, 9530], [9699, 9700], [9963, 9965]]
    require(owner == typed["list_object"] and differences == expected and writer.next_index == 213,
            f"unexpected U1 disposition or owner allocation: {differences}")
    require(all(generated[low-start:high-start] == raw[low:high] for low, high, _ in (r["handle"] for r in typed["displays"])),
            "radial handle bytes differ in the composed stream")
    return {"span": [start, stop], "generated_sha256": digest(generated), "saved_sha256": digest(saved),
            "differing_runs": differences, "next_archive_index": writer.next_index}


def composed(raw, typed):
    geometry = DISCOVERY_MODEL
    assignments = tuple(AnnularLabelIntent(geometry.arcs[row["slot"]], xyz(row["fields"]["text"]), row["fields"]["ff80"])
                        for row in typed["displays"])
    start, stop = typed["span"]
    classes = {KObjectList: ReadTag(raw, start).index, "moNodeName_c": SOURCE_NAME_CLASS, POINT_HANDLE: POINT_CLASS_SEED}
    sketch = typed["sketch"]
    drivers = tuple(RadialDriver(arc, f"D{index}") for index, arc in enumerate(geometry.arcs, 1))
    allocator = PersistentIds(27)
    writer = writer_at(CLASS_SEED, classes, {sketch: KSketchClass})
    invalid = (replace(assignments[0], text_local=(float("inf"), 0.0, 0.0)), assignments[1])
    reject(lambda: write_sketch_through_radial(writer, KConfigGen, geometry, sketch, drivers, allocator,
                                               FixedCentre(geometry.points[0]), invalid, DRAFT), "finite active driver")
    require(not writer.build() and writer.classes == classes and writer.next_index == CLASS_SEED
            and allocator.NextValue == 27 and not allocator.Allocations, "radial validation advanced the input allocators")
    values, owner = write_sketch_through_radial(writer, KConfigGen, geometry, sketch, drivers, allocator,
                                               FixedCentre(geometry.points[0]), assignments, DRAFT)
    result = writer.build()
    require(result[:start - START] == raw[START:start] and len(result) == stop - START and owner == typed["list_object"]
            and allocator.NextValue == 29 and len(values) == 2, "composed points, drivers or radial list seam differs")
    region_start = typed["region_list_at"]
    return {"span": [START, stop], "sha256": digest(result), "allocation_end": writer.next_index,
            "sketch_opening": typed["sketch_span"][0], "profile_opening": typed["profile_span"][0],
            "unmodeled_before_region": [stop, region_start, digest(raw[stop:region_start])]}


def changes():
    geometry = AnnularGeometry((-0.013125, 0.00875), 0.021375, 0.009625)
    shifted = AnnularGeometry(geometry.center_m, 0.023375, geometry.inner_radius_m)
    text = ((0.023125, 0.001375, 0.0), (-0.02175, 0.027125, 0.00025))
    active = values_for(geometry)
    original_labels = tuple(RadialLabel(geometry, value, point, 0) for value, point in zip(active, text, strict=True))
    map_classes, map_objects = {KObjectList: 70}, {93: KSketchClass}

    def generate(local=geometry, labels=original_labels, values=active):
        emitter = writer_at(110, map_classes, map_objects)
        write_radial_parents(emitter, KConfigGen, local, 93, values, labels, DRAFT)
        return emitter.build()

    original = generate()
    normal = generate(labels=(replace(original_labels[0], text_local=(*text[0][:2], -0.000625)), original_labels[1]))
    runs = differing_runs(original, normal)
    normal_at = original.index(pack("<3d", *text[0])) + 16
    require(runs and all(normal_at <= a < b <= normal_at + 8 for a, b in runs), "normal-only move altered planar fields")
    planar = generate(labels=(replace(original_labels[0], text_local=(0.031125, -0.004125, 0.0)), original_labels[1]))
    expected_driver = pack("<d", active[0].FieldsValue["f28"].FieldsValue["f58"])
    require(original != planar and original.count(expected_driver) == planar.count(expected_driver) == 2,
            "planar-only move changed its owned driving length")
    new_values = values_for(shifted)
    scaled = generate(shifted, tuple(RadialLabel(shifted, value, point, 0) for value, point in zip(new_values, text, strict=True)),
                      new_values)
    changed_driver = pack("<d", new_values[0].FieldsValue["f28"].FieldsValue["f58"])
    require(scaled.count(expected_driver) == 0 and scaled.count(changed_driver) == 2, "radius edit did not update both owned values")
    ordered = generate(labels=tuple(reversed(original_labels)))
    handle_tag = ordered.index(b"moSkDimHandleRadial_c") - 6
    cursor = ArchiveCursor(ordered, handle_tag, 113, {}, map_objects)
    new_object(cursor, DISPLAY_HANDLE)
    require(ReadDimHandle(cursor, 93) == 1, "visual ordering overrode the actual G1 binding")
    reject(lambda: generate(labels=(replace(original_labels[0], geometry=shifted), original_labels[1])), "foreign sketch")
    reject(lambda: generate(labels=(replace(original_labels[0], value=new_values[0]), original_labels[1])), "does not own")
    reject(lambda: generate(labels=(original_labels[0], original_labels[0])), "exactly once")
    unrelated = writer_at(110, map_classes, {92: KSketchClass, 93: KSketchClass})
    reject(lambda: write_radial_parents(unrelated, KConfigGen, geometry, 92, active, original_labels, DRAFT), "earlier sketch")
    require(not unrelated.build() and unrelated.next_index == 110, "wrong live sketch selection mutated the writer")
    return {"normal_only": digest(normal), "planar_move": digest(planar), "radius_edit": digest(scaled), "reordered": digest(ordered)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "circle", "disjoint", "radius", "eight", "reader"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    folder = (args.reader / CURVE_MANIFEST).parent
    paths = (args.source, args.circle, args.disjoint, args.radius, args.eight, *(folder / (row[0] + ".SLDPRT") for row in ORTHOGONAL))
    cases = [("D19Annulus", SOURCE, RESOLVED, 11.731)] + [
        (n, v[0], v[1], depth) for (n, v), depth in zip(CONTROLS.items(), (7.713, 11.731), strict=True)
    ] + list(EXTRA_CONTROLS.values()) + list(ORTHOGONAL)
    streams = [resolved_from(path, a, r) for path, (_, a, r, _) in zip(paths, cases, strict=True)]
    script = Path(__file__).with_name("InspectRadialParents121.py")
    typed = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script),
                                               str(args.reader), *map(str, paths)], timeout=45))
    report = compare_annulus(streams[0], typed["cases"][0])
    controls = {}
    for (name, pin, _, _), raw, row in zip(cases, streams, typed["cases"], strict=True):
        require(row["sha256"] == pin, "typed radial input identity differs")
        controls[name] = [compare_fields(name, raw, display) for display in row["displays"]]
    print(json.dumps({"reader": typed["reader"], "annulus": report, "controls": controls,
                      "sketch": composed(streams[0], typed["cases"][0]), "contrasts": changes()},
                     sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()

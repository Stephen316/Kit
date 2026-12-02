"""Verify exact annular fixed-point records and the local U1 binding rule."""

import argparse
import json
from pathlib import Path

from VerifyRadialValues import (
    CONTROLS, CORRELATION, DISCOVERY_MODEL, SOURCE_NAME_CLASS, VALUE_END, inspect, new_object, reject,
)
from VerifySketchGeometry import CLASS_SEED, RESOLVED, SOURCE, START, digest, inspect_geometry, require
from FixedCentre import (
    DISPLAY_HANDLE, FIXED_POINT_KIND, POINT_HANDLE, FixedCentre,
    bind_radial_display_handle, write_fixed_centre_sketch, write_radial_display_handle,
)
from PartArchive import PartArchiveWriter
from RadialValues import RadialDriver
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Definition import ArchiveWriter
from convert.adapters.solidworks.Container.Format import KResolvedFeaturesStream
from convert.adapters.solidworks.Sketch.CircularMembers import CircularCursor
from convert.adapters.solidworks.Sketch.Cursor import ReadDimFields
from convert.adapters.solidworks.Sketch.DimHandle import ReadDimHandle

CENTER_END = 7206
POINT_CLASS_SEED = 175
DISPLAY_LIST_CLASS_SEED = 82
SKETCH_OBJECT = 185


def inspect_fixed(blob, start, point_class, name_class=SOURCE_NAME_CLASS):
    shapes = inspect_geometry(blob, start)
    radial = inspect(blob, start, name_class)
    classes = {} if point_class is None else {point_class: POINT_HANDLE}
    offset = radial["end"]
    cursor = CircularCursor(ArchiveCursor(blob, offset, radial["next_index"], classes, {}))
    require(cursor.ReadInts("<4H") == (0, 0, 0, 1), "ordinary sketch must own one embedded logical row")
    logical_start = cursor.Offset
    require(ReadDimFields(cursor, None) == (-1, 0, 0), "fixed point must have no persistent ID or scalar")
    relation_kind_offset = cursor.Offset - offset
    require(cursor.ReadInts("<i5H") == (FIXED_POINT_KIND, 2, 0, 0, 0xFFFE, 0),
            "unexpected logical point kind or relation state")
    handle_start, owner = new_object(cursor, POINT_HANDLE)
    slot_offset = cursor.Offset - offset
    cursor.ReadPayload(POINT_HANDLE, owner)
    slot, block, flags = cursor.Handles[owner]
    centres = {arc["center_slot"] for arc in shapes["arcs"]}
    require(centres == {slot} and (block, flags) == (-1, 0)
            and shapes["points"][slot]["references"] == 1
            and all(point["references"] == 0 for point in shapes["points"] if point["slot"] != slot),
            "fixed-point handle does not own the active shared centre")
    logical_end = cursor.Offset
    require(cursor.ReadInts("<7H") == (0,) * 7, "unexpected remaining logical dimension collections")
    return {
        "start": offset, "end": cursor.Offset, "next_index": cursor.NextIndex,
        "logical_span": [logical_start - offset, logical_end - offset],
        "point_handle_span": [handle_start - offset, logical_end - offset],
        "relation_kind_offset": relation_kind_offset, "slot_offset": slot_offset,
        "handle_object": owner, "point_slot": slot, "value_objects": [r["dimension_object"] for r in radial["values"]],
    }


def generate(model, *, point_class=POINT_CLASS_SEED):
    writer = ArchiveWriter()
    writer.SetNextIndex(CLASS_SEED)
    writer.classes["moNodeName_c"] = SOURCE_NAME_CLASS
    if point_class is not None:
        writer.classes[POINT_HANDLE] = point_class
    allocator = PersistentIds(27)
    drivers = tuple(RadialDriver(arc, label) for arc, label in zip(model.arcs, ("D1", "D2"), strict=True))
    values = write_fixed_centre_sketch(writer, KConfigGen, model, drivers, allocator, FixedCentre(model.points[0]))
    blob = writer.build()
    observation = inspect_fixed(blob, 0, point_class)
    require(observation["end"] == len(blob) and observation["next_index"] == writer.next_index
            and allocator.NextValue == 29, "logical write crossed the display boundary or allocated a persistent ID")
    return blob, observation, values


def compare_controls(path):
    content = path.read_bytes()
    require(digest(content) == CORRELATION, "unexpected #121 field-correlation ledger")
    ledger = json.loads(content)
    result = {}
    for case in ledger["case_ledger"]:
        name = case["name"]
        if name not in CONTROLS:
            continue
        centres = {row["point_indices"]["center"] for row in case["segments"] if row["is_full_circle_by_index_identity"]}
        actual = []
        for relation in case["logical_constraints"]:
            handle = relation["handles"]["h1"]
            slot = handle["fields"]["idx"]
            fields = relation["fields"]
            require(relation["array"] == "log_g1" and handle["identity"]["class"] == POINT_HANDLE
                    and handle["fields"] == {"idx": slot, "f1c": -1, "f08": 0}
                    and [fields[key] for key in ("f50", "f80", "f90", "f94", "f98", "fa0", "fa4")] ==
                    [-1, FIXED_POINT_KIND, 2, 0, 0, 0xFFFE, 0]
                    and slot in centres and case["points"][slot]["fields"]["f20"] == 1,
                    f"{name} has no independently identified logical centre")
            actual.append(slot)
        require(sorted(actual) == sorted(centres), f"{name} logical rows do not cover the actual circle centres")
        u1 = []
        for value in case["radial_dimensions"]:
            (entry,) = value["display_handles"]
            handle = entry["object"]
            registration = handle["fields"]
            slot = value["value_array_index"]
            require(entry["display_in_owning_sketch_list"] and len(entry["display_f850"]) == 1
                    and entry["display_f850"][0]["o"]["$id"] == handle["identity"]["id"]
                    and handle["identity"]["class"] == DISPLAY_HANDLE and registration["ff8"] == slot
                    and registration["ff0"] == {"$id": case["sketch"]["id"], "$class": "sgSketch"},
                    f"{name} display handle does not bind actual sketch and G1 slot")
            u1.append(slot)
        result[name] = {"fixed_points": actual, "u1_value_slots": u1}
    require(set(result) == set(CONTROLS), "missing discovery controls")
    return result


def group(blob, observation):
    return blob[observation["start"]:observation["end"]]


def compare_u1_wire(resolved, geometry, values):
    results = []
    for slot, (start, end, next_slot, previous_class) in enumerate((
        (7792, 7932, 206, None),
        (9358, 9473, 211, 206),
    )):
        writer = PartArchiveWriter()
        writer.SetNextIndex(next_slot)
        writer.objects[SKETCH_OBJECT] = "sgSketch"
        classes = {}
        if previous_class is not None:
            writer.classes[DISPLAY_HANDLE] = previous_class
            classes[previous_class] = DISPLAY_HANDLE
        write_radial_display_handle(writer, KConfigGen, geometry, SKETCH_OBJECT, geometry, values, values[slot])
        emitted = writer.build()
        cursor = ArchiveCursor(resolved, start, next_slot, classes, {SKETCH_OBJECT: "sgSketch"})
        _, native_handle = new_object(cursor, DISPLAY_HANDLE)
        require(ReadDimHandle(cursor, SKETCH_OBJECT) == slot and cursor.Offset == end
                and cursor.NextIndex == writer.next_index and resolved[start:end] == emitted,
                "local U1 handle differs physically from D19")
        input_classes = {} if previous_class is None else {previous_class: DISPLAY_HANDLE}
        generated = ArchiveCursor(emitted, 0, next_slot, input_classes.copy(), {SKETCH_OBJECT: "sgSketch"})
        new_object(generated, DISPLAY_HANDLE)
        require(ReadDimHandle(generated, SKETCH_OBJECT) == slot and generated.Offset == len(emitted),
                "U1 registration does not resolve its own sketch and value")
        wrong_owner = bytearray(emitted)
        wrong_owner[-6:-4] = (SKETCH_OBJECT - 1).to_bytes(2, "little")
        damaged = ArchiveCursor(wrong_owner, 0, next_slot, input_classes,
                                {SKETCH_OBJECT: "sgSketch", SKETCH_OBJECT - 1: "sgSketch"})
        new_object(damaged, DISPLAY_HANDLE)
        reject(lambda: ReadDimHandle(damaged, SKETCH_OBJECT), "owns its sketch")
        results.append({"span": [start, end], "sha256": digest(emitted), "object": native_handle, "value_slot": slot})
    return results


def verify(source, correlation):
    source_bytes = source.read_bytes()
    require(digest(source_bytes) == SOURCE, "unexpected D19 discovery archive digest")
    resolved = SldprtArchive.from_bytes(source_bytes).require(KResolvedFeaturesStream)
    require(digest(resolved) == RESOLVED, "unexpected D19 resolved stream")
    original = inspect_fixed(resolved, START, POINT_CLASS_SEED)
    generated, observed, values = generate(DISCOVERY_MODEL)
    expected = group(generated, observed)
    require((original["start"], original["end"]) == (VALUE_END, CENTER_END)
            and resolved[START:CENTER_END] == generated
            and group(resolved, original) == expected
            and original["handle_object"] == observed["handle_object"],
            "model-generated logical group differs physically from D19")
    next_cursor = ArchiveCursor(resolved, CENTER_END, original["next_index"], {DISPLAY_LIST_CLASS_SEED: "suObList"}, {})
    _, _, display_list = next_cursor.TakePointer(("suObList",), CompactOnly=True)
    require(next_cursor.ReadInts("<H") == (2,), "D19 boundary does not lead to the two-display list")

    translated = AnnularGeometry((-0.014, 0.0075), 0.02625, 0.011875)
    shifted, shifted_read, shifted_values = generate(translated)
    require(group(shifted, shifted_read) == expected, "geometry-only changes altered the logical ownership")
    fresh, fresh_read, _ = generate(translated, point_class=None)
    require(fresh_read["handle_object"] == observed["handle_object"] + 1 and len(group(fresh, fresh_read)) > len(expected),
            "first point-handle class did not allocate before its object")

    registrations = [bind_radial_display_handle(DISCOVERY_MODEL, values, row) for row in reversed(values)]
    require([row.FieldsValue["ff8"] for row in registrations] == [1, 0]
            and all(row.FieldsValue["ff0"] is DISCOVERY_MODEL for row in registrations),
            "display caller order was substituted for the actual G1 registration")
    reject(lambda: bind_radial_display_handle(DISCOVERY_MODEL, values, shifted_values[0]), "does not own")
    handles = compare_u1_wire(resolved, DISCOVERY_MODEL, values)

    def reject_wire(relative_offset, mutation, reason):
        broken = bytearray(generated)
        broken[observed["start"] + relative_offset] = mutation
        reject(lambda: inspect_fixed(broken, 0, POINT_CLASS_SEED), reason)

    reject_wire(observed["relation_kind_offset"], 16, "logical point kind")
    reject_wire(observed["slot_offset"], 1, "active shared centre")
    twins = AnnularGeometry(DISCOVERY_MODEL.center_m, DISCOVERY_MODEL.outer_radius_m, DISCOVERY_MODEL.inner_radius_m)
    for wrong_point in (twins.points[0], DISCOVERY_MODEL.points[1]):
        writer = ArchiveWriter()
        allocator = PersistentIds(27)
        reject(lambda: write_fixed_centre_sketch(writer, KConfigGen, DISCOVERY_MODEL, (), allocator,
                                                 FixedCentre(wrong_point)), "actual shared centre")
        require(not writer.build() and allocator.NextValue == 27, "invalid relation partially changed writer state")
    return {
        "scope": "annular-fixed-centre-and-u1-registration",
        "source_sha256": SOURCE, "resolved_sha256": RESOLVED, "source_span": [VALUE_END, CENTER_END],
        "logical_bytes": len(expected), "logical_sha256": digest(expected), "point_slot": original["point_slot"],
        "point_handle_object": original["handle_object"], "next_display_list_object": display_list,
        "fresh_class_sha256": digest(group(fresh, fresh_read)), "controls": compare_controls(correlation),
        "refused": ["wrong_logical_kind", "seam_slot", "foreign_or_seam_point", "foreign_u1_value", "foreign_u1_sketch"],
        "u1_handles": handles, "complete_display_generated": False, "native_application_observations": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--correlation", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.source, args.correlation), sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()

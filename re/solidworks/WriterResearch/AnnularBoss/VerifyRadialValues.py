"""Verify annular G1 value ownership and physical boundaries without CAD."""

import argparse
import json
from math import isclose
from pathlib import Path
from struct import pack

from VerifySketchGeometry import (
    CLASS_SEED, END, RESOLVED, SOURCE, START, digest, inspect_geometry, require,
)
from RadialValues import (
    ARC_HANDLE, INACTIVE_CLASS, LENGTH_CLASS, RADIAL_CLASS, RADIUS_KIND,
    RadialDriver, write_annular_sketch_values,
)
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import (
    ArchiveError, EncodeObjectRef, KClassRefKind, KDefinitionKind,
)
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Definition import ArchiveWriter
from convert.adapters.solidworks.Container.Format import KResolvedFeaturesStream
from convert.adapters.solidworks.Sketch.CircularMembers import CircularCursor
from convert.adapters.solidworks.Sketch.Cursor import ReadDimFields

CORRELATION = "488ae90f7ff88edcb38b673d83601a2e7411523b85f1506acd38984a6961a83c"
VALUE_END = 7129
SOURCE_NAME_CLASS = 4
DISCOVERY_MODEL = AnnularGeometry((5.371 * 0.001, -7.193 * 0.001), 23.719 * 0.001, 11.137 * 0.001)
CONTROLS = {"ControlCircle": (1, 15), "D01CircleRadius": (1, 3), "D19Annulus": (2, 3),
            "D20TwoCircles": (2, 3), "D21EightCircles": (8, 3)}


def new_object(cursor, name):
    start = cursor.Offset
    tag, _, identity = cursor.TakePointer((name,), CompactOnly=True)
    require(tag.kind in (KDefinitionKind, KClassRefKind), f"{name} must allocate a fresh object")
    return start, identity


def inspect(blob, start, inherited_name_class):
    geometry = inspect_geometry(blob, start)
    offset = start + geometry["end"]
    arcs = geometry["arcs"]
    classes = {CLASS_SEED: ARC_HANDLE}
    if inherited_name_class is not None:
        classes[inherited_name_class] = "moNodeName_c"
    objects = {row["adjacency_object"]: ARC_HANDLE for row in arcs}
    cursor = CircularCursor(ArchiveCursor(blob, offset, geometry["next_index"], classes, objects))
    require(cursor.ReadInts("<H") == (len(arcs),), "G1 count does not match the two actual arcs")
    values = []
    for slot, owner in enumerate(arcs):
        begin, dimension = new_object(cursor, RADIAL_CLASS)
        first_owned = cursor.NextIndex
        persistent_id, parameter, state = ReadDimFields(cursor, LENGTH_CLASS)
        require(first_owned <= parameter < cursor.NextIndex
                and len(cursor.NodeNames) == slot + 1 and len(cursor.Scalars) == slot + 1
                and state == 0 and cursor.ReadInts("<i4H") == (RADIUS_KIND, 2, 0, 0, 0),
                "radius has no fresh owned scalar or has incompatible value state")
        active_tag, active = new_object(cursor, ARC_HANDLE)
        active_payload = cursor.Offset
        cursor.ReadPayload(ARC_HANDLE, active)
        _, inactive = new_object(cursor, INACTIVE_CLASS)
        cursor.ReadPayload(INACTIVE_CLASS, inactive)
        require(cursor.Handles[active] == (slot, -1, 0)
                and cursor.Handles[inactive] == (-2, -1, 0),
                "active radius operand does not target its actual circular member")
        require(cursor.ReadInts("<2i") == (0, 0) and cursor.ReadPoint(3) == (1.0, 0.0, 0.0),
                "unexpected ordinary radius orientation or group state")
        label, radius = cursor.Scalars[parameter]
        require(isclose(radius, owner["radius_m"], rel_tol=1e-14, abs_tol=0.0),
                "radius scalar disagrees with its actual driven arc")
        values.append({
            "span": [begin - offset, cursor.Offset - offset],
            "dimension_object": dimension, "persistent_id": persistent_id,
            "parameter_object": parameter, "name": label, "radius_m": radius,
            "radius_span": [cursor.ScalarOffsets[parameter] - offset, cursor.ScalarOffsets[parameter] + 8 - offset],
            "arc_slot": slot, "adjacency_object": owner["adjacency_object"],
            "active_operand": active, "inactive_operand": inactive,
            "active_tag_offset": active_tag - offset, "active_slot_offset": active_payload - offset,
        })
    require(len({row["parameter_object"] for row in values}) == len(values)
            and len({row["persistent_id"] for row in values}) == len(values)
            and len({row["name"] for row in values}) == len(values),
            "duplicate radius identity, scalar owner or name")
    return {"start": offset, "end": cursor.Offset, "next_index": cursor.NextIndex, "values": values}


def generate(model, *, names=("D1", "D2"), counter=27, reserved=(), inherited=SOURCE_NAME_CLASS):
    writer = ArchiveWriter()
    writer.SetNextIndex(CLASS_SEED)
    if inherited is not None:
        writer.classes["moNodeName_c"] = inherited
    allocator = PersistentIds(counter, reserved)
    drivers = tuple(RadialDriver(arc, name) for arc, name in zip(model.arcs, names, strict=True))
    nodes = write_annular_sketch_values(writer, KConfigGen, model, drivers, allocator)
    blob = writer.build()
    observed = inspect(blob, 0, inherited)
    require(observed["end"] == len(blob) and observed["next_index"] == writer.next_index,
            "the generated G1 value group did not consume its complete archive scope")
    for row, node, driver in zip(observed["values"], nodes, drivers, strict=True):
        require(row["persistent_id"] == node.FieldsValue["f50"]
                and node.FieldsValue["arc_owner"] is driver.arc and row["name"] == driver.name
                and row["radius_m"] == node.FieldsValue["f28"].FieldsValue["f58"],
                "readback lost its model-owned radial driver")
    return blob, observed


def group(blob, observation):
    return blob[observation["start"]:observation["end"]]


def compare_control_ledger(path):
    content = path.read_bytes()
    require(digest(content) == CORRELATION, "unexpected #121 field-correlation ledger")
    ledger = json.loads(content)
    cases = {row["name"]: row for row in ledger["case_ledger"] if row["name"] in CONTROLS}
    require(set(cases) == set(CONTROLS), "independent discovery controls are incomplete")
    checked = {}
    for name, (count, kind) in CONTROLS.items():
        case = cases[name]
        require(case["split"] in ("control", "discovery"), "unexpected training split")
        values = case["radial_dimensions"]
        require(len(values) == count, "independent driver count differs")
        checked[name] = []
        for slot, row in enumerate(values):
            dim = row["dimension"]["fields"]
            param = row["parameter"]["fields"]
            label = row["parameter_name"]["fields"]["f08"]
            handles = row["geometry_handles"]
            require((dim["f80"], dim["f90"], dim["f94"], dim["f98"], dim["fa0"], dim["g1"], dim["g2"]) ==
                    (kind, 2, 0, 0, 0, 0, 0)
                    and dim["dir"] == {"x": 1.0, "y": 0.0, "z": 0.0}
                    and (param["f0c"], param["f28"], param["f08"], param["f2c"], param["f20"], param["f48"], param["f68"]) ==
                    (0, 0x40000000, -1, 0, "", None, 0)
                    and handles["h1"]["fields"] == {"idx": slot, "f1c": -1, "f08": 0}
                    and handles["h2"]["fields"] == {"idx": 0x777F, "f18": -2, "f1c": -1, "f08": 0}
                    and abs(row["parameter_minus_geometry_m"]) < 1e-14,
                    f"independent radial construction contrast differs for {name} row {slot}")
            checked[name].append({"name": label, "kind": kind, "arc_slot": slot})
    return checked


def contrast(label, model, base_group, owned, changed_slots):
    blob, observed = generate(model)
    candidate = group(blob, observed)
    changes = {index for index, (old, new) in enumerate(zip(base_group, candidate, strict=True)) if old != new}
    actual_slots = set()
    for slot, row in enumerate(owned["values"]):
        fields = changes.intersection(range(*row["radius_span"]))
        if fields:
            actual_slots.add(slot)
            changes -= fields
    require(not changes and actual_slots == changed_slots, f"{label} changed another radial field or owner")
    return {"values_sha256": digest(candidate), "altered_radius_slots": sorted(actual_slots)}


def reject(action, expected_reason):
    try:
        action()
    except (ArchiveError, ValueError) as error:
        require(expected_reason in str(error), f"unexpected refusal: {error}")
    else:
        raise ValueError(f"expected refusal for {expected_reason}")


def verify(source, correlation):
    source_bytes = source.read_bytes()
    require(digest(source_bytes) == SOURCE, "unexpected D19 discovery archive digest")
    archive = SldprtArchive.from_bytes(source_bytes)
    resolved = archive.require(KResolvedFeaturesStream)
    require(digest(resolved) == RESOLVED, "unexpected D19 resolved stream")
    source_values = inspect(resolved, START, SOURCE_NAME_CLASS)
    generated, owned = generate(DISCOVERY_MODEL)
    expected = group(generated, owned)
    require((source_values["start"], source_values["end"]) == (END, VALUE_END)
            and source_values["values"] == owned["values"]
            and group(resolved, source_values) == expected
            and resolved[START:VALUE_END] == generated,
            "independently generated radial values differ from the actual D19 owner span")
    datum = AnnularGeometry((0.03125, -0.015625), 0.015625, 0.0078125)
    base, base_values = generate(datum)
    base_group = group(base, base_values)
    edits = {
        "outer": contrast("outer radius", AnnularGeometry(datum.center_m, 0.01953125, datum.inner_radius_m),
                          base_group, base_values, {0}),
        "inner": contrast("inner radius", AnnularGeometry(datum.center_m, datum.outer_radius_m, 0.005859375),
                          base_group, base_values, {1}),
        "translation": contrast("centre translation",
                                AnnularGeometry((-0.0078125, 0.0625), datum.outer_radius_m, datum.inner_radius_m),
                                base_group, base_values, set()),
    }
    remapped, remapped_values = generate(datum, names=("OuterRadius", "BoreRadius"), counter=400,
                                        reserved=(401,), inherited=None)
    require([row["persistent_id"] for row in remapped_values["values"]] == [400, 402],
            "persistent allocator reservation was skipped incorrectly")
    first, second = base_values["values"]
    start = base_values["start"]
    bad_slot = bytearray(base)
    bad_slot[start + second["active_slot_offset"]] = 0
    reject(lambda: inspect(bad_slot, 0, SOURCE_NAME_CLASS), "actual circular member")
    alias = bytearray(base)
    tag = start + first["active_tag_offset"]
    alias[tag:tag + 2] = EncodeObjectRef(first["adjacency_object"])
    reject(lambda: inspect(alias, 0, SOURCE_NAME_CLASS), "allocate a fresh object")
    stale = bytearray(base)
    first_offset, end_offset = (start + index for index in first["radius_span"])
    stale[first_offset:end_offset] = pack("<d", second["radius_m"])
    reject(lambda: inspect(stale, 0, SOURCE_NAME_CLASS), "actual driven arc")

    writer = ArchiveWriter()
    allocator = PersistentIds(27)
    geometric_twin = AnnularGeometry(datum.center_m, datum.outer_radius_m, datum.inner_radius_m)
    foreign = (RadialDriver(geometric_twin.arcs[0], "D1"), RadialDriver(datum.arcs[1], "D2"))
    reject(lambda: write_annular_sketch_values(writer, KConfigGen, datum, foreign, allocator), "actual outer and inner")
    require(not writer.build() and allocator.NextValue == 27, "invalid owner partially changed writer state")
    return {
        "scope": "annular-sketch-geometry-and-radius-values",
        "source_sha256": SOURCE, "resolved_sha256": RESOLVED, "source_span": [END, VALUE_END],
        "value_bytes": len(expected), "values_sha256": digest(expected), "source_values": owned["values"],
        "control_ledger_sha256": CORRELATION, "independent_controls": compare_control_ledger(correlation),
        "edit_contrasts": edits, "remapped_values_sha256": digest(group(remapped, remapped_values)),
        "remapped_values": remapped_values["values"],
        "refused": ["wrong_arc_slot", "adjacency_alias", "stale_scalar", "foreign_model_owner"],
        "full_native_part_generated": False, "native_application_observations": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--correlation", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.source, args.correlation), sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()

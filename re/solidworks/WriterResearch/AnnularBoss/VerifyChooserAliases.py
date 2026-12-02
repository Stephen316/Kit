"""Verify exact reached chooser aliases with independently pinned source owners."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
from struct import pack_into
import subprocess
import sys

from VerifyBlindBossRecords import make_model, writer_at
from VerifyContourChains import CONTROLS, resolved_from
from VerifyRadialValues import DISCOVERY_MODEL, reject
from VerifySketchGeometry import RESOLVED, SOURCE, digest, require
from BlindBossRecords import KBossClass
from BossChoice import KFaceClass
from ChooserAliases import (
    AllocatedSurface, ChooserFileBinding, SelectedWallFace, write_empty_secondary_chooser,
    write_existing_file_surface, write_face_alias, write_repeated_faces,
)
from RectangleTrim import KReferenceClass
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, KObjectRefKind, ReadTag
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Resolved.BossChooser import CheckChoiceOwn
from convert.adapters.solidworks.Container.Cmgr import KExtObjectClass
from convert.adapters.solidworks.Resolved.FaceIdentity import KCapClass, KEdgeClass, ReadFaceHead, ReadSurfaceId

CAP_ROLES = {0: "start", 1: "end"}


def decode_secondary(blob, start, boss, other_boss=None):
    objects = {boss: KBossClass}
    if other_boss is not None:
        objects[other_boss] = KBossClass
    cursor = ArchiveCursor(blob, start, max(objects) + 1, {}, objects)
    require(cursor.ReadInts("<2H") == (1, 0), "secondary chooser must be present and empty")
    CheckChoiceOwn(cursor, {"object_index": boss})
    return cursor.Offset


def decode_faces(blob, start, map_next, face_class, objects, slots):
    cursor = ArchiveCursor(blob, start, map_next, {face_class: KFaceClass}, objects.copy())
    require(cursor.ReadInts("<H") == (len(slots),), "repeated face count differs")
    for row in slots:
        face, _ = ReadFaceHead(cursor, KClassRefKind, 768, ExpectedSides=len(row) - 2)
        require(face["classifier"] == 0, "unexpected face classifier")
        for surface in row:
            if surface is None:
                cursor.ReadNull()
            else:
                _, _, target = cursor.TakePointer((surface.class_name,), KObjectRefKind, CompactOnly=True)
                require(target == surface.archive_object, "repeated face selects another valid primary surface")
        require(cursor.ReadInts("<5I") == (0, 0, KConfigGen, 0, 0), "unexpected modern face reference trailer")
    return cursor.Offset, cursor.NextIndex


def model_row(model, selected, arc=None):
    raise_for = "unexpected selected surface role"
    nodes = []
    for row in selected:
        if row is None:
            nodes.append(None)
            continue
        kind = row["class"]
        occurrence = row["occurrence"]
        if kind == KEdgeClass:
            require(type(occurrence) is int and 1 <= occurrence <= len(model.sketch.arcs), raise_for)
            member = model.sketch.arcs[occurrence - 1]
            require(arc is None or member is arc, "selection does not bind its ordered actual wall")
        else:
            require(kind == KCapClass and occurrence in CAP_ROLES, raise_for)
            member = CAP_ROLES[occurrence]
        nodes.append(AllocatedSurface(model, model.output_atom, kind, member, row["object"]))
    return tuple(nodes)


def compare_primary_surface(source, model, boss, node, surface):
    start, end = node["span"]
    tag = ReadTag(source, start)
    if tag.kind not in (KDefinitionKind, KClassRefKind):
        raise ValueError("primary surface is not an allocated object")
    reference = ReadTag(source, node["reference_span"][0])
    require(reference.kind == KClassRefKind, "historical feature-reference class not allocated")
    classes = {KReferenceClass: reference.index}
    if tag.kind == KClassRefKind:
        classes[surface.class_name] = tag.index
    objects = {boss: KBossClass, node["file_object"]: KExtObjectClass}
    next_value = surface.archive_object - int(tag.kind == KDefinitionKind)
    writer = writer_at(next_value, classes, objects)
    file = ChooserFileBinding(model, model.output_atom, node["file_object"], node["reference_time"])
    require(write_existing_file_surface(writer, KConfigGen, model, boss, file, surface) == node["object"],
            "primary reference did not allocate its intended surface")
    cursor = ArchiveCursor(source, start, next_value, {v: k for k, v in classes.items()}, objects.copy())
    read = ReadSurfaceId(cursor, surface.class_name, tag.kind, IsCap=surface.class_name == KCapClass)
    require(cursor.Offset == end and writer.next_index == cursor.NextIndex and writer.build() == source[start:end]
            and (read["object_index"], read["feature_ref_object"], read["file_ref_object"], read["feature_id"],
                 read["time_word"], read["occurrence"]) ==
            (node["object"], node["reference_object"], node["file_object"],
             model.feature_id, file.reference_time, node["occurrence"]),
            "primary historical file, surface or feature occurrence differs")
    return {"span": [start, end], "object": node["object"], "sha256": digest(writer.build())}


def compare(name, source, typed, model):
    boss = typed["boss"]["object"]
    require(model.feature_id == typed["boss"]["id"] and typed["secondary_items"] == 0,
            "unexpected secondary owner or selected objects")
    secondary = typed["originals"][-1]["span"][1] + 4
    end = decode_secondary(source, secondary, boss)
    writer = writer_at(boss + 1, objects={boss: KBossClass})
    write_empty_secondary_chooser(writer, KConfigGen, model, model, boss, ())
    require(writer.build() == source[secondary:end], "secondary owner fragment differs physically")
    report = {"secondary": {"span": [secondary, end], "sha256": digest(writer.build())},
              "bodies": typed["output_count"], "repeated_present": bool(typed["repeated"])}
    if name == "D20TwoCircles":
        require(typed["output_count"] == 2 and not typed["repeated"], "expected alternate native chooser branch")
        return report

    original, = typed["originals"]
    repeated, = typed["repeated"]
    refs = [node for row in original["faces"] for node in row if node is not None]
    require(len({node["file_object"] for node in refs}) == len({node["reference_time"] for node in refs}) == 1,
            "selected side and end identities do not share the same source document and feature clock")
    start = repeated["row_start"] - 2
    face_class = ReadTag(source, repeated["row_start"]).index
    slots = tuple(model_row(model, row, arc) for row, arc in zip(
        original["faces"], model.contours if name == "D19Annulus" else (None, None), strict=True,
    ))
    primary = [node for row in slots for node in row if node is not None]
    reached = list(zip(refs, primary, strict=True))
    require(ReadTag(source, reached[0][0]["reference_span"][0]).kind == KDefinitionKind,
            "the first representation no longer creates the historical reference class")
    report["existing_file_primary_surfaces"] = [
        compare_primary_surface(source, model, boss, node, surface) for node, surface in reached[1:]
    ]
    selected = {node.archive_object: node.class_name for row in slots for node in row if node is not None}
    next_index = repeated["face_objects"][0]
    writer = writer_at(next_index, {KFaceClass: face_class}, {boss: KBossClass, **selected})
    if name == "D19Annulus":
        primary = tuple(SelectedWallFace(arc, row) for arc, row in zip(model.contours, slots, strict=True))
        copied = tuple(SelectedWallFace(face.arc, face.slots) for face in primary)
        write_repeated_faces(writer, KConfigGen, model, model, boss, primary, copied)
    else:
        writer.u16(len(slots))
        for row in slots:
            write_face_alias(writer, KConfigGen, row)
    stop, next_value = decode_faces(source, start, next_index, face_class, selected, slots)
    require(stop == repeated["row_end"] and next_value == writer.next_index
            and writer.build() == source[start:stop],
            "repeated face array differs from the exact selected aliases")
    report["repeated_faces"] = {"span": [start, stop], "sha256": digest(writer.build()),
                                "face_objects": repeated["face_objects"],
                                "ordered_source_targets": [[node.archive_object if node else None for node in row]
                                                           for row in slots]}
    return report


def alternate_and_refusals():
    sketch = AnnularGeometry((-0.013175, 0.0089375), 0.016375, 0.009125)
    model = make_model(71, 52, "Local boss", "Depth", 19.375, 501, sketch)
    foreign_sketch = AnnularGeometry(sketch.center_m, sketch.outer_radius_m, sketch.inner_radius_m)
    foreign = make_model(71, 52, "Local boss", "Depth", 19.375, 501, foreign_sketch)
    boss_index, face_class, next_value = 300, 320, 400
    primary = tuple(SelectedWallFace(arc, (
        AllocatedSurface(model, model.output_atom, KCapClass, "start", base),
        None,
        AllocatedSurface(model, model.output_atom, KEdgeClass, arc, base + 1),
        None,
        AllocatedSurface(model, model.output_atom, KCapClass, "end", base + 2),
    )) for arc, base in zip(model.contours, (330, 350), strict=True))
    repeated = tuple(SelectedWallFace(row.arc, row.slots) for row in primary)
    slots = tuple(row.slots for row in primary)
    selected = {node.archive_object: node.class_name for row in slots for node in row if node is not None}
    writer = writer_at(next_value, {KFaceClass: face_class}, {boss_index: KBossClass, **selected})
    first, second = primary
    reject(lambda: write_repeated_faces(writer, KConfigGen, model, foreign, boss_index, primary, repeated),
           "actual Boss owner")
    alias_different = replace(first.slots[2], boss=foreign, atom=foreign.output_atom, occurrence=foreign.contours[0])
    foreign_row = replace(first, slots=first.slots[:2] + (alias_different,) + first.slots[3:])
    reject(lambda: write_repeated_faces(writer, KConfigGen, model, model, boss_index, (foreign_row, second), repeated),
           "actual Boss output")
    same_geometry_distinct_object = replace(first.slots[2])
    wrong_repeated = replace(first, slots=first.slots[:2] + (same_geometry_distinct_object,) + first.slots[3:])
    reject(lambda: write_repeated_faces(writer, KConfigGen, model, model, boss_index, primary, (wrong_repeated, second)),
           "exact ordered primary")
    reject(lambda: write_repeated_faces(writer, KConfigGen, model, model, boss_index, primary, tuple(reversed(repeated))),
           "exact ordered primary")
    reject(lambda: write_empty_secondary_chooser(writer, KConfigGen, model, model, boss_index, (first,)),
           "populated secondary")
    require(not writer.build() and writer.next_index == next_value, "selection rejection changed the writer")
    write_repeated_faces(writer, KConfigGen, model, model, boss_index, primary, repeated)
    blob = writer.build()
    require(decode_faces(blob, 0, next_value, face_class, selected, slots) == (len(blob), next_value + 2),
            "valid alternative ordered references did not survive")
    wrong_wire = bytearray(blob)
    # The first overlap is a same-class cap from the other reached wall.
    pack_into("<H", wrong_wire, 42, 350)
    reject(lambda: decode_faces(wrong_wire, 0, next_value, face_class, selected, slots), "another valid primary surface")
    secondary = writer_at(next_value, objects={boss_index: KBossClass})
    write_empty_secondary_chooser(secondary, KConfigGen, model, model, boss_index, ())
    wrong_wire = bytearray(secondary.build())
    pack_into("<H", wrong_wire, 4, boss_index - 1)
    reject(lambda: decode_secondary(wrong_wire, 0, boss_index, boss_index - 1), "current feature")
    file = ChooserFileBinding(model, model.output_atom, 190, 123456)
    materialize = writer_at(420, {KReferenceClass: 40}, {boss_index: KBossClass, 190: KExtObjectClass})
    planned = replace(first.slots[2], archive_object=421)
    reject(lambda: write_existing_file_surface(materialize, KConfigGen, model, boss_index,
                                               replace(file, boss=foreign), planned), "historical file")
    reject(lambda: write_existing_file_surface(materialize, KConfigGen, model, boss_index,
                                               file, replace(planned, occurrence=foreign.contours[0])),
           "actual annular wall")
    require(not materialize.build(), "foreign primary identity changed the allocator")
    require(write_existing_file_surface(materialize, KConfigGen, model, boss_index, file, planned) == 421,
            "alternate surface did not allocate the planned object")
    generated = ArchiveCursor(materialize.build(), 0, 420, {40: KReferenceClass}, {190: KExtObjectClass})
    actual = ReadSurfaceId(generated, planned.class_name, KDefinitionKind)
    require((actual["occurrence"], actual["time_word"], actual["feature_id"]) == (2, 123456, 71),
            "alternate surface occurrence, feature and reference clock changed")
    return digest(blob)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "circle", "disjoint", "reader"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    paths = (args.source, args.circle, args.disjoint)
    inputs = [("D19Annulus", SOURCE, RESOLVED)] + [(n, v[0], v[1]) for n, v in CONTROLS.items()]
    model = [make_model(feature, 26, "CurveBoss", "D1", depth, 101, DISCOVERY_MODEL)
             for feature, depth in ((34, 11.731), (33, 7.713), (34, 11.731))]
    sources = [resolved_from(path, a, r) for path, (_, a, r) in zip(paths, inputs, strict=True)]
    script = Path(__file__).with_name("InspectChooserOwners121.py")
    typed = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", str(script), str(args.reader), *(str(path) for path in paths)], timeout=45,
    ))
    cases = {}
    for (name, pin, _), source, observed, intent in zip(inputs, sources, typed["cases"], model, strict=True):
        require(observed["sha256"] == pin, "typed chooser does not identify this pinned source")
        cases[name] = compare(name, source, observed, intent)
    print(json.dumps({
        "scope": "annular-boss-empty-secondary-and-repeated-face-aliases",
        "reader_revision": typed["revision"], "cases": cases,
        "alternate_selection_sha256": alternate_and_refusals(),
        "complete_chooser_generated": False, "native_application_observations": False,
    }, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()

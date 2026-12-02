"""Verify bounded terminal Boss generation and its actual typed owners."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
from struct import pack_into
import subprocess
import sys

from VerifyContourChains import CONTROLS, resolved_from
from VerifyRadialValues import DISCOVERY_MODEL, reject
from VerifySketchGeometry import RESOLVED, SOURCE, digest, require
from BlindBossRecords import (
    ATOM_CLASS, KBossClass, ORDINARY_BOSS_NODE_FLAGS, PARAM_CLASS, PROFILE_CLASS, AnnularBossIntent,
    write_blind_depth_parameter, write_blind_end_prefix, write_boss_profile_prefix, write_output_roster,
)
from PartArchive import PartArchiveWriter
from ResolvedFolders import KNameClass
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, KObjectRefKind, ReadTag
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Resolved.BossEnd import ReadEndHead
from convert.adapters.solidworks.Resolved.NamedNode import ReadNamedNode
from convert.adapters.solidworks.Sketch.Cursor import SketchArchive

OFFSETS = {
    "D19Annulus": (10953, 11074, 11108),
    "ControlCircle": (8976, 9097, 9131),
    "D20TwoCircles": (11150, 11271, 11311),
}


def writer_at(next_index, classes=None, objects=None):
    writer = PartArchiveWriter()
    writer.SetNextIndex(next_index)
    writer.classes.update(classes or {})
    writer.objects.update(objects or {})
    return writer


def make_model(feature_id, profile_id, name, depth_name, depth_mm, body_id, sketch=DISCOVERY_MODEL):
    profile = ArchiveNode(RuntimeClass(PROFILE_CLASS, 1), {"pd_f80": sketch, "f08": profile_id})
    atom = ArchiveNode(RuntimeClass(ATOM_CLASS, 1), {
        "f140": body_id, "body_kind": 0, "f130": feature_id, "f12c": feature_id,
    })
    return AnnularBossIntent(sketch, profile, tuple(reversed(sketch.arcs)), atom, name, feature_id, depth_name, depth_mm)


def inspect_prefix(blob, start, map_next, profile_slot, other_profile=None):
    objects = {profile_slot: PROFILE_CLASS}
    if other_profile is not None:
        objects[other_profile] = PROFILE_CLASS
    cursor = ArchiveCursor(blob, start, map_next, {4: KNameClass}, objects)
    _, _, boss = cursor.TakePointer((KBossClass,), KDefinitionKind, CompactOnly=True)
    cursor.TakePointer((KNameClass,), KClassRefKind, CompactOnly=True)
    name, tree_id = ReadNamedNode(cursor, (ORDINARY_BOSS_NODE_FLAGS,))
    require(cursor.ReadInts("<H") == (1,), "expected a single profile owner")
    _, _, parent = cursor.TakePointer((PROFILE_CLASS,), KObjectRefKind, CompactOnly=True)
    require(parent == profile_slot and cursor.ReadInts("<i") == (0,), "extrusion selects the wrong profile owner")
    return cursor.Offset, (boss, name, tree_id)


def inspect_roster(blob, offset, outputs):
    objects = {row["object"]: ATOM_CLASS for row in outputs}
    cursor = ArchiveCursor(blob, offset, max(objects) + 1, {}, objects)
    require(cursor.ReadInts("<iH") == (1, len(outputs)), "configured output count differs")
    for row in outputs:
        _, _, reached = cursor.TakePointer((ATOM_CLASS,), KObjectRefKind, CompactOnly=True)
        require(reached == row["object"], "wrong configured output atom identity")
    require(cursor.ReadInts("<i") == (0,), "unexpected auxiliary output group")
    cursor.ReadNull()
    require(cursor.ReadInts("<i") == (len(outputs),)
            and cursor.ReadInts(f"<{len(outputs)}i") == tuple(row["body_id"] for row in outputs),
            "saved body identifiers do not bind those atoms")
    require(cursor.ReadInts("<3i") == (3, 0, 1), "unexpected output roster return")
    return cursor.Offset


def inspect_depth(blob, offset, index, length_class):
    cursor = SketchArchive(ArchiveCursor(blob, offset, index, {length_class: PARAM_CLASS, 4: KNameClass}, {}))
    owns = cursor.ReadObject(PARAM_CLASS)
    require(owns == index and cursor.NextIndex == index + 2, "depth must allocate an actual named parameter")
    return cursor.Offset, cursor.Scalars[owns], cursor.ScalarOffsets[owns]


def compare(name, source, typed, model):
    boss, profile, end, driver = (typed[key] for key in ("boss", "profile", "end", "driver"))
    prefix_finish, roster_start, roster_finish = OFFSETS[name]
    require(typed["save_subtypes"] == [3, 1] and not end["is_reversed"] and end["mode"] == "blind",
            "typed source is outside the witnessed forward blind branch")
    require(profile["span"][1] == boss["span"][0] and driver["owner"]["display_index"] == typed["display"]["object"],
            "typed Boss does not own its contiguous profile or reached depth display")
    require((model.feature_id, model.name, model.depth_name, model.depth_mm)
            == (boss["id"], boss["name"], driver["name"], driver["depth_mm"]),
            "declared disclosure model does not agree with the typed authored fields")
    prefix_start = boss["span"][0]
    writer = writer_at(boss["object"] - 1, {KNameClass: 4}, {profile["object"]: PROFILE_CLASS})
    write_boss_profile_prefix(writer, KConfigGen, model, model.profile, profile["object"])
    require(inspect_prefix(source, prefix_start, boss["object"] - 1, profile["object"])
            == (prefix_finish, (boss["object"], boss["name"], boss["id"])),
            "source did not independently resolve its single parent")
    require(writer.build() == source[prefix_start:prefix_finish], "Boss parent prefix is not exact")

    outputs = typed["outputs"]
    require(inspect_roster(source, roster_start, outputs) == roster_finish,
            "source output roster did not land at the chooser boundary")
    output_result = {"span": [roster_start, roster_finish], "outputs": outputs, "generated_exact": False,
                     "retained_chooser_presence": typed["has_body_chooser"]}
    if len(outputs) == 1:
        (output,) = outputs
        writer = writer_at(boss["object"], objects={output["object"]: ATOM_CLASS})
        write_output_roster(writer, KConfigGen, model, model.output_atom, output["object"])
        require(writer.build() == source[roster_start:roster_finish], "single output roster is not exact")
        output_result.update(generated_exact=True, sha256=digest(writer.build()))
    else:
        writer = writer_at(boss["object"], objects={row["object"]: ATOM_CLASS for row in outputs})
        reject(lambda: write_output_roster(writer, KConfigGen, model, model.output_atom, outputs[0]["object"]),
               "unique allocated")

    end_start = end["span"][0]
    display_start = typed["display"]["span"][0]
    cursor = ArchiveCursor(source, end_start, end["object"] - 1, {}, {})
    wire_end = ReadEndHead(cursor, KDefinitionKind)
    require(wire_end["object_index"] == end["object"] and wire_end["conditions"] == (0, 0)
            and cursor.Offset == display_start, "blind end does not reach its actual owned display")
    writer = writer_at(end["object"] - 1)
    write_blind_end_prefix(writer, KConfigGen, model)
    require(writer.build() == source[end_start:display_start], "end prefix is not exact")

    depth_start, depth_end = driver["span"]
    length_class = ReadTag(source, depth_start).index
    stop, value, offset = inspect_depth(source, depth_start, driver["object"], length_class)
    require((stop, value) == (depth_end, (model.depth_name, model.depth_mm / 1000)),
            "source depth is not the actual local value")
    writer = writer_at(driver["object"], {PARAM_CLASS: length_class, KNameClass: 4})
    write_blind_depth_parameter(writer, KConfigGen, model)
    require(writer.build() == source[depth_start:depth_end], "authored named depth allocation is not exact")
    return {
        "profile_and_feature": {"span": [prefix_start, prefix_finish], "sha256": digest(source[prefix_start:prefix_finish])},
        "output_roster": output_result, "end": {"span": [end_start, display_start], "sha256": digest(source[end_start:display_start])},
        "depth": {"span": [depth_start, depth_end], "scalar_span": [offset, offset + 8], "mm": model.depth_mm,
                  "sha256": digest(writer.build()), "object": driver["object"]},
    }


def contrasts(model):
    moved = AnnularGeometry((-0.013175, 0.0089375), 0.016375, 0.009125)
    moved_intent = make_model(71, 52, "Local boss", model.depth_name, model.depth_mm, 501, moved)
    base = writer_at(400, {PARAM_CLASS: 80, KNameClass: 4})
    new = writer_at(400, {PARAM_CLASS: 80, KNameClass: 4})
    translated = writer_at(400, {PARAM_CLASS: 80, KNameClass: 4})
    edit = replace(model, depth_mm=19.375)
    for writer, state in ((base, model), (new, edit), (translated, moved_intent)):
        write_blind_depth_parameter(writer, KConfigGen, state)
    source, changed = base.build(), new.build()
    _, _, value_offset = inspect_depth(source, 0, 400, 80)
    changes = {i for i, (left, right) in enumerate(zip(source, changed, strict=True)) if left != right}
    require(source == translated.build() and changes and changes <= set(range(value_offset, value_offset + 8))
            and inspect_depth(changed, 0, 400, 80)[1] == (model.depth_name, 0.019375),
            "depth mutation escaped its owning binary64 or changed the wrong value")

    reject(lambda: replace(model, profile=moved_intent.profile), "actual profile")
    reject(lambda: replace(model, contours=tuple(reversed(model.contours))), "inner then outer")
    reject(lambda: replace(model, contours=(moved.arcs[1], model.contours[1])), "inner then outer")
    reject(lambda: replace(model, output_atom=moved_intent.output_atom), "configured solid output")
    reject(lambda: replace(model, direction=1), "forward single")
    reject(lambda: replace(model, depth_mm=-1), "finite positive")
    writer = writer_at(400, {KNameClass: 4}, {300: PROFILE_CLASS, 190: ATOM_CLASS})
    reject(lambda: write_boss_profile_prefix(writer, KConfigGen, model, moved_intent.profile, 300), "referenced profile")
    reject(lambda: write_output_roster(writer, KConfigGen, model, moved_intent.output_atom, 190), "configured output atom")
    require(not writer.build() and writer.next_index == 400, "invalid owner changed emitted archive state")
    write_boss_profile_prefix(writer, KConfigGen, model, model.profile, 300)
    prefix = bytearray(writer.build())
    pack_into("<H", prefix, len(prefix) - 6, 299)
    reject(lambda: inspect_prefix(prefix, 0, 400, 300, 299), "wrong profile owner")
    roster = writer_at(420, objects={200: ATOM_CLASS})
    producer = moved_intent.output_atom.FieldsValue["f130"]
    moved_intent.output_atom.FieldsValue["f130"] = model.feature_id
    reject(lambda: write_output_roster(roster, KConfigGen, moved_intent, moved_intent.output_atom, 200),
           "configured solid output")
    moved_intent.output_atom.FieldsValue["f130"] = producer
    require(not roster.build(), "changed configured owner wrote a partial roster")
    write_output_roster(roster, KConfigGen, moved_intent, moved_intent.output_atom, 200)
    output = {"object": 200, "body_id": 501}
    require(inspect_roster(roster.build(), 0, (output,)) == len(roster.build()),
            "body ID or archive relocation changed the roster owner")
    broken = bytearray(roster.build())
    pack_into("<i", broken, len(broken) - 16, 502)
    reject(lambda: inspect_roster(broken, 0, (output,)), "saved body identifiers")
    return {"depth_mm": edit.depth_mm, "changed_scalar_offsets": sorted(changes),
            "old_sha256": digest(source), "new_sha256": digest(changed),
            "relocated_roster_sha256": digest(roster.build())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "circle", "disjoint", "reader"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    paths = (args.source, args.circle, args.disjoint)
    cases = [("D19Annulus", SOURCE, RESOLVED)] + [(n, v[0], v[1]) for n, v in CONTROLS.items()]
    models = [make_model(feature, 26, "CurveBoss", "D1", depth, 101)
              for feature, depth in ((34, 11.731), (33, 7.713), (34, 11.731))]
    sources = [resolved_from(path, a, r) for path, (_, a, r) in zip(paths, cases, strict=True)]
    script = Path(__file__).with_name("InspectBossOwners121.py")
    typed = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", str(script), str(args.reader), *(str(path) for path in paths)], timeout=45,
    ))
    reports = {}
    for (name, pin, _), source, observed, model in zip(cases, sources, typed["cases"], models, strict=True):
        require(observed["sha256"] == pin, "typed report names a different source")
        reports[name] = compare(name, source, observed, model)
    print(json.dumps({
        "scope": "annular-terminal-blind-boss-bounded-records", "reader_revision": typed["revision"],
        "cases": reports, "independent_depth_edit": contrasts(models[0]),
        "complete_annular_boss_generated": False, "native_application_observations": False,
    }, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()

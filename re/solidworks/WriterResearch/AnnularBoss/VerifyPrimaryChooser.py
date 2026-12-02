"""Verify historical file allocation and primary chooser at physical archive boundaries."""

import argparse
from dataclasses import replace
import json
from math import hypot, sqrt
from pathlib import Path
from struct import pack
import subprocess
import sys

from VerifyBlindBossRecords import make_model, writer_at
from BlindBossRecords import ATOM_CLASS, KBossClass
from ChooserAliases import SelectedWallFace
from CmgrExternal import ReadExtRecord
from PrimaryChooser import (
    BodyEnclosure, CompanionSelection, HistoricalContext, HistoricalDocument, enclosure_centre,
    write_first_surface, write_primary_and_companion, write_primary_chooser,
)
from RectangleTrim import KReferenceClass
from SketchGeometry import AnnularGeometry
from VerifyChooserAliases import model_row
from VerifyContourChains import CONTROLS, resolved_from
from VerifyRadialValues import DISCOVERY_MODEL, reject
from VerifySketchGeometry import RESOLVED, SOURCE, digest, require
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import KDefinitionKind
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Resolved.FaceIdentity import KCapClass, KEdgeClass

CURVE_MANIFEST = "re/solidworks/v2026/corpus/curves-discovery/Manifest.json"
CURVE_MANIFEST_SHA256 = "83fdec0c415f6b2152d8df6bb12deba1b24313e8580597452505b139ec59a42e"
EXTRA_CONTROLS = {
    "radius": ("D01CircleRadius", "ee8ef8654e1673ee6ee0d0ee2167e6a4e4db9e832f99cbca2cae6feb298f970b",
               "d75d823889a796cebb2c0eb2bcb6f37bfff725839c25fd4504ade24f700c1e87", 11.731),
    "eight": ("D21EightCircles", "d51971d09bd449932b3bb5b18784dee3a29b7b41dec49b8a98729464f52bd5bf",
              "12aecf91ca6fbf3d45aa182792fcb431b23774d7d55be3a69e73dae8b3a02d07", 11.731),
}


def read_first(blob, start, next_index, surface_class):
    cursor = ArchiveCursor(blob, start, next_index, {}, {})
    _, _, surface = cursor.TakePointer((surface_class,), KDefinitionKind, CompactOnly=True)
    cursor.ReadNull()
    _, _, reference = cursor.TakePointer((KReferenceClass,), KDefinitionKind, CompactOnly=True)
    file_slot = cursor.NextIndex + 1
    file, modified_time = ReadExtRecord(cursor, KConfigGen, SelfReference=False)
    producer, feature_time, occurrence = cursor.ReadInts("<iIi")
    if surface_class == KCapClass:
        require(cursor.ReadInts("<i") == (0,), "unexpected cap selector")
    return cursor.Offset, (surface, reference, file_slot, file, modified_time, producer, feature_time, occurrence)


def first_surface(source, typed, model, document, context, surface_row, occurrence):
    start, stop = surface_row["span"]
    origin = surface_row["object"] - 1
    writer = writer_at(origin)
    surface, file = write_first_surface(writer, KConfigGen, model, document, context, occurrence)
    end, values = read_first(source, start, origin, surface.class_name)
    slot, reference, file_slot, state, modified, producer, feature_time, mark = values
    require(end == stop and writer.build() == source[start:stop] and modified == 0
            and surface.archive_object == slot and file.archive_object == file_slot
            and (slot, reference, file_slot, producer, feature_time, mark) ==
            (surface_row["object"], surface_row["reference_object"], typed["historical"]["object"],
             model.feature_id, context.feature_time, surface_row["occurrence"])
            and (state.Title, state.ConfigName, state.SavedTime) ==
            (document.title, document.configuration, document.saved_time), "first historical selector differs")
    return {"span": [start, stop], "sha256": digest(writer.build()), "file_span": typed["historical"]["span"],
            "allocation": [slot, reference, file_slot], "saved_time": state.SavedTime, "feature_time": feature_time}


def primary_chooser(source, typed, model, document, context, enclosure, include_companion):
    body, = typed["originals"]
    boss = typed["boss"]["object"]
    atom, = typed["output_objects"]
    start, stop = body["span"][0] - 4, body["span"][1] + 2
    writer = writer_at(body["object"] - 1, objects={boss: KBossClass, atom: ATOM_CLASS})
    source_rows = tuple(model_row(model, row, arc) for row, arc in zip(body["faces"], model.contours, strict=True))
    selection = tuple(SelectedWallFace(arc, tuple(node.occurrence if node else None for node in row))
                      for arc, row in zip(model.contours, source_rows, strict=True))
    rows, file = write_primary_chooser(writer, KConfigGen, model, boss, model.output_atom, atom, document, context,
                                       selection, enclosure)
    indices = [[surface.archive_object if surface else None for surface in row.slots] for row in rows]
    require(writer.build() == source[start:stop] and file.archive_object == typed["historical"]["object"]
            and indices == [[node.archive_object if node else None for node in row] for row in source_rows],
            "configured primary chooser prefix or its allocated selections differ")
    result = {"span": [start, stop], "sha256": digest(writer.build()), "allocated_slots": indices,
              "face_roster_end": body["face_spans"][-1][1]}
    if include_companion:
        (repeated,) = typed["repeated"]
        next_writer = writer_at(body["object"] - 1, objects={boss: KBossClass, atom: ATOM_CLASS})
        spec = CompanionSelection(model, model.output_atom, selection)
        same_geometry_other = replace(selection[0])
        reject(lambda: write_primary_and_companion(next_writer, KConfigGen, model, boss, model.output_atom, atom,
            document, context, selection, enclosure, replace(spec, primary_rows=(same_geometry_other, selection[1]))),
            "actual primary selection")
        reject(lambda: write_primary_and_companion(next_writer, KConfigGen, model, boss, model.output_atom, atom,
            document, context, selection, enclosure, replace(spec, atom=object())), "actual primary selection")
        require(not next_writer.build() and next_writer.next_index == body["object"] - 1,
                "foreign companion ownership altered its allocator")
        _, _, companion_id, box_id = write_primary_and_companion(next_writer, KConfigGen, model, boss,
            model.output_atom, atom, document, context, selection, enclosure, spec)
        end = repeated["body_span"][1] + 4
        require(next_writer.build() == source[start:end] and (companion_id, box_id) ==
                (repeated["object"], repeated["box_object"]), "complete chooser companion or its allocated cache differs")
        result["companion"] = {"span": [stop, end], "sha256": digest(next_writer.build()[stop - start:]),
                               "chooser": companion_id, "separate_box": box_id}
    return result


def bounds_candidates(record, model, row):
    require(record["split"] in ("discovery", "control") and row["sha256"] == record["sha256"],
            "curve controls are not paired")
    observed = record["source_observations"]
    require(sorted(observed["author"]["body_boxes"]) == sorted(observed["reopened"]["body_boxes"]),
            "native body extrema did not survive reopen")
    boxes = list(observed["reopened"]["body_boxes"])
    result = []
    for primary in row["originals"]:
        expected = primary["box"]
        require(expected["f08"] == 1, "unexpected chooser centre type")
        center = tuple(expected["f10"][axis] for axis in "xyz")
        marks = {surface["occurrence"] for face in primary["faces"] for surface in face
                 if surface is not None and surface["class"] == KEdgeClass}
        geometry = observed["author"]["geometry"]
        require(marks and all(0 < mark <= len(geometry) and geometry[mark - 1]["kind"] == "circle" for mark in marks),
                "native chooser walls do not bind the measured circle geometry")
        wall_centers = [geometry[mark - 1]["center"] for mark in marks]
        match = [box for box in boxes if all(box[0] < x < box[3] and box[1] < y < box[4] for x, y in wall_centers)]
        require(len(match) == 1, "native physical enclosure does not bind one actual chooser body")
        (box,) = match
        boxes.remove(box)
        enclosure = BodyEnclosure(model.output_atom, tuple(box[:3]), tuple(box[3:]))
        actual = enclosure_centre(enclosure)
        require(pack("<4d", *actual[0], actual[1]) == pack("<4d", *center, expected["f28"]),
                "box-derived centre or diameter differs from the saved chooser bounds")
        comparison = hypot(*(high - low for low, high in zip(enclosure.low, enclosure.high, strict=True)))
        result.append((enclosure, {"midpoint": center, "diameter_hex": actual[1].hex(),
                                   "exact_with_hypot": comparison == actual[1], "wall_marks": sorted(marks)}))
    require(not boxes, "a native output enclosure was left unmatched")
    return result


def alternatives():
    sketch = AnnularGeometry((-0.013175, 0.0089375), 0.016375, 0.009125)
    model = make_model(71, 52, "Local boss", "Depth", 19.375, 501, sketch)
    foreign = make_model(71, 52, "Local boss", "Depth", 19.375, 501,
                         AnnularGeometry(sketch.center_m, sketch.outer_radius_m, sketch.inner_radius_m))
    document = HistoricalDocument("Authored part", "Design A", 455001)
    context = HistoricalContext(document, model, model.output_atom, 450002)
    selection = tuple(SelectedWallFace(arc, ("end", None, arc, "start", None)) for arc in model.contours)
    writer = writer_at(420, objects={300: KBossClass, 301: ATOM_CLASS})

    bounds = BodyEnclosure(model.output_atom, (-0.02955, -0.0074375, 0.0), (0.0032, 0.0253125, 0.019375))

    def generate(local_document=document, historical=context, rows=selection, atom=model.output_atom, atom_slot=301,
                 enclosure=bounds):
        return write_primary_chooser(writer, KConfigGen, model, 300, atom, atom_slot, local_document, historical,
                                     rows, enclosure)

    reject(lambda: generate(local_document=replace(document)), "actual document")
    reject(lambda: generate(historical=replace(context, boss=foreign)), "actual document")
    reject(lambda: generate(historical=replace(context, atom=foreign.output_atom)), "actual document")
    reject(lambda: generate(atom=foreign.output_atom, enclosure=replace(bounds, atom=foreign.output_atom)),
           "actual configured output body")
    reject(lambda: generate(enclosure=replace(bounds, atom=foreign.output_atom)), "actual output body")
    reject(lambda: generate(enclosure=replace(bounds, high=bounds.low)), "nondegenerate solid")
    reject(lambda: generate(atom_slot=300), "moAtom_c alias")
    wrong_row = replace(selection[0], slots=("end", None, foreign.contours[0], "start", None))
    reject(lambda: generate(rows=(wrong_row, selection[1])), "actual wall")
    require(not writer.build() and writer.next_index == 420, "rejected file, body or face changed allocation")
    rows, binding = generate()
    require(rows[0].slots[2].occurrence is model.contours[0] and rows[1].slots[2].occurrence is model.contours[1]
            and binding.reference_time == context.feature_time, "alternate order or owner lost")
    first = writer_at(500)
    write_first_surface(first, KConfigGen, model, document, context, "end")
    end, actual = read_first(first.build(), 0, 500, KCapClass)
    state = actual[3]
    require(end == len(first.build()) and (state.Title, state.ConfigName, state.SavedTime, *actual[-3:]) ==
            ("Authored part", "Design A", 455001, 71, 450002, 1), "alternate document lost separate history/feature state")
    return digest(writer.build())


def arithmetic_counterexamples():
    rows = []
    for dims_mm in ((3.719, 5.173, 11.137), (3.719, 31.719, 11.137)):
        dims_m = tuple(value / 1000 for value in dims_mm)
        box = BodyEnclosure(object(), (0.0, 0.0, 0.0), dims_m)
        x, y, z = (value * value for value in dims_m)
        result = (sqrt((x + y) + z), sqrt((x + z) + y), sqrt((y + z) + x), hypot(*dims_m))
        require(result[0] == enclosure_centre(box)[1] and len(set(result[:3])) > 1,
                "axis-order counterexample did not distinguish scalar formulas")
        rows.append({"dimensions_mm": dims_mm, "dimensions_m_hex": [value.hex() for value in dims_m],
                     "xy_z_xz_y_yz_x_hypot": [value.hex() for value in result]})
    for ends in ((1.0e307, 2.0e307), (0.0, 1.0e-200)):
        box = BodyEnclosure(object(), (ends[0],) * 3, (ends[1],) * 3)
        require(hypot(*([ends[1] - ends[0]] * 3)) > 0, "norm should be representable before scalar squares")
        reject(lambda: enclosure_centre(box), "unrepresentable chooser enclosure")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "circle", "disjoint", "reader"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--companion", action="store_true", help="also verify the explicit companion and unused controls")
    for key in EXTRA_CONTROLS:
        parser.add_argument(f"--{key}", type=Path)
    args = parser.parse_args()
    paths = (args.source, args.circle, args.disjoint)
    inputs = [("D19Annulus", SOURCE, RESOLVED, 11.731)] + [
        (n, v[0], v[1], depth) for (n, v), depth in zip(CONTROLS.items(), (7.713, 11.731), strict=True)
    ]
    if args.companion:
        if any(getattr(args, key) is None for key in EXTRA_CONTROLS):
            parser.error("--companion requires both --radius and --eight")
        paths += tuple(getattr(args, key) for key in EXTRA_CONTROLS)
        inputs.extend(EXTRA_CONTROLS.values())
    streams = [resolved_from(path, a, r) for path, (_, a, r, _) in zip(paths, inputs, strict=True)]
    typed = json.loads(subprocess.check_output([sys.executable, "-I", "-B",
                       str(Path(__file__).with_name("InspectChooserOwners121.py")), str(args.reader), *map(str, paths)]))
    manifest = (args.reader / CURVE_MANIFEST).read_bytes()
    require(digest(manifest) == CURVE_MANIFEST_SHA256, "unexpected pinned discovery manifest")
    records = {record["name"]: record for record in json.loads(manifest)["records"]}
    report = {}
    for index, ((name, _, _, depth), source, row) in enumerate(zip(inputs, streams, typed["cases"], strict=True)):
        model = make_model(row["boss"]["id"], 26, "CurveBoss", "D1", depth, 101, DISCOVERY_MODEL)
        original = next(surface for surface in row["originals"][0]["faces"][0] if surface is not None)
        occurrence = model_row(model, (original,))[0].occurrence
        file = row["historical"]
        document = HistoricalDocument(file["title"], file["configuration"], file["saved_time"])
        historical = HistoricalContext(document, model, model.output_atom, original["reference_time"])
        report[name] = {"first": first_surface(source, row, model, document, historical, original, occurrence)}
        enclosure_matches = bounds_candidates(records[name], model, row)
        report[name]["bounds"] = [record for _, record in enclosure_matches]
        if args.companion:
            present = name in {"D19Annulus", "ControlCircle", "D01CircleRadius"}
            require(row["chooser_flags"] == [1, int(present), int(present), 0], "unexpected explicit companion state")
            report[name]["chooser_flags"] = row["chooser_flags"]
            if present:
                (original_body,), (copy,) = row["originals"], row["repeated"]
                require(original_body["box_object"] != copy["box_object"] and original_body["box"] == copy["box"],
                        "companion lost a distinct copy of its primary enclosure state")
            else:
                require(not row["repeated"], "unexpected repeated body chooser")
        if index == 0:
            (enclosure, _), = enclosure_matches
            report[name]["primary"] = primary_chooser(source, row, model, document, historical, enclosure, args.companion)
    result = {"reader": typed["revision"], "cases": report, "alternate_sha256": alternatives()}
    if args.companion:
        result["arithmetic_counterexamples"] = arithmetic_counterexamples()
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()

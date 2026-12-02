"""Verify the first circular Boss display against five pinned discovery archives."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
from struct import calcsize, pack
import subprocess
import sys

from VerifyBlindBossRecords import make_model, writer_at
from BlindBossRecords import KNameClass, PARAM_CLASS
from BlindDimension import KClassName
from Display.Compose import DisplayDraft, KDisplayClass
from DisplayBaseHead import KBaseHeadFormat
from Display.EndOwner import EncodeBossReturn, KBlindEndClass
from DisplayFavorite import KFavoriteClass
from DisplayMasks import DisplayPrefs
from DistanceDisplay import CircularDepthDisplay, write_circular_depth_display, write_circular_end_start
from VerifyRadialValues import reject
from VerifyContourChains import CONTROLS, resolved_from
from VerifyPrimaryChooser import EXTRA_CONTROLS
from VerifySketchGeometry import RESOLVED, SOURCE, digest, require
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import KDefinitionKind, ReadTag
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Container.LocalFrame import ReadLocalPose
from convert.adapters.solidworks.Resolved.BossDepth import ReadDepthClose, ReadFeatHandle
from convert.adapters.solidworks.Sketch.Cursor import SketchArchive, ReadDimFields
from convert.adapters.solidworks.Sketch.DisplayFields import ReadCache, ReadPlacement
from convert.adapters.solidworks.Sketch.DisplayOpen import ReadDisplayOpen

DRAFT = DisplayDraft(Preferences=DisplayPrefs(design_intent=True, inward_tolerance_rounding=False,
                                               remove_zero=False, uppercase_dimension=False),
                     Alignment=(1, 1), Standard=0, ExtendLeader=True, SplitDual=False,
                     ArrowHead=1, Precision=2, AltPrecision=2)


def compare(name, source, typed, model):
    start, stop = typed["display"]["span"]
    native = typed["distance"]
    param = typed["driver"]["span"][0]
    favorite = native["favorite"]["span"][0]
    seeded = {kind: ReadTag(source, offset).index for kind, offset in (
        (PARAM_CLASS, param), (KNameClass, param + 2), (KFavoriteClass, favorite),
    )}
    end_slot = typed["end"]["object"]
    seeded[KBlindEndClass] = end_slot - 1
    pose = CircularDepthDisplay(model, model.profile, native["dimension_id"],
                                tuple(value * 1000 for value in native["anchor"]), native["witness"])
    writer = writer_at(typed["display"]["object"] - 1, seeded, {end_slot: KBlindEndClass})
    generated = write_circular_depth_display(writer, KConfigGen, model, pose, DRAFT)
    data = writer.build()
    original = source[start:stop]
    require(len(data) == len(original), f"{name} display lengths {len(data)}, {len(original)}")
    padding = native["favorite"]["span"][1] - start + calcsize(KBaseHeadFormat) + calcsize("<9dI")
    require(data[padding:padding + 4] == b"\0" * 4 and
            data[:padding] == original[:padding] and data[padding + 4:] == original[padding + 4:],
            f"{name} display differs outside the ignored matrix padding: "
            f"{[index for index, (a, b) in enumerate(zip(data, original, strict=True)) if a != b]}")
    require(generated == (typed["display"]["object"], *(native[field]["object"] for field in ("handle", "dimension", "favorite"))),
            "display owner allocation differs")
    metres = model.depth_mm / 1000
    require(native["depth_copies"] == [metres, pack("<d", metres).hex()], "depth cache did not match the typed owner")
    require(native["merge_requested"] == 1, "unexpected raw end merge request")
    start_slot = write_circular_end_start(writer, KConfigGen, model, model.profile, end_slot, merge_requested=True)
    start_end = native["start"]["span"][1]
    require(start_slot == native["start"]["object"] and writer.build()[len(data):] == source[stop:start_end],
            f"typed parent continuation or owned sketch-plane start differs {start_slot} {native['start']} "
            f"{[(i,a,b) for i,(a,b) in enumerate(zip(writer.build()[len(data):], source[stop:start_end], strict=True)) if a!=b]}")
    boss_end = typed["boss"]["span"][1]
    require(EncodeBossReturn(Generation=KConfigGen) + pack("<i", 0) == source[boss_end - 12:],
            "outer Boss return or empty resolved footer differs")
    return {"span": [start, stop], "sha256": digest(data), "allocations": generated,
            "depth_mm": model.depth_mm, "end_properties": native["end_properties"],
            "ignored_matrix_word": [start + padding, original[padding:padding + 4].hex()],
            "start_return": {"span": [stop, start_end], "object": start_slot, "sha256": digest(source[stop:start_end])}}


def contrasts():
    model = make_model(71, 52, "Custom boss", "Cut depth", 19.375, 501)
    foreign = make_model(71, 52, "Custom boss", "Cut depth", 19.375, 501)
    seeded = {PARAM_CLASS: 80, KNameClass: 40, KFavoriteClass: 120, KBlindEndClass: 298}
    writer = writer_at(300, seeded, {299: KBlindEndClass})
    pose = CircularDepthDisplay(model, model.profile, 815, (-29.125, 10.75, 0.0), -0.003125)
    reject(lambda: write_circular_depth_display(writer, KConfigGen, model, replace(pose, boss=foreign), DRAFT),
           "actual Boss and profile")
    reject(lambda: write_circular_depth_display(writer, KConfigGen, model, replace(pose, support=foreign.profile), DRAFT),
           "actual Boss and profile")
    reject(lambda: write_circular_depth_display(writer, KConfigGen, model, replace(pose, anchor_mm=(1.0, 2.0, 3.0)), DRAFT),
           "Front-plane distance anchor")
    require(not writer.build() and writer.next_index == 300, "invalid presentation changed the writer")
    allocations = write_circular_depth_display(writer, KConfigGen, model, pose, DRAFT)
    generated = writer.build()
    cursor = ArchiveCursor(generated, 0, 300, {index: name for name, index in seeded.items()}, {299: KBlindEndClass})
    cursor.TakePointer((KDisplayClass,), KDefinitionKind, CompactOnly=True)
    ReadDisplayOpen(cursor, DisplayMode=201)
    ReadFeatHandle(cursor, KDefinitionKind)
    cursor.TakePointer((KClassName,), KDefinitionKind, CompactOnly=True)
    local = SketchArchive(cursor)
    dimension_id, parameter, _ = ReadDimFields(local, PARAM_CLASS)
    name, value = local.Scalars[parameter]
    cursor.Offset, cursor.NextIndex = local.Offset, local.NextIndex
    points = cursor.ReadPoint(9)
    require(cursor.ReadInts("<H") == (1,), "expected explicit distance vectors")
    cursor.ReadPoint(6)
    require(cursor.ReadInts("<H") == (1,), "expected explicit distance transform")
    ReadLocalPose(cursor)
    require(cursor.ReadInts("<4H") == (0, 1, 1, 0), "expected circular arrow settings")
    ReadPlacement(cursor)
    cache = ReadCache(cursor)
    ReadDepthClose(cursor)
    expected = model.depth_mm / 1000
    require(cursor.Offset == len(generated) and (name, value, dimension_id) == (model.depth_name, expected, pose.dimension_id)
            and cache == (expected, expected) and points[:6] == (-0.029125, 0.01075, 0.0, -0.029125, 0.01075, expected),
            "relocated changed driver, pose or duplicate caches differ")
    reject(lambda: write_circular_end_start(writer, KConfigGen, model, foreign.profile, 299, merge_requested=True), "actual profile")
    reject(lambda: write_circular_end_start(writer, KConfigGen, model, model.profile, 298, merge_requested=True), "owning end specification")
    require(writer.build() == generated, "wrong start owner mutated the completed display")
    return {"sha256": digest(generated), "depth_mm": model.depth_mm, "allocations": allocations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "circle", "disjoint", "radius", "eight", "reader"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    paths = (args.source, args.circle, args.disjoint, args.radius, args.eight)
    cases = [("D19Annulus", SOURCE, RESOLVED, 11.731)] + [
        (n, v[0], v[1], depth) for (n, v), depth in zip(CONTROLS.items(), (7.713, 11.731), strict=True)
    ] + list(EXTRA_CONTROLS.values())
    streams = [resolved_from(path, a, r) for path, (_, a, r, _) in zip(paths, cases, strict=True)]
    script = Path(__file__).with_name("InspectBossOwners121.py")
    report = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script), str(args.reader),
                                                *map(str, paths)], timeout=45))
    results = {}
    for (name, pin, _, depth), row, stream in zip(cases, report["cases"], streams, strict=True):
        require(row["sha256"] == pin and row["driver"]["depth_mm"] == depth, "disclosed depth or identity differs")
        model = make_model(row["boss"]["id"], row["profile"]["id"], "CurveBoss", "D1", depth, 101)
        results[name] = compare(name, stream, row, model)
    print(json.dumps({"cases": results, "contrast": contrasts(), "reader": report["revision"]},
                     sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()

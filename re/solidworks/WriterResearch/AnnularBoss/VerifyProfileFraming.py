"""Verify circular profile framing, frozen sketch seams and one complete profile."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys

from VerifyBlindBossRecords import make_model, writer_at
from BossBase import FeatureRelease
from EmptyContourCaches import AnnularCacheState
from FixedCentre import POINT_HANDLE, FixedCentre
from LocalComponent import KPartClass, KUnitComponent
from OriginSketch import KObjectList, KSketchClass
from ProfileFraming import PrincipalSupport, ProfileSave, write_annular_profile, write_circular_sketch_environment, write_profile_open, write_profile_support
from RadialPresentation import AnnularLabelIntent
from RadialValues import RadialDriver
from ResolvedFolders import KNameClass
from ResolvedOrigin import KPlaneRef
from ResolvedPrincipal import KPlaneClass
from VerifyContourChains import CONTROLS, resolved_from
from VerifyFixedCentre import POINT_CLASS_SEED
from VerifyPrimaryChooser import CURVE_MANIFEST, EXTRA_CONTROLS
from VerifyRadialParents import DRAFT, differing_runs, xyz
from VerifyRadialValues import DISCOVERY_MODEL, reject
from VerifySketchGeometry import RESOLVED, SOURCE, digest, require
from VerifyTerminalSequence import ORTHOGONAL, feature_instant
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import ReadTag


def model_states(row):
    model = make_model(71, row["profile_id"], "Independent Boss", "Depth", 12.75, 601)
    support = row["profile_support"]
    part = ArchiveNode(RuntimeClass(KPartClass, 1), {})
    datum = ArchiveNode(RuntimeClass(KPlaneClass, 1), {"f08": support["datum_id"]})
    model.profile.FieldsValue.update(owner=part, datum=datum)
    history = row["profile_history"]
    release = FeatureRelease(*(history[key] for key in ("f2b0", "f2b4", "f300", "f301", "f2ac")))
    save = ProfileSave(model.profile, row["profile_name"], release, (history["f2b8"], history["f2bc"]), history["f29c"],
                       feature_instant(history["f2a4"], history["f2a0"]), history["f1e0"], history["hidden"] == 0)
    return model, save, PrincipalSupport(model.profile, datum, part, support["reference_time"], support["access"])


def map_inputs(source, row):
    profile_at = row["profile_span"][0]
    sketch_at = row["sketch_span"][0]
    ref = row["profile_support"]
    classes = {KNameClass: ReadTag(source, profile_at + ReadTag(source, profile_at).size).index,
               KSketchClass: ReadTag(source, sketch_at).index,
               KPlaneRef: ReadTag(source, ref["span"][0]).index,
               KUnitComponent: ReadTag(source, ref["component_at"]).index,
               KObjectList: ReadTag(source, row["span"][0]).index,
               POINT_HANDLE: POINT_CLASS_SEED}
    objects = {row["origin_sketch"]: KSketchClass, ref["part_object"]: KPartClass, ref["datum_object"]: KPlaneClass}
    return classes, objects


def compare(raw, row, name):
    model, save, support = model_states(row)
    profile, sketch = row["profile_object"], row["sketch"]
    start, stop = row["profile_span"]
    point_count_at = row["sketch_span"][0] + 2
    u1_end, region_start = row["span"][1], row["region_list_at"]
    classes, objects = map_inputs(raw, row)
    opening = writer_at(profile - 1, classes, objects)
    require(write_profile_open(opening, KConfigGen, model.profile, row["origin_sketch"], save) == (profile, sketch)
            and opening.build() == raw[start:point_count_at], "profile opening differs")
    env = writer_at(sketch + 1)
    write_circular_sketch_environment(env, KConfigGen, *row["counts"])
    require(env.build() == raw[u1_end:region_start],
            f"sketch framing size and fields differ: {len(env.build())}, {region_start-u1_end}")
    ref = row["profile_support"]
    frame = writer_at(ref["object"], classes, objects)
    require(write_profile_support(frame, KConfigGen, model.profile, support, ref["part_object"], ref["datum_object"]) == ref["object"]
            and frame.build() == raw[ref["span"][0] - 2:stop], "owned profile support or trailer differs")
    report = {"opening": [start, point_count_at, digest(opening.build())], "environment": [u1_end, region_start, digest(env.build())],
              "support": [ref["span"][0] - 2, stop, digest(frame.build())], "counts": row["counts"]}
    if name != "D19Annulus":
        return report
    foreign = ArchiveNode(RuntimeClass(KPlaneClass, 1), {"f08": support.datum.FieldsValue["f08"]})
    refused = writer_at(ref["object"], classes, objects)
    reject(lambda: write_profile_support(refused, KConfigGen, model.profile, replace(support, datum=foreign),
                                         ref["part_object"], ref["datum_object"]), "actual part and principal datum")
    geometry = DISCOVERY_MODEL
    drivers = tuple(RadialDriver(arc, f"D{slot}") for slot, arc in enumerate(geometry.arcs, 1))
    labels = tuple(AnnularLabelIntent(geometry.arcs[display["slot"]], xyz(display["fields"]["text"]), display["fields"]["ff80"])
                   for display in row["displays"])
    whole = writer_at(profile - 1, classes, objects)
    require(write_annular_profile(whole, KConfigGen, model, row["origin_sketch"], save, support, ref["part_object"],
                                  ref["datum_object"], drivers, PersistentIds(27), FixedCentre(geometry.points[0]), labels,
                                  DRAFT, AnnularCacheState(geometry)) == (profile, sketch), "composed profile allocations differ")
    differences = [[start + low, start + high] for low, high in differing_runs(raw[start:stop], whole.build())]
    require(differences == [[8444,8446], [9505,9506], [9521,9522], [9529,9530], [9699,9700], [9963,9965]]
            and whole.next_index == 219, "complete generated profile has unresolved seams outside U1")
    report["profile"] = [start, stop, digest(whole.build())]
    report["next_archive_index"] = whole.next_index
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "circle", "disjoint", "radius", "eight", "reader"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    folder = (args.reader / CURVE_MANIFEST).parent
    paths = (args.source, args.circle, args.disjoint, args.radius, args.eight, *(folder / (row[0] + ".SLDPRT") for row in ORTHOGONAL))
    cases = [("D19Annulus", SOURCE, RESOLVED)] + [(n, v[0], v[1]) for n, v in CONTROLS.items()] + [
        row[:3] for row in (*EXTRA_CONTROLS.values(), *ORTHOGONAL)]
    streams = [resolved_from(path, a, r) for path, (_, a, r) in zip(paths, cases, strict=True)]
    script = Path(__file__).with_name("InspectRadialParents121.py")
    typed = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script), str(args.reader),
                                               *map(str, paths)], timeout=45))
    results = {name: compare(blob, row, name) for (name, _, _), blob, row in zip(cases, streams, typed["cases"], strict=True)}
    print(json.dumps({"reader": typed["reader"], "cases": results}, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()

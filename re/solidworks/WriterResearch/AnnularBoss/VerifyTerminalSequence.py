"""Verify partition ownership and adjacent annular Boss construction against pinned controls."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
from struct import calcsize
import subprocess
import sys

from VerifyBlindBossRecords import OFFSETS, inspect_prefix, make_model, writer_at
from BlindBossRecords import ATOM_CLASS, KBossClass, KNameClass, PARAM_CLASS, PROFILE_CLASS
from BossBase import BossBaseState, FeatureInstant, FeatureRelease, write_boss_base
from BossEndOpen import KMarkClass, WriteBossEndOpen
from ChooserAliases import SelectedWallFace
from CmgrInherited import KBuildVersion, KFileSession, ReadArcFeature
from Display.Compose import KDisplayClass
from Display.EndOwner import EncodeFreshProps, EndProps, KBlindEndClass, ReadEndProps
from DisplayBaseHead import KBaseHeadFormat
from DisplayFavorite import KFavoriteClass
from DistanceDisplay import CircularDepthDisplay
from PrimaryChooser import CompanionSelection, HistoricalContext, HistoricalDocument
from TerminalSequence import (
    PartitionHistory, compose_boss_feature, compose_terminal_sequence, require_original_end_properties,
    unresolved_end_properties, write_partition_end_bridge,
)
from VerifyChooserAliases import model_row
from VerifyConfigRoot import CAPTURE_REVISION, principal_captures
from VerifyContourChains import CONTROLS, resolved_from
from VerifyDistanceDisplay import DRAFT
from VerifyPrimaryChooser import CURVE_MANIFEST, CURVE_MANIFEST_SHA256, EXTRA_CONTROLS, bounds_candidates
from VerifyRadialValues import DISCOVERY_MODEL, reject
from VerifySketchGeometry import RESOLVED, SOURCE, digest, require
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeClass, KClassRefKind, KDefinitionKind, ReadTag
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor, FieldCursor
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Format import KResolvedFeaturesStream
from convert.adapters.solidworks.Resolved.BossEnd import ReadEndHead

ORTHOGONAL = (
    ("D17TopCircle", "cdf237d6d0ae21c0e81de168d2d0d6153a1b6dc20cd2d53beca88bf60e4b7aa5",
     "b9b03ee967f6a42713049cbab183be1e48d960fb82a05a6a850dd26be61e0d49", 11.731),
    ("D18RightCircle", "3bf38305bea09980a8a44da09a8721ae00294a9683c1a1fc157335f17fda61a9",
     "f68406cbd1825bafcf14e71887c919515167905751193354b916bf5d9b5a4736", 11.731),
)


def bridge(raw, native, model):
    state = native["partition"]
    selected, activation = state["history"]
    mark_at = state["span"][0]
    mark_class = ReadTag(raw, mark_at).index
    next_slot, start = state["object"], mark_at - 12
    atom, boss = native["outputs"][0]["object"], native["boss"]["object"]
    # Each source's selected kernel state is corroborated by the partition walk before emission.
    history = PartitionHistory(model, model.output_atom, activation, selected)
    writer = writer_at(next_slot, {KMarkClass: mark_class}, {boss: KBossClass, atom: ATOM_CLASS})
    reached = write_partition_end_bridge(writer, KConfigGen, model, boss, atom, history)
    end = native["display"]["span"][0]
    require(reached == (next_slot, native["end"]["object"]) and writer.build() == raw[start:end],
            "partition bridge or first end opening differs")
    cursor = ArchiveCursor(raw, start, next_slot, {mark_class: KMarkClass}, {})
    require(cursor.ReadInts("<3i") == (0, 0, 1), "unexpected atom and rollback route")
    cursor.TakePointer((KMarkClass,), KClassRefKind, CompactOnly=True)
    require(cursor.ReadInts("<i") == (selected,) and cursor.ReadInts("<13i3Hi") == (0,) * 17,
            "guarded partition marker or empty atom/body returns differ")
    require(cursor.Offset == native["end"]["span"][0], "partition reader passed the exact end boundary")
    require(ReadEndHead(cursor, KDefinitionKind)["object_index"] == reached[1] and cursor.Offset == end,
            "wrong followed end object")
    return {"span": [start, end], "bridge_end": native["end"]["span"][0], "slots": reached,
            "filed_mark": selected, "activation": activation, "physical_partition_sha256": state["sha256"],
            "bridge_sha256": digest(raw[start:native["end"]["span"][0]]),
            "sha256": digest(writer.build())}


def end_properties(raw, native):
    start = native["distance"]["start"]["span"][1]
    end = native["end"]["span"][1]
    cursor = FieldCursor(raw, start)
    row = ReadEndProps(cursor, Generation=KConfigGen)
    require(cursor.Offset == end and list(row) == native["distance"]["end_properties"], "end properties owner differs")
    require(bytes(raw[start:end]) != EncodeFreshProps(Generation=KConfigGen), "expected a saved non-default end state")
    return {"span": [start, end], "fields": row._asdict(), "sha256": digest(raw[start:end])}


def feature_instant(high, low):
    clock = ((high & 0xFFFFFFFF) << 32) | (low & 0xFFFFFFFF)
    seconds, ticks = divmod(clock, 10_000_000)
    return FeatureInstant(seconds - 11644473600, ticks)


def base_state(native, model):
    f = native["boss_base"]
    require(f["hidden"] in (0, 1), "unexpected raw hidden state")
    release = FeatureRelease(*(f[key] for key in ("f2b0", "f2b4", "f300", "f301", "f2ac")))
    return BossBaseState(model, model.profile, release, (f["f2b8"], f["f2bc"]), f["f29c"],
                         feature_instant(f["f2a4"], f["f2a0"]), f["f1e0"], f["hidden"] == 0)


def base_report(raw, native, model):
    boss, profile = native["boss"]["object"], native["profile"]["object"]
    start, owners = inspect_prefix(raw, native["boss"]["span"][0], boss - 1, profile)
    require(owners == (boss, model.name, model.feature_id), "wrong opening Boss and profile")
    writer = writer_at(boss + 2, objects={boss: KBossClass, profile: PROFILE_CLASS})
    state = base_state(native, model)
    write_boss_base(writer, KConfigGen, model, boss, profile, state)
    end = start + len(writer.build())
    require(len(writer.build()) == 121 and writer.build() == raw[start:end] and writer.next_index == boss + 2,
            "typed inherited Boss state did not land on the output roster")
    require(FieldCursor(raw, end).ReadInts("<iH") == (1, len(native["outputs"])), "base overruns the real output roster")
    release = state.creation_release
    return {"span": [start, end], "sha256": digest(writer.build()),
            "release": [release.file_version, release.date_code, release.service_pack,
                        release.subservice_pack, release.parasolid_version],
            "update_version": state.last_update_version, "update_stamp": state.update_stamp,
            "registration": [state.feature_time.unix_seconds, state.feature_time.fraction_100ns],
            "regeneration_seconds": state.regeneration_seconds}


def compose(raw, native, chooser, model, record, include_base=False):
    boss, atom = native["boss"]["object"], native["outputs"][0]["object"]
    history = PartitionHistory(model, model.output_atom, *reversed(native["partition"]["history"]))
    file = chooser["historical"]
    (rows,) = chooser["originals"]
    outputs = [node for row in rows["faces"] for node in row if node is not None]
    first = outputs[0]
    document = HistoricalDocument(file["title"], file["configuration"], file["saved_time"])
    historical = HistoricalContext(document, model, model.output_atom, first["reference_time"])
    source_rows = tuple(model_row(model, row, arc) for row, arc in zip(rows["faces"], model.contours, strict=True))
    selections = tuple(SelectedWallFace(arc, tuple(node.occurrence if node else None for node in row))
                       for arc, row in zip(model.contours, source_rows, strict=True))
    ((enclosure, _),) = bounds_candidates(record, model, chooser)
    companion = CompanionSelection(model, model.output_atom, selections)
    native_display = native["distance"]
    presentation = CircularDepthDisplay(model, model.profile, native_display["dimension_id"],
                                        tuple(value * 1000 for value in native_display["anchor"]), native_display["witness"])
    classes = {KNameClass: ReadTag(raw, native["driver"]["span"][0] + 2).index,
               PARAM_CLASS: ReadTag(raw, native["driver"]["span"][0]).index,
               KMarkClass: ReadTag(raw, native["partition"]["span"][0]).index,
               KFavoriteClass: ReadTag(raw, native_display["favorite"]["span"][0]).index}
    profile = native["profile"]["object"]
    seed_next = boss - 1 if include_base else rows["object"] - 1
    objects = {profile: PROFILE_CLASS, atom: ATOM_CLASS} if include_base else {boss: KBossClass, atom: ATOM_CLASS}
    seed = writer_at(seed_next, classes, objects)
    base = base_state(native, model)

    def generate(local_history=history, local_pose=presentation, local_base=base):
        if include_base:
            return compose_boss_feature(seed, KConfigGen, model, profile, atom, local_base, local_history, document,
                                        historical, selections, enclosure, companion, local_pose, DRAFT,
                                        merge_requested=True, entry_count=19)
        return compose_terminal_sequence(seed, KConfigGen, model, boss, atom, local_history, document, historical,
                                         selections, enclosure, companion, local_pose, DRAFT,
                                         merge_requested=True, entry_count=19)

    foreign = make_model(model.feature_id, native["profile"]["id"], model.name, model.depth_name, model.depth_mm, 101)
    reject(lambda: generate(replace(history, boss=foreign)), "actual Boss and configured output")
    reject(lambda: generate(replace(history, atom=foreign.output_atom)), "actual Boss and configured output")
    reject(lambda: generate(replace(history, selected_id=history.activation_id)), "selected mark and earlier activation")
    reject(lambda: generate(local_pose=replace(presentation, support=foreign.profile)), "actual Boss and profile")
    if include_base:
        reject(lambda: generate(local_base=replace(base, boss=foreign)), "actual Boss and profile")
        reject(lambda: generate(local_base=replace(base, profile=foreign.profile)), "actual Boss and profile")
        reject(lambda: generate(local_base=replace(base, visible=False)), "visible Boss base")
        reject(lambda: generate(local_base=replace(base, feature_time=FeatureInstant(1794786802, 10_000_000))),
               "valid registration instant")
    sequence = generate()
    changed = generate(replace(history, selected_id=4019))
    require(not seed.build() and seed.next_index == seed_next and seed.classes == classes and seed.objects == objects,
            "composing did not preserve the input archive state")
    start = native["boss"]["span"][0] if include_base else OFFSETS["D19Annulus"][1]
    gap_start, gap_end = native_display["start"]["span"][1], native["end"]["span"][1]
    padding = native_display["favorite"]["span"][1] + calcsize(KBaseHeadFormat) + calcsize("<9dI") - start
    generated = sequence.before_end_properties
    saved = raw[start:gap_start]
    require(len(generated) == len(saved) and generated[padding:padding + 4] == b"\x00" * 4
            and generated[:padding] == saved[:padding] and generated[padding + 4:] == saved[padding + 4:]
            and sequence.after_end_properties == raw[gap_end:], "composed Boss span or separate outer return differs")
    selection_at = native["partition"]["span"][0] + 2 - start
    shifted = changed.before_end_properties
    require(shifted[:selection_at] == generated[:selection_at]
            and shifted[selection_at:selection_at + 4] == (4019).to_bytes(4, "little", signed=True)
            and shifted[selection_at + 4:] == generated[selection_at + 4:]
            and changed.after_end_properties == sequence.after_end_properties,
            "changed partition state must affect only its own scalar")
    require(sequence.start_object + 1 == sequence.next_archive_index
            and sequence.mark_object == native["partition"]["object"], "emitter map did not reach actual typed owners")
    result = {"generated_before": [start, gap_start, digest(generated)], "ignored_padding": start + padding,
            "missing": [gap_start, gap_end, sequence.missing_end_properties],
            "generated_after": [gap_end, len(raw), digest(sequence.after_end_properties)],
            "allocation_end": sequence.next_archive_index, "changed_mark_sha256": digest(shifted)}
    if include_base:
        changed_clock = FeatureInstant(1800000001, 9999999)
        edited = generate(local_base=replace(base, feature_time=changed_clock)).before_end_properties
        filetime_at = OFFSETS["D19Annulus"][0] - start + calcsize("<iiIBiiiidiH4sBHHBIHhf2iHIBBiii")
        decoded_clock = FieldCursor(edited, filetime_at).ReadInts("<2I")
        require(decoded_clock == changed_clock.filetime() and edited[:filetime_at] == generated[:filetime_at]
                and edited[filetime_at + 8:] == generated[filetime_at + 8:], "registration clock affects only its eight bytes")
        result["changed_registration_sha256"] = digest(edited)
    return result


def rectangle_contrasts(include_base=False):
    report = {}
    for recipe, asset, data, _, measurement in principal_captures():
        name = asset["path"].split("/")[-1]
        if recipe != "P03" or name not in {"P03-solidworks-plane-yz.SLDPRT", "P03-solidworks-direction-negative.SLDPRT"}:
            continue
        archive = SldprtArchive.from_bytes(data, asset["path"])
        raw = archive.require(KResolvedFeaturesStream)
        (operation,) = [row["operation"] for row in measurement["feature_tree"] if row["type"] == "Extrusion"]
        end_tag = EncodeClass(KBlindEndClass, 1)
        require(raw.count(end_tag) == 1, "receipt-pinned control requires one direct blind end")
        at = raw.index(end_tag)
        probe = ArchiveCursor(raw, at, 400, {}, {})
        end = ReadEndHead(probe, KDefinitionKind, Directions=(0, 1))
        reverse = operation["reverse_direction"]
        require((end["direction"], end["conditions"]) == (int(reverse), (operation["end_condition"], 0))
                and operation["both_directions"] is False and measurement["body_count"] == 1,
                "signed end disagrees with independently reopened rectangle")
        marker_tag = ReadTag(raw, at - 68)
        display_tag = ReadTag(raw, probe.Offset)
        require(marker_tag.kind == display_tag.kind == KClassRefKind, "receipt-pinned bridge class slots differ")
        state = FieldCursor(raw, at - 66).ReadInts("<i")[0]
        writer = writer_at(400, {KMarkClass: marker_tag.index, KDisplayClass: display_tag.index})
        WriteBossEndOpen(writer, KConfigGen, state, reverse)
        bridge = writer.build()
        require(bridge == raw[probe.Offset - len(bridge):probe.Offset], "rectangle rollback or signed end differs")
        cursor = FieldCursor(raw, len(raw) - 36)
        props = ReadEndProps(cursor, Generation=KConfigGen)
        require(cursor.Offset == len(raw) - 16 and (name.endswith("negative.SLDPRT") == reverse),
                "the negative or orthogonal rectangle is not its receipt-pinned branch")
        report[name] = {"sha256": asset["sha256"], "resolved_sha256": digest(raw),
                        "mark_and_end": [probe.Offset - len(bridge), probe.Offset, state, reverse, digest(bridge)],
                        "end_properties": props._asdict()}
        if include_base:
            roster = {"P03-solidworks-plane-yz.SLDPRT": 12298 - 34,
                      "P03-solidworks-direction-negative.SLDPRT": 12226 - 34}[name]
            base_start = roster - 121
            probe = ArchiveCursor(raw, base_start, 260, {}, {})
            inherited = ReadArcFeature(probe, KConfigGen, AllowRegenTime=True)
            require(probe.ReadInts("<i3H") == (0, 0, 0, 0) and probe.Offset == roster,
                    "P03 inherited fields do not land on the pinned roster")
            model = make_model(27, 26, "Rectangle contrast", "D1", 10.0, 101)
            base = BossBaseState(model, model.profile, FeatureRelease(KConfigGen, KBuildVersion, 4, 0, KFileSession),
                                 (inherited.LastGeneration, inherited.LastBuild), inherited.UpdateStamp,
                                 feature_instant(inherited.FileTime.high, inherited.FileTime.low),
                                 inherited.RegenTime, True)
            writer = writer_at(260, objects={258: KBossClass, 176: PROFILE_CLASS})
            write_boss_base(writer, KConfigGen, model, 258, 176, base)
            require(writer.build() == raw[base_start:roster], "P03 alternate release base differs")
            report[name]["base"] = [base_start, roster, digest(writer.build()), inherited.RegenTime]
            report[name]["original_end_refusals"] = unresolved_end_properties(props)
    require(len(report) == 2, "orthogonal and reversed P03 controls are required")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "circle", "disjoint", "radius", "eight", "reader"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--base", action="store_true", help="verify inherited state and compose from the Boss definition")
    args = parser.parse_args()
    folder = (args.reader / CURVE_MANIFEST).parent
    paths = (args.source, args.circle, args.disjoint, args.radius, args.eight, *(folder / (row[0] + ".SLDPRT") for row in ORTHOGONAL))
    cases = [("D19Annulus", SOURCE, RESOLVED, 11.731)] + [
        (n, v[0], v[1], depth) for (n, v), depth in zip(CONTROLS.items(), (7.713, 11.731), strict=True)
    ] + list(EXTRA_CONTROLS.values()) + list(ORTHOGONAL)
    streams = [resolved_from(path, a, r) for path, (_, a, r, _) in zip(paths, cases, strict=True)]
    script = Path(__file__).with_name("InspectBossOwners121.py")
    typed = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script), "--partition",
                                               str(args.reader), *map(str, paths)], timeout=45))
    chooser = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script.with_name("InspectChooserOwners121.py")),
                                                 str(args.reader), str(args.source)], timeout=45))["cases"][0]
    manifest = (args.reader / CURVE_MANIFEST).read_bytes()
    require(digest(manifest) == CURVE_MANIFEST_SHA256, "unexpected pinned discovery manifest")
    record = next(row for row in json.loads(manifest)["records"] if row["name"] == cases[0][0])
    result = {}
    for (name, pin, _, depth), row, stream in zip(cases, typed["cases"], streams, strict=True):
        require(row["sha256"] == pin and row["driver"]["depth_mm"] == depth, "disclosed depth or identity differs")
        model = make_model(row["boss"]["id"], row["profile"]["id"], row["boss"]["name"], row["driver"]["name"],
                           depth, row["outputs"][0]["body_id"], DISCOVERY_MODEL)
        result[name] = {"end_properties": end_properties(stream, row)}
        if args.base:
            result[name]["base"] = base_report(stream, row, model)
            result[name]["original_end_refusals"] = unresolved_end_properties(EndProps(*row["distance"]["end_properties"]))
        if len(row["outputs"]) == 1:
            result[name]["bridge"] = bridge(stream, row, model)
        else:
            result[name]["parallel_partition_history"] = row["partition"]["history"]
        if name == "D19Annulus":
            result[name]["composed"] = compose(stream, row, chooser, model, record, args.base)
    if args.base:
        require_original_end_properties(EndProps(0, 0, 0, 0, 0))
        for field in EndProps._fields:
            values = EndProps(0, 0, 0, 0, 0)._replace(**{field: 1})
            require(unresolved_end_properties(values) == (field,), "every noncanonical end option must refuse independently")
            reject(lambda: require_original_end_properties(values), field)
        reject(lambda: unresolved_end_properties(EndProps(0, 0, 1 << 31, 0, 0)), "exact signed source fields")
    print(json.dumps({"cases": result, "rectangle_contrasts": rectangle_contrasts(args.base), "reader": typed["revision"],
                      "rectangle_capture_revision": CAPTURE_REVISION}, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()

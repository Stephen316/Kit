# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

import argparse
from hashlib import sha256
import json
from math import dist, isclose
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
AUDIT_HASH = "c1ed46dabbcd3705c4a8f17e6bf8a8aa233dbcbaca5a4bc90367e538b56f4465"
READER_REVISION = "9e622542ab662366a47eb45f7b4761c2e5682694"
PARTITION = "Contents/Config-0-Partition"
RESOLVED = "Contents/Config-0-ResolvedFeatures"
P04 = Path("re/automation/PairedCaptures/P04/solidworks-c1986308375a")
P04_RECEIPT_HASH = "7fd2fffa3c690998753a80cab81da2f1c2446c9fcec39574e3983a7f4345cae5"
FORMAT = "solidworks.sldprt"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    check(digest(data) == expected, f"{path.name}: immutable digest differs")
    return data


def inputs(path):
    audit = json.loads(pinned(path, AUDIT_HASH))
    check(audit["native_build"] == "34.4.1.1011" and audit["native_lifecycle_completed"],
          "saved cohort has no completed native lifecycle")
    cohort = {}
    for label, row in audit["saved_reads"].items():
        archive, stage = row["archive"], row["reopen_stage"]
        data = pinned(Path(archive["path"]), archive["sha256"])
        reading = json.loads(pinned(Path(stage["path"]), stage["sha256"]))
        check(reading["input_sha256"] == digest(data) and reading["status"] == "passed"
              and reading["open_errors"] == reading["open_warnings"] == 0
              and reading["documents_before"] == reading["documents_after"] == 0,
              "selected native reopen did not qualify")
        (opened,), (rebuilt,) = reading["observations"]["opened"]["bodies"], reading["observations"]["rebuilt"]["bodies"]
        for field in ("volume_mm3", "center_mm", "faces", "edges", "vertices"):
            check(opened[field] == rebuilt[field], f"{label}: saved body changed during native fresh rebuild")
        cohort[label] = data, opened, stage["sha256"]
    check(len(cohort) == 6, "expected the six frozen longitudinal saves")
    return cohort


def sdk(data, include_brep=True):
    from convert import open_document

    return open_document(data, source_format=FORMAT, include_brep=include_brep, include_tessellation=False)


def refusal(call, exception):
    try:
        call()
    except exception as error:
        return str(error)
    raise ValueError("the frozen refusal boundary changed")


def topology(document):
    (design,) = document.bodies
    (kernel,) = document.brep.bodies
    return {
        "body": design.id,
        "producer": design.final_feature_id,
        "kernel_design_body_id": kernel.design_body_id,
        "design_topology": [design.topology.face_count, design.topology.edge_count, design.topology.vertex_count],
        "design_volume_mm3": design.topology.volume,
        "kernel_topology": [len(document.brep.faces), len(document.brep.edges), len(document.brep.vertices)],
        "diagnostics": [value.code for value in document.diagnostics],
    }


def native_measure(document, observed):
    from convert.adapters.solidworks.Core.Partition.PartMass import ReadPartMass
    from convert.adapters.solidworks.Core.Partition.PartTopology import LinearPartBox

    bounds = LinearPartBox(document.brep)
    mass = ReadPartMass(document.brep, bounds)
    check(mass is not None, "public planar partition did not yield closed mass")
    vertices = document.brep.vertices
    check(len(vertices) == len(observed["geometry"]["vertices_mm"])
          and all(sum(dist(tuple(getattr(vertex.point, axis) for axis in "xyz"), native) <= 1e-8
                      for vertex in vertices) == 1 for native in observed["geometry"]["vertices_mm"])
          and isclose(mass.Volume, observed["volume_mm3"], rel_tol=0, abs_tol=1e-8)
          and dist(mass.Centroid, observed["center_mm"]) <= 1e-8,
          "active planar vertices or mass disagree with the native reopen")
    return {"volume_mm3": mass.Volume, "center_mm": mass.Centroid}


def source_matches_partition(source, document):
    profile, terminal = source["typed_profile_geometry"], source["terminal_close"]
    check(terminal["direction"] in (0, 1) and terminal["depth_m"] > 0, "unsupported blind direction")
    offset = terminal["depth_m"] * (-1 if terminal["direction"] else 1)
    origin = profile["origin_m"]
    u, v, n = profile["axes"]

    def world(point, extent):
        x, y = point
        return tuple(1000 * (value + x * vx + y * vy + extent * nz)
                     for value, vx, vy, nz in zip(origin, u, v, n, strict=True))

    predicted_vertices = [world(point, height) for point in profile["corner_slots"] for height in (0, offset)]
    predicted_edges = [tuple(world(point, height) for point in edge)
                       for edge in profile["line_endpoints_m"] for height in (0, offset)]
    predicted_edges += [(world(point, 0), world(point, offset)) for point in profile["corner_slots"]]
    brep = document.brep
    points = {row.id: tuple(getattr(row.point, key) for key in "xyz") for row in brep.vertices}
    actual_edges = [(points[edge.start_vertex_id], points[edge.end_vertex_id]) for edge in brep.edges]
    vertices_match = len(points) == len(predicted_vertices) and all(
        sum(dist(native, expected) <= 1e-8 for native in points.values()) == 1 for expected in predicted_vertices)

    def same_edge(left, right):
        return any(all(dist(a, b) <= 1e-8 for a, b in zip(left, orientation, strict=True))
                   for orientation in (right, right[::-1]))

    edges_match = len(actual_edges) == len(predicted_edges) and all(
        sum(same_edge(edge, expected) for edge in actual_edges) == 1 for expected in predicted_edges)
    return {"vertices_match": vertices_match, "edges_match": edges_match}


def unsafe_config_contrast(cases, expected_native):
    from convert.adapters.solidworks.Config.Scene import ReadSketchBlock

    def read_alternate_scene(cursor, read_pointer, *, Scoped=False):
        ReadSketchBlock(cursor, read_pointer, Scoped=True)

    result = {}
    with patch("convert.adapters.solidworks.Config.Presentation.ReadSketchBlock", read_alternate_scene):
        for label, data in cases.items():
            observed = topology(sdk(data))
            check(observed["kernel_design_body_id"] == observed["body"]
                  and observed["design_topology"] == observed["kernel_topology"],
                  "configuration-only contrast did not exercise the existing automatic attachment")
            if label in expected_native:
                check(isclose(observed["design_volume_mm3"], expected_native[label], rel_tol=0, abs_tol=1e-8),
                      "configuration-only contrast unexpectedly differs from genuine source")
            else:
                check(not isclose(observed["design_volume_mm3"], expected_native["Probe1Edited"],
                                  rel_tol=0, abs_tol=1e-8),
                      "configuration-only contrast did not reveal the wrong-cache attachment")
            result[label] = observed
    return result


def package_cases(cohort, fixture_root, typed, *, warm_check=None):
    from convert.adapters.solidworks.Config.OrdinaryMap import ReadOrdinaryMap
    from convert.adapters.solidworks.Container.Archive import ArchiveError
    from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import NativePartModel, TypedBodyId
    from convert.adapters.solidworks.Core.Partition.PartMass import ReadPartMass
    from convert.adapters.solidworks.Core.Partition.PartTopology import LinearPartBox

    saved = {}
    warm = {}
    for label, (data, observed, reopen_sha) in cohort.items():
        archive = SldprtArchive.from_bytes(data)
        document = sdk(data)
        model = NativePartModel(archive, None)
        (operation,) = model.operations
        outcome = topology(document)
        boundary = refusal(lambda: ReadOrdinaryMap(archive.require("Contents/Config-0"), 19000), ArchiveError)
        check("witnessed scene concept" in boundary and TypedBodyId(model) is None
              and not operation.archive_spans and outcome["kernel_design_body_id"] == ""
              and outcome["design_topology"] == [0, 0, 0] and outcome["design_volume_mm3"] is None
              and outcome["kernel_topology"] == [observed[field] for field in ("faces", "edges", "vertices")],
              "the frozen SDK ownership boundary changed")
        saved[label] = {"source_sha256": digest(data), "native_reopen_sha256": reopen_sha,
                        "operation": {"feature_id": operation.object_id, "profile_id": operation.profile_id,
                                      "kind": operation.kind},
                        "configuration_refusal": boundary, "public": outcome,
                        "geometry_observation": native_measure(document, observed)}
        if warm_check is not None:
            result = warm_check(archive.require(PARTITION), document, typed[label], typed[label], observed)
            check(result["geometry_and_owner_match"], f"{label}: warm comparison failed: {result}")
            warm[label] = result
    p04 = fixture_root / P04
    receipt = json.loads(pinned(p04 / "receipt.json", P04_RECEIPT_HASH))
    measurements = json.loads(pinned(p04 / receipt["measurements"], receipt["measurement_receipt_sha256"]))
    cut_reports = {}
    foreign = None
    for row in receipt["native_files"]:
        data = pinned(p04 / row["file"], row["sha256"])
        outcome = topology(sdk(data))
        observed = measurements["observations"]["reopened_files"][row["file"]]
        check(outcome["kernel_design_body_id"] == outcome["body"] and outcome["producer"] == "sldprt:feature:46"
              and isclose(outcome["design_volume_mm3"], observed["volume_mm3"], rel_tol=0, abs_tol=1e-7)
              and outcome["design_topology"] == outcome["kernel_topology"],
              "independent P04 Cut changed its previously proven body attachment")
        cut_reports[row["file"]] = {"source_sha256": row["sha256"], "public": outcome}
        if row["file"].endswith("baseline-a.SLDPRT"):
            foreign = data
    check(len(cut_reports) == 11 and foreign is not None, "expected all eleven independent P04 saves")
    host = cohort["Probe1Edited"][0]
    stale = cohort["Probe1Restored"][0]
    variants = {}
    experiment_cases = {label: item[0] for label, item in cohort.items()}
    same_mark = cohort["Probe2Edited"][0]
    check(typed["Probe1Edited"]["active_partition"]["marks"] == typed["Probe2Edited"]["active_partition"]["marks"]
          and typed["Probe1Edited"]["configuration_atom"] == typed["Probe2Edited"]["configuration_atom"],
          "the same-mark control no longer preserves candidate owner words")
    for label, replacement, physical in (
        ("foreign_cut_partition", foreign, None),
        ("stale_same_atom_partition", stale, typed["Probe1Restored"]),
        ("different_edit_same_marks_partition", same_mark, typed["Probe2Edited"]),
    ):
        streams = SldprtArchive.from_bytes(host).streams
        streams[PARTITION] = SldprtArchive.from_bytes(replacement).require(PARTITION)
        variant = BuildSldprt(streams, Template=host)
        experiment_cases[label] = variant
        check(SldprtArchive.from_bytes(variant).streams == streams, "negative changed another container member")
        adversarial = sdk(variant)
        result = topology(adversarial)
        mass = ReadPartMass(adversarial.brep, LinearPartBox(adversarial.brep))
        correspondence = source_matches_partition(typed["Probe1Edited"]["compact_contour_probe"], adversarial)
        check(result["producer"] == saved["Probe1Edited"]["public"]["producer"]
              and result["kernel_design_body_id"] == "" and result["design_volume_mm3"] is None
              and not any(correspondence.values())
              and not isclose(mass.Volume, saved["Probe1Edited"]["geometry_observation"]["volume_mm3"],
                              rel_tol=0, abs_tol=1e-8),
              "substituted cache unexpectedly claims the unchanged public design body")
        variants[label] = {"replaced_stream": PARTITION, "experimental_archive_sha256": digest(variant),
                           "public": result, "unowned_partition_volume_mm3": mass.Volume,
                           "source_geometry_comparison": correspondence}
        if warm_check is not None:
            guarded = warm_check(streams[PARTITION], adversarial, typed["Probe1Edited"], physical)
            check(not guarded["geometry_and_owner_match"], f"{label}: warm comparison accepted an incompatible cache")
            warm[label] = guarded
    shifted = unsafe_config_contrast(experiment_cases, {label: observed["volume_mm3"]
                                                       for label, (_, observed, _) in cohort.items()})
    report = {"saved_reads": saved, "p04_linked_controls": cut_reports, "substitution_negatives": variants,
              "configuration_only_unsafe_contrast": shifted}
    if warm_check is not None:
        report["analytic_warm_comparison"] = warm
    return report


def stopped_resolved_trace(error):
    trace = error.__traceback__
    observed = {}
    parent = {}
    lookup = None
    while trace is not None:
        values = trace.tb_frame.f_locals
        if trace.tb_frame.f_code.co_name == "ReadValueMut":
            owner = values["FrameValue"].NodeValue
            parent = {"parent_class": owner.ClassValue.NameValue, "parent_archive_object": owner.IndexValue,
                      "parent_starts_at": owner.StartOffset, "field": values["RuleValue"].NameValue}
        node = values.get("NodeValue")
        name = getattr(getattr(node, "ClassValue", None), "NameValue", None)
        if name == "moSimpleSurfIdRep_c":
            reader = values.get("ReaderValue")
            cursor = getattr(reader, "Cursor", None)
            observed.update({"class": name, "archive_object": node.IndexValue, "start_offset": node.StartOffset})
            if cursor is not None:
                observed["body_cursor"] = cursor.GetOffset()
                lookup = reader.MapValue.Snapshot()
        trace = trace.tb_next
    return {**observed, **parent}, lookup


def compact_contour_probe(archive, stopped, snapshot, expected_atom, cfg):
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.Archive import ArchiveError
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
    from convert.adapters.solidworks.Resolved.BossEnd import ReadBossClose
    from convert.adapters.solidworks.Resolved.BossEntry import ReadBossHead, ReadOpNode
    from convert.adapters.solidworks.Resolved.ContourChain import ReadChainState
    from convert.adapters.solidworks.Resolved.ContourSurf import ReadContourEdge, ReadTrimSurface
    from convert.adapters.solidworks.Resolved.ContourTrim import ReadRectEnd
    from convert.adapters.solidworks.Resolved.ProfilePlane import CheckProfileRef, ReadProfileRef
    from convert.adapters.solidworks.Resolved.ProfileSketch import ReadProfileBody
    from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame

    entries = {entry.IndexValue: entry.EntryValue for entry in snapshot.EntriesValue}
    object_index = stopped["archive_object"]
    profile_index = stopped["parent_archive_object"]
    check(entries[object_index].ClassValue.NameValue == stopped["class"]
          and entries[object_index - 1].NameValue == stopped["class"]
          and entries[profile_index].ClassValue.NameValue == stopped["parent_class"],
          "the stopped linked owner does not provide both allocation classes")
    blob = archive.require(RESOLVED)

    def at(offset, next_index):
        classes = {index: value.NameValue for index, value in entries.items()
                   if index < next_index and isinstance(value, RuntimeClass)}
        objects = {index: value.ClassValue.NameValue for index, value in entries.items()
                   if index < next_index and isinstance(value, ArchiveNode)}
        return ArchiveCursor(blob, offset, next_index, classes, objects)

    cursor = at(stopped["start_offset"], object_index - 1)
    owner = {"profile_object": profile_index, "native_feature_id": entries[profile_index].FieldsValue["f08"]}
    try:
        surface = ReadTrimSurface(cursor, owner)
        finish = cursor.Offset
        edge_count, = cursor.ReadInts("<H")
        check(edge_count == 4, "compact contour did not reach four owned edges")
        edges = [ReadContourEdge(cursor, owner, surface) for _ in range(edge_count)]
    except (ArchiveError, ValueError) as error:
        return {"status": "refused", "reason": str(error), "cursor": cursor.Offset}
    observed = {"status": "observed", "profile_feature": owner["native_feature_id"],
                "surface_span": [stopped["start_offset"], finish], "edge_array_end": cursor.Offset,
                "edge_native_ids": [edge["edge_id"] for edge in edges]}
    try:
        profile_cursor = at(stopped["parent_starts_at"], profile_index - 1)
        profile = ReadProfileBody(profile_cursor, 19000)
        lines = [line for line in profile.Geometry["lines"] if line["native_id"] >= 0]
        all_ids = tuple(line["native_id"] for line in lines)
        check(profile.ObjectIndex == profile_index and profile.FeatureId == owner["native_feature_id"]
              and len(lines) == 4 and set(all_ids) == set(observed["edge_native_ids"]),
              "compact and linked sketch owners differ")
        ReadChainState(profile_cursor, True, all_ids)
        support = ReadProfileRef(profile_cursor, 19000)
        datums = {value.FieldsValue["f08"]: value for value in entries.values()
                  if isinstance(value, ArchiveNode) and value.ClassValue.NameValue == "moRefPlane_c"}
        frame = ReadPrismFrame(entries[profile_index], cfg.RootValue, datums)
        vector = lambda value: tuple(getattr(value, key) for key in "xyz")
        axes = CheckProfileRef(support, tuple(value / 1000 for value in vector(frame.origin)),
                               vector(frame.z_axis))
        check(tuple(vector(axis) for axis in (frame.x_axis, frame.y_axis, frame.z_axis)) == axes
              and entries[support.PartIndex] is cfg.RootValue,
              "compact and linked support frames disagree")
        points = profile.Geometry["points_metres"]
        observed["typed_profile_geometry"] = {
            "support_feature": support.FeatureId, "origin_m": support.ShiftScale[:3], "axes": axes,
            "component_part_slot": support.PartIndex,
            "configuration_root_slot": cfg.RootValue.IndexValue,
            "corner_slots": [points[index] for index in sorted({i for line in lines for i in line["point_indices"]})],
            "line_endpoints_m": [[points[index] for index in line["point_indices"]] for line in lines],
            "driver_values_m": {row["name"]: row["metres"] for row in profile.Geometry["length_dimensions"]},
        }
    except (ArchiveError, ValueError) as error:
        observed["typed_profile_refusal"] = str(error)
    try:
        check(cursor.ReadInts("<i") == (0,), "compact profile return changed")
        ReadRectEnd(cursor, True)
        operation = ReadOpNode(cursor, "moExtrusion_c", (0x40000140, 0xC0000140),
                               profile_index, surface["file_reference"]["object_index"])
        observed["terminal_operation"] = operation
        head = ReadBossHead(cursor, operation, (0, 1))
        check(head["transfer_object"] == expected_atom.IndexValue, "terminal transfer atom differs")
        observed["terminal_transfer"] = {"configuration_atom": head["transfer_object"],
                                         "native_atom": expected_atom.FieldsValue["f140"]}
        observed["feature_mark"] = {"object": head["partition_object"], "native_id": head["partition_state"]}
        closed = ReadBossClose(cursor)
        check(cursor.ReadInts("<i") == (0,) and cursor.Offset == len(blob), "compact list return changed")
        observed["terminal_close"] = {"stream_end": cursor.Offset,
                                      "depth_m": closed["depth_display"]["dimension"]["metres"],
                                      "direction": head["end_specification"]["direction"]}
    except (ArchiveError, ValueError) as error:
        observed["terminal_refusal"] = {"reason": str(error), "cursor": cursor.Offset}
    return observed


def typed_cases(cohort, *, with_ordinals=False):
    from convert.adapters.solidworks.Archive.Bodies.BodyUnsupported import BodyUnsupported
    from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
    from convert.adapters.solidworks.Archive.Config.MakeLinkContext import MakeLinkContext
    from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
    from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
    from convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut import ReadResolvedMut
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.BodyNames.ReadBodyAttrs import ReadBodyAttrs
    from convert.adapters.solidworks.Core.TypedResolved.BodyNames.ReadBodyCache import ReadBodyCache
    from convert.adapters.solidworks.Core.TypedResolved.BodyNames.ReadBodyScalar import ReadBodyScalar
    from convert.adapters.solidworks.Core.TypedResolved.BodyNames.ReadBodyTree import ReadBodyTree
    from convert.adapters.solidworks.Core.TypedResolved.BodyNames.ReadNamedBody import ReadNamedBody
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

    results = {}
    for label, (data, _, _) in cohort.items():
        archive = SldprtArchive.from_bytes(data)
        header = ReadHeaderGraph(archive.require("Contents/Config-0-ModelHeader"), 19000)
        cfg = ReadConfigMut(archive.require("Contents/Config-0"), 19000, header)
        cmgr = ReadCmgrMut(archive.require("Contents/CMgr"), 19000)
        for graph in (cfg, cmgr):
            report = graph.ReportValue
            check(report["completed"] and not report["missing_schemas"] and not report["provisional_schemas"],
                  "pinned source archive owner graph was not fully typed")
        manager = cfg.RootValue.FieldsValue["fd88"]
        (row,) = manager["atoms"]
        atom = RequireNative(row["o"], "moAtom_c")
        inherited = [entry for entry in cfg.MapValue.EntriesValue
                     if getattr(getattr(entry.EntryValue, "ClassValue", None), "NameValue", None) == "moAtom_c"]
        check(manager["n6c"] == len(inherited) == 1 and inherited[0].EntryValue is atom
              and atom.FieldsValue["body_kind"] == 0, "active configuration does not own one physical atom")
        document = sdk(data)
        nodes, marks = ReadBodyCache(document, archive, PARTITION)
        tree = ReadBodyTree(nodes)
        attrs = ReadBodyAttrs(nodes, nodes[tree.BodyIndex])
        atom_id = ReadBodyScalar(nodes, attrs, "ATOM_ID_2001", 1)
        modifier = ReadBodyScalar(nodes, attrs, "LAST_BODY_MODIFYING_FEATURE_ID", 1)
        check(atom_id == atom.FieldsValue["f140"] and modifier == atom.FieldsValue["f12c"] == atom.FieldsValue["f130"]
              and atom.FieldsValue["f180"] == atom.FieldsValue["f1b0"] and "BODY_MATCH" not in attrs,
              "typed narrower body identities or missing match attribute differ")
        named_refusal = refusal(lambda: ReadNamedBody(document, archive, 0), BodyUnsupported)
        try:
            ReadResolvedMut(archive.require(RESOLVED), 19000, cfg.MapValue, MakeLinkContext(cfg, cmgr))
        except BodyUnsupported as error:
            stopped, snapshot = stopped_resolved_trace(error)
            check(str(error) == named_refusal == "unsupported SOLIDWORKS body class moSimpleSurfIdRep_c schema 1"
                  and stopped.get("start_offset") is not None and snapshot is not None,
                  "the linked owner failed at another boundary")
        else:
            raise ValueError("old linked owner unexpectedly qualified this saved body")
        compact = compact_contour_probe(archive, stopped, snapshot, atom, cfg)
        check("typed_profile_geometry" in compact and "terminal_close" in compact,
              f"the compact continuation failed: {compact}")
        model_mark = RequireNative(cfg.RootValue.FieldsValue.get("fe38"), "moPMarkRecord_c").FieldsValue["f18"]
        check(marks == (compact["feature_mark"]["native_id"], model_mark),
              "saved feature and activation marks differ from the physical kernel marks")
        matching = source_matches_partition(compact, document)
        check(all(matching.values()), "typed profile and saved active partition disagree")
        results[label] = {
            "configuration_map": cfg.MapValue.CounterValue,
            "configuration_mark": model_mark,
            "configuration_atom": {"object": atom.IndexValue, "span": [atom.StartOffset, atom.EndOffset],
                                   "atom_id": atom_id, "producer_id_fields": modifier,
                                   "match_words": [atom.FieldsValue["f180"], atom.FieldsValue["f1b0"]]},
            "active_partition": {"typed_records": len(nodes), "marks": marks, "body": tree.BodyIndex,
                                 "atom_attribute": attrs["ATOM_ID_2001"].IndexValue,
                                 "modifier_attribute": attrs["LAST_BODY_MODIFYING_FEATURE_ID"].IndexValue,
                                 "owned_attributes": sorted(attrs)},
            "linked_resolved_refusal": stopped,
            "compact_contour_probe": compact,
            "source_geometry_comparison": matching,
        }
        if with_ordinals:
            packet = results[label]["active_partition"]
            packet["stream_sha256"] = digest(archive.require(PARTITION))
            (payload,) = (value for value in document.brep_payloads
                          if value.source_stream == PARTITION and value.kind == "partition")
            packet["payload_sha256"] = payload.sha256
            packet["owned_timestamp"] = ReadBodyScalar(nodes, attrs, "ENT_TIME_STAMP_2001", 1)
            (solid,) = (node for node in nodes.values() if node.KindValue == 19 and node.String("type") == "S")
            packet["solid_region"] = solid.IndexValue
            packet["solid_shell"] = solid.Integer("shell")
            packet["owned_ordinals"] = {
                name: sorted(node.IndexValue for node in nodes.values() if node.KindValue == kind)
                for name, kind in (("body", 12), ("shell", 13), ("face", 14), ("loop", 15),
                                   ("edge", 16), ("coedge", 17), ("vertex", 18), ("region", 19),
                                   ("curve", 30), ("surface", 50))
            }
    return results


def main():
    parser = argparse.ArgumentParser(description="Reproduce the six saved body ownership boundaries offline")
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, default=ROOT)
    parser.add_argument("--typed-only", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--with-ordinals", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    cohort = inputs(args.audit)
    if args.typed_only:
        reader = args.reader.resolve(strict=True)
        git = ["git", "--no-replace-objects", "-C", str(reader)]
        check(subprocess.check_output([*git, "rev-parse", "--verify", "HEAD"], timeout=15).decode().strip()
              == READER_REVISION, "trusted typed reader checkout differs from its fixed revision")
        subprocess.run([*git, "diff", "--quiet", "HEAD", "--", "src"], timeout=15, check=True)
        check(not subprocess.check_output([*git, "ls-files", "--others", "--exclude-standard", "--", "src"], timeout=15),
              "trusted typed reader checkout has untracked source")
        sys.path.insert(0, str(reader / "src"))
        result = typed_cases(cohort, with_ordinals=args.with_ordinals)
    else:
        typed = subprocess.check_output(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--typed-only",
             "--audit", str(args.audit), "--reader", str(args.reader)], timeout=120)
        owners = json.loads(typed)
        sys.path.insert(0, str(ROOT / "src"))
        result = package_cases(cohort, args.fixtures, owners)
        result.update(audit_sha256=AUDIT_HASH, linked_reader_revision=READER_REVISION, linked_owners=owners)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

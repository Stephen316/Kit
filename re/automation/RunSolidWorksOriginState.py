# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = Path("re/solidworks/WriterResearch")
REQUEST = RESEARCH / "OwnerLifecycleRequests/OriginProfileStateRequest.json"
REQUEST_HASH = "210bb1add59d0c3058aaeeea3a900bd65274fe481b78e8a07bff5fc9444578b1"
INSTALLED_EXE_HASH = "200ac2597814daaead89c1de698a45341850fa2fe0d8c094debb316009e7ea7f"
AUTHORING = Path("re/automation/CaptureTools/SolidWorksAuthoring")
LAUNCHER = AUTHORING / "RunOriginState.ps1"
EXTRA_SOURCES = (
    Path(__file__).relative_to(ROOT),
    LAUNCHER,
    AUTHORING / "OriginStateReadback.cs",
    REQUEST,
    RESEARCH / "AuthoredProfile.py",
)
PHASES = (
    "saveonlya", "saveonlyb", "rebuildonly",
    "originvisibility", "sketchvisibility", "sketchwidth",
)
EDITS = PHASES[3:]
REBUILDS = {"rebuildonly": ["observed"], "sketchwidth": ["observed", "restored"]}
PART_FILE = "P03.SLDPRT"

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / RESEARCH))

from AuthoredProfile import ReadAuthoredOpen
from convert.adapters.solidworks.Config.OrdinaryMap import ReadOrdinaryMap
from convert.adapters.solidworks.Container.Archive import ArchiveError, ContainerMo
from convert.adapters.solidworks.Container.Container import SldprtArchive, SldprtFormatError
from convert.adapters.solidworks.Container.Format import KEYWORDS_STREAM
from convert.adapters.solidworks.Core.Native import ParseKeywords
from convert.adapters.solidworks.Resolved.ContourChain import ReadChainState
from convert.adapters.solidworks.Resolved.ContourTrim import ReadRectEnd, ReadRectTrim
from convert.adapters.solidworks.Resolved.OriginProfile import ReadOrigin
from convert.adapters.solidworks.Resolved.ProfilePlane import ReadProfileRef
from convert.adapters.solidworks.Resolved.ProfileSketch import ReadProfileBody
from convert.adapters.solidworks.Resolved.ResolvedHead import OpenResolved
from convert.adapters.solidworks.Resolved.SystemPrefix import ReadSysPrefix


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def pinned_blob(revision, path, expected):
    data = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(ROOT), "show", f"{revision}:{path}"],
        timeout=30,
    )
    require(digest(data) == expected, f"committed digest differs for {path}")
    return data


def frozen_input():
    request_data = (ROOT / REQUEST).read_bytes()
    require(digest(request_data) == REQUEST_HASH, "the frozen Origin request changed")
    request = json.loads(request_data)
    stock = request["stock"]
    receipt = request["stock_receipt"]
    source = pinned_blob(stock["revision"], stock["path"], stock["sha256"])
    receipt_data = pinned_blob(stock["revision"], receipt["path"], receipt["sha256"])
    receipt_row = json.loads(receipt_data)
    measurement_path = (Path(receipt["path"]).parent / "measurements.json").as_posix()
    require(receipt_row["measurements"] == "measurements.json"
            and receipt_row["measurement_receipt_sha256"] == receipt["measurements_sha256"]
            and any(row["file"] == Path(stock["path"]).name and row["sha256"] == stock["sha256"]
                    and row["save_errors"] == row["save_warnings"] == 0
                    for row in receipt_row["native_files"]), "stock and its measurement receipt disagree")
    pinned_blob(stock["revision"], measurement_path, receipt["measurements_sha256"])
    return request, request_data, source


def open_config(archive, generation):
    config = archive.require("Contents/Config-0")
    resolved = archive.require("Contents/Config-0-ResolvedFeatures")
    config_map, model = ReadOrdinaryMap(config, generation)
    cursor = OpenResolved(resolved, config_map, 18 + model["atom_count"])
    return cursor, model, resolved


def typed_origin(cursor, generation, stream):
    system = ReadSysPrefix(cursor)
    origin = ReadOrigin(cursor, generation)
    require(origin.Support.FeatureId == system.Planes[0].FeatureId, "Origin support does not resolve Front")
    display = stream[origin.Geometry.EndOffset:origin.DisplayEnd]
    return origin, {
        "owner_span": [origin.Offset, origin.EndOffset],
        "owner_sha256": digest(stream[origin.Offset:origin.EndOffset]),
        "tree_id": origin.FeatureId,
        "front_tree_id": origin.Support.FeatureId,
        "support_time": origin.Support.TimeValue,
        "support_time_span": [origin.Support.FeatureOffset + 4, 4],
        "profile_state_span": [origin.StateOffset, 4],
        "profile_state": origin.StateValue,
        "profile_state_meaning": "unclassified",
        "origin_display_span": [origin.Geometry.EndOffset, origin.DisplayEnd],
        "origin_display_sha256": digest(display),
    }


def typed_profile(cursor, model, generation, stream, origin):
    from copy import deepcopy

    start = cursor.Offset
    fields, sketch_offset, object_index = ReadAuthoredOpen(deepcopy(cursor), generation, origin.SketchIndex)
    profile = ReadProfileBody(cursor, generation)
    require(
        (fields.Name, fields.TreeId, sketch_offset, object_index)
        == (profile.NameValue, profile.FeatureId, profile.SketchOffset, profile.SketchIndex)
        and fields.Name == "RectangleSketch", "the authored sketch opening selects a different owner",
    )
    dimensions = [
        {"name": dim["name"], "metres": dim["metres"], "span": [span.ScalarOffset, 8]}
        for dim, span in zip(profile.Geometry["length_dimensions"], profile.Members.Distances, strict=True)
    ]
    require(len([dim for dim in dimensions if dim["name"] == "width_mm"]) == 1, "unique typed width absent")
    result = {
        "name": fields.Name,
        "tree_id": fields.TreeId,
        "opening_flags": fields.Flags,
        "opening_span": [start, profile.Members.Points[0].Offset],
        "opening_sha256": digest(stream[start:profile.Members.Points[0].Offset]),
        "dimensions": dimensions,
    }
    tail_start = cursor.Offset
    try:
        edges = tuple(line["native_id"] for line in profile.Geometry["lines"] if line["native_id"] >= 0)
        has_atom = model["atom_count"] == 1
        ReadChainState(cursor, has_atom, edges)
        support = ReadProfileRef(cursor, generation)
        trim = ReadRectTrim(
            cursor, {"profile_object": profile.ObjectIndex, "native_feature_id": profile.FeatureId},
            edges, int(has_atom),
        )
        ReadRectEnd(cursor, has_atom)
        result["trailer"] = {
            "span": [tail_start, cursor.Offset],
            "sha256": digest(stream[tail_start:cursor.Offset]),
            "support_tree_id": support.FeatureId,
            "state_word": trim["state_word"],
        }
    except ArchiveError as error:
        result["trailer_refusal"] = str(error)
    return result


def inspect(data):
    result = {"sha256": digest(data), "status": "unclassified"}
    try:
        archive = SldprtArchive.from_bytes(data)
        streams = archive.streams
        result["archive"] = {
            "container_version": archive.format_version,
            "model_generation": ContainerMo(streams),
            "streams": {name: {"size": len(value), "sha256": digest(value)}
                        for name, value in sorted(streams.items())},
        }
        configurations, _ = ParseKeywords(archive.require(KEYWORDS_STREAM))
        lanes = [name for name in streams if re.fullmatch(r"Contents/Config-\d+-ResolvedFeatures", name)]
        require([(row.configuration_id, row.name) for row in configurations] == [(0, "Default")]
                and lanes == ["Contents/Config-0-ResolvedFeatures"], "archive does not identify a sole Default lane")
        result["archive"]["active_configuration_directory"] = "Contents/Config-0"
        generation = result["archive"]["model_generation"]
        cursor, model, stream = open_config(archive, generation)
        origin, typed = typed_origin(cursor, generation, stream)
        result["origin"] = typed
        result["authored_sketch"] = typed_profile(cursor, model, generation, stream, origin)
        result["status"] = "typed_spans_observed"
        return result, streams
    except (SldprtFormatError, ValueError, KeyError) as error:
        if "origin" in result:
            result["status"] = "typed_origin_only"
        result["typed_refusal"] = str(error)
        return result, locals().get("streams", {})


def changed_spans(before, after):
    if before == after:
        return []
    if len(before) != len(after):
        prefix = next((i for i, (a, b) in enumerate(zip(before, after)) if a != b), min(len(before), len(after)))
        suffix = 0
        while suffix < min(len(before), len(after)) - prefix and before[-1-suffix] == after[-1-suffix]:
            suffix += 1
        return [{"before": [prefix, len(before) - suffix], "after": [prefix, len(after) - suffix]}]
    ranges = []
    start = None
    for index, (first, second) in enumerate(zip(before, after, strict=True)):
        if first != second and start is None:
            start = index
        elif first == second and start is not None:
            ranges.append([start, index])
            start = None
    if start is not None:
        ranges.append([start, len(before)])
    return [{"before": span, "after": span} for span in ranges]


def compare_streams(before, after):
    return {name: changed_spans(before.get(name, b""), after.get(name, b""))
            for name in sorted(before.keys() | after.keys())
            if name not in before or name not in after or before[name] != after[name]}


def checked_stock(request, source):
    observed, streams = inspect(source)
    expected = request["stock_offline_observation"]
    origin = observed.get("origin", {})
    require(observed["status"] == "typed_spans_observed"
            and origin.get("owner_span") == expected["origin_owner_half_open"]
            and origin.get("profile_state_span") == expected["profile_state_span"]
            and origin.get("tree_id") == expected["origin_tree_id"]
            and origin.get("front_tree_id") == expected["front_tree_id"]
            and origin.get("support_time") == expected["support_time"]
            and origin.get("profile_state") == expected["profile_state_by_save"]["baseline-a"],
            f"stock typed Origin does not match the frozen request: {observed}")
    return observed, streams


def check_native_phase(raw, alias, expected_input, launch_hash):
    read_only = alias.startswith(("stock", "reopen-"))
    stages = ["open"] if read_only else ["open", "observed", *(["restored"] if alias in EDITS else [])]
    require(raw["phase"] == alias and raw["input_sha256"] == raw["output_sha256"] == expected_input
            and raw["launch_sha256"] == launch_hash and raw["read_only"] is read_only
            and raw["open"] == {"returned": True, "errors": 0, "warnings": 0}
            and [row["stage"] for row in raw["observations"]] == stages,
            f"{alias}: process did not report the expected input, mode, and stages")
    require(raw["rebuilds"] == [
        {"stage": stage, "action": "IModelDoc2.ForceRebuild3(false)", "returned": True}
        for stage in REBUILDS.get(alias, [])
    ],
            f"{alias}: unexpected explicit rebuilds")
    expected_saves = [] if read_only else [
        "Observed/" + PART_FILE, *(["Restored/" + PART_FILE] if alias in EDITS else []),
    ]
    require([save["file"] for save in raw["outputs"]] == expected_saves
            and all(save["action"] == "IModelDocExtension.SaveAs(Silent|Copy)"
                    and save["returned"] is True and save["errors"] == save["warnings"] == 0
                    for save in raw["outputs"]),
            f"{alias}: unexpected native save outputs")


def visibility_controls(phases, outputs):
    def states(alias):
        return [row["state"] for row in phases[alias]["native_readback"]["observations"]]

    results = {}
    for phase, field, alternate, kind in (
        ("originvisibility", "origin_toggle", "sketch_visibility", bool),
        ("sketchvisibility", "sketch_visibility", "origin_toggle", int),
    ):
        base, changed, restored = states(phase)
        changed_open, = states("reopen-" + phase)
        restored_open, = states("reopen-" + phase + "-restored")
        actions = phases[phase]["native_readback"]["actions"]
        action_ok = len(actions) == 2 and all(
            row.get("returned") is True if phase == "originvisibility"
            else row.get("attempted") and isinstance(row.get("selected"), dict) for row in actions
        )
        non_target = [row[alternate] for row in (base, changed, restored, changed_open, restored_open)]
        observed_values = [row[field] for row in (base, changed, restored, changed_open, restored_open)]
        baseline_ok = all(type(value) is kind and (kind is bool or value in (1, 2)) for value in observed_values)
        geometry_rows = [row["geometry"] for row in (base, changed, restored, changed_open, restored_open)]
        native_owner_rows = [
            [(row[field]["id"], row[field]["name"], row[field]["type"]) for field in ("origin", "sketch")]
            for row in (base, changed, restored, changed_open, restored_open)
        ]
        persistence = (
            action_ok and baseline_ok and changed[field] != base[field]
            and restored[field] == restored_open[field] == base[field]
            and changed_open[field] == changed[field]
            and all(value == non_target[0] for value in non_target)
            and (type(non_target[0]) is int if phase == "originvisibility" else type(non_target[0]) is bool)
            and all(row == native_owner_rows[0] for row in native_owner_rows)
            and all(same_geometry(row, geometry_rows[0]) for row in geometry_rows)
        )
        contrast_ids = set(outputs) - {phase}
        words = {alias: outputs[alias].get("origin", {}).get("profile_state") for alias in outputs}
        origin_matches = persistence and all(
            evidence["status"] == "typed_spans_observed" and "trailer" in evidence["authored_sketch"]
            for evidence in outputs.values()
        ) and (
            words[phase + "-restored"] == outputs["stock"].get("origin", {}).get("profile_state")
            and all(words[phase] != words[alias] for alias in contrast_ids)
        )
        results[phase] = {
            "native_action": ("changed_and_restored_on_fresh_reopen" if persistence else "unsupported_or_nonpersistent"),
            "persisted_field_correlation": "distinct_and_restored" if origin_matches else "unresolved",
            "native_values_open_changed_restored_fresh_changed_fresh_restored": observed_values,
            "profile_state_values": words,
            "runtime_member_meaning": "unclassified_pending_independent_REA_trace",
        }
    return results


def same_geometry(left, right):
    if type(left) in (float, int) and type(right) in (float, int):
        return abs(left - right) <= 1e-13
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_geometry(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(same_geometry(a, b) for a, b in zip(left, right, strict=True))
    return left == right


def collect(args, request, request_bytes, source_data, stock_observed, stock_streams):
    import RunSolidWorksBossWitness as protocol

    pins = protocol.SourcePins(args.collector_revision, EXTRA_SOURCES)
    executable = protocol.registered_executable()
    require(executable is not None, "SOLIDWORKS registered executable is unavailable")
    executable = Path(executable)
    install = protocol.InstallPins(executable)
    require(install[executable.name] == INSTALLED_EXE_HASH, "installed executable differs from the measured build pin")
    output_parent = protocol.directory(args.output.parent)
    output = output_parent / args.output.name
    require(output != ROOT and ROOT not in output.parents, "choose private output outside the checkout")
    with protocol.OracleLease():
        protocol.CheckStopped()
        output.mkdir(mode=0o700, exist_ok=False)
        try:
            protocol.write_new(output / "Request.json", request_bytes)
            protocol.write_new(output / PART_FILE, source_data)
            plan = {
                "format": "kit.solidworks.origin-profile-state-plan.v1",
                "request_sha256": REQUEST_HASH,
                "build": request["native_build"]["executable"],
                "image_sha256": INSTALLED_EXE_HASH,
                "stock": request["stock"],
                "collector_revision": args.collector_revision,
                "collector_sources": pins,
                "installation": install,
            }
            protocol.write_record(output / "Plan.json", plan)
            plan_hash = protocol.sha256(protocol.file_bytes(output / "Plan.json"))
            stock_file = output / PART_FILE
            stock_hash = request["stock"]["sha256"]
            phases, artifacts, process_ids = {}, {"stock": stock_observed}, set()
            artifact_receipts = {}

            def phase(alias, source, expected):
                phase_directory = output / alias
                phase_directory.mkdir(mode=0o700, exist_ok=False)
                if alias in PHASES:
                    (phase_directory / "Observed").mkdir(mode=0o700)
                if alias in EDITS:
                    (phase_directory / "Restored").mkdir(mode=0o700)
                phase_input = phase_directory / PART_FILE
                protocol.CopyEvidence(source, phase_input, expected)
                command = protocol.PhaseCommand(executable)
                command[command.index("-File") + 1] = str(ROOT / LAUNCHER)
                command.remove("-CompileOnly")
                command += [
                    "-PhaseName", alias, "-WitnessDirectory", str(output),
                    "-PlanSha256", plan_hash, "-InputSha256", expected,
                ]
                raw, peer, finished, launch_hash = protocol.LaunchPhase(
                    output, alias, plan_hash, expected, executable, args.timeout_seconds, Command=command,
                )
                check_native_phase(raw, alias, expected, launch_hash)
                require(digest(protocol.file_bytes(phase_input, protocol.MAX_BYTES)) == expected,
                        f"{alias}: readback input changed")
                identity = peer["pid"], peer["created"]
                require(identity not in process_ids, f"{alias}: process identity was reused")
                process_ids.add(identity)
                phases[alias] = {
                    "native": {**peer, "exited": finished},
                    "launch_sha256": launch_hash,
                    "raw_sha256": digest((phase_directory / "Raw.json").read_bytes()),
                    "native_readback": raw,
                }
                protocol.write_record(phase_directory / "Receipt.json", phases[alias])
                for saved in raw["outputs"]:
                    path = phase_directory / saved["file"]
                    data = protocol.file_bytes(path, protocol.MAX_BYTES)
                    require(digest(data) == saved["sha256"], f"{alias}: post-close output changed")
                    label = alias + ("-restored" if saved["file"].startswith("Restored/") else "")
                    evidence, streams = inspect(data)
                    evidence["relative_path"] = path.relative_to(output).as_posix()
                    artifacts[label] = evidence
                    sidecar = path.with_name("TypedEvidence.json")
                    protocol.write_record(sidecar, {
                        **evidence, "changes_from_stock": compare_streams(stock_streams, streams),
                    })
                    artifact_receipts[label] = {
                        "path": sidecar.relative_to(output).as_posix(),
                        "sha256": digest(protocol.file_bytes(sidecar)),
                    }
                return raw

            phase("stockbefore", stock_file, stock_hash)
            for alias in PHASES:
                phase(alias, stock_file, stock_hash)
            for alias, artifact in list(artifacts.items())[1:]:
                phase("reopen-" + alias, output / artifact["relative_path"], artifact["sha256"])
            phase("stockafter", stock_file, stock_hash)
            require(digest(protocol.file_bytes(stock_file, protocol.MAX_BYTES)) == stock_hash
                    and protocol.SourcePins(args.collector_revision, EXTRA_SOURCES) == pins
                    and protocol.InstallPins(executable) == install, "collection pins changed during observation")
            result = {
                "status": "observations_collected_runtime_meaning_unclassified",
                "request_sha256": REQUEST_HASH,
                "plan_sha256": plan_hash,
                "phase_receipts": {
                    alias: {
                        "path": f"{alias}/Receipt.json",
                        "sha256": digest(protocol.file_bytes(output / alias / "Receipt.json")),
                        "native": reading["native"],
                    }
                    for alias, reading in phases.items()
                },
                "stock_typed_evidence": stock_observed,
                "artifacts": artifact_receipts,
                "visibility_contrasts": visibility_controls(phases, artifacts),
                "remaining": "Independently trace the serialized word to its runtime receiver member and uses.",
            }
            protocol.write_record(output / "OriginStateEvidence.json", result)
            return result
        except Exception as error:
            protocol.write_record(output / "Failure.json", {"error": type(error).__name__, "reason": str(error)[:4096]})
            raise


def main():
    parser = argparse.ArgumentParser(description="Collect frozen SOLIDWORKS Origin profile state observations")
    parser.add_argument("--verify-request", action="store_true", help="decode the exact stock with no native imports or activity")
    parser.add_argument("--collector-revision")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout-seconds", type=int, default=300)
    args = parser.parse_args()
    if args.verify_request and (args.collector_revision is not None or args.output is not None):
        parser.error("--verify-request takes no native collection arguments")
    if not args.verify_request and (
        os.name != "nt" or args.collector_revision is None or args.output is None
        or not 1 <= args.timeout_seconds <= 3600
    ):
        parser.error("native collection requires Windows, --collector-revision, --output and a bounded timeout")
    request, request_bytes, data = frozen_input()
    observed, streams = checked_stock(request, data)
    if args.verify_request:
        print(json.dumps({"request_sha256": REQUEST_HASH, "stock": observed}, indent=2, sort_keys=True))
    else:
        collect(args, request, request_bytes, data, observed, streams)


if __name__ == "__main__":
    main()

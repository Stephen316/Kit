"""Verify offline projection and unchanged publication for a native-authored Boss."""

import argparse
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from hashlib import sha256
from io import BytesIO
import json
from math import isclose
from pathlib import Path
import subprocess
from zipfile import ZipFile

from convert import open_document, write_document
from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Container.Archive import ContainerMo
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.Lines.ReadLineLoop import ReadLineLoop
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName


MANIFEST_SHA = "d0070bb0cdc36d0887946714a628c8f6c57c977ead99b1120c2c7ba53cd7c7e3"
BUNDLE_SHA = "11afe4d18ee2dbc901e3619b69faa0e5dfd47ca2281c367cb25bc33c592aa13c"
BUILD = "34.4.1.1011"
FORMAT = "solidworks.sldprt"
CASE = {
    "disclosed": ("Discovery01/Author/NoOpBefore/Prism.SLDPRT", "Discovery01/NoOpBefore/Record.json"),
    "warmed": ("Discovery02/Author/NoOpBefore/Prism.SLDPRT", "Discovery02/NoOpBefore/Record.json"),
    "held-out": ("BodyHeldout/Author/HeldOut/Prism.SLDPRT", "BodyHeldout/Author/Record.json"),
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def pinned_member(path, manifest, label):
    expected = manifest["members"][label]
    with ZipFile(path) as archive:
        (member,) = [info for info in archive.infolist() if info.filename == label]
        require(member.file_size == expected["bytes"], f"extent differs for {label}")
        data = archive.read(member)
    require(len(data) == expected["bytes"] and digest(data) == expected["sha256"],
            f"digest differs for {label}")
    return data


def source_input(args):
    manifest_raw = args.manifest.read_bytes()
    require(digest(manifest_raw) == MANIFEST_SHA and digest(args.bundle.read_bytes()) == BUNDLE_SHA,
            "replay manifest or bundle pin differs")
    manifest = json.loads(manifest_raw)
    require(manifest["bundle"]["sha256"] == BUNDLE_SHA, "bundle custody differs")
    source_name, receipt_name = CASE[args.case]
    raw = pinned_member(args.bundle, manifest, source_name)
    receipt_raw = pinned_member(args.bundle, manifest, receipt_name)
    receipt = json.loads(receipt_raw)
    require(receipt["passed"] and receipt["oracle_identity"]["build"] == BUILD,
            "native input receipt is not a successful exact-build observation")
    return raw, receipt, {"source": source_name, "source_sha256": digest(raw),
                          "receipt": receipt_name, "receipt_sha256": digest(receipt_raw)}


def public_state(raw):
    states = {}
    for label, brep in (("full", True), ("design", False)):
        document = open_document(raw, source_format=FORMAT, strict=True, include_brep=brep)
        document.assert_valid()
        projected = type(document).from_json(document.to_json())
        require(projected == document, f"{label} public JSON round trip differs")
        # Compare using a common input label. Source archive identity and retained bytes
        # are reported separately and remain visible in the unmodified public document.
        state = json.loads(document.to_json())
        source = state["source"]
        source.pop("sha256")
        source.pop("path")
        state["metadata"].pop("solidworks_source_bytes", None)
        states[label] = state
    return states


def graph_wire(value):
    if isinstance(value, ArchiveNode):
        require(value.IndexValue is not None, "archive reference has no allocation")
        return {"object": value.IndexValue}
    if isinstance(value, bytes):
        return {"bytes": len(value), "sha256": digest(value)}
    if isinstance(value, (tuple, list)):
        return [graph_wire(item) for item in value]
    if isinstance(value, Mapping):
        require(all(isinstance(key, str) for key in value), "unexpected native field key")
        return {key: graph_wire(item) for key, item in value.items()}
    if value is None or type(value) in (str, bool, int, float):
        return value
    if is_dataclass(value) and type(value).__module__.startswith("convert.adapters.solidworks."):
        return {"type": type(value).__name__, "fields":
                {field.name: graph_wire(getattr(value, field.name)) for field in fields(value)}}
    raise TypeError(f"unclassified typed value {type(value).__name__}")


def graph_state(graph):
    report = graph.ReportValue
    require(report["completed"] and not report["missing_schemas"] and not report["provisional_schemas"],
            "typed graph has unresolved schema ownership")
    byte_fields = report["native_byte_fields"]
    require(all(row["completed"] and row["declared_length"] == row["observed_length"]
                for row in byte_fields), "typed graph has an incomplete declared byte field")
    entries = {}
    for entry in graph.MapValue.EntriesValue:
        value = entry.EntryValue
        if isinstance(value, ArchiveNode):
            entry_type = value.ClassValue
            row = {"class": entry_type.NameValue, "schema": entry_type.SchemaValue,
                   "fields": graph_wire(value.FieldsValue)}
        else:
            row = {"class": value.NameValue, "schema": value.SchemaValue}
        entries[str(entry.IndexValue)] = row
    return {"counter": graph.MapValue.CounterValue, "entries": entries,
            "native_byte_fields": graph_wire(byte_fields)}


def model_state(raw):
    archive = SldprtArchive.from_bytes(raw)
    version = ContainerMo(archive.streams)
    require(archive.format_version == 4 and version == 19000, "outside the generation 19000 saved part scope")
    link = ReadNativeLink(archive, 0, ReadSource=True)
    features = IndexFeatures(link)
    (profile,) = [node for node in features.values() if node.ClassValue.NameValue == "moProfileFeature_c"]
    (boss,) = [node for node in features.values() if node.ClassValue.NameValue == "moExtrusion_c"]
    operation = ReadExtrude(link, boss, features)
    require(operation.ParentsValue == (profile,), "Boss does not depend on its sole authored profile")
    frame = ReadPrismFrame(profile, link.ConfigValue.RootValue, features)
    require((frame.z_axis.x, frame.z_axis.y, frame.z_axis.z) == (0, 0, 1),
            "source did not select its actual Front Plane")
    loop = ReadLineLoop(profile.FieldsValue["pd_f80"], link)
    segments = [[list(loop.PointsValue[slot].PositionValue) for slot in (segment.StartValue, segment.EndValue)]
                for segment in loop.LinesValue]
    body = link.ConfigValue.RootValue.FieldsValue["fd88"]["atoms"][0]["o"]
    require(boss.FieldsValue["f528"]["items"][0]["o"] is body
            and body.FieldsValue["f130"] == body.FieldsValue["f12c"] == NativeNodeId(boss),
            "Boss does not produce its exact configured atom")
    fields = {
        "profile": [NativeNodeId(profile), ReadNativeName(profile)],
        "boss": [NativeNodeId(boss), ReadNativeName(boss)],
        "segments_mm": segments,
        "closed_traversal": list(loop.OrderValue),
        "depth_m": operation.DepthValue.DepthValue.native_value,
        "depth_name": operation.DepthValue.DepthValue.name,
        "depth_owner": dict(operation.DepthValue.DepthValue.TypedOwner),
        "configured_atom": body.FieldsValue["f140"],
    }
    return {
        "typed": {
            "manager": graph_state(ReadCmgrMut(archive.require("Contents/CMgr"), version)),
            "configuration": graph_state(link.ConfigValue),
            "resolved": {"roots": graph_wire(link.ResolvedValue.RootsValue),
                         "extras": graph_wire(link.ResolvedValue.ExtraFields),
                         **graph_state(link.ResolvedValue)},
        },
        "public": public_state(raw),
        "streams": {name: {"bytes": len(clear), "sha256": digest(clear)}
                    for name, clear in archive.streams.items()},
        "authored": fields,
    }


def compare_native(observed, assumed):
    require(observed["bodies"] == 1 and observed["sketch_relations"] == 0
            and observed["document_properties"] == {} and observed["dimension_driving"],
            "outside the frozen no-extra native intent")
    require(isclose(observed["depth_m"], assumed["depth_m"], abs_tol=1e-12),
            "owned depth differs from the native observation")
    expected = [[[axis * 1000 for axis in endpoint[:2]] for endpoint in segment["points"]]
                for segment in observed["sketch_segments"] if segment["kind"] == 0]
    actual = assumed["segments_mm"]
    require(len(expected) == len(observed["sketch_segments"]) == len(actual)
            and all(isclose(left, right, rel_tol=0, abs_tol=1e-8)
                    for truth, decoded in zip(expected, actual, strict=True)
                    for end_truth, end_decoded in zip(truth, decoded, strict=True)
                    for left, right in zip(end_truth, end_decoded, strict=True)),
            "the directed archived profile differs from independent native geometry")


def native_observation(receipt, raw):
    if "rebuilt" in receipt:
        require(receipt["open_errors"] == receipt["open_warnings"] == 0,
                "reopen did not produce a clean independent observation")
        return receipt["rebuilt"]
    samples = receipt["samples"]
    if isinstance(samples, Mapping):
        samples = samples.values()
    (sample,) = (row for row in samples if row["sha256"] == digest(raw))
    require(sample["save_status"] == {"saved": True, "errors": 0, "warnings": 0},
            "sealed authoring receipt does not describe a clean source save")
    return sample["api_observation"]


def refuse_unmeasured(raw):
    document = open_document(raw, source_format=FORMAT, strict=True)
    target = BytesIO(b"existing destination")
    target.seek(4)
    try:
        write_document(
            document, target, destination_format=FORMAT, allow_carrier=False,
            values={"final_destination": r"C:\KitSavedBasicBoss\Prism.SLDPRT", "require_native_transfers": True},
        )
    except ValueError as error:
        require(target.getvalue() == b"existing destination" and target.tell() == 4,
                "unmeasured failure changed existing destination")
        return str(error)
    raise ValueError("unmeasured saved part reached publication")


def frozen_candidate(args, parser):
    import re

    if args.candidate is None:
        if args.case == "held-out":
            parser.error("held-out remains sealed until an emitter revision and candidate hash are frozen")
        return None
    if re.fullmatch(r"[a-f0-9]{40}", args.emitter or "") is None or re.fullmatch(r"[a-f0-9]{64}", args.candidate_sha or "") is None:
        parser.error("candidate evaluation requires full emitter commit and output hash")
    require(subprocess.check_output(["git", "cat-file", "-t", args.emitter], text=True).strip() == "commit",
            "emitter commit is unavailable")
    candidate = args.candidate.read_bytes()
    require(digest(candidate) == args.candidate_sha, "frozen emitter candidate hash differs")
    return candidate


def changed_keys(source, candidate):
    return sorted(key for key in source.keys() | candidate.keys()
                  if source.get(key) != candidate.get(key))


def candidate_comparison(source, candidate):
    equality = {name: source[name] == candidate[name]
                for name in ("typed", "public", "authored", "streams")}
    changes = {name: changed_keys(source[name], candidate[name])
               for name in ("authored", "streams")}
    changes["public"] = {mode: changed_keys(source["public"][mode], candidate["public"][mode])
                         for mode in source["public"]}
    changes["typed"] = {graph: changed_keys(source["typed"][graph]["entries"],
                                             candidate["typed"][graph]["entries"])
                        for graph in source["typed"]}
    return equality, changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--case", choices=CASE, required=True)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--candidate-sha")
    parser.add_argument("--emitter")
    args = parser.parse_args()
    candidate = frozen_candidate(args, parser)
    raw, receipt, custody = source_input(args)
    source = model_state(raw)
    observed = native_observation(receipt, raw)
    compare_native(observed, source["authored"])
    report = {"case": args.case, "custody": custody,
              "state_sha256": digest(canonical(source)), "authored": source["authored"],
              "streams": source["streams"], "coverage": "typed linked model and both public projections",
              "unmeasured_refusal": refuse_unmeasured(raw),
              "reported_native_source_metrics": {
                  name: observed[name] for name in
                  ("bodies", "faces", "edges", "vertices", "volume_m3", "area_m2", "centre_of_mass_m")
              },
              "native_candidate_acceptance": False}
    qualified = False
    if candidate is not None:
        result = model_state(candidate)
        compare_native(observed, result["authored"])
        equality, changes = candidate_comparison(source, result)
        report["candidate"] = {"sha256": args.candidate_sha, "emitter": args.emitter,
                               "state_sha256": digest(canonical(result)), "equal_sections": equality,
                               "changed_fields_by_owner": changes}
        qualified = all(equality.values())
    report["complete_offline_comparison"] = qualified
    print(json.dumps(report, indent=2, sort_keys=True))
    if candidate is not None and not qualified:
        raise SystemExit(4)


if __name__ == "__main__":
    main()

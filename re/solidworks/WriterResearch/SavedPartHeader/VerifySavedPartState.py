"""Verify the assembled saved header, configuration, definition and history stream graph."""

from argparse import ArgumentParser
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "SavedLineBoss"), str(HERE.parents[3] / "src")]

from SavedPartHeader import CONFIG_HEADER, HEADER_ROOT, capture_header_input, generate_saved_headers
from SavedPartMetadata import capture_saved_metadata
from SavedPartSidecars import KObjectDb, LiveRecords
from SavedPartState import capture_saved_part_state, emit_saved_part_members
from convert.adapters.solidworks.Archive.Bodies.BodyUnsupported import BodyUnsupported
from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
from convert.adapters.solidworks.Container.Archive import ArchiveError
from convert.adapters.solidworks.Archive.Header.HeaderBoundsField import KHeaderBox
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Header.WriteHeaderGraph import WriteHeadGraph
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

EXPECTED_MANIFEST = "d0070bb0cdc36d0887946714a628c8f6c57c977ead99b1120c2c7ba53cd7c7e3"
MANIFEST = HERE.parents[1] / "measurements/2026/VendorBossCorpus/ReplayInputs.json"
PREFIX = "Discovery"
ROLES = ("NoOpBefore", "NoOpAfter", "DepthContrast", "ProfileContrast")


def digest(value):
    return sha256(value).hexdigest()


def open_pinned(path, pin):
    source = path.read_bytes()
    if digest(source) != pin["sha256"] or len(source) != pin["bytes"]:
        raise ValueError("disclosed archive does not match its locked corpus entry")
    archive = SldprtArchive.FromBytes(source)
    link = ReadNativeLink(archive, 0, ReadSource=True)
    return archive, link


def inspect(path, pin):
    archive, link = open_pinned(path, pin)
    try:
        state = capture_saved_part_state(archive, link)
    except BodyUnsupported as exc:
        if str(exc) != "SOLIDWORKS part Definition has an alternate renderer profile":
            raise
        headers = generate_saved_headers(capture_header_input(archive, link))
        return {"source_sha256": pin["sha256"], "refused": str(exc),
                "streams": {name: check_header(archive.require(name), value) for name, value in (
                    (HEADER_ROOT, headers.top), (CONFIG_HEADER, headers.configuration))}}
    generated = emit_saved_part_members(state)
    check_bounds_refusal(state.headers)
    result = {}
    for member, payload in generated.streams.items():
        saved = archive.require(member)
        if member in {CONFIG_HEADER, HEADER_ROOT}:
            result[member] = check_header(saved, payload)
        elif member == KObjectDb and LiveRecords(saved) == LiveRecords(payload):
            result[member] = {"sha256": digest(payload), "bytes": len(payload),
                              "identical": saved == payload, "all_live_records_preserved": True}
        elif saved != payload:
            raise ValueError(f"{member} changed under typed same-source reassembly")
        else:
            result[member] = {"sha256": digest(payload), "bytes": len(payload), "identical": True}
    config = ReadConfigMut(generated.streams["Contents/Config-0"], 19000,
                           ReadHeaderGraph(generated.streams[CONFIG_HEADER], 19000))
    if (generated.configuration.MapValue.CounterValue != config.MapValue.CounterValue
            or config.MapValue.CounterValue != link.ConfigValue.MapValue.CounterValue):
        raise ValueError("saved part configuration changed its inherited allocation boundary")
    return {"source_sha256": pin["sha256"], "streams": result, "resolved_seed": config.MapValue.CounterValue,
            "unemitted_members": sorted(set(archive.streams) - set(generated.streams))}


def check_header(saved, payload):
    source = ReadHeaderGraph(saved, 19000)
    candidate = ReadHeaderGraph(payload, 19000)
    source_box = source.FieldsValue["bbox"]
    candidate_box = candidate.FieldsValue["bbox"]
    candidate.FieldsValue["bbox"] = source_box
    if WriteHeadGraph(candidate, 19000) != saved:
        raise ValueError("saved header differs outside its independently recalculated frame")
    differences = sum(old != new for old, new in zip(KHeaderBox.pack(*source_box),
                                                     KHeaderBox.pack(*candidate_box), strict=True))
    return {"sha256": digest(payload), "bytes": len(payload), "identical": saved == payload,
            "recalculated_frame_bytes_changed": differences,
            "max_frame_delta_m": max(abs(old - new) for old, new in zip(source_box, candidate_box, strict=True))}


def check_bounds_refusal(headers):
    original = headers.bounds
    incorrect = replace(original, Maximum=(original.Maximum[0] + 0.001, *original.Maximum[1:]))
    try:
        generate_saved_headers(replace(headers, bounds=incorrect))
    except ValueError as exc:
        if str(exc) != "saved header extent disagrees with the linked line Boss":
            raise
    else:
        raise ValueError("a foreign header extent was allowed to reach the output")


def property_refusal(path, pin):
    archive, link = open_pinned(path, pin)
    try:
        capture_saved_metadata(archive, link.ConfigValue.HeaderValue)
    except (ArchiveError, ValueError) as exc:
        if "part property" not in str(exc):
            raise
        return str(exc)
    raise ValueError("the independently authored custom property was allowed")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--discovery-one", type=Path, required=True)
    parser.add_argument("--discovery-two", type=Path, required=True)
    args = parser.parse_args()
    manifest = MANIFEST.read_bytes()
    if digest(manifest) != EXPECTED_MANIFEST:
        raise ValueError("the replay input manifest disagrees with the disclosed frozen revision")
    pins = json.loads(manifest)["members"]
    cases = {}
    for index, base in enumerate((args.discovery_one, args.discovery_two), 1):
        for role in ROLES:
            name = f"{PREFIX}{index:02d}/Author/{role}/Prism.SLDPRT"
            cases[name] = inspect(base / "Author" / role / "Prism.SLDPRT", pins[name])
    for name, result in cases.items():
        expected = 31 if "NoOp" in name else 2
        if len(result["streams"]) != expected or ("refused" in result) != (expected == 2):
            raise ValueError("the scoped saved part discovery result changed")
    custom_name = "Discovery01/Author/CustomText/Prism.SLDPRT"
    custom = property_refusal(args.discovery_one / "Author/CustomText/Prism.SLDPRT", pins[custom_name])
    print(json.dumps({"manifest_sha256": EXPECTED_MANIFEST, "cases": cases, "authored_property_refusal": custom},
                     sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()

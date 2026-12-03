"""Run typed archive and captured-geometry comparisons for symmetric literals."""

import argparse
from dataclasses import asdict, replace
import json
from math import isclose
from pathlib import Path
import platform
import sys
import traceback

from convert import open_document
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from DirectOwnedLadder import aliased_binding
from RunLadder import audit_reads, digest, git, json_bytes, required_refusal
from Symmetric import Request, generate, verify


def changed_measurement(payload):
    model = ReadDocument(payload)
    context = SelectExtrusion(BuildGraph(model))
    target = context.Extrude
    changes = 0

    def change(field):
        nonlocal changes
        if field.FieldName != "symmetricMeasurementType":
            return field
        changes += 1
        return replace(field, Value=3 - field.Value)

    def revise(record):
        return replace(record, Groups=tuple(
            replace(group, Fields=tuple(change(field) for field in group.Fields))
            for group in record.Groups
        ))

    segments = tuple(
        replace(segment, Records=tuple(
            revise(record) if record.ObjectId == target.ObjectId else record
            for record in segment.Records
        )) if segment.Metadata.Header.SegmentId == target.SegmentId else segment
        for segment in model.Segments
    )
    if changes != 1:
        raise ValueError("Counterexample must invert exactly one measurement convention")
    return EmitParsed(replace(model, Segments=segments))


def compare_control(checkout, request, document, contrast):
    manifest = json.loads((checkout / "re/Fusion/Reconstruction/CircularSpans/Manifest.json").read_bytes())
    (source,) = (
        row for row in manifest["samples"]
        if (row["group"], row["name"]) == contrast
    )
    if source["side_mode"] != request.mode or digest((checkout / source["file"]).read_bytes()) != source["sha256"]:
        raise ValueError("Source control mode or exact bytes disagree")
    (measured,) = source["observed"]["bodies"]
    (body,) = document.bodies
    top = body.topology
    measured_distance = [p for p in source["observed"]["parameters"] if p["role"] == "AlongDistance"]
    if (
        len(measured_distance) != 1 or measured["solid"] is not True
        or (top.face_count, top.edge_count, top.vertex_count) != (measured["faces"], measured["edges"], measured["vertices"])
        or not isclose(measured_distance[0]["value"] * 10, request.distance_mm, abs_tol=1e-10)
    ):
        raise ValueError("Source control driver or physical topology disagrees")
    bounds = top.bounding_box
    actual = (top.volume / 1000, top.surface_area / 100, *(
        axis / 10 for point in (bounds.minimum, bounds.maximum) for axis in (point.x, point.y, point.z)
    ))
    wanted = (measured["volume_cm3"], measured["area_cm2"], *measured["min_cm"], *measured["max_cm"])
    if any(not isclose(a, b, rel_tol=1e-10, abs_tol=1e-10) for a, b in zip(actual, wanted, strict=True)):
        raise ValueError("Generated geometry differs from independent source capture")
    return {"path": source["file"], "sha256": source["sha256"], "build": manifest["application_version"]}


def measure_case(checkout, directory, request, contrast, audit):
    audit[0] = True
    try:
        candidate = generate(request)
    finally:
        audit[0] = False
    result = verify(candidate, request)
    document = open_document(candidate)
    cases = {
        "InvertedMeasurement.f3d": (changed_measurement(candidate), "saved geometry or parameter values disagree"),
        "AliasedBinding.f3d": (aliased_binding(candidate), "binding is not reciprocal"),
    }
    refusals = {
        name: required_refusal(lambda: open_document(archive), reason)
        for name, (archive, reason) in cases.items()
    }
    artifacts = {
        "Request.json": json_bytes(asdict(request)),
        "Candidate.f3d": candidate,
        "NeutralDocument.json": (document.to_json() + "\n").encode(),
        **{name: archive for name, (archive, _) in cases.items()},
    }
    if contrast:
        result["independent_source_geometry"] = compare_control(checkout, request, document, contrast)
    for name, payload in artifacts.items():
        (directory / name).write_bytes(payload)
    return {
        **result,
        "candidate_sha256": digest(candidate),
        "bytes": len(candidate),
        "refusals": refusals,
        "artifacts": {name: digest(payload) for name, payload in artifacts.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk_checkout", type=Path)
    parser.add_argument("unused_output", type=Path)
    args = parser.parse_args()
    checkout = args.sdk_checkout.resolve()
    out = args.unused_output.resolve()
    if git(checkout, "status", "--porcelain", "--", "src/convert", "src/interchange"):
        raise ValueError("Pristine SDK checkout is required")
    out.mkdir(parents=True)
    audit, resources = audit_reads(checkout)
    sources = (
        "Symmetric.py", "SymmetricLadder.py", "DirectOwned.py", "DirectOwnedLadder.py",
        "Generate.py", "Snapshot.py", "Verify.py", "RunLadder.py",
    )
    report = {
        "sdk_revision": git(checkout, "rev-parse", "HEAD"),
        "generator": {
            name: digest(Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n"))
            for name in sources
        },
        "python": platform.python_version(),
        "python_executable_sha256": digest(Path(sys.executable).read_bytes()),
        "native_application_ran": False,
        "vendor_loadable": False,
        "application_usable": False,
        "rows": [],
    }
    cases = (
        ("FullControl", (20, 15, 10, 20, "symmetric_full"), ("Original", "DiscSymmetric")),
        ("FullHoldoutControl", (13, -7, 7, 31, "symmetric_full"), ("HeldOut", "DiscSymmetric")),
        ("PerSideControl", (20, 15, 10, 20, "symmetric_half"), ("Half", "DiscHalf")),
        ("FullFractional", (-19.875, 13.625, 7.375, 7.125, "symmetric_full"), None),
        ("PerSideFractional", (23.125, -17.375, 2.875, 29.375, "symmetric_half"), None),
    )
    for name, values, contrast in cases:
        row = {"case": name, "input": values}
        directory = out / name
        directory.mkdir()
        try:
            row.update(measure_case(checkout, directory, Request(name, *values), contrast, audit))
            row["status"] = "passed"
        except Exception:
            row["status"] = "failed"
            (directory / "Failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
        report["rows"].append(row)
        print(name, row["status"], flush=True)
        (out / "Receipt.json").write_bytes(json_bytes(report))
    good = Request("Invalid-input control", 0, 0, 2, 4, "symmetric_full")
    report["input_refusals"] = {
        name: required_refusal(lambda: replace(good, **change), reason)
        for name, change, reason in (
            ("negative_distance", {"distance_mm": -2}, "positive representable"),
            ("nonfinite_center", {"x_mm": float("inf")}, "finite millimeter"),
            ("zero_radius", {"radius_mm": 0}, "positive representable"),
            ("unsupported_mode", {"mode": "one_sided"}, "supported symmetric"),
        )
    }
    report["constructor_resources"] = {
        name: digest((checkout / name).read_bytes()) for name in sorted(resources)
    }
    (out / "Receipt.json").write_bytes(json_bytes(report))
    return int(any(row["status"] != "passed" for row in report["rows"]))


if __name__ == "__main__":
    raise SystemExit(main())

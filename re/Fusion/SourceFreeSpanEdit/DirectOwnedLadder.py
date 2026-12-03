"""Exercise the direct-owned circular span author at the persisted archive boundary."""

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
from DirectOwned import Request, generate, verify_direct_owned, verify_inventory
from Generate import generate as generate_extra_parameter_control
from RunLadder import audit_reads, digest, git, json_bytes, required_refusal


def aliased_binding(payload):
    model = ReadDocument(payload)
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    along = graph.Resolve(context.Along.Fields["parameter"])
    wrong_binding = context.Extrude.Fields["rTaperAngle"]
    changes = 0

    def change(field):
        nonlocal changes
        if field.FieldName != "dcParameter":
            return field
        changes += 1
        return replace(field, Value=wrong_binding)

    def revise(record):
        return replace(record, Groups=tuple(
            replace(group, Fields=tuple(change(field) for field in group.Fields))
            for group in record.Groups
        ))

    segments = tuple(
        replace(segment, Records=tuple(
            revise(record) if record.ObjectId == along.ObjectId else record
            for record in segment.Records
        )) if segment.Metadata.Header.SegmentId == along.SegmentId else segment
        for segment in model.Segments
    )
    if changes != 1:
        raise ValueError("Counterexample must change exactly one reciprocal reference")
    return EmitParsed(replace(model, Segments=segments))


def generate_case(request, destination, audit):
    audit[0] = True
    try:
        candidate = generate(request)
    finally:
        audit[0] = False
    report = verify_direct_owned(candidate, request)
    counterfeit = aliased_binding(candidate)
    decoded = open_document(candidate)
    artifacts = {
        "Request.json": json_bytes(asdict(request)),
        "Candidate.f3d": candidate,
        "NeutralDocument.json": (decoded.to_json() + "\n").encode(),
        "AliasedBinding.f3d": counterfeit,
    }
    reason = required_refusal(lambda: open_document(counterfeit), "binding is not reciprocal")
    for name, payload in artifacts.items():
        (destination / name).write_bytes(payload)
    return {
        **report,
        "candidate_sha256": digest(candidate),
        "bytes": len(candidate),
        "alias_refusal": reason,
        "artifacts": {name: digest(payload) for name, payload in artifacts.items()},
    }


def compare_native_control(checkout, row):
    manifest_path = checkout / "re/Fusion/Reconstruction/CircularSpans/Manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    (source,) = (
        item for item in manifest["samples"]
        if item["group"] == "Original" and item["name"] == "DiscTwoSided"
    )
    if digest((checkout / source["file"]).read_bytes()) != source["sha256"]:
        raise ValueError("Independent source control digest disagrees")
    (body,) = source["observed"]["bodies"]
    if body["solid"] is not True or (body["faces"], body["edges"], body["vertices"]) != (3, 2, 2):
        raise ValueError("Independent source control is outside the shape envelope")
    bounds = tuple(axis / 10 for point in row["bounds_mm"] for axis in point)
    actual = (row["volume_mm3"] / 1000, row["area_mm2"] / 100, *bounds)
    expected = (body["volume_cm3"], body["area_cm2"], *body["min_cm"], *body["max_cm"])
    if any(not isclose(a, b, rel_tol=1e-10, abs_tol=1e-10) for a, b in zip(actual, expected, strict=True)):
        raise ValueError("Generated analytic geometry differs from independent source capture")
    return {
        "source": source["file"],
        "sha256": source["sha256"],
        "build": manifest["application_version"],
        "volume_area_and_bounds_agree": True,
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
        "DirectOwned.py", "DirectOwnedLadder.py", "Generate.py",
        "Snapshot.py", "Verify.py", "RunLadder.py",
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
        ("OwnedNativeContrast", "source_contrast", (20, 15, 10, 20, 5)),
        ("OwnedCentered", "discovery", (0, 0, 7.25, 30, 11)),
        ("OwnedTranslated", "discovery", (11, -4, 5, 21, 13)),
        ("OwnedShortAlong", "held_out", (-8.375, 22.125, 3.625, 1.125, 38.875)),
        ("OwnedShortAgainst", "held_out", (12.875, -19.125, 8.625, 76.125, 1.375)),
        ("OwnedSmallProfile", "held_out", (27.25, 8.625, 0.875, 3.125, 6.375)),
    )
    for name, cohort, values in cases:
        row = {"case": name, "cohort": cohort, "inputs_mm": values}
        case = out / name
        case.mkdir()
        try:
            row.update(generate_case(Request(name, *values), case, audit))
            if cohort == "source_contrast":
                row["native_source_geometry"] = compare_native_control(checkout, row)
            row["status"] = "passed"
        except Exception:
            row["status"] = "failed"
            (case / "Failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
        report["rows"].append(row)
        print(name, row["status"], flush=True)
        (out / "Receipt.json").write_bytes(json_bytes(report))

    exemplar = Request("Legacy extra user parameter", 11, -4, 5, 21, 13)
    legacy = generate_extra_parameter_control(exemplar)
    (out / "ExtraUserParameterControl.f3d").write_bytes(legacy)
    report["extra_parameter_control"] = {
        "sha256": digest(legacy),
        "reason": required_refusal(
            lambda: verify_inventory(legacy, exemplar),
            "exactly four owned literals and no user parameters",
        ),
    }
    report["invalid_inputs"] = {
        field: required_refusal(lambda: replace(exemplar, **{field: value}), reason)
        for field, value, reason in (
            ("x_mm", float("inf"), "finite millimeter"),
            ("radius_mm", False, "finite millimeter"),
            ("along_mm", 0, "must be positive"),
            ("against_mm", 21, "unequal TwoSides"),
        )
    }
    report["constructor_resources"] = {
        name: digest((checkout / name).read_bytes()) for name in sorted(resources)
    }
    (out / "Receipt.json").write_bytes(json_bytes(report))
    return int(any(row["status"] != "passed" for row in report["rows"]))


if __name__ == "__main__":
    raise SystemExit(main())

"""Audit source-free reverse archives and reject broken coincident rim witnesses."""

import argparse
from dataclasses import asdict, replace
from pathlib import Path
import platform
import sys
import traceback
from types import SimpleNamespace

from convert import open_document
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.SketchAttrib import SketchAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from DirectOwnedLadder import aliased_binding
from Reverse import Request, generate, verify
from RunLadder import audit_reads, digest, git, json_bytes, required_refusal
from SymmetricLadder import compare_control


def wrong_coincident_curve(payload):
    model = ReadDocument(payload)
    (part,) = model.Snapshots
    state = part.Snapshot
    entities = state.Entities
    links = []
    for index, value in enumerate(entities):
        if not isinstance(value, SketchAttrib):
            continue
        owner = entities[value.Links.OwnerRef]
        if isinstance(owner, CoedgeNode) and owner.Partner != -1:
            links.append(index)
    if len(links) != 2:
        raise ValueError("Reverse snapshot must bind both uses of its zero rim")
    index = links[0]
    tag = entities[index]
    altered = replace(tag, SourceLink=replace(tag.SourceLink, PrimaryId=tag.SourceLink.PrimaryId + 1))
    changed = replace(state, Entities=(*entities[:index], altered, *entities[index + 1:]))
    return EmitParsed(replace(model, Snapshots=(replace(part, Snapshot=changed),)))


def measure(checkout, directory, request, contrast, audit):
    audit[0] = True
    try:
        candidate = generate(request)
    finally:
        audit[0] = False
    result = verify(candidate, request)
    doc = open_document(candidate)
    cases = {
        "WrongCoincidentCurve.f3d": (wrong_coincident_curve(candidate), "source link belongs to another curve"),
        "AliasedBinding.f3d": (aliased_binding(candidate), "binding is not reciprocal"),
    }
    refusals = {
        name: required_refusal(lambda: open_document(archive), reason)
        for name, (archive, reason) in cases.items()
    }
    files = {
        "Request.json": json_bytes(asdict(request)),
        "Candidate.f3d": candidate,
        "NeutralDocument.json": (doc.to_json() + "\n").encode(),
        **{name: archive for name, (archive, _) in cases.items()},
    }
    if contrast:
        observed = SimpleNamespace(mode="one_sided", distance_mm=request.distance_mm)
        result["independent_source_geometry"] = compare_control(checkout, observed, doc, contrast)
    for name, payload in files.items():
        (directory / name).write_bytes(payload)
    return {
        **result,
        "candidate_sha256": digest(candidate),
        "bytes": len(candidate),
        "refusals": refusals,
        "artifacts": {name: digest(payload) for name, payload in files.items()},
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
        "Reverse.py", "ReverseLadder.py", "SymmetricLadder.py", "DirectOwned.py",
        "DirectOwnedLadder.py", "Generate.py", "Snapshot.py", "Verify.py", "RunLadder.py",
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
        ("ReverseControl", (20, 15, 10, -20), ("Original", "DiscFlip")),
        ("ReverseHoldoutControl", (13, -7, 7, -31), ("HeldOut", "DiscFlip")),
        ("ReverseFractional", (-19.875, 13.625, 7.375, -7.125), None),
        ("ReverseSmallRadius", (12.125, -27.375, 0.875, -25.625), None),
    )
    for name, numbers, contrast in cases:
        row = {"case": name, "inputs_mm": numbers}
        directory = out / name
        directory.mkdir()
        try:
            row.update(measure(checkout, directory, Request(name, *numbers, "one_sided_reverse"), contrast, audit))
            row["status"] = "passed"
        except Exception:
            row["status"] = "failed"
            (directory / "Failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
        report["rows"].append(row)
        print(name, row["status"], flush=True)
        (out / "Receipt.json").write_bytes(json_bytes(report))
    good = Request("Invalid-input control", 0, 0, 2, -4, "one_sided_reverse")
    report["input_refusals"] = {
        name: required_refusal(lambda: replace(good, **change), reason)
        for name, change, reason in (
            ("positive_distance", {"distance_mm": 4}, "negative distance"),
            ("nonfinite_center", {"x_mm": float("inf")}, "finite millimeter"),
            ("zero_radius", {"radius_mm": 0}, "positive radius"),
            ("unsupported_mode", {"mode": "symmetric_full"}, "negative one-sided reverse mode"),
        )
    }
    report["constructor_resources"] = {
        name: digest((checkout / name).read_bytes()) for name in sorted(resources)
    }
    (out / "Receipt.json").write_bytes(json_bytes(report))
    return int(any(row["status"] != "passed" for row in report["rows"]))


if __name__ == "__main__":
    raise SystemExit(main())

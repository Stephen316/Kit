"""Audit exact V2 literals and detect changes smaller than the SDK's geometry tolerance."""

import argparse
from dataclasses import asdict, replace
from math import inf, nextafter
from pathlib import Path
import platform
import sys
import traceback

from convert import open_document
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from DirectOwned import Request as LegacyRequest, generate as generate_legacy
from LiteralV2 import Request, evaluate_plain_mm, generate, solid_carriers, verify
from RunLadder import audit_reads, digest, git, json_bytes, required_refusal


def altered_saved_cap(payload):
    model = ReadDocument(payload)
    (part,) = model.Snapshots
    state = part.Snapshot
    planes, _, _ = solid_carriers(state)
    index = next(i for i in planes if state.Entities[i].OriginCm[2] < 0)
    original = state.Entities[index]
    moved = replace(original, OriginCm=(*original.OriginCm[:2], nextafter(original.OriginCm[2], -inf)))
    altered = replace(state, Entities=(*state.Entities[:index], moved, *state.Entities[index + 1:]))
    return EmitParsed(replace(model, Snapshots=(replace(part, Snapshot=altered),)))


def run_case(request, destination, audit):
    audit[0] = True
    try:
        candidate = generate(request)
    finally:
        audit[0] = False
    report = verify(candidate, request)
    counterfeit = altered_saved_cap(candidate)
    open_document(counterfeit)
    reason = required_refusal(
        lambda: verify(counterfeit, request),
        "Saved solid changed an exact native cap station",
    )
    files = {
        "Request.json": json_bytes(asdict(request)),
        "Candidate.f3d": candidate,
        "NeutralDocument.json": (open_document(candidate).to_json() + "\n").encode(),
        "OneUlpSavedCap.f3d": counterfeit,
    }
    for name, payload in files.items():
        (destination / name).write_bytes(payload)
    return {
        **report,
        "candidate_sha256": digest(candidate),
        "bytes": len(candidate),
        "one_ulp_cap_refusal": reason,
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
        "LiteralV2.py", "LiteralV2Ladder.py", "DirectOwned.py",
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
        ("V2IndependentControl", (20, 15, 10, "20 mm", "5 mm")),
        ("V2Discriminating", (20, 15, 10, "20 mm", "12.625 mm")),
        ("V2DecimalText", (-7.125, 6.375, 4.875, "19.5070 mm", "1.750 mm")),
        ("V2SeparatedScale", (6.875, -9.625, 2.375, "0.125 mm", "59.075 mm")),
    )
    for name, values in cases:
        row = {"case": name}
        case = out / name
        case.mkdir()
        try:
            row.update(run_case(Request(name, *values), case, audit))
            row["status"] = "passed"
        except Exception:
            row["status"] = "failed"
            (case / "Failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
        report["rows"].append(row)
        print(name, row["status"], flush=True)
        (out / "Receipt.json").write_bytes(json_bytes(report))

    exemplar = Request("Legacy division contrast", 20, 15, 10, "20 mm", "12.625 mm")
    legacy = generate_legacy(LegacyRequest(exemplar.title, 20, 15, 10, 20, 12.625))
    (out / "LegacyDivisionControl.f3d").write_bytes(legacy)
    report["legacy_value_refusal"] = {
        "sha256": digest(legacy),
        "reason": required_refusal(lambda: verify(legacy, exemplar), "reciprocal wire value"),
    }
    report["invalid_inputs"] = {
        label: required_refusal(lambda: evaluate_plain_mm(text), message)
        for label, text, message in (
            ("negative", "-1 mm", "plain-mm decimal"),
            ("parenthesized_negative", "-( 1 mm )", "plain-mm decimal"),
            ("exponent", "1e2 mm", "plain-mm decimal"),
            ("alternate_units", "1 cm", "plain-mm decimal"),
            ("missing_integer", ".5 mm", "plain-mm decimal"),
            ("leading_zero", "01 mm", "plain-mm decimal"),
            ("leading_sign", "+1 mm", "plain-mm decimal"),
            ("space", "1  mm", "plain-mm decimal"),
            ("non_ascii_digits", "١ mm", "plain-mm decimal"),
            ("zero", "0 mm", "positive finite"),
        )
    }
    equal = replace(exemplar, along_expression="1.00000000000000001 mm", against_expression="1 mm")
    report["invalid_inputs"]["conversion_equal"] = required_refusal(
        lambda: equal.geometry(), "unequal TwoSides",
    )
    report["constructor_resources"] = {
        name: digest((checkout / name).read_bytes()) for name in sorted(resources)
    }
    (out / "Receipt.json").write_bytes(json_bytes(report))
    return int(any(row["status"] != "passed" for row in report["rows"]))


if __name__ == "__main__":
    raise SystemExit(main())

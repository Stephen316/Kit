"""Prepare or independently verify the exact P03 sketch presentation experiment."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "re/automation"), str(HERE.parent), str(ROOT / "src")]

from PrepareSourceOrderWitness import (
    CAPTURE, CONTROL, MEASUREMENTS, REPLAY_REVISION, check_stock_measurements,
    publish_json, publish_plan, require,
)

import VerifySolidWorksBossWitness as verifier
from HeaderLogs import ReadHeaderLogs
from HeaderSelf import ReadHeaderSelf
from HeaderTail import ReadHeaderTail
from convert.adapters.solidworks.Container.Archive import ArchiveError, ContainerMo
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Format import KConfigStream, KResolvedFeaturesStream
from convert.adapters.solidworks.Resolved.RectanglePart import ReadRectPart

SCOPE = "p03-source-order-presentation"
FROZEN_MANIFEST = "de1b4ac15aac449039470ffb31e409db54832066ce6bad223ce38a065c137152"
REQUEST_PROOF = "78e9a0c391854fab28472f660f040d82060981c184e40bcfaf8c2f931b24b049"
SOURCE = "db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357"
HISTORY = ("RectangleSketch", "BlindBoss")
TITLE = "P03IndependentRequestAudit"
HEADER_FIELDS = ("root_history_name", "self_reference_title", "document_visible_sketches")
NATIVE_FIELDS = ("document_title", "document_display_sketches", "sketch_feature_visible_code")
CASES = {
    "source": (SOURCE, None, ("Part1", "Part11", False)),
    "legacy": (
        "29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a",
        "d460d8352b7e34526a5e95d451d5671454d8b30d8ef96e5adf90111d67812a49",
        (TITLE, TITLE, True),
    ),
    "history": (
        "49113a3553571997f10ce0c2e20feb0479ead00ef29ca8904233a64305f81414",
        "332f5b08c73d18be3e4089c92a167588b86e6aa5e3268529467cf28227e41090",
        ("Part1", TITLE, True),
    ),
    "visibility": (
        "7616a0a7298ff1dfaece5713c3a8268055c92efa47c2dfe34ac7e02c5b23c6b8",
        "cd52c23acad913f25a127242f061244b8e5efd26ce43b83d443a48c00cf6bd50",
        (TITLE, TITLE, False),
    ),
    "both": (
        "1671444ceb5828ca80d1d7d7676ed004b88f5e02fb8c741b0a0fb4154c56749f",
        "f394a6d40d3482c68cd9c9b774cc319f8337768f7f7b1a230626ad8b4c7f9140",
        ("Part1", TITLE, False),
    ),
}


def observed(value):
    return {"status": "observed", "value": value}


def unresolved_header():
    return {name: {"status": "unresolved", "reason": "typed owner unavailable"} for name in HEADER_FIELDS}


def header_state(archive):
    report = unresolved_header()
    try:
        header = archive.require("Contents/Config-0-ModelHeader")
        require(header == archive.require("Header2"), "ModelHeader copies differ")
        generation = ContainerMo(archive.streams)
        cursor, logs = ReadHeaderLogs(header, generation)
        report["root_history_name"] = observed(logs.Revisions[0].Name)
        report["self_reference_title"] = observed(ReadHeaderSelf(cursor, generation).File.Title)
        tail = ReadHeaderTail(cursor, generation)
        report["document_visible_sketches"] = observed(tail.VisibleSketches)
    except (ArchiveError, ValueError) as error:
        return report, None, str(error)
    return report, tail, None


def read_archive(path, archive_pin):
    verifier.CheckArchive(path, archive_pin)
    return SldprtArchive.from_bytes(path.read_bytes())


def input_state(archive, expected):
    state, tail, error = header_state(archive)
    require(error is None and tuple(row["value"] for row in state.values()) == expected,
            f"typed input presentation differs: {error or state}")
    return state, tail


def archive_report(archive, archive_pin, tail):
    part = ReadRectPart(
        archive.require(KConfigStream), archive.require(KResolvedFeaturesStream),
        ContainerMo(archive.streams),
    )
    boss = part.Boss
    require(boss is not None and (part.Profile.NameValue, boss["name"]) == HISTORY,
            "typed input does not retain the witness owners")
    width, height = part.Profile.Geometry["length_dimensions"]
    depth = boss["depth_display"]["dimension"]
    require((width["name"], height["name"], depth["parameter_name"]) ==
            ("width_mm", "height_mm", "depth_mm"), "typed input drivers differ")
    metres = [item["metres"] for item in (width, height, depth)]
    low, high = tail.Bounds.Minimum, tail.Bounds.Maximum
    verifier.CheckPoint([right - left for left, right in zip(low, high, strict=True)], metres)
    return {
        "archive_sha256": archive_pin,
        "scope": "typed-offline-rectangular-input",
        "dimensions_mm": [value * 1000 for value in metres],
        "volume_m3": math.prod(metres),
        "centroid_metres": [(left + right) / 2 for left, right in zip(low, high, strict=True)],
        "bounds_metres": [low, high],
    }


def binding(case, plan_hash, report):
    archive_pin, request_pin, _ = CASES[case]
    return {
        "schema": 1, "scope": SCOPE, "case": case,
        "plan_sha256": plan_hash, "archive_sha256": archive_pin,
        "request_sha256": request_pin, "source_sha256": SOURCE,
        "frozen_manifest_sha256": FROZEN_MANIFEST, "native_request_proof_sha256": REQUEST_PROOF,
        "stock_measurements_sha256": MEASUREMENTS, "input_model_header": report,
    }


def prepare(frozen, output):
    manifest = verifier.ReadPinned(frozen / "Manifest.json", FROZEN_MANIFEST)
    proof = verifier.ReadPinned(frozen / "NativeRequestProof.json", REQUEST_PROOF)
    require(manifest["source_sha256"] == proof["source_sha256"] == SOURCE
            and proof["comparison_manifest_sha256"] == FROZEN_MANIFEST, "source linkage differs")
    control = ROOT / CAPTURE / "P03-solidworks-baseline-b.SLDPRT"
    verifier.CheckArchive(control, CONTROL)
    expected_shapes = check_stock_measurements(control.parent, verifier)
    output.mkdir(exist_ok=False)
    plans = {}
    for case, (archive_pin, request_pin, expected) in CASES.items():
        if request_pin:
            require(manifest["cases"][case] == {
                "candidate_sha256": archive_pin, "request_sha256": request_pin, "readback": list(expected),
            }, "exact comparison row differs")
            source = frozen / f"{case}.SLDPRT"
            request = frozen / f"{case}.json"
            packet = verifier.ReadPinned(request, request_pin)
            require(packet["source_evidence"]["source_sha256"] == SOURCE, "request source differs")
        else:
            source = control.with_name("P03-solidworks-baseline-a.SLDPRT")
        archive = read_archive(source, archive_pin)
        state, tail = input_state(archive, expected)
        folder = output / case
        folder.mkdir()
        (folder / "Candidate.SLDPRT").write_bytes(source.read_bytes())
        if request_pin:
            (folder / "Request.json").write_bytes(request.read_bytes())
        verdict = publish_plan(folder, control, archive_report(archive, archive_pin, tail),
                               list(HISTORY), expected_shapes, verifier)
        plan_hash = verdict["plan_sha256"]
        binding_hash = publish_json(folder / "Binding.json", binding(case, plan_hash, state))
        verify_packet(folder, plan_hash, binding_hash)
        plans[case] = {"plan_sha256": plan_hash, "binding_sha256": binding_hash}
    return publish_json(output / "Batch.json", {
        "schema": 1, "scope": SCOPE, "fixture_revision": REPLAY_REVISION,
        "native_observations_verified": False, "cases": plans,
    })


def verify_packet(folder, plan_hash, binding_hash):
    evidence = verifier.ReadPinned(folder / "Binding.json", binding_hash)
    case = evidence["case"]
    require(case in CASES, "unknown presentation control")
    archive_pin, request_pin, expected = CASES[case]
    plan = verifier.VerifyPlan(folder, plan_hash)
    require(plan["source_revision"] == REPLAY_REVISION and plan["candidate_sha256"] == archive_pin
            and plan["history"] == list(HISTORY), "witness plan does not bind this exact case")
    state, _ = input_state(read_archive(folder / "Candidate.SLDPRT", archive_pin), expected)
    require(evidence == binding(case, plan_hash, state), "fixed presentation binding differs")
    required_shapes = check_stock_measurements(ROOT / CAPTURE, verifier)
    require(plan["shapes"] == required_shapes, "native edit contrasts differ from independent stock observations")
    if request_pin:
        request = verifier.ReadPinned(folder / "Request.json", request_pin)
        require(request["source_evidence"]["source_sha256"] == SOURCE, "request source differs")
    else:
        require(not (folder / "Request.json").exists(), "stock source cannot carry a candidate request")
    return evidence, plan


def check_value(row, value_type):
    require(type(row) is dict, "typed native presentation field required")
    if row.get("status") == "observed":
        verifier.CheckFields(row, "status value")
        require(type(row["value"]) is value_type and row["value"] != "",
                "native presentation value has wrong type")
    else:
        require(row.get("status") == "unresolved", "invalid presentation status")
        reason = row.get("reason")
        verifier.CheckFields(row, "status reason hresult" if reason == "com_error" else "status reason")
        require(reason in ("empty", "com_error", "not_implemented")
                and (reason != "com_error" or type(row["hresult"]) is int),
                "invalid unresolved observation")


def verify_phase(folder, phase, sidecar_pin, receipt, plan):
    path = folder / phase
    sidecar = verifier.ReadPinned(path / "Presentation.json", sidecar_pin)
    verifier.CheckFields(sidecar, "schema phase plan_sha256 launch_sha256 raw_sha256 input_sha256 output_sha256 observations")
    launch = verifier.ReadPinned(path / "Launch.json", sidecar["launch_sha256"])
    raw = verifier.ReadPinned(path / "Raw.json", sidecar["raw_sha256"])
    verifier.CheckFields(raw, "launch_sha256 input_sha256 output_sha256 open read_only save controls measurements")
    require(type(sidecar["schema"]) is int and sidecar["schema"] == 1
            and all(sidecar[field] == receipt[field] == launch[field]
                    for field in ("phase", "plan_sha256", "input_sha256"))
            and all(launch["native"][field] == receipt["owner"][field] for field in ("pid", "created", "session"))
            and sidecar["output_sha256"] == receipt["output_sha256"]
            and raw["launch_sha256"] == sidecar["launch_sha256"]
            and all(raw[field] == receipt[field] for field in (
                "input_sha256", "output_sha256", "open", "read_only", "save", "controls", "measurements",
            )), "presentation sidecar differs from the native lifecycle evidence")
    stages = ("opened", *(row["stage"] for row in receipt["measurements"]))
    if phase == "edit":
        stages += ("saved",)
    rows = sidecar["observations"]
    require(type(rows) is list and len(rows) == len(stages), "native presentation stages are incomplete")
    for row, stage in zip(rows, stages, strict=True):
        verifier.CheckFields(row, "stage profile document_title document_display_sketches sketch_feature_visible_code")
        require(row["stage"] == stage and row["profile"] == plan["history"][0],
                "native presentation stage or owner differs")
        check_value(row["document_title"], str)
        check_value(row["document_display_sketches"], bool)
        check_value(row["sketch_feature_visible_code"], int)
    return rows


def compare_visibility(observation, header):
    observed_api = observation["document_display_sketches"]
    stored = header["document_visible_sketches"]
    if not (observed_api["status"] == stored["status"] == "observed"):
        return "unresolved"
    return "same" if observed_api["value"] == stored["value"] else "different"


def verify_collection(folder, binding_hash, plan_hash, edit_hash, reopen_hash, edit_sidecar, reopen_sidecar):
    binding, plan = verify_packet(folder, plan_hash, binding_hash)
    lifecycle = verifier.VerifyWitness(folder, plan_hash, edit_hash, reopen_hash)
    phases = {}
    for phase, receipt_hash, sidecar_hash in (
        ("edit", edit_hash, edit_sidecar), ("reopen", reopen_hash, reopen_sidecar),
    ):
        receipt = verifier.ReadPhase(folder, phase, receipt_hash, plan, plan_hash)
        phases[phase] = {
            "presentation_sha256": sidecar_hash,
            "observations": verify_phase(folder, phase, sidecar_hash, receipt, plan),
        }
    restored_path = folder / "Restored.SLDPRT"
    with verifier.LocalFile(restored_path) as stored:
        restored_bytes = stored.read(256 * 1024 * 1024 + 1)
    require(len(restored_bytes) <= 256 * 1024 * 1024 and sha256(restored_bytes).hexdigest() == lifecycle["restored_sha256"],
            "saved presentation archive differs from fresh-reopen pin")
    try:
        saved, _, error = header_state(SldprtArchive.from_bytes(restored_bytes))
    except (ArchiveError, ValueError) as failure:
        saved, error = unresolved_header(), str(failure)
    values = [
        row[field]["status"] for phase in phases.values()
        for row in phase["observations"] for field in NATIVE_FIELDS
    ]
    measured = values.count("observed")
    return {
        **lifecycle, "scope": SCOPE, "binding_sha256": binding_hash,
        "case": binding["case"], "request_sha256": binding["request_sha256"],
        "input_model_header": binding["input_model_header"], "restored_model_header": saved,
        "restored_header_decode_issue": error, "phases": phases,
        "native_presentation_status": "complete" if measured == len(values) else "partial" if measured else "unresolved",
        "native_document_display_vs_model_header": {
            "initial_open_vs_input": compare_visibility(phases["edit"]["observations"][0], binding["input_model_header"]),
            "fresh_open_vs_saved": compare_visibility(phases["reopen"]["observations"][0], saved),
        },
        "native_history_root_observation": "unresolved",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    prep = modes.add_parser("prepare")
    prep.add_argument("--frozen", type=Path, required=True)
    prep.add_argument("--output", type=Path, required=True)
    check = modes.add_parser("verify")
    check.add_argument("--folder", type=Path, required=True)
    for label in ("binding", "plan", "edit", "reopen", "edit-presentation", "reopen-presentation"):
        check.add_argument(f"--{label}-sha256", required=label in ("binding", "plan"))
    args = parser.parse_args()
    if args.mode == "prepare":
        result = {"batch_sha256": prepare(args.frozen.resolve(), args.output.resolve())}
    else:
        native_pins = (args.edit_sha256, args.reopen_sha256, args.edit_presentation_sha256,
                       args.reopen_presentation_sha256)
        require(all(native_pins) or not any(native_pins), "supply all four native phase pins")
        folder = args.folder.resolve()
        if all(native_pins):
            result = verify_collection(folder, args.binding_sha256, args.plan_sha256, *native_pins)
        else:
            result, _ = verify_packet(folder, args.plan_sha256, args.binding_sha256)
            result["native_observations_verified"] = False
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

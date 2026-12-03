"""Check endpoint candidate saves with exact SDK graph and raw wire checks."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Sdk import select_runtime


def pinned(path, expected=None):
    raw = path.read_bytes()
    actual = sha256(raw).hexdigest()
    if expected is not None and actual != expected:
        raise ValueError(f"{path.name} custody mismatch")
    return raw, actual


def check_case(case, stages):
    from convert.adapters.Fusion import SpanCandidate
    from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import CheckSpanRead, ReadSpanSpec
    from convert.adapters.Fusion.Authoring.SpanMeasurement.BuildSpanPlan import BuildSpanPlan
    from convert.adapters.Fusion.Authoring.SpanMeasurement.CheckSpanWire import CheckSpanWire
    from convert.adapters.Fusion.Bridge.ReadStrict import ReadStrict
    from convert.adapters.base.ReadOptions import ReadOptions
    from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import EvaluatePlainMm
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
    from interchange import CadDocument

    original, candidate_digest = pinned(Path(case["candidate_path"]), case["candidate_sha256"])
    source, source_digest = pinned(Path(case["model_path"]), case["model_sha256"])
    probes = case["independent_matching_control"]["probes"]
    plan = BuildSpanPlan(CadDocument.from_json(source.decode("utf-8")), SpanCandidate(original), probes["d1"], probes["d3"])
    if plan.Digest != candidate_digest or plan.Payload is not original:
        raise ValueError("prepared measurement plan disagrees with candidate bytes")
    baseline = ReadStrict(original, ReadOptions())
    native_root = stages / ("PublicEndpoint" + case["case"])
    scope_raw, scope_digest = pinned(native_root / "ScopeSummary.json")
    scope = json.loads(scope_raw)
    if scope["typed_original_archive_sha256"] != candidate_digest:
        raise ValueError("native scope disagrees with the frozen candidate")
    _, native_digest = pinned(native_root / "NativeSummary.json", scope["native_summary_sha256"])
    output = {"candidate_sha256": candidate_digest, "model_sha256": source_digest,
              "native_scope_sha256": scope_digest, "native_summary_sha256": native_digest,
              "recorded_native_bracket_completed": scope["native_bracket_completed"],
              "recorded_exact_full_material_aspect_qualified": scope["exact_full_material_aspect_qualified"],
              "stages": {}}
    for number, edit in enumerate((plan.Along, plan.Against), 1):
        prep = native_root / f"Probe{number}Candidate"
        measured, stage_digest = pinned(prep / "NativeStage.json")
        stage = json.loads(measured)
        if stage["input_sha256"] != candidate_digest or stage["status"] != "passed":
            raise ValueError(f"Native {edit.Role} stage does not match the candidate")
        for label, model in (("Edited", edit.Expected), ("Restored", plan.Baseline)):
            filename = label + ".f3d"
            saved, digest = pinned(prep / filename, stage["archives"][filename])
            reopen = native_root / f"Probe{number}Reopen{label}"
            fresh, fresh_digest = pinned(reopen / "NativeStage.json")
            reopened = json.loads(fresh)
            if reopened["input_sha256"] != digest or reopened["status"] != "passed":
                raise ValueError(f"Native {edit.Role} saved {label} stage does not match fresh reopen")
            strict = ReadStrict(saved, ReadOptions())
            if strict.source.sha256 != digest:
                raise ValueError("strict SDK read did not bind the exact save")
            request = ReadSpanSpec(model)
            CheckSpanRead(request, model, strict)
            along = EvaluatePlainMm(request.AlongExpression)
            against = EvaluatePlainMm(request.AgainstExpression)
            CheckSpanWire(ReadDocument(saved), request, along, against)
            output["stages"][edit.Role + label] = {
                "save_sha256": digest, "native_candidate_stage_sha256": stage_digest,
                "native_reopen_stage_sha256": fresh_digest, "literal_owner_and_neutral_graph_exact": True,
                "stored_live_and_saved_caps_cm": [(-against).hex(), along.hex()],
                "strict_material_id_after_save": strict.materials[0].id,
                "material_local_identity_matches_original": strict.materials[0].id == baseline.materials[0].id,
            }
    return output


def main():
    parser = ArgumentParser(description=__doc__)
    for key in ("sdk", "intake", "stages", "output"):
        parser.add_argument("--" + key, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--sdk-revision", required=True)
    parser.add_argument("--intake-sha256", required=True)
    args = parser.parse_args()
    select_runtime(args.sdk, args.sdk_revision)
    raw, intake_digest = pinned(args.intake, args.intake_sha256)
    packet = json.loads(raw)
    if packet["color_packet"] != "EndpointColor" or packet["schema"] != 3:
        raise ValueError("Unsupported endpoint intake")
    result = {"sdk_revision": args.sdk_revision, "intake_sha256": intake_digest,
              "whole_material_comparison_performed": False, "native_conversion_qualified": False,
              "cases": {case["case"]: check_case(case, args.stages) for case in packet["cases"]}}
    with args.output.open("x", encoding="utf-8", newline="\n") as record:
        record.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()

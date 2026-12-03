"""Replay the scoped live material check against the sealed diagnostic observations."""

from argparse import ArgumentParser
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckAliasPair import CheckAliasPair
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckDirectSave import CheckDirectSave
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckLiveMat import CheckLiveMat
from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue
from interchange import CadDocument


STAGES = {
    "ContrastBefore": "697811f61d00705c3a89eed8171638be191607e2d7cd82da635289b3d05dade1",
    "SharedOpen": "bc7238d9d3ee7872cb30cb09799a23b01202a311dd0784b8d96b3c13baa31443",
    "SplitOpenEditRestore": "d06a5c855341bf3817f6fe4be4083f4581d09b26a6b731945e8530bffaa485dc",
    "SplitReopenEdit": "c39dd786efba919cdb268f2833c46044c2638455e55ababec515eefc00e4db4e",
    "SplitReopenRestore": "6b13f47cc737892ca25ce813cdd41f9187dbb9deaaffd4c7390246100eb91d73",
    "ContrastAfter": "f862f4fb71b577f0b79d3e1c20e24be303dbc420ce8fd846d7b67600013f96ce",
}
CYAN_SOURCE = "fab778357cbde579cd668256196f24a395c4c5b7fbb8ae26fb663f5d0b7a05d7"


SPLIT_SHA = "fd1086fc0387d3f49fea70104a0c6deba4c0fe3aec9f8a5b4c8556e59c3341c5"
SAVES = {
    "Edited.f3d": "79c6319bf904477165904558a035d82058c4329102eba4378b37b58a6885fd66",
    "Restored.f3d": "15c578dfa33e49d3b491d26c03436268d65befa5c96c671cd7d66aa0c2f6b01e",
}
PENDING = frozenset({"active_version_guid", "body_texture_mapping", "inactive_body_color_cache", "legacy_appearance"})


def check(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: digest mismatch")
    return raw


def diagnostic_failure(body, scene, request, expected, **kwargs):
    try:
        CheckLiveMat(body, scene, request, **kwargs)
    except ValueError as error:
        if expected in str(error):
            return str(error)
        raise
    raise ValueError(f"contradiction accepted: {expected}")


def replay(directory, source):
    request = ReadSpanSpec(CadDocument.from_json(check(source, CYAN_SOURCE).decode()))
    yellow = replace(request, Material=replace(request.Material, Color=ColorValue(1.0, 1.0, 0.0, 1.0)))
    outcomes = {}
    for stage, digest in STAGES.items():
        values = json.loads(check(directory / stage / "NativeStage.json", digest))["observations"]
        outcomes[stage] = {}
        for phase, observed in values.items():
            body, = observed["bodies"]
            scene = observed["native_scene"]
            if stage.startswith("Contrast"):
                result = diagnostic_failure(body, scene, request, "direct physical material name")
            elif stage == "SharedOpen":
                result = diagnostic_failure(body, scene, request, "direct body appearance source",
                                            TargetColor=(0, 255, 255, 255))
            else:
                edited = stage == "SplitReopenEdit" or phase == "active_color_edited"
                model = yellow if edited else request
                CheckLiveMat(body, scene, model, TargetColor=(255, 0, 255, 255))
                diagnostic_failure(body, scene, model, "direct target intrinsic color",
                                   TargetColor=(255, 255, 255, 255))
                result = "live material and three faces match the diagnostic role contract"
            outcomes[stage][phase] = result
    return {"source_sha256": CYAN_SOURCE, "stages": outcomes,
            "production_native_qualification": False}


def replay_archives(directory, initial):
    candidate = check(initial, SPLIT_SHA)
    results = {}
    saved_root = directory / "SplitOpenEditRestore"
    for filename, digest in SAVES.items():
        saved = check(saved_root / filename, digest)
        edited = ColorValue(1.0, 1.0, 0.0, 1.0) if filename == "Edited.f3d" else None
        pending = CheckDirectSave(candidate, SPLIT_SHA, saved, digest, EditedColor=edited)
        if pending != PENDING:
            raise ValueError(f"{filename}: unexpected evidence gaps {pending!r}")
        results[filename] = {"sha256": digest, "pending": sorted(pending)}
    edited_sha = SAVES["Edited.f3d"]
    restored_sha = SAVES["Restored.f3d"]
    CheckAliasPair(
        check(saved_root / "Edited.f3d", edited_sha), edited_sha,
        check(saved_root / "Restored.f3d", restored_sha), restored_sha,
    )
    return results


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--native-report", type=Path, required=True)
    parser.add_argument("--cyan-source", type=Path, required=True)
    parser.add_argument("--split-candidate", type=Path, required=True)
    args = parser.parse_args()
    result = replay(args.native_report, args.cyan_source)
    result["selected_native_save_roles"] = replay_archives(args.native_report, args.split_candidate)
    result["paired_alias_schema_and_value_check"] = "passed"
    print(json.dumps(result, sort_keys=True, indent=2))

"""Compare selected roles in the sealed no-color blue driver saves."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from convert.adapters.Fusion import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSpanSave import CheckSpanSave
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckAliasPair import CheckAliasPair
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckDirectSave import CheckDirectSave
from convert.adapters.Fusion.Authoring.SpanMeasurement.BuildSpanPlan import BuildSpanPlan
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckDirBox import CheckDirBox
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckLiveMat import CheckLiveMat
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.ReadCtrlLabel import ReadCtrlLabel
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckPriorBox import CheckPriorBox
from interchange import CadDocument
import convert


INTAKE_SHA = "7e95c57e6dc4dee47ae76bd34b2f4839645352fea668fc333aba3546b84b2e3f"
SUMMARY_SHA = "a9744aeebb6273a2fc4d34ae019b6ec62cdd0e46076cb5e131c111da1d014dd4"
STAGES = {
    "ProbeD1Candidate": "32bf0bbede398c71d0526950736495ae7875fcc86e4b4f69bddfc759c6cb19fa",
    "ProbeD3Candidate": "7542a3cafd1b0f4b3197a9625bedea7dfb5d8102f0a8e8aaabcba12af308a50b",
}
REOPENS = {
    "ProbeD1ReopenEdited": "b5eb9db09986283812a0d5e03d94bd65714983164a917528375e273a07d976b6",
    "ProbeD1ReopenRestored": "251a1110fbe78994ac5546137b15991731d9c630b37a09ce34676e28af3e8bc5",
    "ProbeD3ReopenEdited": "cd581c7762ee3ab9f0b95372dee3c19742ab00243615a4699f0d26433d811115",
    "ProbeD3ReopenRestored": "f61530890a49dea045e2580afd84df0286e26ef64cf56088c1b77b6a94c660c4",
}
PENDING = frozenset({"body_texture_mapping", "legacy_appearance"})


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: digest mismatch")
    return raw


def replay(intake, native):
    checkout = Path(__file__).resolve().parents[5]
    if not Path(convert.__file__).resolve().is_relative_to(checkout / "src"):
        raise ValueError("the imported Fusion SDK does not belong to this checkout")
    manifest = json.loads(pinned(intake, INTAKE_SHA))
    matching = [row for row in manifest["cases"] if row["case"] == "TargetBlueDiscovery"]
    row, = matching
    data = intake.parent / "TargetBlueDiscovery"
    source = CadDocument.from_json(pinned(data.with_suffix(".json"), row["model_sha256"]).decode())
    candidate = SpanCandidate(pinned(data.with_suffix(".f3d"), row["candidate_sha256"]))
    edits = row["independent_matching_control"]["probes"]
    plan = BuildSpanPlan(source, candidate, edits["d1"], edits["d3"])
    summary = json.loads(pinned(native / "BlueV2NativeSummary.json", SUMMARY_SHA))
    if summary["full_scoped_native_blue_bracket"] is not True:
        raise ValueError("the retained discovery bracket is incomplete")
    if summary["original_candidate_archive_sha256"] != candidate.Digest:
        raise ValueError("the retained discovery bracket binds a different candidate")
    index = {entry["phase"]: entry for entry in summary["native_stages"]}
    if len(index) != 8 or index.keys() != {"ControlBefore", "ControlAfter", *STAGES, *REOPENS}:
        raise ValueError("the retained bracket has a different stage inventory")
    controls = {}
    identities = set()
    for name, metadata in index.items():
        folder = native / name
        raw = json.loads(pinned(folder / "NativeStage.json", metadata["native_stage_sha256"]))
        dispatch = json.loads(pinned(folder / "Dispatch.json", metadata["dispatch_sha256"]))
        transport = json.loads(pinned(folder / "Transport.json", metadata["transport_sha256"]))
        pinned(folder / "Task.json", dispatch["task_sha256"])
        if raw["pid"] != transport["pid"] or transport["stage_sha256"] != metadata["native_stage_sha256"]:
            raise ValueError(f"{name}: mismatched process custody")
        identities.add((raw["pid"], transport["process_creation_filetime"]))
        if name in ("ControlBefore", "ControlAfter"):
            digest = metadata["archives"]["Control.f3d"]
            request = ReadSpanSpec(source)
            witness = ReadCtrlLabel(pinned(folder / "Control.f3d", digest), digest, request)
            for observed in raw["observations"].values():
                CheckDirBox(observed, request)
                body, = observed["bodies"]
                CheckLiveMat(body, observed["native_scene"], request, SavedLabel=witness)
            controls[name] = {"archive_sha256": digest, "stage_sha256": metadata["native_stage_sha256"]}
    if len(identities) != 8:
        raise ValueError("the retained bracket reuses a native process lifetime")
    output = {}
    for (name, stage_sha), model in zip(STAGES.items(), (plan.Along.Expected, plan.Against.Expected), strict=True):
        folder = native / name
        raw = json.loads(pinned(folder / "NativeStage.json", stage_sha))
        if raw["stage"] != name or raw["status"] != "passed" or raw["input_sha256"] != candidate.Digest:
            raise ValueError(f"{name}: incompatible stage")
        if tuple(raw["observations"]) != ("opened", "rebuilt", "edited", "restored"):
            raise ValueError(f"{name}: incomplete driver observations")
        stored = {}
        for filename, expected in (("Edited.f3d", model), ("Restored.f3d", source)):
            digest = raw["archives"][filename]
            saved = pinned(folder / filename, digest)
            CheckSpanSave(expected, saved, digest)
            found = CheckDirectSave(candidate.Payload, candidate.Digest, saved, digest, StableDriver=True)
            preceding = source if filename == "Edited.f3d" else model
            CheckPriorBox(saved, digest, ReadSpanSpec(preceding))
            if found != PENDING:
                raise ValueError(f"{name}/{filename}: unexpected saved mapping result {found!r}")
            reopen_name = name.removesuffix("Candidate") + "Reopen" + Path(filename).stem
            reopen_sha = REOPENS[reopen_name]
            reopened = json.loads(pinned(native / reopen_name / "NativeStage.json", reopen_sha))
            if reopened["status"] != "passed" or reopened["input_sha256"] != digest or tuple(
                reopened["observations"]
            ) != ("opened", "rebuilt"):
                raise ValueError(f"{reopen_name}: incompatible fresh reopen")
            request = ReadSpanSpec(expected)
            for observed in reopened["observations"].values():
                CheckDirBox(observed, request)
                body, = observed["bodies"]
                CheckLiveMat(body, observed["native_scene"], request, TargetColor=(255,) * 4)
            stored[filename] = {"sha256": digest, "reopen_stage_sha256": reopen_sha,
                                "pending": sorted(found)}
        edited = stored["Edited.f3d"]["sha256"]
        restored = stored["Restored.f3d"]["sha256"]
        CheckAliasPair(
            pinned(folder / "Edited.f3d", edited), edited,
            pinned(folder / "Restored.f3d", restored), restored,
        )
        output[name] = {"stage_sha256": stage_sha, "saved": stored,
                        "paired_alias_schema_and_value_check": "passed"}
    return {"intake_sha256": INTAKE_SHA, "candidate_sha256": candidate.Digest,
            "control_witnesses": controls, "native_summary_sha256": SUMMARY_SHA,
            "saves": output, "production_native_qualification": False}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--intake", type=Path, required=True)
    parser.add_argument("--native-report", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.intake, args.native_report), indent=2, sort_keys=True))
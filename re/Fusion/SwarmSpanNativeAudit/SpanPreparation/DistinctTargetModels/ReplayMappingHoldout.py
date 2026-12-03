"""Apply the predeclared Blue mapping predicates to the separate Green holdout."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import convert
from interchange import CadDocument
from convert.adapters.Fusion import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
from convert.adapters.Fusion.Authoring.SpanMeasurement.BuildSpanPlan import BuildSpanPlan
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckPriorBox import CheckPriorBox
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSpanSave import CheckSpanSave
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckAliasPair import CheckAliasPair
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckDirectSave import CheckDirectSave
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.HasTextureState import HasTextureState
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields, PointCoords
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument


SEAL_SHA = "0e7179094b850d0e20d59afb2fd8d8d7a11939099376a5cc93e57a56bb8df03d"
GOLDEN_SHA = "a0b6dbc5c1594d6c708763aee1e79853faa3522eb412ec678b6cc0adc08dd56e"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: digest mismatch")
    return raw


def assess(args):
    checkout = Path(__file__).resolve().parents[5]
    if not Path(convert.__file__).resolve().is_relative_to(checkout / "src"):
        raise ValueError("the imported Fusion SDK does not belong to this checkout")
    seal = json.loads(pinned(Path(__file__).with_name("BlueDerivedMappingHypothesesV1.json"), SEAL_SHA))
    gold = json.loads(pinned(args.golden, GOLDEN_SHA))["TargetGreenHoldout"]
    blue_sha = "b86c1a553c689282dc18c7ef74d0ece6d7e44a4879ace323fa518d4139a2063a"
    blue = pinned(args.blue_save, blue_sha)
    candidate_sha = seal["ground_truth"]["green_candidate"]
    candidate = pinned(args.green_candidate, candidate_sha)
    source_sha = "b459547cffd0f22a977bd857cb2e5c104f3fce41da654f63133dd254c4a8ae8e"
    model = CadDocument.from_json(pinned(args.green_candidate.with_suffix(".json"), source_sha).decode())
    plan = BuildSpanPlan(model, SpanCandidate(candidate), "11.183 mm", "24.1725 mm")
    summary = json.loads(pinned(args.green_native / "GreenV2NativeSummary.json", args.green_summary_sha256))
    if summary["original_candidate_archive_sha256"] != candidate_sha:
        raise ValueError("the sealed Green native bracket binds a different candidate")
    index = {entry["phase"]: entry for entry in summary["native_stages"]}
    reports = {}
    for driver, edited in (("d1", plan.Along.Expected), ("d3", plan.Against.Expected)):
        name = f"Probe{driver.upper()}Candidate"
        entry = index[name]
        report = {}
        for file, prior in (("Edited.f3d", "baseline"), ("Restored.f3d", driver + "_edited")):
            digest = entry["archives"][file]
            saved = pinned(args.green_native / name / file, digest)
            expected = edited if file == "Edited.f3d" else model
            preceding = model if file == "Edited.f3d" else edited
            CheckSpanSave(expected, saved, digest)
            modules = sorted(CheckDirectSave(candidate, candidate_sha, saved, digest, StableDriver=True))
            CheckPriorBox(saved, digest, ReadSpanSpec(preceding))
            try:
                CheckPriorBox(saved, digest, ReadSpanSpec(expected))
            except ValueError as error:
                if "preceding analytic bounds" not in str(error):
                    raise
                current_state_contrast = str(error)
            else:
                raise ValueError(f"{name}/{file}: current-state cache contrast was accepted")
            try:
                CheckAliasPair(blue, blue_sha, saved, digest)
                alias = "matches independently retained Blue noncolor alias and schemas"
            except ValueError as error:
                alias = str(error)
            graph = BuildGraph(ReadDocument(saved))
            present = HasTextureState(graph, SelectExtrusion(graph).BodyNode)
            wood = graph.OneClass("ProceduralWoodTextureMapping")
            bounds = ObjectFields(wood.Fields["textureMappingBoundingBox"])
            box = [[v.hex() for v in PointCoords(bounds[key])] for key in ("min", "max")]
            previous = gold[prior]["bounding_box_native_cm_hex"]
            residuals = [{"corner": corner, "axis": axis, "actual": seen, "expected": expected}
                         for corner, (first, second) in enumerate(zip(box, previous, strict=True))
                         for axis, (seen, expected) in enumerate(zip(first, second, strict=True))
                         if seen != expected]
            report[file] = {
                "sha256": digest, "alias": alias, "pending": modules,
                "texture_graph_matches": present, "texture_box_matches_frozen_preceding_state": not residuals,
                "texture_box_differences": residuals,
                "current_state_cache_contrast": current_state_contrast,
                "texture_origin_cm_hex": [v.hex() for v in PointCoords(wood.Fields["origin"])],
            }
        reports[driver] = report
    return {
        "hypothesis_sha256": SEAL_SHA, "holdout_candidate_sha256": candidate_sha,
        "holdout_summary_sha256": args.green_summary_sha256, "driver_saves": reports,
        "public_conversion_qualified": False,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("green-candidate", "green-native", "golden", "blue-save"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--green-summary-sha256", required=True)
    print(json.dumps(assess(parser.parse_args()), indent=2, sort_keys=True))
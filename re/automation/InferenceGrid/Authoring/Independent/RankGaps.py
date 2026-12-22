# SPDX-License-Identifier: MIT
"""Rank gaps from a finished working run, choose experiments and compare with an earlier ranking."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE.parents[2]), str(ROOT / "src")]

from GapExperiments import Select
from GapExposure import Gather
from GapRanking import Compare, Rank
from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
from InferenceGrid.FeatureCatalogue import ReadCatalogue
from WorkingFiles import Hash


def Write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def Summary(ranking, selection, comparison):
    lines = [f"{len(ranking['parts'])} parts, {ranking['designs']} distinct designs, "
             f"{len(ranking['unavailable'])} unavailable. Research only, no capture authorized.", ""]
    for category in ("format", "tool_fault", "infrastructure"):
        picked = [(g, d) for g, d in zip(ranking["ranked"], selection["decisions"], strict=True)
                  if g["category"] == category]
        lines.append(f"{category} gaps {len(picked)}")
        for gap, decision in picked[:25]:
            owner = gap["owner"] or {}
            label = owner.get("native_class") or owner.get("native_type") or "-"
            if owner.get("kind") == "extrusion":
                label += " {family_code}/{operation_code}/{termination_code}".format(**owner)
            lines.append(f"  {gap['designs']} designs {gap['files']} files {gap['blocked']} blocked | {gap['stage']} | "
                         f"{label} | {gap['reason']} | {decision['decision']} {decision.get('recipe', '')}".rstrip())
    if comparison:
        lines += ["", f"Compared with the baseline: {comparison['closed']} closed, {comparison['moved']} moved, "
                  f"{comparison['added']} added, {comparison['refused']} parts refused"]
    following = selection["next"]
    lines += ["", "Next " + (following["decision"] + " " + following["next"] if following else
                             "none, every gap needs a design decision, a recipe or loader evidence")]
    return "\n".join(lines) + "\n"


def Main():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--run", type=Path, required=True, help="finished working-file run directory")
    parser.add_argument("--output", type=Path, required=True, help="unused directory")
    parser.add_argument("--reserved", type=Path, action="append", default=[], help="earlier Selection.json, repeatable")
    parser.add_argument("--baseline", type=Path, help="earlier Ranking.json for the same source files")
    parser.add_argument("--exposure-store", type=Path, help="existing exposure database")
    parser.add_argument("--exposure-baseline", help="frozen exposure baseline SHA-256")
    parser.add_argument("--exposure-snapshot", type=Path, help="owner status snapshot")
    parser.add_argument("--exposure-snapshot-sha256", help="owner status snapshot SHA-256")
    parser.add_argument("--claim-root", type=Path, action="append", default=[], help="complete claim roots, repeatable")
    parser.add_argument("--archive-root", type=Path, action="append", default=[], help="complete archive roots, repeatable")
    parser.add_argument("--exposure-unchecked", action="store_true",
                        help="offline preview: propose cases without checking exposure history")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("use an unused output directory")
    try:
        index = args.run / "Output" / "Documents.json"
        raw = index.read_bytes()
        report = json.loads(raw)
        if report["state"] == "running":
            raise ValueError("the working run has not finished")
        ranking = Rank(report["documents"], report["holds"], args.run / "Output", report["reader"]["revision"], Hash)
        if not ranking["parts"]:
            raise ValueError("no part evidence is available")
        exposure_requested = any((args.exposure_store, args.exposure_baseline, args.exposure_snapshot,
                                  args.exposure_snapshot_sha256, args.claim_root, args.archive_root))
        if exposure_requested and args.exposure_unchecked:
            raise ValueError("--exposure-unchecked cannot be combined with exposure history")
        history = None
        if exposure_requested:
            history = Gather(args.exposure_store, args.exposure_baseline, args.exposure_snapshot,
                             args.exposure_snapshot_sha256, capture_roots=args.claim_root,
                             archive_roots=args.archive_root, selections=args.reserved)
            reserved = set(history["tokens"] or ())
        else:
            reserved = {t for path in args.reserved for batch in json.loads(path.read_bytes())["batches"].values()
                        for case in batch.values() for t in case["tokens"]}
        catalogue = ReadCatalogue(ROOT / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json", None)
        if history is not None:
            hold = history["reason"] if history["status"] == "held" else None
        else:
            hold = None if args.exposure_unchecked else "exposure history was not supplied"
        selection = Select(ranking, catalogue, reserved, exposure_hold=hold)
        selection["exposure"] = (history if history is not None else
                                 dict(status="not_checked", reason="executable cases require the owner's exposure check"))
        comparison = Compare(json.loads(args.baseline.read_bytes()), ranking) if args.baseline else None
        revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
        if index.read_bytes() != raw:
            raise ValueError("the working run changed during ranking")
        # A failed step leaves only the .partial folder, so readers never see an incomplete result.
        staging = args.output.with_name(args.output.name + ".partial")
        staging.mkdir(parents=True)
        for name, samples in selection["batches"].items():
            path = staging / (name + "Cases.json")
            Write(path, dict(schema_version=1, cases=[c["override"] for c in samples.values()]))
            plan = BuildAuthorPlan({"solidworks": catalogue}, revision, path, name.split("-")[0])
            if plan["samples"] != {k: c["selection"] for k, c in samples.items()}:
                raise ValueError("the authoring planner changed a selected case")
            Write(staging / (name + "Plan.json"), plan)
        Write(staging / "Ranking.json", ranking)
        selection.update(source_revision=revision, run_sha256=sha256(raw).hexdigest(),
                         ranking_sha256=Hash(staging / "Ranking.json"))
        Write(staging / "Selection.json", selection)
        if comparison:
            Write(staging / "Comparison.json", comparison)
        text = Summary(ranking, selection, comparison)
        (staging / "Summary.txt").write_text(text, encoding="utf-8")
        staging.rename(args.output)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        parser.exit(1, "gap ranking refused: " + (str(error) or type(error).__name__) + "\n")
    print(text, end="")
    return 0 if selection["next"] else 3


if __name__ == "__main__":
    sys.exit(Main())

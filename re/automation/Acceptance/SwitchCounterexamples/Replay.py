# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "re/automation/InferenceGrid/Authoring"))

from LearnSwitches import Discover
from ExperimentPlan import SwitchControls
from OperationFields import Require
from ReplayRetained import Candidates, Pin, ReadBytes
from RetainedCycle import Publish
from Records import digest


def Run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", type=Path, required=True)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--recipe", action="append")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    original = ReadBytes(args.status)
    revision = Pin(args.reader)
    implementations = {str(path.relative_to(ROOT)):sha256(ReadBytes(path)).hexdigest()
                       for path in sorted((ROOT / "re/automation/InferenceGrid/Authoring").glob("*.py"))}
    sys.path.insert(0, str(args.reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(args.reader.resolve() / "src"), "wrong SDK checkout")
    recipes = args.recipe or ["fillet-constant", "extrude-offset-start"]
    groups, _, sources = Candidates(json.loads(original), None)
    rows = defaultdict(list)
    for group in groups.values():
        for row in group:
            if row[2]["case"]["recipe"] in recipes:
                rows[row[2]["case"]["recipe"]].append(row)
    def Check():
        Require(ReadBytes(args.status) == original, "retained snapshot changed")
        for run in json.loads(original)["cohorts"]:
            path = Path(run["run"]) / "CatalogueResult.json"
            if path.parent.name in sources:
                Require(sha256(ReadBytes(path)).hexdigest() == sources[path.parent.name], "retained roster changed")
    report = dict(snapshot=sha256(original).hexdigest(), reader=revision, implementations=implementations, recipes={},
                  native_acceptance="not_established")
    for recipe in recipes:
        Require(Path(recipe).name == recipe and len(rows[recipe]) >= 5, "insufficient retained recipe cases")
        folder = args.output / recipe
        folder.mkdir()
        ctx = SimpleNamespace(folder=folder, check=Check)
        result = Discover(ctx, recipe, rows[recipe])
        Require(len(result["reserved_sources"]) >= 3, "missing reserved cases")
        Require(not {tuple(p["source"]) for p in result["discovery_proof"]}
                .intersection(tuple(source) for source in result["reserved_sources"]), "holdout used for discovery")
        Publish(folder / "Result.json", result)
        report["recipes"][recipe] = dict(status=result["status"], cases=len(rows[recipe]),
            discovery_cases=result["discovery_cases"], gaps=result["gaps"],
            resolution=result["resolution"], holdouts=result.get("holdouts", result.get("reserved_holdouts")),
            files=result.get("files", 0), fields=sorted(result.get("rule", {}).get("rules", {})))
        Publish(args.output / "Report.json", report)
        print(json.dumps(dict(recipe=recipe, **{k:v for k,v in report["recipes"][recipe].items()
                                               if k not in ("gaps", "resolution")})), flush=True)
    Check()
    Require(Pin(args.reader) == revision, "reader revision changed")
    Require(all(sha256(ReadBytes(ROOT / name)).hexdigest() == value
                for name,value in implementations.items()), "switch implementation changed during replay")
    fields = json.loads(ReadBytes(args.status.parent / "FieldCycle.json"))
    epoch = digest(dict(pins=fields["pins"], sources=sources))
    pins = dict(reader=revision, runner=Pin(ROOT))
    progress = dict(status="drained", pins=pins, epoch=digest(dict(pins=pins, epoch=epoch)),
                    held={key:value["gaps"] for key,value in report["recipes"].items() if value["gaps"]})
    path = args.output / "Progress.json"
    Publish(path, progress)
    ctx = SimpleNamespace(epoch=epoch, config=dict(pins=pins, inputs=dict(switches=str(path))))
    plans = SwitchControls(ctx)
    Require(len(plans) == sum(len(gaps) for gaps in progress["held"].values()), "missing switch assessment")
    Require(all(plan["status"] == "missing_native_capability" for plan in plans), "ambiguous rule admitted")
    Publish(args.output / "Plan.json", plans)
    Publish(path, dict(progress, epoch="0" * 64))
    Require(SwitchControls(ctx) == [], "stale switch assessment accepted")
    Publish(path, progress)
    report.update(planning_cases=len(plans), stale_epoch_rejected=True)
    Publish(args.output / "Report.json", report)


if __name__ == "__main__":
    Run()

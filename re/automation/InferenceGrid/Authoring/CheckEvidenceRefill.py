# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def Check(root, snapshot, selection):
    sys.path[:0] = [str(root / "re/automation"), str(root / "src")]
    from InferenceGrid.FeatureCatalogue import ReadCatalogue
    from EvidenceRefill import NextGrid, PendingHolds

    state = json.loads(snapshot.read_bytes())
    revision = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != state["source_pin"]:
        raise ValueError("use the catalogue revision recorded in the guard snapshot")
    path = root / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json"
    catalogue = ReadCatalogue(path, None)
    reserved = set(json.loads(selection.read_bytes())["all_reserved_ids"])
    entries = list(state["cohorts"])
    prepared = set()
    print(json.dumps({"held_cohorts": PendingHolds(entries)}))
    with TemporaryDirectory() as work:
        index = 0
        while True:
            batch = NextGrid(catalogue, revision, entries, reserved, {"P05", "revolve-cut"}, prepared)
            print(json.dumps({key: value for key, value in batch.items() if key != "cases"}))
            if not batch["cases"]:
                return
            index += 1
            directory = Path(work) / str(index)
            cases = directory.with_suffix(".json")
            cases.write_text(json.dumps({"schema_version": 1, "cases": batch["cases"]}))
            subprocess.run(
                [sys.executable, "-B", str(root / "re/automation/InferenceGrid/RunFeatureCatalogue.py"),
                 "--directory", str(directory), "--batch-format", "solidworks", "--catalogue",
                 str(path), "--author-samples", "--capture-mode", batch["mode"],
                 "--authoring-cases", str(cases), "--prepare-only"],
                cwd=root, check=True, stdout=subprocess.DEVNULL, timeout=180,
            )
            raw = (directory / "AuthoringPlan.json").read_bytes()
            plan = json.loads(raw)
            if (plan["mode"] != batch["mode"] or plan["source_revision"] != revision
                    or sorted(plan["samples"]) != sorted(batch["identities"])
                    or reserved.intersection(plan["samples"])):
                raise ValueError("prepared catalogue differs from selection")
            features = [sample["feature"] for sample in plan["samples"].values()]
            if len(set(features)) != len(features) or set(features).intersection(set(batch["planned_features"]).union(prepared)):
                raise ValueError("automatic capture repeated a feature")
            prepared.update(features)
            reserved.update(plan["samples"])


if __name__ == "__main__":
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("root", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("selection", type=Path)
    args = parser.parse_args()
    Check(args.root.resolve(), args.snapshot, args.selection)

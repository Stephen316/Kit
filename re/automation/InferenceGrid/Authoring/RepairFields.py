# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
from pathlib import Path
import sqlite3
import sys
from contextlib import closing

from OperationFields import Require, Retained, Verify
from ReplayRetained import Candidates, ReadBytes, ROOT, SourceKey
from RetainedCycle import Clean, Publish
from Records import digest


def Repair(config, revision, draft=False):
    settings = json.loads(ReadBytes(config))
    output = Path(settings["output"])
    reader = Path(settings["reader"])
    snapshot = config.parent / "Status.json"
    raw = ReadBytes(snapshot)
    progress = json.loads(ReadBytes(output / "Progress.json"))
    key = "draft-neutral" if draft else "fillet-constant"
    field = "angle_rad" if draft else "radius_m"
    if progress["held"].get(key) != "outside trained scope":
        return
    groups, _, sources = Candidates(json.loads(raw), None)
    pins = settings["pins"]
    epoch = digest(dict(pins=pins, sources=sources))
    Require(epoch == progress["epoch"] and progress["pins"] == pins, "stale field cycle")
    rows = [row for group in groups.values() for row in group if row[2]["case"]["recipe"] == key]
    folder = output / epoch
    plan = json.loads(ReadBytes(folder / (key + ".json")))["plan"]
    Require(plan["recipe"] == key and plan["pins"] == pins and plan["bindings"] == {field:"D1"},
            "unexpected failing rule")
    base = folder / (("Draft-" if draft else "Radius-") + revision)
    base.mkdir(exist_ok=True)
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected reader")
    with closing(sqlite3.connect(base / "Owner.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        result = base / "Result.json"
        if result.exists():
            return
        status = dict(repair=revision, rule=digest(plan), matched=0, status="investigating",
                      native_acceptance="not_established")
        signature = None
        refused = False
        for index, row in enumerate(rows):
            if (config.parent / "Stop.json").exists() or ReadBytes(snapshot) != raw or json.loads(ReadBytes(config)) != settings:
                return
            Clean(ROOT, revision)
            Clean(reader, pins["reader"])
            receipt = base / (digest(SourceKey(row)) + ".json")
            try:
                if not receipt.exists():
                    trial = Retained(row, repair=not draft)
                    fields = Verify(plan, trial)
                    if draft:
                        forms = {(0, f["fields"][field]["mirror_delta"]) for f in fields
                                 if "mirror_delta" in f["fields"][field]}
                        Require(not forms or forms == {(0, 538)}, "unexpected draft spacing")
                        if not forms:
                            Require(all("offset" in f["fields"][field] for f in fields), "missing scalar")
                            forms = {(0,)}
                    else:
                        forms = {tuple(f["fields"][field]["mirror_deltas"]) for f in fields}
                    common = sorted(set.intersection(*(set(offsets) for offsets in forms)))
                    Require(len(common) >= (1 if draft else 2), "insufficient shared copies")
                    Require(len({f["fields"][field]["value"] for f in fields}) > 1, "no field edit")
                    Clean(ROOT, revision)
                    Clean(reader, pins["reader"])
                    Publish(receipt, dict(fields=fields, source=SourceKey(row), offsets=common))
                proof = json.loads(ReadBytes(receipt))
                Require(proof["source"] == list(SourceKey(row)), "wrong repair source")
                if index == 0:
                    signature = [0] if draft else proof["offsets"]
                    Publish(base / "Candidate.json", dict(plan=plan, mirror_deltas=signature))
                Require(set(signature) <= set(proof["offsets"]), "required relative copies changed")
                original = folder / (digest(dict(source=SourceKey(row), rule=plan)) + ".json")
                if original.exists() and json.loads(ReadBytes(original)).get("error") == "outside trained scope":
                    refused = True
                status["matched"] += len(proof["fields"])
                Publish(base / "Progress.json", status)
            except (ValueError, KeyError, TypeError) as error:
                status.update(status="held", error=str(error), source=SourceKey(row))
                Publish(result, status)
                return
        Require(refused and len(rows) >= 5, "no disjoint repair evidence")
        status.update(status="active", plan=plan, mirror_deltas=signature)
        Publish(result, status)
        Publish(base / "Progress.json", status)


if __name__ == "__main__":
    Repair(Path(sys.argv[1]).resolve(strict=True), sys.argv[2], sys.argv[3:] == ["draft"])

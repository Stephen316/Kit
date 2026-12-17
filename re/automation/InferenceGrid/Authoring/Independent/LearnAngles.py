# SPDX-License-Identifier: MIT
"""Infer dimension ownership from controlled two-direction revolve edits."""
import json, re, struct
from pathlib import Path
from CaseEvidence import CompareNative
from OperationFields import Decode, Fit, Inputs, Require
from ReplayRetained import ReadBytes
from Records import digest


def ProjectAngles(rule, raw, build):
    fields = Decode(rule["plan"], dict(Inputs(raw), build=build))
    Require(all(not f.get("paired") or f["mirror_delta"] == rule["delta"]
                for f in fields.values()), "inconsistent angle mirrors")
    return fields


def LearnAngles(cases, settings, slot, item, build):
    location = Path(settings["workers"]["collision"]["receipts"])
    registered = json.loads(ReadBytes(location / "Enabled.json"))[slot]["rule"]
    Require(digest(registered) == item["rule"], "changed registered angle evidence")
    Require(len(cases) >= 4, "insufficient independent edits")
    from convert.adapters.solidworks import SldprtArchive
    examples, signatures, deltas = [], [], None
    seen = set()
    for case in cases:
        Require(seen.isdisjoint(case["tokens"]), "duplicate angle control")
        seen.update(case["tokens"])
        for sample in case["samples"]:
            Require(sample["build"] == build, "different control build")
            row = Inputs(sample["raw"])
            feature, = [f for f in sample["native"]["feature_tree"] if f["name"] == "RecipeFeature"]
            row["observed"] = {k:feature["operation"][k] for k in ("angle1_rad","angle2_rad")}
            if row["signature"] not in signatures:
                signatures.append(row["signature"])
            examples.append(row)
            streams = SldprtArchive.from_bytes(sample["raw"]).streams
            for value in row["values"].values():
                data = streams[value["stream"]]
                start = value["offset"]
                needle = struct.pack("<d", value["value"])
                Require(data[start:start+8] == needle, "unbound angle scalar")
                gaps = {match.start()-start for match in re.finditer(re.escape(needle),data)
                        if match.start() >= start+8}
                deltas = gaps if deltas is None else deltas & gaps
    bindings = Fit(examples)
    Require(set(bindings)=={"angle1_rad","angle2_rad"} and deltas and len(deltas)==1, "ambiguous angle bindings")
    plan = dict(recipe=slot, bindings=bindings, signatures=signatures, build=build,
                pins=registered["plan"]["pins"])
    rule = dict(plan=plan, delta=deltas.pop(), pins=registered["pins"])
    for case in cases:
        for sample in case["samples"]:
            CompareNative("collision", ProjectAngles(rule,sample["raw"],build),sample["native"])
    return dict(status="active",rule=rule)

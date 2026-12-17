# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from CycleContext import Load
from OperationFields import Require
from Records import digest
from RetainedCycle import Clean, ReadBytes, ROOT


def Tangent(settings):
    spec = settings["tangent"]
    raw = ReadBytes(Path(spec["receipt"]))
    Require(sha256(raw).hexdigest() == spec["sha256"], "changed tangent comparison")
    proof = json.loads(raw)
    rule = proof["rule"]
    key = "tangent_propagation@RecipeFeature"
    binding = rule["rules"][key]
    Require(proof["revision"] == spec["revision"] and proof["reader"] == spec["reader_revision"]
            and proof["snapshot"] == settings["snapshot"] and proof["status"] == "verified_projection"
            and proof["request"]["case"]["recipe"] == "fillet-constant"
            and set(rule["rules"]) == {key} and binding["owner"] == "RecipeFeature"
            and binding["field"] == "tangent_propagation"
            and proof["comparison"]["survivors"] == [binding["step"]]
            and len(proof["holdouts"]) >= 3 and proof["discovery"], "unverified tangent comparison")
    seen = set(proof["comparison"]["sources"])
    checkpoints = set(proof["comparison"]["checkpoints"])
    for group in proof["discovery"] + proof["holdouts"]:
        Require(group["checkpoint"] not in checkpoints and len(group["files"]) >= 3,
                "repeated or incomplete switch control")
        checkpoints.add(group["checkpoint"])
        states = set()
        for row in group["files"]:
            value = row["fields"][key]
            Require(type(value) is bool and row["source"] not in seen, "invalid switch evidence")
            states.add(value)
            seen.add(row["source"])
        Require(len(states) == 2, "missing switch contrast")
    return rule


def Index(settings, guard):
    Require(not (guard / "Stop.json").exists()
            and sha256(ReadBytes(guard / "Status.json")).hexdigest() == settings["snapshot"], "owner changed")
    result = {}
    for name in ("learning", "diameter", "precision", "resolved", "switches", "collision"):
        if name not in settings["workers"]:
            continue
        spec = settings["workers"][name]
        progress = Path(spec["progress"])
        if not progress.exists():
            continue
        state = Load(progress)
        if state["status"] != "drained" and not (name == "switches" and state["status"]=="learning"
                                                and state.get("active")):
            continue
        folder = Path(spec["receipts"])
        enabled = Load(folder / "Enabled.json")
        if name == "switches" and state["status"]=="learning":
            enabled = {k:v for k,v in enabled.items() if k in state["active"]}
        Require(set(enabled) == set(state["active"]), "changed rule roster")
        for key, entry in enabled.items():
            Require(Path(key).name == key, "ambiguous rule")
            slot = key
            if name == "resolved":
                parent = Load(Path(settings["workers"]["dimensions"]["progress"]))
                if digest(parent["held"]) != state["trigger"]:
                    continue
                Require(Path(entry["proof"]).name == entry["proof"], "invalid resolution path")
                path = folder / entry["proof"]
                proof = Load(path)["proof"]
                candidate = proof["candidate"]
                Require(sha256(ReadBytes(path)).hexdigest()==entry["sha256"]
                        and candidate["recipe"] == key and candidate["origin"] == parent["held"][key]
                        and candidate["pins"]["runner"] == spec["revision"]
                        and candidate["snapshot"] == settings["snapshot"] and candidate["rule"] == entry["rule"]
                        and proof["holdouts"] and min(proof["holdouts"].values())>=2, "stale resolution")
                rule = entry["rule"]
            elif name == "collision":
                parent=Load(Path(spec["parent"]))
                if parent["status"]!="drained" or digest(parent["outcomes"])!=state["trigger"]:
                    continue
                Require(Path(entry["proof"]).name==entry["proof"],"unsafe experiment proof")
                path=folder/entry["proof"]
                token=path.name.split(".")[0]
                proof=Load(path)
                rule=entry["rule"]
                Require(parent["outcomes"][token]["status"]=="held" and proof["candidate"]==rule
                        and state["snapshot"]==settings["snapshot"]==parent["snapshot"]
                        and rule["pins"]["runner"]==spec["revision"] and len(proof["controls"])>=2
                        and Load(Path(spec["parent"]).parent/"Challenges"/token/"ProgressCaptureRequest.json")["recipe"]==key
                        and sha256(ReadBytes(path)).hexdigest()==entry["receipt"],"stale experiment proof")
            elif name == "switches":
                path = folder / (key+".switches.json")
                proof = Load(path)
                Require(proof["status"]=="active" and proof["holdouts"]>=3
                        and proof["rule"] == entry["rule"] and sha256(ReadBytes(path)).hexdigest()==entry["receipt"]
                        and state["pins"]["runner"]==spec["revision"], "stale switch rule")
                rule = entry["rule"]
                slot = "switch/"+key
            elif name == "precision":
                record = Load(folder / (key + ".json"))
                Require(record["projection"] == entry == state["active"][key] and entry["cases"] >= 6
                        and entry["recovered"] > 0 and entry["candidate"]["pins"]["runner"] == spec["revision"],
                        "missing recovery proof")
                rule = entry["candidate"]
            else:
                report = folder / (key + ".learned.json")
                Require(not (folder / (key + ".withdrawn.json")).exists()
                        and sha256(ReadBytes(report)).hexdigest() == entry["receipt"]
                        and Load(report)["rule"] == entry["rule"] and state["active"][key]["holdouts"] >= 2
                        and state["pins"]["runner"] == spec["revision"], "missing learned proof")
                rule = entry["rule"]
            Require(slot not in result, "duplicate projection")
            result[slot] = dict(worker=name, revision=spec["revision"], rule=digest(rule))
    if "tangent" in settings:
        slot = "switch/fillet-constant"
        Require(slot not in result, "duplicate tangent registration")
        result[slot] = dict(worker="tangent", revision=settings["tangent"]["revision"],
                            rule=digest(Tangent(settings)))
    return dict(snapshot=settings["snapshot"], config=digest(settings), rules=result,
                native_acceptance="not_established")


def Project(config, key, source, build):
    settings = Load(config)
    Clean(ROOT, settings["revision"])
    index = Path(settings["output"]) / "Rules.json"
    registry = Load(index)
    Require(registry == Index(settings, config.parent), "changed research registry")
    item = registry["rules"][key]
    if item["worker"] == "tangent":
        spec = settings["tangent"]
        root = Path(spec["root"]).resolve(strict=True)
        Clean(root, item["revision"])
        script = root / "re/automation/InferenceGrid/Authoring/SwitchReadback.py"
        projected = json.loads(subprocess.check_output([sys.executable, "-B", script, "project",
            spec["receipt"], spec["sha256"], source.resolve(strict=True), build, spec["reader"]], cwd=root))
    else:
        spec = settings["workers"][item["worker"]]
        root = Path(spec["root"])
        args = config.parent / spec["config"]
        script = root / "re/automation/InferenceGrid/Authoring" / spec["script"]
        Require(sha256(ReadBytes(args)).hexdigest() == spec["config_sha256"]
                and script.name in ("LearningPass.py", "RecoverLengths.py", "ResolveHolds.py", "LearnSwitches.py", "ReconcileExperiments.py"), "changed worker")
        Clean(root, item["revision"])
        projected = json.loads(subprocess.check_output([sys.executable, "-B", script, args, key,
                                                      source.resolve(strict=True), build], cwd=root))
    Require(projected["rule"] == item["rule"] and registry == Load(index) == Index(settings, config.parent)
            and Load(config) == settings, "rule changed while reading")
    return projected


if __name__ == "__main__":
    print(json.dumps(Project(Path(sys.argv[1]).resolve(strict=True), sys.argv[2], Path(sys.argv[3]), sys.argv[4]),
                     allow_nan=False))

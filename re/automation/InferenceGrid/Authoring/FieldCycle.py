# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import os
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from zipfile import BadZipFile

from ReplayRetained import Candidates, ReadBytes, ROOT, SourceKey
from RetainedCycle import Clean, Publish
from OperationFields import Examples, Fit, Require, Retained, Verify
from Records import digest


CROSS = "revolve-two-direction"
TEMPLATES = {
    CROSS: {"angle1_rad": "D1", "angle2_rad": "D2"},
    "revolve-midplane": {"angle1_rad": "D1"},
    "draft-neutral": {"angle_rad": "D1"},
    "shell": {"thickness_m": "D1"},
    "chamfer-angle-distance": {"distance1_m": "D1", "angle_rad": "D2"},
    "fillet-constant": {"radius_m": "D1"},
}


def Crossed(config, settings, snapshot, output, cases, rule):
    if any(row[2]["case"]["parameters"]["angle2_deg"] > row[2]["case"]["parameters"]["angle1_deg"]
           for row in cases):
        raise ValueError("use available crossed controls before requesting another capture")
    challenge = output / "CrossedProfile"
    challenge.mkdir(exist_ok=True)
    target = challenge / "Report.json"
    case = dict(recipe=CROSS, parameters=dict(angle1_deg=37.125, angle2_deg=103.375, height_mm=cases[0][2]["case"]["parameters"]["height_mm"]))
    if not target.exists():
        Require(settings.get("crossed_capture_budget") == 1, "fresh challenge unavailable")
        with (challenge / "Request.json").open("x") as stream:
            json.dump(dict(snapshot=snapshot, case=case, rule=digest(rule), examined=len(cases),
                           discriminator="positional angles versus sorted magnitude", stop_after=1), stream)
        subprocess.run([sys.executable, "-B", Path(__file__).with_name("ChallengeCapture.py"),
                        config, challenge], check=True)
    report = json.loads(ReadBytes(target))
    Require(report["verification_mode"] == "fresh_process" and report["case"]["recipe"] == CROSS
            and all(report["case"]["parameters"][k] == v for k,v in case["parameters"].items())
            and report["measurements"]["configured_case"] == report["case"], "wrong challenge")
    sources = {}
    for item in report["archives"]:
        path = Path(item["path"]).resolve(strict=True)
        Require(path.is_relative_to(challenge.resolve()) and path.name == item["file"], "wrong challenge path")
        sources[path.name] = ReadBytes(path)
    rows = Examples(report["measurements"], sources, digest(report))
    Require(any(r["observed"]["angle2_rad"] > r["observed"]["angle1_rad"] for r in rows),
            "challenge did not separate competing rules")
    swapped = dict(rule, bindings={"angle1_rad":"D2", "angle2_rad":"D1"})
    try:
        Verify(swapped, rows)
    except ValueError as exc:
        Require("independent operation mismatch" in str(exc), "invalid negative control")
    else:
        raise ValueError("swapped angle control survived")
    return rows

def Run(config):
    original = ReadBytes(config)
    settings = json.loads(original)
    guard = config.parent
    raw = ReadBytes(guard / "Status.json")
    snapshot = sha256(raw).hexdigest()
    state = json.loads(raw)
    if (state["status"] not in ("failed", "settled") or state["pending_capture_batches"]
            or state.get("reason") != "no eligible progress-qualified successor cohort"):
        return
    reader = Path(settings["reader"]).resolve(strict=True)
    output = Path(settings["output"]).resolve(strict=True)
    pins = settings["pins"]

    def Check():
        if ((guard / "Stop.json").exists() or ReadBytes(config) != original
                or ReadBytes(guard / "Status.json") != raw):
            raise RuntimeError("guard admission changed")
        Clean(ROOT, pins["runner"])
        Clean(reader, pins["reader"])

    Check()
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected reader")
    with closing(sqlite3.connect(output / "Owner.sqlite3", timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        groups, _, sources = Candidates(state, None)
        recipes = defaultdict(list)
        for group in groups.values():
            for row in group:
                recipes[row[2]["case"]["recipe"]].append(row)
        epoch = digest(dict(pins=pins, sources=sources))
        folder = output / epoch
        folder.mkdir(exist_ok=True)
        status = dict(pid=os.getpid(), epoch=epoch, pins=pins, snapshot=snapshot, status="investigating",
                      cases={key:len(rows) for key,rows in recipes.items()}, rules={}, held={},
                      deployed_files=0, native_acceptance="not_established")
        progress = output / "Progress.json"
        Publish(progress, status)
        active = folder / "Active.json"
        plans = {}
        for key in sorted(recipes, key=lambda name:(name != CROSS, name)):
            rows = recipes[key]
            if key not in TEMPLATES and key not in ("extrude-two-direction", "extrude-offset-start",
                                                    "extrude-midplane", "extrude-thin"):
                status["held"][key] = "no independently supported scalar operation schema"
                continue
            Check()
            receipt = folder / (key + ".json")
            if not receipt.exists():
                try:
                    Require(len(rows) >= 4, "insufficient independent cases")
                    training = Retained(rows[0])
                    bindings = TEMPLATES[key] if key in TEMPLATES else Fit(training)
                    Require(bindings, "no unique varying scalar binding")
                    signatures = [item["signature"] for item in training if set(bindings.values()) <= set(item["values"])]
                    Require(len(signatures) == len(training), "missing owned dimension in discovery")
                    plan = dict(recipe=key, bindings=bindings, signatures=list({digest(s):s for s in signatures}.values()),
                                build=training[0]["build"], pins=pins)
                    Publish(folder / (key + ".candidate.json"), plan)
                    trials = [training, Retained(rows[1]), Retained(rows[2])]
                    if key == CROSS:
                        Verify(plan, training)
                        trials.append(Crossed(config, settings, snapshot, output, rows, plan))
                    all_rows = [r for trial in trials for r in trial]
                    Require(len({trial[0]["checkpoint"] for trial in trials}) == len(trials)
                            and len({r["source"] for r in all_rows}) == len(all_rows), "shared evidence")
                    Verify(plan, all_rows)
                    varying = {field:name for field,name in bindings.items()
                               if len({r["observed"][field] for r in all_rows}) >= 2}
                    Require(varying, "constant operation fields")
                    plan = dict(plan, bindings=varying)
                    Check()
                    Publish(receipt, dict(plan=plan, cases=[SourceKey(r) for r in rows[:3]],
                                          measurements=Verify(plan, all_rows)))
                except (ValueError, KeyError, TypeError, OSError, BadZipFile, subprocess.CalledProcessError) as exc:
                    Publish(receipt, dict(error=str(exc), cases=[SourceKey(r) for r in rows[:3]]))
            evidence = json.loads(ReadBytes(receipt))
            if "error" in evidence:
                status["held"][key] = evidence["error"]
            else:
                plan = evidence["plan"]
                Require(plan["pins"] == pins and plan["recipe"] == key, "mismatched operation receipt")
                plans[key] = plan
                status["rules"][key] = dict(bindings=plan["bindings"], tested=len(evidence["measurements"]))
            Publish(progress, status)
        Check()
        Publish(active, plans)
        status["status"] = "applying"
        Publish(progress, status)
        deployed = json.loads(ReadBytes(active))
        for index in range(3, max((len(recipes[k]) for k in deployed), default=0)):
            for key, rule in list(deployed.items()):
                if index >= len(recipes[key]):
                    continue
                Check()
                row = recipes[key][index]
                receipt = folder / (digest(dict(source=SourceKey(row), rule=rule)) + ".json")
                if not receipt.exists():
                    try:
                        decoded = Verify(rule, Retained(row))
                        Check()
                        Publish(receipt, dict(source=SourceKey(row), rule=digest(rule), fields=decoded))
                    except (ValueError, KeyError, TypeError, OSError, BadZipFile) as exc:
                        Publish(receipt, dict(source=SourceKey(row), error=str(exc)))
                evidence = json.loads(ReadBytes(receipt))
                if "error" in evidence:
                    status["held"][key] = evidence["error"]
                    del deployed[key]
                    del status["rules"][key]
                    Publish(active, deployed)
                else:
                    status["deployed_files"] += len(evidence["fields"])
                status["updated"] = time.time()
                Publish(progress, status)
        status["status"] = "drained"
        Publish(progress, status)


if __name__ == "__main__":
    Run(Path(sys.argv[1]).resolve(strict=True))

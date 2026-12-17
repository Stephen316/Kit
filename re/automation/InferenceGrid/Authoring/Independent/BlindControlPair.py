# SPDX-License-Identifier: MIT
"""Prepare two fresh P03 native-name cases for a D1-only owner."""
import json
import math
import subprocess
import sys
from pathlib import Path

from CaseEvidence import ControlTokens
from PlanChallenges import ReadBytes, Require
from ProgressCapture import CaseKey


def States(case):
    params = case["parameters"]
    options = case["options"]
    states = [case]
    for key in params:
        changed = dict(params, **{key: float(params[key]) * 1.1})
        states.append(dict(recipe="P03", parameters=changed, options=options))
    states.append(dict(recipe="P03", parameters=params,
                       options=dict(options, basis="YZ", direction=1, termination="blind")))
    states.append(dict(recipe="P03", parameters=params, options=dict(options, direction=-1)))
    return states


def SelectPair(row, shape, used, claims, revision):
    from InferenceGrid.Authoring.ReadCases import MakeCase
    Require(isinstance(shape, list) and len(shape) == 4 and shape[-1] == ["D1"], "working owner is not D1-only")
    Require(isinstance(revision, str) and len(revision) == 40 and all(c in "0123456789abcdef" for c in revision), "invalid source revision")
    item = row[2]
    Require(item["case"]["recipe"] == "P03" and item["feature"] == "family:extrude:boss-base-extrude", "P03 boss control required")
    mode = json.loads(ReadBytes(row[0] / "AuthoringPlan.json"))["mode"]
    Require(mode == "discovery", "P03 discovery control required")
    blocked = set(used)
    keys = []
    for claim in claims:
        if claim.get("recipe") != "P03":
            continue
        for state in States(claim):
            blocked.update(ControlTokens(state))
            keys.append(CaseKey(state))
    candidates = []
    for index in range(1, 257):
        params = dict(width_mm=40 + index / 8, height_mm=20, depth_mm=10 + index / 4)
        override = dict(application="solidworks", feature=item["feature"], parameters=params,
                        options={"native_depth_name": True})
        selection = MakeCase("solidworks", item["feature"], override, mode, Required=True)
        case = selection["case"]
        states = States(case)
        Require(all(math.isfinite(v) and v > 0 and json.loads(json.dumps(v, allow_nan=False)) == v
                    for state in states for v in state["parameters"].values()), "parameter does not round trip")
        tokens = set().union(*(ControlTokens(state) for state in states))
        statekeys = [CaseKey(state) for state in states]
        if not blocked.isdisjoint(tokens) or any(key in keys for key in statekeys):
            continue
        blocked.update(tokens)
        keys.extend(statekeys)
        candidates.append(dict(identity="solidworks:" + case["id"], mode=mode, override=override,
                               selection=selection, tokens=sorted(tokens)))
        if len(candidates) == 2:
            break
    Require(len(candidates) == 2, "no fresh control pair")
    root = Path(__file__).resolve().parents[5]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    Require(head == revision, "planner checkout revision differs")
    helper = Path(__file__).resolve().with_name("ReplayChallenges.py")
    result = subprocess.run([sys.executable, "-I", "-B", str(helper)], cwd=root,
                            input=json.dumps(dict(revision=revision, cases=candidates), allow_nan=False),
                            text=True, capture_output=True, timeout=120, check=True)
    pins = json.loads(result.stdout)
    Require(len(pins) == len(candidates), "planner did not replay both controls")
    for candidate, pin in zip(candidates, pins, strict=True):
        candidate["capture_plan_digest"] = pin
    return dict(cases=candidates, status="prepared", capture_authorized=False)


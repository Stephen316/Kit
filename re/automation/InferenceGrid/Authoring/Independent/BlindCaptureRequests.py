# SPDX-License-Identifier: MIT
"""Prepare owner requests for four frozen blind controls without dispatch."""
from BlindControlPair import States
from BlindControlResume import RequestKey
from CaseEvidence import ControlTokens
from OperationFields import Require
from ProgressCapture import ValidateRequest
from Records import digest


def Pin(value):
    return isinstance(value, str) and len(value) == 64 and not set(value) - set("0123456789abcdef")


def Prepare(freeze, freeze_pin, snapshot, budget):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    Require(isinstance(freeze, dict) and Pin(freeze_pin) and freeze.get("freeze_sha256") == freeze_pin
            and digest({k:v for k,v in freeze.items() if k != "freeze_sha256"}) == freeze_pin,
            "frozen manifest changed")
    Require(Pin(snapshot) and type(budget) is int and budget >= 0, "invalid snapshot or budget")
    Require(freeze["version"] == 1 and freeze["capture_authorized"] is False
            and set(freeze["roles"]) == {"training", "validation"}, "invalid frozen roles")
    Require(isinstance(freeze["shape"], list) and len(freeze["shape"]) == 4
            and freeze["shape"][-1] == ["D1"], "frozen target is not D1-only")
    used = set()
    requests = {}
    for role in ("training", "validation"):
        candidates = freeze["roles"][role]
        Require(len(candidates) == 2 and len(freeze["case_sha256"][role]) == 2, "incomplete frozen role")
        requests[role] = []
        for index, candidate in enumerate(candidates):
            selected = candidate["selection"]
            case = selected["case"]
            normalized = {k:v for k,v in case.items() if k != "id"}
            Require(digest(case) == freeze["case_sha256"][role][index] and case["id"] == digest(normalized)[:16]
                    and candidate["identity"] == "solidworks:" + case["id"] and candidate["mode"] == "discovery"
                    and selected["application"] == "solidworks" and selected["feature"] == "family:extrude:boss-base-extrude"
                    and Pin(candidate["capture_plan_digest"]), "frozen case or planner pin changed")
            raw = dict(recipe="P03", parameters=normalized["parameters"], options={"native_depth_name": True})
            Require(ValidateSolid(raw) == normalized, "frozen native-name case changed")
            tokens = set().union(*(ControlTokens(state) for state in States(case)))
            Require(tokens == set(candidate["tokens"]) and used.isdisjoint(tokens), "frozen control roles overlap")
            used.update(tokens)
            request = dict(case=raw, feature=selected["feature"], snapshot=snapshot,
                           discriminator=RequestKey(freeze_pin, role, index),
                           capture_plan_digest=candidate["capture_plan_digest"])
            accepted, feature = ValidateRequest(request)
            Require(accepted == raw and feature == selected["feature"], "owner validation changed request")
            requests[role].append(request)
    return dict(freeze=freeze_pin, revision=freeze["revision"], build=freeze["build"], snapshot=snapshot,
                budget=budget, requests=requests, capture_authorized=False, status="prepared")

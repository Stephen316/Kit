# SPDX-License-Identifier: MIT
"""Route a pinned working tangent challenge to one owned topology fixture."""

from hashlib import sha256
import json
from pathlib import Path
import re

from TangentFixtureDispatch import (
    Canonical, Dispatch, ERRORS, FEATURE, RECIPE, Record, Require, SCHEMA, ValidateRequest, WriteNew,
)
from CaseEvidence import ControlTokens
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from InferenceGrid.Authoring.ProgressCapture import Guard, Read, ValidateRequest as ValidateControl
from NativeAcceptance.Records import ReadBytes
from Records import digest

CHALLENGE = "TangentChallenge.json"
REQUEST = "TangentFixtureRequest.json"


def IsDigest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def ReadProposal(learning, challenge, run):
    Require(challenge["status"] == "proposed_inactive" and challenge["capture_authorized"] is False
            and challenge["artifact"] == CHALLENGE and IsDigest(challenge["sha256"]),
            "working tangent challenge is not an inactive pinned proposal")
    raw = ReadBytes(run / CHALLENGE, 1024 * 1024)
    Require(sha256(raw).hexdigest() == challenge["sha256"], "working tangent proposal digest changed")
    plan = json.loads(raw)
    Require(plan["status"] == challenge["status"] and plan["recipe"] == RECIPE
            and plan["baseline"] == learning["baseline"] and IsDigest(plan["baseline"])
            and IsDigest(plan["snapshot"]) and plan["capture_authorized"] is False
            and plan["registry_admission"] is False and plan["native_acceptance"] == "not_established",
            "working tangent proposal scope changed")
    Require(challenge["controls"] == len(plan["controls"]) == 3
            and challenge["owners"] == len(plan["owners"]) > 0, "working tangent proposal is missing controls or owners")

    predictions = {}
    tokens = set()
    for row, variant in zip(plan["controls"], ("baseline", "tangent-chain-off", "baseline"), strict=True):
        request = row["pending_request"]
        Require(row["status"] == "native_ready" and request["snapshot"] == plan["snapshot"]
                and row["feature"] == FEATURE and row["prediction"] is (variant == "baseline"),
                "working tangent control is not ready for its predicted setting")
        case, feature = ValidateControl(request)
        normalized = ValidateSolid(case)
        identity = digest(normalized)
        Require(case == row["case"] and feature == FEATURE and case["options"]["variant"] == variant
                and identity == row["normalized_sha256"] and identity not in predictions
                and row["tokens"] == sorted(ControlTokens(normalized)) and tokens.isdisjoint(row["tokens"]),
                "working tangent control identity or exclusions changed")
        predictions[identity] = row["prediction"]
        tokens.update(row["tokens"])

    owners = {}
    for row in plan["owners"]:
        observed = row["observed"]
        Require(IsDigest(row["source"]) and IsDigest(row["document"]) and type(row["owner"]) is int and row["owner"] > 0
                and type(observed) is bool
                and row["counterexamples"] == [identity for identity, prediction in predictions.items() if prediction != observed],
                "working tangent owner does not have a pinned opposite-setting control")
        owner = row["source"], row["document"], row["owner"]
        Require(owners.setdefault(owner, observed) is observed, "contradictory working tangent owner observations")
    return plan["snapshot"], len(owners), plan["reader"]


def Prepare(run):
    request = dict(schema=SCHEMA, role="native-switch-challenge", width_mm=40, height_mm=25,
                   depth_mm=12, corner_radius_mm=6, fillet_radius_mm=1.25)
    raw = Record(request)
    ValidateRequest(raw)
    path = run / REQUEST
    try:
        WriteNew(path, raw)
    except FileExistsError:
        Require(ReadBytes(path, 1024) == raw, "working tangent fixture request changed")
    return path, sha256(raw).hexdigest()


def Attach(learning, tangent_challenge, run, *, dispatch=False, prepare=Prepare, comparison_artifact=None):
    """Prepare one topology witness from an inactive working challenge and defer to its owner."""
    if not tangent_challenge:
        return None
    result = dict(status="held", capture_authorized=False, registry_admission=False,
                  native_acceptance="not_established")
    try:
        Require(type(dispatch) is bool, "invalid working tangent dispatch mode")
        if tangent_challenge["status"] == "held":
            return dict(result, reason=tangent_challenge.get("reason", "working tangent controls remain held"))
        run = Canonical(run)
        snapshot, owners, reader = ReadProposal(learning, tangent_challenge, run)
        radius_profile = learning["radius_owner"]
        guard_config = Canonical(radius_profile["config"])
        settings = Read(guard_config, radius_profile["sha256"])
        Guard(guard_config, snapshot, FEATURE, RECIPE)
        request, request_pin = prepare(run)
        result.update(artifact=request.name, sha256=request_pin, proposal_sha256=tangent_challenge["sha256"],
                      snapshot=snapshot, owners=owners)
        profile = learning.get("tangent_owner")
        Require(isinstance(profile, dict), "working tangent fixture awaits a dedicated owner")
        Require(type(profile.get("capture_budget")) is int and profile["capture_budget"] == 1,
                "working tangent fixture owner has no fixed capture allowance")
        config = Canonical(profile["config"])
        Require(config == guard_config and profile["sha256"] == radius_profile["sha256"],
                "working tangent fixture owner does not share the proposal guard")
        Require(type(settings.get("tangent_fixture_capture_budget")) is int
                and settings["tangent_fixture_capture_budget"] == 1,
                "working tangent fixture guard has no fixed capture allowance")
        capture = Dispatch(profile, request, request_pin, snapshot,
                           live=dispatch and profile.get("automatic") is True)
        result["capture"] = capture
        if capture.get("report_sha256"):
            from TangentFixtureComparison import Attach as Compare
            kwargs = {"artifact": comparison_artifact} if comparison_artifact else {}
            comparison = Compare(run, profile, snapshot, request_pin, capture, reader, learning["build"],
                                 tangent_challenge["sha256"], **kwargs)
            return dict(result, status=comparison["status"], reason=comparison["reason"], comparison=comparison)
        return dict(result, status=capture["status"], reason=capture.get("reason"))
    except ERRORS as error:
        return dict(result, reason=str(error)[:300])

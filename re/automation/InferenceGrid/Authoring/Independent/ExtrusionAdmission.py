# SPDX-License-Identifier: MIT
"""Audit exact frozen extrusion cases without spending their capture allowance."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from CaseEvidence import ControlTokens
from ExtrusionCounterexamples import TokenDigest
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from PrepareExtrusionCapture import ChallengeBytes
from ProgressCapture import CaseKey, Guard, Read, ValidateRequest, ValidReport, Worktree
from ReconcileCapturePins import Reconcile
from Records import digest
from VerifyRules import CheckFrozen


def ReadDb(path):
    path = Path(path).absolute()
    Require(path.resolve(strict=True) == path, "redirected extrusion evidence ledger")
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, isolation_level=None)


def Claims(config):
    return {path.name: ReadBytes(path) for path in (config.parent / "ProgressCapture").glob("*.json")}


def Allowance(profile, config):
    budget = profile["capture_budget"]
    Require(type(budget) is int and budget >= 0, "invalid fixed extrusion allowance")
    if not profile.get("directory"):
        return dict(status="uninitialized", budget=budget, used=0), {}
    root = Path(profile["directory"])
    Require(root.is_absolute() and root.resolve() == root, "redirected extrusion allowance directory")
    marker = root / "Allowance.json"
    ledger = root / "Allowance.sqlite3"
    if not marker.exists() and not ledger.exists():
        Require(not marker.is_symlink() and not ledger.is_symlink(), "redirected extrusion allowance")
        return dict(status="uninitialized", budget=budget, used=0), {}
    Require(Read(marker) == dict(config=str(config), config_sha256=profile["sha256"], capture_budget=budget),
            "extrusion allowance changed")
    with closing(ReadDb(ledger)) as db:
        rows = db.execute("SELECT identity,intent,case_index,request,folder,state FROM attempts").fetchall()
    Require(len(rows) <= budget, "extrusion allowance exceeded")
    attempts = {identity: (intent, slot, request, folder, status)
                for identity, intent, slot, request, folder, status in rows}
    return dict(status="recorded", budget=budget, used=len(rows), remaining=budget-len(rows)), attempts


def MakeRequest(intent, pin, case, capture):
    recipe = intent["recipe"]
    raw = dict(recipe=recipe, parameters=case["parameters"])
    if recipe == "extrude-offset-start":
        raw["options"] = {"direction": case["options"]["direction"]}
    request = dict(case=raw, snapshot=intent["pins"]["snapshot"],
                   discriminator="Verify frozen extrusion dimensions " + pin)
    selected, feature = ValidateRequest(request)
    code = (
        "import sys,json;sys.path.insert(0,sys.argv[1]);"
        "from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid;"
        "print(json.dumps(ValidateSolid(json.load(sys.stdin))))"
    )
    normalized = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", "-c", code, str(capture / "re/automation")],
        input=json.dumps(selected).encode(), timeout=60,
    ))
    Require(normalized == {key: value for key, value in case.items() if key != "id"},
            "capture normalization differs from frozen extrusion slot")
    identity = sha256(json.dumps(CaseKey(normalized), sort_keys=True).encode()).hexdigest()
    return request, feature, normalized, identity


def InspectClaim(blob, request, normalized, settings, allowance, pin, slot):
    if blob is None:
        return dict(state="reserved_inactive" if allowance is None else "charged_unsealed")
    claim = json.loads(blob)
    directory = Path(claim["folder"])
    Require(directory.is_absolute() and directory.resolve(strict=True) == directory, "redirected extrusion claim folder")
    if (claim["request"] != request or claim["case"] != request["case"] or claim["normalized"] != normalized
            or claim["revision"] != settings["capture_revision"] or claim["host_sha256"] != settings["host_sha256"]):
        return dict(state="foreign_claim", claim_sha256=sha256(blob).hexdigest())
    result = dict(state="claimed_unsealed", claim_sha256=sha256(blob).hexdigest(), folder=str(directory))
    serialized = json.dumps(request, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if allowance is None or allowance[:4] != (pin, slot, serialized, str(directory)):
        return dict(result, state="claim_requires_allowance_recovery")
    path = directory / "Report.json"
    if not path.exists():
        return result
    raw = ReadBytes(path)
    if allowance[4] != "sealed":
        return dict(result, state="report_requires_allowance_recovery", report_sha256=sha256(raw).hexdigest())
    Require(Read(directory / "ProgressCaptureRequest.json") == request
            and dict(Read(directory / "Admission.json"), folder=str(directory)) == claim,
            "extrusion native admission differs from claim")
    report = ValidReport(json.loads(raw), directory, normalized)
    from convert.adapters.solidworks import SldprtArchive

    tokens = {"source:" + digest(claim), "checkpoint:" + digest(report)}
    for archive in report["archives"]:
        data = ReadBytes(Path(archive["path"]))
        file_sha = sha256(data).hexdigest()
        Require(file_sha == archive["sha256"], "extrusion seal archive changed")
        stream = SldprtArchive.from_bytes(data).streams["Contents/Config-0-ResolvedFeatures"]
        Require(stream, "missing extrusion seal resolved stream")
        tokens.update({"archive:" + file_sha, "resolved:" + sha256(stream).hexdigest()})
    Require(ReadBytes(path) == raw, "extrusion native report changed")
    return dict(result, state="sealed", report_sha256=sha256(raw).hexdigest(), evidence_tokens=tokens)


def GuardEvidence(config, snapshot, state, feature, recipe):
    active = []
    for cohort in state["cohorts"]:
        with closing(ReadDb(Path(cohort["run"]) / "Store/ledger.sqlite3")) as db:
            if db.execute("SELECT 1 FROM attempts WHERE ended IS NULL LIMIT 1").fetchone():
                active.append(cohort["name"])
    try:
        Require(Guard(config, snapshot, feature, recipe) == state and not active, "extrusion guard state changed")
    except ValueError as exc:
        status, reason = "held", str(exc)
    else:
        status, reason = "ready", "guard allows owner admission review"
    scopes = sorted(name for name, features in state.get("retained_feature_holds", {}).items() if feature in features)
    return dict(status=status, reason=reason, held_cohorts=scopes, live_controller_attempts=sorted(active))


def Evaluate(profile, intent_path, intent_sha256, reservations_path, registry_path, *, working_reader=None):
    """Check current disjointness and ownership for the two exact intent cases."""
    intent_path = Path(intent_path).absolute()
    raw = ReadBytes(intent_path)
    Require(sha256(raw).hexdigest() == intent_sha256, "frozen extrusion intent changed")
    intent = json.loads(raw)
    recipe = intent["recipe"]
    Require(recipe.startswith("extrude-") and intent["schema"] == 1 and len(intent["cases"]) == 2
            and intent["model"]["recipe"] == recipe and intent["model"]["status"] == "retained_candidate"
            and intent["model_sha256"] == digest(intent["model"]) and intent["capture_authorized"] is False,
            "invalid frozen competing extrusion intent")
    if working_reader is not None:
        Require(intent["source_pins"].get("reader_revision") == digest(working_reader),
                "extrusion intent reader pin changed")
    config = Path(profile["config"]).resolve(strict=True)
    settings = Read(config, profile["sha256"])
    host = Path(settings["host"]).resolve(strict=True)
    host_config = Read(host, settings["host_sha256"])
    Require(host_config["verification_mode"] == "fresh_process" and host_config.get("desktop_workers"),
            "extrusion host is not an independent desktop oracle")
    snapshot = intent["pins"]["snapshot"]
    status = config.parent / "Status.json"
    state = Read(status, snapshot)
    guard_root = Path(state["source_root"]).resolve(strict=True)
    capture = Path(settings["capture_root"]).resolve(strict=True)
    Require(state["source_pin"] == intent["pins"]["capture_revision"], "extrusion guard source changed")

    with closing(ReadDb(reservations_path)) as reservations, closing(ReadDb(registry_path)) as registry:
        versions = [db.execute("pragma data_version").fetchone() for db in (reservations, registry)]
        row = reservations.execute("SELECT payload FROM intents WHERE id=?", (intent_sha256,)).fetchone()
        Require(row is not None and row[0] == raw, "extrusion intent is not durably reserved")
        baseline = intent["pins"]["baseline"]
        payload = registry.execute("SELECT payload FROM frozen WHERE identity=?", (baseline,)).fetchone()
        Require(payload is not None, "missing extrusion baseline")
        frozen = json.loads(payload[0])
        Require(digest(frozen) == baseline and frozen["registry"]["snapshot"] == snapshot
                and Path(frozen["supervisor"]).parent == config.parent, "extrusion baseline differs")
        CheckFrozen(frozen)
        with TemporaryDirectory() as work:
            challenge = Path(work) / "Challenge.json"
            challenge_raw = ChallengeBytes(intent)
            challenge.write_bytes(challenge_raw)
            proof = Reconcile(challenge, sha256(challenge_raw).hexdigest(), guard_root, config, profile["sha256"],
                              intent_path, intent_sha256)
        Require(proof["status"] == "plan_compatible", "extrusion plan compatibility proof failed")
        registered = {token for token, in registry.execute("SELECT DISTINCT token FROM exposure")}
        frozen_exposure = set(intent["exclusion_tokens"])
        expected = intent["source_pins"].get("registry_exposure")
        baseline_matches = expected in (None, TokenDigest(registered)) and registered <= frozen_exposure
        prior = Claims(config)
        allowance, attempts = Allowance(profile, config)
        planned = set()
        for cohort in state["cohorts"]:
            plan = Read(Path(cohort["run"]) / "AuthoringPlan.json", cohort["hashes"]["AuthoringPlan.json"])
            for sample in plan["samples"].values():
                if sample["application"] == "solidworks" and sample["case"]["recipe"] == recipe:
                    planned.update(ControlTokens(sample["case"]))
        peers = set()
        pair_tokens = []
        results = []
        requests = []
        features = set()
        for slot, item in enumerate(intent["cases"]):
            case = item["selection"]["case"]
            tokens = ControlTokens(case)
            Require(case["recipe"] == recipe and tokens == set(item["tokens"]) and peers.isdisjoint(tokens),
                    "extrusion frozen case tokens changed or overlap")
            peers.update(tokens)
            request, feature, normalized, identity = MakeRequest(intent, intent_sha256, case, capture)
            Require(feature == item["selection"]["feature"], "extrusion request feature differs from frozen plan")
            features.add(feature)
            native = InspectClaim(prior.get(identity + ".json"), request, normalized, settings,
                                  attempts.get(identity), intent_sha256, slot)
            other_claims = set()
            for name, blob in prior.items():
                if name == identity + ".json" and native["state"] != "foreign_claim":
                    continue
                other = json.loads(blob)["normalized"]
                if other["recipe"] == recipe:
                    other_claims.update(ControlTokens(other))
            captured = native.pop("evidence_tokens", set())
            all_tokens = tokens | captured
            owners = [reservations.execute("SELECT intent,case_index FROM claims WHERE token=?", (token,)).fetchone()
                      for token in sorted(all_tokens)]
            owned = all(owner == (intent_sha256, slot) for owner in owners)
            overlaps = sorted(all_tokens & (registered | frozen_exposure | planned | other_claims))
            pair_tokens.append(all_tokens)
            results.append(dict(slot=slot, identity=item["identity"], claim_identity=identity,
                                plan_sha256=item["capture_plan_digest"], tokens_sha256=TokenDigest(all_tokens),
                                sealed_evidence_count=len(captured), recipe=recipe, feature=feature,
                                ownership_proven=owned, disjoint=not overlaps, overlap_tokens=overlaps, native=native))
            requests.append(request)
        between_slots = pair_tokens[0] & pair_tokens[1]
        if between_slots:
            for entry in results:
                entry["overlap_tokens"] = sorted(set(entry["overlap_tokens"]) | between_slots)
                entry["disjoint"] = False
        Require(len(features) == 1, "frozen extrusion pair has different owner features")
        feature, = features
        guard = GuardEvidence(config, snapshot, state, feature, recipe)
        blockers = []
        if guard["status"] != "ready":
            blockers.append(guard["reason"])
        if guard["live_controller_attempts"]:
            blockers.append("active controller attempts remain")
        if not baseline_matches:
            blockers.append("frozen extrusion exposure snapshot changed")
        if any(not entry["ownership_proven"] or not entry["disjoint"] for entry in results):
            blockers.append("frozen case ownership lost or overlaps current evidence")
        if any(entry["native"]["state"] not in ("sealed", "reserved_inactive") for entry in results):
            blockers.append("existing native extrusion attempt needs owner recovery")
        pending = [entry["slot"] for entry in results if entry["native"]["state"] == "reserved_inactive"]
        if pending and (allowance["status"] != "recorded" or allowance.get("remaining", 0) < len(pending)):
            blockers.append("no durable extrusion allowance for the pending slots")
        status_name = "held" if blockers else "prepared_inactive" if pending else "sealed_evidence"
        Require(Claims(config) == prior and Read(config, profile["sha256"]) == settings
                and Read(host, settings["host_sha256"]) == host_config and Read(status, snapshot) == state
                and Allowance(profile, config) == (allowance, attempts)
                and GuardEvidence(config, snapshot, state, feature, recipe) == guard
                and [db.execute("pragma data_version").fetchone() for db in (reservations, registry)] == versions
                and ReadBytes(intent_path) == raw
                and all(sha256(ReadBytes(Path(entry["native"]["folder"]) / "Report.json")).hexdigest()
                        == entry["native"]["report_sha256"] for entry in results
                        if "report_sha256" in entry["native"]), "extrusion eligibility inputs changed")
        Worktree(guard_root, state["source_pin"])
        Worktree(capture, settings["capture_revision"])
        return dict(status=status_name, recipe=recipe, intent_sha256=intent_sha256, snapshot=snapshot,
                    role="fresh_validation", plan_replay=digest(proof), guard=guard, cases=results,
                    allowance=allowance, blockers=blockers, capture_authorized=False,
                    pending_request=requests[pending[0]] if pending and not blockers else None,
                    registry_admission=False, native_acceptance="not_established")

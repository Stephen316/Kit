# SPDX-License-Identifier: MIT
"""Spend one fixed allowance on the working crossed-offset control."""

from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from ConditionalCutCycle import ClaimName, Serialize
from ExperimentPlan import Normalize
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProgressCapture import Admit, Guard, Read, Worktree
from Records import digest
from TangentFixtureDispatch import Canonical, WriteNew
from WorkingOffsetChallenge import Database, ERRORS, FEATURE, RECIPE, Roster
from WorkingOffsetComparison import ARTIFACT, PROPOSAL, Attach as Compare, FreezeRequest
from WorkingTangentDispatch import CapturePinned, Present


CHARGE = "OffsetSwitchCharge.json"
SEAL = "OffsetSwitchSeal.json"


def Policy(learning, profile):
    guard = learning["extrusion_owner"]
    config = Canonical(profile["config"])
    Require(config == Canonical(guard["config"]) and profile["sha256"] == guard["sha256"],
            "crossed offset owner does not share the working guard")
    settings = Read(config, profile["sha256"])
    Require(type(profile["capture_budget"]) is int and profile["capture_budget"] == 1
            and type(settings.get("offset_switch_capture_budget")) is int
            and settings["offset_switch_capture_budget"] == 1,
            "crossed offset requires a fixed one-case guard allowance")
    directory = Canonical(profile["directory"])
    Require(directory == Canonical(settings["offset_switch_owner_directory"]) and directory.is_dir()
            and (not guard.get("directory") or directory != Path(guard["directory"]).absolute()),
            "crossed offset allowance directory differs from the guard owner")
    policy = dict(version=1, config=str(config), config_sha256=profile["sha256"], directory=str(directory),
                  budget=1, baseline=learning["baseline"], build=learning["build"])
    return directory, config, settings, policy


def CompareStaged(learning, challenge, run, save, digest_file, proposal_bytes, proposal_pin):
    Require(sha256(proposal_bytes).hexdigest() == proposal_pin, "crossed offset proposal changed")
    with TemporaryDirectory(prefix="OffsetComparison-", dir=run.parent) as stage:
        stage = Path(stage)
        path = stage / PROPOSAL
        WriteNew(path, proposal_bytes)
        proposal = dict(path=str(path), sha256=proposal_pin)
        pinned = dict(learning, offset_candidates=dict(learning["offset_candidates"], proposal=proposal))
        summary = Compare(pinned, challenge, stage, save, digest_file)
        Require("sha256" in summary, summary["reason"])
        raw = ReadBytes(stage / ARTIFACT, 16 * 1024 * 1024)
        Require(sha256(raw).hexdigest() == summary["sha256"], "crossed offset comparison receipt changed")
        return summary, json.loads(raw)


def Publish(run, save, digest_file, summary, comparison):
    path = run / ARTIFACT
    prior = json.loads(ReadBytes(path)) if Present(path) else None
    if prior and prior.get("report_sha256"):
        Require(prior == comparison, "existing crossed offset comparison is sealed to other evidence")
    elif prior != comparison:
        save(path, comparison)
    return dict(summary, sha256=digest_file(path))


def CheckNative(config, policy, settings, snapshot):
    Read(config, policy["config_sha256"])
    host = Read(Canonical(settings["host"]), settings["host_sha256"])
    Require(host["verification_mode"] == "fresh_process" and host.get("desktop_workers"),
            "crossed offset requires a desktop oracle and independent reopen")
    Worktree(Canonical(settings["capture_root"]), settings["capture_revision"])
    Guard(config, snapshot, FEATURE, RECIPE)


def Watch(stack, learning, run, config, settings):
    roots = {run.parent.parent / "Rules/ExtrusionIntents"}
    if learning.get("extrusion_intents"):
        roots.add(Path(learning["extrusion_intents"]))
    profile = learning["extrusion_owner"]
    if profile.get("directory"):
        roots.add(Path(profile["directory"]) / "Rules/ExtrusionIntents")
    reservations = [Path(path / "Reservations.sqlite3").absolute() for path in roots]
    fields = config.parent / "FieldCycle.json"
    initial = ReadBytes(fields)
    ctx = SimpleNamespace(guard=config.parent, fields=json.loads(initial), config=settings)
    roster = Roster(ctx, profile, reservations)
    databases = []
    for path in (*roster[2], Path(learning["store"]).absolute() / "Exposure.sqlite3"):
        Database(stack, path, databases)

    def Recheck():
        Require(ReadBytes(fields) == initial and Roster(ctx, profile, reservations) == roster
                and all(db.execute("PRAGMA data_version").fetchone() == before for db, before in databases),
                "crossed offset exposure or ownership changed during dispatch")

    return Recheck


def Resume(learning, challenge, run, save, digest_file, directory, config, settings, policy, write_seal):
    charge_path = directory / CHARGE
    raw = ReadBytes(charge_path, 2 * 1024 * 1024)
    charge = json.loads(raw)
    proposal_bytes = charge["proposal"].encode("utf-8")
    proposal = json.loads(proposal_bytes)
    candidate = learning["offset_candidates"]
    proposal_pin = charge["proposal_sha256"]
    request = FreezeRequest(proposal, proposal_pin, candidate["sha256"], policy["config_sha256"], settings["pins"]["reader"])
    normalized = charge["normalized"]
    Require(charge["policy"] == policy and request == charge["request"]
            and digest(normalized) == proposal["normalized_sha256"], "crossed offset charge pins changed")
    folder = directory / "Capture"
    claim = config.parent / "ProgressCapture" / ClaimName(normalized)

    def Owned():
        if Present(folder):
            Canonical(folder)
        if not Present(claim):
            return False
        expected = Admit(request["case"], request, normalized, settings["capture_revision"], settings["host_sha256"])
        Require(Canonical(folder) == folder and Read(claim) == dict(expected, folder=str(folder))
                and Read(folder / "ProgressCaptureRequest.json") == request and Read(folder / "Admission.json") == expected,
                "crossed offset native claim is outside its charged slot")
        return True

    Owned()
    summary, comparison = CompareStaged(learning, challenge, run, save, digest_file, proposal_bytes, proposal_pin)
    Require(ReadBytes(charge_path, 2 * 1024 * 1024) == raw, "crossed offset charge changed during comparison")
    owned = Owned()
    report_pin = comparison.get("report_sha256")
    seal = directory / SEAL
    if report_pin is None:
        Require(not Present(seal) and (owned or not Present(folder / "Report.json")),
                "charged crossed offset report lost its owner or seal")
        return dict(Publish(run, save, digest_file, summary, comparison), dispatch=dict(status="held", attempts=1,
                    reason="charged crossed offset slot awaits a sealed report or owner recovery"))
    Require(owned and sha256(ReadBytes(folder / "Report.json", 16 * 1024 * 1024)).hexdigest() == report_pin,
            "sealed crossed offset report differs from the charged slot")
    evidence = dict(charge_sha256=sha256(raw).hexdigest(), report_sha256=report_pin)
    if write_seal:
        try:
            WriteNew(seal, Serialize(evidence))
        except FileExistsError:
            pass
    if Present(seal):
        Require(Read(seal) == evidence, "sealed crossed offset report changed")
    return dict(Publish(run, save, digest_file, summary, comparison),
                dispatch=dict(status="sealed", attempts=1, report_sha256=report_pin))


def Launch(learning, challenge, run, save, digest_file, directory, config, settings, policy):
    candidate = learning["offset_candidates"]
    spec = candidate.get("proposal")
    if spec is None:
        Require(challenge["artifact"] == PROPOSAL, "wrong crossed offset proposal artifact")
        spec = dict(path=str(run / PROPOSAL), sha256=challenge["sha256"])
    proposal_bytes = ReadBytes(Canonical(spec["path"]), 1024 * 1024)
    proposal_pin = spec["sha256"]
    Require(sha256(proposal_bytes).hexdigest() == proposal_pin, "crossed offset proposal changed")
    proposal = json.loads(proposal_bytes)
    with ExitStack() as stack:
        recheck = Watch(stack, learning, run, config, settings)
        CheckNative(config, policy, settings, proposal["snapshot"])
        summary, comparison = CompareStaged(learning, challenge, run, save, digest_file, proposal_bytes, proposal_pin)
        request = comparison.get("frozen_request")
        if request is None:
            Require(not comparison.get("report_sha256"), "sealed crossed offset report has no allowance charge")
            return dict(Publish(run, save, digest_file, summary, comparison),
                        dispatch=dict(status="held", reason=comparison["reason"]))
        normalized = Normalize(SimpleNamespace(config=settings), request["case"])
        expected = FreezeRequest(proposal, proposal_pin, candidate["sha256"], policy["config_sha256"], settings["pins"]["reader"])
        claim = config.parent / "ProgressCapture" / ClaimName(normalized)
        Require(request == expected and digest(normalized) == proposal["normalized_sha256"]
                and not Present(claim) and not any(directory.iterdir()),
                "crossed offset allowance is occupied or its normalized request changed")
        CheckNative(config, policy, settings, proposal["snapshot"])
        recheck()
        charge = dict(policy=policy, proposal=proposal_bytes.decode("utf-8"), proposal_sha256=proposal_pin,
                      request=request, normalized=normalized)
        charge_path = directory / CHARGE
        WriteNew(charge_path, Serialize(charge))
        CheckNative(config, policy, settings, proposal["snapshot"])
        recheck()
        Require(ReadBytes(charge_path, 2 * 1024 * 1024) == Serialize(charge), "crossed offset charge changed before launch")
        folder = directory / "Capture"
        folder.mkdir()
        Canonical(folder)
        CapturePinned(config, policy["config_sha256"], folder, request)
    return Resume(learning, challenge, run, save, digest_file, directory, config, settings, policy, True)


def Attach(learning, offset_challenge, run, save, digest_file, *, dispatch=False):
    """Consume the sealed offset report and dispatch only with explicit owner opt-in."""
    if not learning.get("offset_candidates") or not offset_challenge:
        return None
    profile = learning.get("offset_switch_owner")
    active = False
    try:
        Require(type(dispatch) is bool, "invalid crossed offset dispatch mode")
        if profile:
            active = Present(Path(profile["directory"]) / CHARGE)
            directory, config, settings, policy = Policy(learning, profile)
            launch = dispatch and profile.get("automatic") is True
            if active:
                return Resume(learning, offset_challenge, run, save, digest_file, directory, config, settings, policy, launch)
            if launch:
                active = True
                return Launch(learning, offset_challenge, run, save, digest_file, directory, config, settings, policy)
            reason = "crossed offset dispatch requires explicit opt-in"
        else:
            reason = "crossed offset awaits a fixed guard owner allowance"
    except ERRORS as error:
        reason = str(error)[:350]
        if active:
            return dict(status="held", reason=reason, capture_authorized=False, registry_admission=False,
                        dispatch=dict(status="held", reason=reason))
    summary = Compare(learning, offset_challenge, run, save, digest_file)
    return dict(summary, dispatch=dict(status="held", reason=reason))

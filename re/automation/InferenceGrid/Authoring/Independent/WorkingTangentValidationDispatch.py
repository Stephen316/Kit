# SPDX-License-Identifier: MIT
"""Resume independent tangent holdouts through their fixed native owner."""

from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProgressCapture import Read
from TangentFixtureDispatch import Canonical
from WorkingOffsetChallenge import Database, ERRORS
from WorkingOffsetValidationDispatch import (
    Advance, CheckQualification as Stage, Discovery, FrozenPlan as Plan, Publish as PublishProof, SLOTS,
)
from WorkingTangentDispatch import CapturePinned, NativeCheck, Present
from WorkingTangentQualification import ARTIFACT, CHALLENGE, COMPARISON, PLAN, PLAN_PIN, Attach as Qualify, HoldoutRequest


ALLOWANCE = "TangentValidationAllowance.json"
LEDGER = "TangentValidationAttempts.sqlite3"
LABEL = "tangent validation"


def Policy(learning, profile):
    radius = learning["radius_owner"]
    config = Canonical(profile["config"])
    Require(config == Canonical(radius["config"]) and profile["sha256"] == radius["sha256"],
            "tangent validation owner does not share the working guard")
    settings = Read(config, profile["sha256"])
    Require(type(profile["capture_budget"]) is int and profile["capture_budget"] == len(SLOTS)
            and type(settings.get("tangent_validation_capture_budget")) is int
            and settings["tangent_validation_capture_budget"] == len(SLOTS),
            "tangent validation requires a fixed three-case guard allowance")
    directory = Canonical(profile["directory"])
    prior = (radius, learning.get("tangent_switch_owner") or {}, learning.get("tangent_owner") or {})
    reserved = {Path(p["directory"]).resolve() for p in prior if p.get("directory")}
    Require(directory == Canonical(settings["tangent_validation_owner_directory"]) and directory.is_dir()
            and directory not in reserved, "tangent validation allowance directory differs from the guard owner")
    policy = dict(version=1, config=str(config), config_sha256=profile["sha256"], directory=str(directory),
                  budget=len(SLOTS), baseline=learning["baseline"], build=learning["build"])
    return directory, config, settings, policy


def Watch(stack, learning, run, config, settings):
    guard = config.parent
    profile = learning["radius_owner"]
    radius = Path(profile["directory"]).absolute() / "Frozen.json" if profile.get("directory") else None
    databases = []
    Database(stack, Path(learning["store"]).absolute() / "Exposure.sqlite3", databases)

    def Pins():
        paths = {guard / "FieldCycle.json", *sorted((guard / "ProgressCapture").glob("*.json"))}
        if radius is not None and Present(radius):
            paths.add(radius)
        return {path: sha256(ReadBytes(path)).hexdigest() for path in paths}

    original = Pins()

    def Recheck():
        Require(all(db.execute("PRAGMA data_version").fetchone() == before for db, before in databases)
                and Pins() == original, "tangent validation exposure or ownership changed during dispatch")

    return Recheck


def CheckQualification(learning, run, save, digest_file, discovery):
    return Stage(learning, run, save, digest_file, discovery, qualify=Qualify, comparison=COMPARISON,
                 challenge=CHALLENGE, artifact=ARTIFACT, label="tangent")


def FrozenPlan(qualification, run, config, settings, policy):
    return Plan(qualification, run, config, settings, policy, folder="TangentValidation", filename=PLAN,
                marker=PLAN_PIN, holdout=HoldoutRequest, label=LABEL)


def Publish(run, save, digest_file, summary, full, dispatch):
    return PublishProof(run, save, digest_file, summary, full, dispatch, artifact=ARTIFACT, label="tangent")


def CheckNative(config, policy, settings, snapshot):
    NativeCheck(Path(policy["directory"]), config, settings, dict(policy=policy, snapshot=snapshot), initialized=False)


def Attach(learning, tangent_comparison, run, save, digest_file, *, dispatch=False):
    """Continue the same tangent validation allowance after a working run restarts."""
    profile = learning.get("tangent_validation_owner")
    active = False
    try:
        Require(type(dispatch) is bool, "invalid tangent validation dispatch mode")
        if profile:
            directory = Path(profile["directory"])
            active = Present(directory / ALLOWANCE) or Present(directory / LEDGER)
            directory, config, settings, policy = Policy(learning, profile)
            launch = dispatch and profile.get("automatic") is True
            if active or launch:
                active = True
                discovery = None if Present(directory / ALLOWANCE) else Discovery(
                    run, tangent_comparison, comparison=COMPARISON, challenge=CHALLENGE, label="tangent")
                return Advance(learning, run, save, digest_file, directory, config, settings, policy, discovery, launch,
                               adapter=sys.modules[__name__])
            reason = "tangent validation dispatch requires explicit opt-in"
        else:
            reason = "tangent validation awaits a fixed guard owner allowance"
    except ERRORS as error:
        reason = str(error)[:350]
        if active:
            return dict(status="held", reason=reason, capture_authorized=False, registry_admission=False,
                        dispatch=dict(status="held", reason=reason))
    summary = Qualify(learning, tangent_comparison, run, save, digest_file)
    return dict(summary, dispatch=dict(status="held", reason=reason)) if summary else None

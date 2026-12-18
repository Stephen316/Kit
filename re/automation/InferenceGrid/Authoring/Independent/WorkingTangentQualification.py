# SPDX-License-Identifier: MIT
"""Reserve and replay independent qualification for the typed saved fillet switch."""

from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaseEvidence import ControlTokens
from ConditionalCutCycle import Serialize
from ExperimentPlan import Admission, Normalize
from LearnSwitches import Observe
from NativeAcceptance.Records import ReadBytes
from OperationFields import Examples, Require
from ProgressCapture import Worktree
from Records import digest
from ReplayRetained import Candidates
from SwitchCounterexamples import ValidateGroups
from TangentFixtureDispatch import Canonical, WriteNew
from VerifyRules import CheckFrozen
from WorkingOffsetChallenge import Database, ERRORS, ReadTracked
from WorkingOffsetComparison import LoadReport, Sha
from WorkingOffsetQualification import DiscoveryFields
from WorkingTangentComparison import (
    ARTIFACT as COMPARISON, CHALLENGE, Compare, Discovery, Excluded, FIELD, FEATURE, FreezeControls,
    HistoricalSurvivor, OWNER, RECIPE, STREAM, VerifyToggle,
)
from WorkingTangentDispatch import LEDGER, MARKER, Present


ARTIFACT = "TangentQualification.json"
PLAN = "TangentValidationPlan.json"
PLAN_PIN = "TangentValidationPin.json"
VARIANTS = ("tangent-chain-off", "baseline", "tangent-chain-off")
TYPED_OWNER = dict(class_name="Fillet_c", field="f81c", encoding="u8", stream=STREAM, length=1)


def VerifyOwners(rows):
    Require(rows, "tangent validation has no typed saved owners")
    for row in rows:
        Require(Sha(row["source"]) and "fields" in row, "tangent readback lacks typed owner evidence")
        fields = row["fields"]
        flag = fields["tangent_propagation"]
        Require(fields["owner_name"] == OWNER and type(fields["owner_id"]) is int and fields["owner_id"] > 0
                and all(flag[key] == expected for key, expected in TYPED_OWNER.items()) and type(flag["value"]) is bool
                and 0 < flag["owner_offset"] < flag["radial_offset"] < flag["radial_end"] <= flag["preceding_list_offset"]
                < flag["offset"] < flag["owner_end"], "tangent readback lacks the exact typed fillet member")


def ReadDiscovery(learning, run, supplied, ctx, pins):
    owner = learning.get("tangent_switch_owner")
    directory = Canonical(owner["directory"]) if owner else None
    if directory is not None:
        marker = directory / MARKER
        allowance = ReadTracked(marker, pins)
        path = Canonical(directory / CHALLENGE)
        pin = allowance["freeze"]["proposal"]
        Require(allowance["freeze"] == supplied["freeze"] and allowance["snapshot"] == supplied["snapshot"],
                "tangent discovery does not match the fixed owner scope")
    else:
        candidate = learning["tangent_candidates"]
        spec = candidate.get("proposal") or dict(path=str(run / CHALLENGE), sha256=supplied["proposal_sha256"])
        path, pin = Canonical(spec["path"]), spec["sha256"]
    Require(pin == supplied["proposal_sha256"], "tangent discovery proposal differs from its comparison")
    plan = ReadTracked(path, pins, pin)
    claim_slots = []
    for claim_path in (ctx.guard / "ProgressCapture").glob("*.json"):
        claim = ReadTracked(claim_path, pins)
        took = claim.get("request", {}).get("switch_freeze")
        if not isinstance(took, dict):
            continue
        slot = took.get("slot")
        if type(slot) is int and slot in range(len(VARIANTS)) and took == dict(supplied["freeze"], slot=slot):
            if Present(Path(claim["folder"]) / "Report.json"):
                claim_slots.append(slot)
    Require(sorted(claim_slots) == list(range(len(VARIANTS))),
            "tangent discovery did not independently replay three sealed pre-capture claims")
    checked = Compare(learning, path, pin)
    Require(DiscoveryFields(checked) == DiscoveryFields(supplied) and checked["status"] == "compared"
            and not checked["typed_disagreements"] and len(checked["reports"]) == len(VARIANTS),
            "tangent discovery did not independently replay")
    VerifyOwners(checked["typed"])
    controls, _ = FreezeControls(plan, ctx, checked["freeze"])
    receipts = [LoadReport(ctx, request, normal, pins, label="tangent discovery") for request, normal, _, _ in controls]
    Require(all(report is not None for _, _, report in receipts)
            and [pins[path] for _, path, _ in receipts] == checked["reports"], "tangent discovery report custody changed")
    if directory is not None:
        ledger = Canonical(directory / LEDGER)
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True, isolation_level=None)) as db:
            charges = db.execute("SELECT slot, request, report FROM calls ORDER BY slot").fetchall()
            stamp = db.execute("SELECT pin FROM allowance").fetchall()
        Require(stamp == [(pins[marker],)] and allowance["requests"] == [r[0] for r in controls]
                and charges == [(slot, Serialize(request), expected)
                                for slot, ((request, _, _, _), expected) in enumerate(zip(controls, checked["reports"], strict=True))]
                and all(path.parent == directory / str(slot) for slot, (_, path, _) in enumerate(receipts)),
                "tangent discovery reports are outside their sealed allowance")
    return plan, [report for _, _, report in receipts]


def RawCase(radius, variant):
    return dict(recipe=RECIPE, parameters=dict(radius_mm=radius), options=dict(variant=variant))


def Choose(ctx, state, excluded):
    cases = []
    used = set(excluded)
    for variant in VARIANTS:
        for index in range(6237, 45000, 173):
            case = RawCase(index / 10000, variant)
            normalized = ValidateSolid(case)
            tokens = ControlTokens(normalized)
            if not used.isdisjoint(tokens):
                continue
            request = dict(case=case, snapshot=ctx.snapshot, discriminator="independently validate the saved tangent switch across radius and inch-display edits")
            status, reason = Admission(ctx, request, state)
            if status == "held":
                return None, reason
            if status == "native_ready":
                Require(Normalize(ctx, case) == normalized, "capture compiler changed the tangent validation case")
                cases.append(dict(request=request, normalized=digest(normalized), tokens=sorted(tokens)))
                used.update(tokens)
                break
        else:
            return None, "no unused reviewed tangent validation controls remain"
    return cases, None


def HoldoutRequest(plan, slot, ctx):
    row = plan["cases"][slot]
    request = row["request"]
    raw = request["case"]
    radius = raw["parameters"]["radius_mm"]
    Require(type(radius) in (int, float) and radius == round(radius * 10000) / 10000
            and round(radius * 10000) in range(6237, 45000, 173)
            and raw == RawCase(radius, VARIANTS[slot]) and request["snapshot"] == ctx.snapshot,
            "tangent validation request is outside the frozen radius and switch scope")
    normal = Normalize(ctx, raw)
    Require(digest(normal) == row["normalized"] and sorted(ControlTokens(normal)) == row["tokens"],
            "tangent validation normalized control changed")
    return dict(request, tangent_validation=dict(role="independent_validation", reservation=digest(plan), slot=slot)), normal


def Measure(reader, captures, requests, discovery, build, excluded, pins):
    from convert.adapters.solidworks import SldprtArchive

    groups, files, observations = [], [], {}
    owners = {(row["pid"], row["created"]) for report in discovery for row in report["native_owners"]}
    Require(len(owners) == 2 * len(discovery), "tangent discovery reused a native process")
    consumed = set()
    for slot, ((claim, path, report), (request, _)) in enumerate(zip(captures, requests, strict=True)):
        fresh = {(row["pid"], row["created"]) for row in report["native_owners"]}
        Require(len(fresh) == 2 and owners.isdisjoint(fresh), "tangent validation reused a native process")
        owners.update(fresh)
        VerifyToggle(report, VARIANTS[slot] == "baseline", request["case"]["parameters"]["radius_mm"])
        raw_files = {}
        checkpoint = digest(report)
        tokens = {"checkpoint:" + checkpoint, "checkpoint:" + pins[path], "source:" + digest(ReadTracked(claim, pins))}
        for saved in report["archives"]:
            source = Canonical(saved["path"])
            raw = ReadBytes(source, 64 * 1024 * 1024)
            pin = saved["sha256"]
            Require(sha256(raw).hexdigest() == pin, "tangent validation archive changed")
            pins[source] = pin
            tokens.update({"archive:" + pin, "resolved:" + sha256(SldprtArchive.from_bytes(raw).require(STREAM)).hexdigest()})
            raw_files[saved["file"]] = raw
            files.append(saved)
        Require((excluded | consumed).isdisjoint(tokens), "tangent validation archive or checkpoint was previously exposed")
        consumed.update(tokens)
        samples = Examples(report["measurements"], raw_files, checkpoint, observer=Observe)
        observations.update({row["source"]: row["truth"][OWNER][FIELD.split("@", 1)[0]] for row in samples})
        groups.append(samples)
    ValidateGroups(groups, build)
    child = HERE / "WorkingTangentComparison.py"
    typed = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(child), "typed"],
                                              input=json.dumps([reader, files]).encode(), timeout=120))
    VerifyOwners(typed)
    Require([row["source"] for row in typed] == [saved["sha256"] for saved in files]
            and all(row["fields"]["tangent_propagation"]["value"] is observations[row["source"]] for row in typed),
            "typed tangent member differs from independent native readback")
    return typed, consumed


def Qualification(learning, run, comparison_pin):
    pins = {}
    result = dict(status="held", role="independent_validation", capture_authorized=False,
                  registry_admission=False, publication=False, native_acceptance="not_established")
    comparison = ReadTracked(run / COMPARISON, pins, comparison_pin)
    if comparison["status"] != "compared" or not comparison.get("reports"):
        return dict(result, reason="independent tangent validation awaits successful sealed discovery")
    profile = learning["radius_owner"]
    config = Canonical(profile["config"])
    settings = ReadTracked(config, pins, profile["sha256"])
    snapshot = comparison["snapshot"]
    state = ReadTracked(config.parent / "Status.json", pins, snapshot)
    ctx = SimpleNamespace(guard=config.parent, snapshot=snapshot, config=settings, path=config,
                          fields=ReadTracked(config.parent / "FieldCycle.json", pins), output=Path(settings["output"]))
    proposal, discovery = ReadDiscovery(learning, run, comparison, ctx, pins)
    candidate = learning["tangent_candidates"]
    candidate_pin = candidate["sha256"]
    frozen_case = ReadTracked(Canonical(candidate["path"]), pins, candidate_pin)
    gap, history, sources, catalogue, known, reserved = Discovery(frozen_case, state)
    if candidate.get("survivors"):
        _, consumed = HistoricalSurvivor(candidate["survivors"], pins, candidate_pin, snapshot, settings["pins"]["reader"],
                                          learning["build"], gap, known, reserved)
        history.update(consumed)
    scope = dict(version=1, baseline=learning["baseline"], build=learning["build"], snapshot=snapshot,
                 config=profile["sha256"], capture_revision=settings["capture_revision"],
                 discovery=digest(DiscoveryFields(comparison)), reports=comparison["reports"],
                 reader=proposal["reader"], owner=TYPED_OWNER)
    directory = run.parent.parent / "Rules" / "TangentValidation" / digest(scope)
    plan_path = directory / PLAN
    marker = directory / PLAN_PIN
    Require(directory.resolve() == directory.absolute(), "tangent validation reservation directory was redirected")

    def Claims():
        return tuple(sorted((ctx.guard / "ProgressCapture").glob("*.json")))

    with ExitStack() as stack:
        databases = []
        db = Database(stack, Path(learning["store"]).absolute() / "Exposure.sqlite3", databases)
        raw, = db.execute("SELECT payload FROM frozen WHERE identity=?", (scope["baseline"],)).fetchone() or (None,)
        Require(raw is not None, "tangent validation lacks frozen exposure")
        frozen = json.loads(raw)
        Require(digest(frozen) == scope["baseline"] and frozen["registry"]["snapshot"] == snapshot
                and Path(frozen["supervisor"]).parent == ctx.guard, "tangent validation exposure scope changed")
        CheckFrozen(frozen)
        claims = Claims()
        plan, frozen_pin = None, None
        if Present(marker) or Present(plan_path):
            frozen_pin = ReadTracked(marker, pins)
            Require(frozen_pin["scope"] == digest(scope), "tangent reservation belongs to another discovery")
            if Present(plan_path):
                plan = ReadTracked(plan_path, pins, frozen_pin["plan_sha256"])
        if plan is not None:
            Require(plan["scope"] == scope and len(plan["cases"]) == len(VARIANTS), "tangent validation reservation changed")
        requests = [HoldoutRequest(plan, slot, ctx) for slot in range(len(VARIANTS))] if plan else []
        captures = [LoadReport(ctx, case, normal, pins, label="tangent validation") for case, normal in requests]
        excluded, reservation = Excluded(state, db, claims, {path for path, _, _ in captures}, profile, pins)
        excluded |= history | set(comparison["evidence_tokens"]) | {"archive:" + row["source"] for row in proposal["owners"]}

        def Recheck():
            CheckFrozen(frozen)
            Require(Claims() == claims and all(db.execute("PRAGMA data_version").fetchone() == before for db, before in databases)
                    and all(sha256(ReadBytes(path)).hexdigest() == pin for path, pin in pins.items())
                    and Candidates(state, sources)[2] == catalogue
                    and (reservation is None or Present(reservation) == (reservation in pins)),
                    "tangent validation inputs changed")
            Worktree(Canonical(settings["capture_root"]), scope["capture_revision"])
            Worktree(Canonical(settings["reader"]), settings["pins"]["reader"])

        if plan is None:
            cases, reason = Choose(ctx, state, excluded)
            if cases is None:
                Recheck()
                return dict(result, reason=reason)
            plan = dict(scope=scope, cases=cases)
            raw = Serialize(plan)
            identity = dict(scope=digest(scope), plan_sha256=sha256(raw).hexdigest())
            Require(frozen_pin is None or frozen_pin == identity, "interrupted tangent validation reservation cannot be reconstructed")
            Recheck()
            directory.mkdir(parents=True, exist_ok=True)
            Canonical(directory)
            if frozen_pin is None:
                try:
                    WriteNew(marker, Serialize(identity))
                except FileExistsError:
                    pass
            Require(ReadTracked(marker, pins) == identity, "conflicting tangent validation reservation")
            try:
                WriteNew(plan_path, raw)
            except FileExistsError:
                pass
            Require(ReadTracked(plan_path, pins, identity["plan_sha256"]) == plan, "conflicting tangent validation plan")
            requests = [HoldoutRequest(plan, slot, ctx) for slot in range(len(VARIANTS))]
            captures = [(None, None, None) for _ in VARIANTS]
        planned = set()
        for _, case in requests:
            tokens = ControlTokens(case)
            Require((excluded | planned).isdisjoint(tokens), "tangent validation case overlaps discovery or another owner")
            planned.update(tokens)
        result.update(plan=dict(path=str(plan_path), sha256=pins[plan_path]), scope=scope)
        if all(report is not None for _, _, report in captures):
            typed, tokens = Measure(scope["reader"], captures, requests, discovery, scope["build"], excluded | planned, pins)
            Recheck()
            return dict(result, status="qualified_typed_switch", reason="three disjoint native holdouts matched the typed tangent member",
                        reports=[pins[path] for _, path, _ in captures], typed=typed, evidence_tokens=sorted(tokens | planned))
        pending = []
        for slot, ((claim, _, report), (request, _)) in enumerate(zip(captures, requests, strict=True)):
            if claim in claims:
                status, reason = ("sealed", None) if report is not None else ("awaiting_report", None)
            else:
                status, reason = Admission(ctx, request, state)
            pending.append(dict(slot=slot, status=status, reason=reason, request=request if status == "native_ready" else None))
        Recheck()
        return dict(result, reason="independent tangent validation awaits three sealed native holdouts", controls=pending)


def Attach(learning, tangent_comparison, run, save, digest_file):
    if not tangent_comparison:
        return None
    base = dict(status="held", capture_authorized=False, registry_admission=False)
    try:
        path = run / COMPARISON
        pin = tangent_comparison.get("sha256")
        if tangent_comparison["status"] != "compared" or not pin:
            raw = ReadBytes(path) if Present(path) else b"{}"
            if json.loads(raw).get("status") != "compared":
                return dict(base, reason="independent tangent validation awaits successful sealed discovery")
            pin = sha256(raw).hexdigest()
        child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                               input=json.dumps([learning, str(run), pin], allow_nan=False).encode(), capture_output=True, timeout=600)
        if child.returncode:
            lines = child.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError(lines[-1][:350] if lines else "independent tangent validation failed")
        result = json.loads(child.stdout)
        path = run / ARTIFACT
        prior = json.loads(ReadBytes(path)) if Present(path) else None
        if prior and prior.get("reports"):
            Require(result == prior, "sealed tangent qualification changed")
        elif prior != result:
            save(path, result)
        return dict(base, status=result["status"], reason=result["reason"], artifact=path.name, sha256=digest_file(path))
    except ERRORS as error:
        return dict(base, reason=str(error)[:350])


if __name__ == "__main__":
    learning, run, pin = json.load(sys.stdin)
    print(json.dumps(Qualification(learning, Path(run), pin), allow_nan=False))

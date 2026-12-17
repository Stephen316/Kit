# SPDX-License-Identifier: MIT
"""Plan and audit independent P04 requests against the unchanged capture owner."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from ConditionalChallenge import CutTokens
from ConditionalCutCycle import CaseExclusions, ClaimName, LoadScope, ReadFreeze, SCOPE
from ExtrusionCounterexamples import TokenDigest
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from P04CaptureRequest import BuildP04Request, FEATURE, Sha256
from ProgressCapture import Guard, Read, ValidateRequest, Worktree
from QualifiedRead import Candidates, LoadProof, ROOT
from Records import digest
from WorkingCut import IsCut, PlanWorkingCut


def GuardDecision(config, snapshot, state):
    live = []
    for cohort in state["cohorts"]:
        path = Path(cohort["run"]) / "Store/ledger.sqlite3"
        Require(path.resolve(strict=True) == path, "redirected controller ledger")
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            if db.execute("SELECT 1 FROM attempts WHERE ended IS NULL LIMIT 1").fetchone():
                live.append(cohort["name"])
    try:
        actual = Guard(config, snapshot, FEATURE, "P04")
    except ValueError as exc:
        status = "held"
        reason = str(exc)
    else:
        Require(actual == state and not live, "controller ownership changed during cut evaluation")
        status = "ready"
        reason = "existing owner admission may review the request"
    held = sorted(name for name, features in state.get("retained_feature_holds", {}).items() if FEATURE in features)
    return dict(status=status, reason=reason, held_cohorts=held, live_controller_attempts=sorted(live))


def WorkingPins(proposal):
    pins = {}
    for finding in proposal["findings"]:
        path = Path(finding["working_path"]).absolute()
        Require(IsCut(finding["feature"]) and finding["evidence"]
                and sha256(ReadBytes(path)).hexdigest() == finding["source"], "unbound working cut finding")
        pins[str(path)] = finding["source"]
    Require(pins, "missing working cut findings")
    return pins


def Claims(config):
    return {path.name: ReadBytes(path) for path in (config.parent / "ProgressCapture").glob("*.json")}


def OwnerState(profile, proposal, settings, build):
    budget = profile["capture_budget"]
    Require(type(budget) is int and 0 <= budget <= 2, "invalid fixed cut allowance")
    directory = Path(profile["directory"])
    Require(directory.is_absolute() and directory.resolve() == directory, "redirected cut owner directory")
    ledger = directory / "ConditionalCut.sqlite3"
    if not ledger.exists():
        Require(not ledger.is_symlink(), "redirected cut owner ledger")
        return dict(budget=budget, remaining=budget, compatible=True, attempted=[])
    Require(ledger.resolve(strict=True) == ledger, "redirected cut owner ledger")
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        frozen = ReadFreeze(db)
        attempts = db.execute("SELECT slot,request,status,report FROM attempts ORDER BY slot").fetchall()
    if frozen is None:
        Require(not attempts, "cut allowance has attempts without frozen ownership")
        return dict(budget=budget, remaining=budget, compatible=True, attempted=[])
    Require(len(attempts) <= frozen["budget"] and [item[0] for item in attempts] == list(range(len(attempts)))
            and all(item[1] == ClaimName(frozen["requests"][item[0]]["case"]) for item in attempts),
            "invalid cut owner attempt ledger")
    same = (frozen["config"] == profile["sha256"] and frozen["budget"] == budget and frozen["build"] == build
            and frozen["host"] == settings["host_sha256"] and frozen["capture_revision"] == settings["capture_revision"]
            and frozen["proposal"] == {key: proposal[key] for key in (*SCOPE, "cases")})
    return dict(budget=frozen["budget"], remaining=frozen["budget"] - len(attempts), compatible=same,
                attempted=[dict(slot=slot, identity=identity, status=status, report=report)
                           for slot, identity, status, report in attempts], freeze=digest(frozen))


def EvaluateAdmission(profile, proposal, registry, *, build):
    """Report exact-case evidence while preserving the existing guard decision."""
    Require(len(proposal["cases"]) == 2 and isinstance(build, str) and build and build.strip() == build,
            "conditional cut admission requires one exact-build pair")
    reference = json.loads(ReadBytes(ROOT / "re/automation/Acceptance/MeasuredSource/ConditionalCut.json"))
    Require(proposal["counts"] == reference["counts"] and Sha256(proposal["replay_sha256"]),
            "missing retained conditional cut comparison")
    proposal_pin = digest({key: proposal[key] for key in (*SCOPE, "cases", "counts", "replay_sha256")})
    sources = WorkingPins(proposal)
    version = registry.execute("pragma data_version").fetchone()
    config = Path(profile["config"]).resolve(strict=True)
    settings = Read(config, profile["sha256"])
    host = Path(settings["host"]).resolve(strict=True)
    host_record = Read(host, settings["host_sha256"])
    Require(host_record["verification_mode"] == "fresh_process" and host_record.get("desktop_workers"),
            "cut host is not an independent desktop oracle")
    state = LoadScope(proposal, config, settings, registry)
    snapshot = proposal["snapshot"]
    prior = Claims(config)
    owner = OwnerState(profile, proposal, settings, build)
    excluded = CaseExclusions(config, state, registry, set())
    guard = GuardDecision(config, snapshot, state)
    cases, peers = [], set()
    for slot, item in enumerate(proposal["cases"]):
        request = BuildP04Request(item, snapshot)
        case, feature = ValidateRequest(request)
        Require(case == request["case"] and feature == FEATURE, "cut request differs from capture owner normalization")
        tokens = CutTokens(case)
        Require(tokens == set(item["tokens"]) and peers.isdisjoint(tokens), "conditional candidate case pins overlap or differ")
        peers.update(tokens)
        params = case["parameters"]
        depth = params["cut_depth_mm"] / 1000
        edit = (params["cut_depth_mm"] + params["depth_mm"]) / 2000
        Require(0 < depth < edit < params["depth_mm"] / 1000, "cut experiment cannot distinguish its blind edit")
        overlaps = sorted(tokens & excluded)
        attempted = any(entry["identity"] == ClaimName(case) for entry in owner["attempted"])
        cases.append(dict(slot=slot, identity=item["identity"], case_sha256=digest(case),
                          plan_sha256=item["capture_plan_digest"], token_sha256=TokenDigest(tokens),
                          prediction=dict(blind_depth_m=depth, edited_blind_depth_m=edit,
                                          through_all_depth_m=None),
                          disjoint=not overlaps and not attempted, overlap_tokens=overlaps, attempted=attempted,
                          request=request))
    Require(cases[0]["prediction"]["blind_depth_m"] != cases[1]["prediction"]["blind_depth_m"],
            "conditional validation pair has no independent baseline depth variation")
    blockers = []
    if guard["status"] != "ready":
        blockers.append(guard["reason"])
    if guard["live_controller_attempts"]:
        blockers.append("active controller attempts remain")
    if not owner["compatible"]:
        blockers.append("another frozen cut pair owns the allowance")
    if owner["remaining"] == 0:
        blockers.append("no remaining owner allowance")
    if owner["attempted"]:
        blockers.append("existing cut attempts belong to the frozen owner cycle")
    if any(not case["disjoint"] for case in cases):
        blockers.append("conditional pair overlaps registered exposure or ownership")
    actionable = not blockers
    next_request = cases[0]["request"] if actionable else None
    for case in cases:
        del case["request"]
    Require(Claims(config) == prior and Read(config, profile["sha256"]) == settings
            and Read(host, settings["host_sha256"]) == host_record
            and Read(config.parent / "Status.json", snapshot) == state
            and GuardDecision(config, snapshot, state) == guard
            and OwnerState(profile, proposal, settings, build) == owner
            and WorkingPins(proposal) == sources
            and registry.execute("pragma data_version").fetchone() == version,
            "conditional cut eligibility inputs changed")
    Worktree(Path(state["source_root"]), state["source_pin"])
    Worktree(Path(settings["capture_root"]), settings["capture_revision"])
    return dict(status="prepared_inactive" if actionable else "held", role="fresh_validation",
                recipe="P04", build=build, snapshot=snapshot, proposal=proposal_pin, guard=guard, owner=owner,
                cases=cases, source_pins=sorted(sources.values()), exclusions_sha256=TokenDigest(excluded),
                pending_request=next_request, blockers=blockers, capture_authorized=False, registry_admission=False,
                native_acceptance="not_established")


def PlanAdmission(spec, profile, findings, registry, *, revision):
    """Select a disjoint pair outside cohort jobs, then evaluate its admission."""
    record = LoadProof(registry, spec["baseline"], "P04")
    status = Path(record["supervisor"]).parent / "Status.json"
    frozen = ReadBytes(status)
    Require(sha256(frozen).hexdigest() == record["registry"]["snapshot"], "changed P04 guard snapshot")
    state = json.loads(frozen)
    groups, _, _ = Candidates(state, None)
    config = Path(profile["config"]).resolve(strict=True)
    Require(config.parent == status.parent, "cut owner profile belongs to another guard")
    prior = Claims(config)
    claims = [json.loads(data)["normalized"] for data in prior.values()]
    used = CaseExclusions(config, state, registry, set())
    version = registry.execute("pragma data_version").fetchone()
    proposal = PlanWorkingCut(spec, findings, registry, revision=revision, state=state,
                              groups=groups, used=used, claimed=claims)
    Require(proposal, "missing conditional cut working proposal")
    if len(proposal["cases"]) != 2:
        return dict(status="held", reason=proposal["reason"], proposal=proposal, capture_authorized=False)
    report = EvaluateAdmission(profile, proposal, registry, build=spec["build"])
    Require(Claims(config) == prior and ReadBytes(status) == frozen
            and registry.execute("pragma data_version").fetchone() == version, "P04 planning inputs changed")
    return dict(status=report["status"], proposal=proposal, eligibility=report, capture_authorized=False)

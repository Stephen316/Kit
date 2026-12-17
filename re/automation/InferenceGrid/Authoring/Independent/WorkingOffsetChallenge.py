# SPDX-License-Identifier: MIT
"""Prepare the missing crossed offset control without starting a capture."""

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
from ExperimentPlan import Admission, Normalize
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProgressCapture import Read, ValidateRequest, Worktree
from Records import digest
from VerifyRules import CheckFrozen

RECIPE = "extrude-offset-start"
FEATURE = "family:extrude:offset-start-extrude"
ARTIFACT = "OffsetChallenge.json"
DISCRIMINATOR = "Cross the reversed start offset with forward extrusion on the same XY sketch frame"
ERRORS = (ValueError, KeyError, TypeError, OSError, RuntimeError, sqlite3.Error, subprocess.SubprocessError)


def ReadTracked(path, pins, expected=None):
    raw = ReadBytes(path, 16 * 1024 * 1024)
    pin = sha256(raw).hexdigest()
    Require(expected is None or pin == expected, f"working offset challenge input changed: {path.name}")
    Require(pins.setdefault(path, pin) == pin, f"working offset challenge input changed: {path.name}")
    return json.loads(raw)


def Database(stack, path, databases):
    Require(path.resolve(strict=True) == path.absolute(), "redirected offset challenge ledger")
    db = stack.enter_context(closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, isolation_level=None)))
    databases.append((db, db.execute("PRAGMA data_version").fetchone()))
    return db


def HasCrossing(case):
    options = case.get("options", {})
    program = options.get("program", {})
    for row in (case, *program.get("edits", ()), *program.get("variants", ())):
        setting = row.get("options", options)
        if row["parameters"]["offset_mm"] < 0 and setting.get("basis", "XY") == "XY" and setting.get("direction", 1) == 1:
            return True
    return False


def Roster(ctx, profile, reservations):
    claims = tuple(sorted((ctx.guard / "ProgressCapture").glob("*.json")))
    fields = Path(ctx.fields["output"])
    crossed = tuple(sorted({*fields.glob("Crossed*/Admission.json"), *fields.glob("Crossed*/Request.json")}))
    paths = set(reservations)
    if profile.get("directory"):
        paths.add(Path(profile["directory"]).absolute() / "Allowance.sqlite3")
    ledgers = tuple(sorted(p for p in paths if p.exists() or p.is_symlink()))
    return claims, crossed, ledgers


def Exclusions(ctx, state, registry, stack, databases, pins, roster):
    tokens = {token for token, in registry.execute("SELECT DISTINCT token FROM exposure")}
    crossed = []

    def Seen(case, source, status, **proof):
        if case["recipe"] == RECIPE:
            tokens.update(ControlTokens(case))
            if HasCrossing(case):
                crossed.append(dict(source=source, status=status, parameters=case["parameters"], **proof))

    claims, requests, ledgers = roster
    for path in claims:
        claim = ReadTracked(path, pins)
        Seen(claim["normalized"], "capture_claim", "attempted", identity=path.stem, sha256=pins[path])
    for path in requests:
        record = ReadTracked(path, pins)
        Seen(record["case"], "crossed_plan", "attempted" if path.name == "Admission.json" else "planned",
             identity=path.parent.name, sha256=pins[path])
    for path in ledgers:
        db = Database(stack, path, databases)
        if path.name == "Allowance.sqlite3":
            for identity, request, status in db.execute("SELECT identity,request,state FROM attempts"):
                Seen(json.loads(request)["case"], "capture_allowance", status, identity=identity)
        else:
            tokens.update(token for token, in db.execute("SELECT token FROM claims"))
            for identity, raw in db.execute("SELECT id,payload FROM intents ORDER BY id"):
                Require(sha256(raw).hexdigest() == identity, "offset challenge reservation changed")
                intent = json.loads(raw)
                if intent["recipe"] == RECIPE:
                    for slot, item in enumerate(intent["cases"]):
                        Seen(item["selection"]["case"], "validation_reservation", "reserved", identity=identity, slot=slot)
    for cohort in state["cohorts"]:
        directory = Path(cohort["run"])
        plan = ReadTracked(directory / "AuthoringPlan.json", pins, cohort["hashes"]["AuthoringPlan.json"])
        report = None
        for identity, item in plan["samples"].items():
            case = item["case"]
            if item["application"] != "solidworks" or case["recipe"] != RECIPE:
                continue
            tokens.update(ControlTokens(case))
            if not HasCrossing(case):
                continue
            path = directory / "CatalogueResult.json"
            if report is None and path.is_file():
                report = ReadTracked(path, pins)
                Require(report["plan_sha256"] == plan["inputs_sha256"], "crossed offset report differs from its cohort plan")
            sample = report["samples"].get(identity, {}) if report else {}
            jobs = sample.get("jobs", [])
            terminals = [job.get("result") for job in jobs if job["kind"] == "capture.catalogue.solidworks.batch"]
            native = sample.get("native_verified") is True
            crossed.append(dict(source="cohort", status="native_verified" if native else sample.get("status", "planned"),
                                cohort=cohort["name"], identity=identity, parameters=case["parameters"],
                                report_sha256=pins.get(path), capture_results=terminals))
    return tokens, sorted(crossed, key=lambda row: (row["source"], row["identity"], row.get("slot", -1), row["status"]))


def ReviewedCase(index):
    return dict(recipe=RECIPE, parameters=dict(offset_mm=round(-7.319 - index * .173, 3),
                                               depth_mm=round(13.127 + index * .311, 3)),
                options=dict(direction=1))


def BuildProposal(ctx, state, tokens, prior):
    protected = [row for row in prior if row["status"] not in ("failed", "cancelled", "rejected")]
    if protected:
        return dict(status="held", reason="an existing crossed offset plan or measurement already owns the contrast",
                    request=None, pending_request=None, existing=protected, overlaps=[])
    overlaps = []
    for index in range(12):
        case = ReviewedCase(index)
        request = dict(case=case, snapshot=ctx.snapshot, discriminator=DISCRIMINATOR)
        executable, feature = ValidateRequest(request)
        normalized = ValidateSolid(executable)
        Require(feature == FEATURE, "crossed offset native route changed")
        touched = ControlTokens(normalized)
        collision = sorted(tokens & touched)
        if collision:
            overlaps.append(dict(case=case, tokens=collision))
            continue
        Require(Normalize(ctx, executable) == normalized, "crossed offset pinned capture compiler differs")
        options = normalized["options"]
        operation = options["program"]["operation"]
        start, end = operation["start"], operation["end"]
        Require(options["basis"] == "XY" and options["direction"] == 1 and operation["kind"] == "extrude"
                and start == dict(kind="offset", offset_mm=-case["parameters"]["offset_mm"], reverse=True)
                and end["kind"] == "blind" and end["depth1_mm"] == case["parameters"]["depth_mm"],
                "crossed offset compiler changed the intended independent toggle")
        admission, reason = Admission(ctx, request, state)
        if admission == "attempted":
            return dict(status="held", reason=reason, request=None, pending_request=None, existing=[], overlaps=overlaps)
        return dict(status="proposed_inactive" if admission == "native_ready" else "held", reason=reason,
                    admission=admission, request=request, pending_request=request if admission == "native_ready" else None,
                    normalized_sha256=digest(normalized), tokens=sorted(touched), existing=[], overlaps=overlaps,
                    prediction=dict(offset_reverse=True, reverse_direction=False, required_sketch_basis="XY",
                                    frame_flipped=False, from_type=3, depth1_m=end["depth1_mm"] / 1000,
                                    offset_m=start["offset_mm"] / 1000))
    return dict(status="held", reason="all bounded crossed offset controls overlap prior use",
                request=None, pending_request=None, existing=[], overlaps=overlaps)


def ReadTargets(reader, targets, pins):
    sdk = Path(reader["root"]).resolve(strict=True)
    Worktree(sdk, reader["revision"])
    ReadTracked(sdk / "re/automation/Corpus.json", pins, reader["manifest_sha256"])
    sys.path.insert(0, str(sdk / "src"))
    from convert.adapters.base import ReadOptions
    from convert.adapters.solidworks.Core.Adapter import SldprtAdapter
    from WorkingOffset import Project
    import convert

    Require(Path(convert.__file__).resolve().is_relative_to(sdk / "src"), "wrong working offset SDK")
    options = ReadOptions(strict=True, include_brep=False, include_tessellation=False,
                          values={"resolve_components": False, "discover_companions": False})
    adapter = SldprtAdapter()
    owners = {}
    for target in targets:
        source = Path(target["source"]).resolve(strict=True)
        source_pin, document_pin = target["sha256"], target["document_sha256"]
        document = ReadTracked(Path(target["document"]), pins, document_pin)
        Require(document["source"]["sha256"] == source_pin, "working offset document source changed")
        actual = Project(adapter.read(source, options), source, source_pin)
        for switch in target["offset_switches"]:
            Require(switch in actual, "working offset switch evidence changed")
            fields = switch["fields"]
            key = source_pin, document_pin, switch["owner_id"]
            proof = dict(source=source_pin, document=document_pin, owner=switch["owner_id"],
                         offset_reverse=fields["offset_reverse"]["value"], reverse_direction=fields["reverse_direction"])
            Require(owners.setdefault(key, proof) == proof, "contradictory working offset observations")
        pins[source] = source_pin
    Worktree(sdk, reader["revision"])
    return [owners[key] for key in sorted(owners)]


def Plan(learning, reader, targets, reservations):
    from ExtrusionCounterexamples import TokenDigest

    pins = {}
    owners = ReadTargets(reader, targets, pins)
    Require(owners, "working offset challenge lacks typed offset observations")
    profile = learning["extrusion_owner"]
    config = Path(profile["config"]).resolve(strict=True)
    settings = ReadTracked(config, pins, profile["sha256"])
    guard = config.parent
    state = ReadTracked(guard / "Status.json", pins)
    snapshot = pins[guard / "Status.json"]
    fields = ReadTracked(guard / "FieldCycle.json", pins)
    ctx = SimpleNamespace(config=settings, fields=fields, path=config, guard=guard,
                          output=Path(settings["output"]), snapshot=snapshot)
    capture = Path(settings["capture_root"]).resolve(strict=True)
    Worktree(capture, settings["capture_revision"])
    databases = []
    baseline = learning["baseline"]
    reservations = [Path(path).absolute() for path in reservations]
    with ExitStack() as stack:
        registry = Database(stack, Path(learning["store"]).absolute() / "Exposure.sqlite3", databases)
        row = registry.execute("SELECT payload FROM frozen WHERE identity=?", (baseline,)).fetchone()
        Require(row is not None, "working offset challenge lacks frozen exposure")
        frozen = json.loads(row[0])
        Require(digest(frozen) == baseline and frozen["registry"]["snapshot"] == snapshot
                and Path(frozen["supervisor"]).parent == guard, "working offset challenge exposure scope changed")
        CheckFrozen(frozen)
        roster = Roster(ctx, profile, reservations)
        tokens, prior = Exclusions(ctx, state, registry, stack, databases, pins, roster)
        proposal = BuildProposal(ctx, state, tokens, prior)
        CheckFrozen(frozen)
        Require(Roster(ctx, profile, reservations) == roster
                and all(db.execute("PRAGMA data_version").fetchone() == before for db, before in databases)
                and all(sha256(ReadBytes(path)).hexdigest() == pin for path, pin in pins.items()),
                "working offset challenge evidence changed during planning")
    Worktree(capture, settings["capture_revision"])
    return dict(proposal, recipe=RECIPE, feature=FEATURE, baseline=baseline, snapshot=snapshot,
                capture_revision=settings["capture_revision"], reader=reader, owners=owners,
                prior_crossed=prior, exclusions_sha256=TokenDigest(tokens), capture_authorized=False,
                registry_admission=False, native_acceptance="not_established")


def Attach(learning, reader, documents, run, save, digest_file):
    targets = []
    for document in documents.values():
        if not document.get("strict"):
            continue
        switches = [row for row in document.get("offset_switches", ()) if row["status"] == "provisional_offset_switch"]
        if switches:
            targets.append(dict(source=document["source"], sha256=document["sha256"],
                                document=str(run / "Output" / document["directory"] / "document.json"),
                                document_sha256=document["document"], offset_switches=switches))
    if not targets:
        return None
    try:
        profile = learning["extrusion_owner"]
        roots = {run.parent.parent / "Rules/ExtrusionIntents"}
        if learning.get("extrusion_intents"):
            roots.add(Path(learning["extrusion_intents"]))
        if profile.get("directory"):
            roots.add(Path(profile["directory"]) / "Rules/ExtrusionIntents")
        reservations = [str(root / "Reservations.sqlite3") for root in sorted(roots)]
        child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                               input=json.dumps([learning, reader, targets, reservations], allow_nan=False).encode(),
                               capture_output=True, timeout=180)
        if child.returncode:
            message = child.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError(message[-1][:350] if message else "crossed offset planning failed")
        result = json.loads(child.stdout)
        Require(result["capture_authorized"] is False and result["registry_admission"] is False,
                "unexpected crossed offset planning authority")
        path = run / ARTIFACT
        save(path, result)
        return dict(status=result["status"], reason=result["reason"], artifact=path.name, sha256=digest_file(path),
                    owners=len(result["owners"]), capture_authorized=False)
    except ERRORS as error:
        return dict(status="held", reason=str(error)[:350], capture_authorized=False)


if __name__ == "__main__":
    print(json.dumps(Plan(*json.load(sys.stdin)), allow_nan=False))

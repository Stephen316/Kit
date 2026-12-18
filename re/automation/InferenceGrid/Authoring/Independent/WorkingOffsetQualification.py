# SPDX-License-Identifier: MIT
"""Reserve independent cases for a successfully challenged, typed offset switch."""

from contextlib import ExitStack
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from CaseEvidence import ControlTokens
from ConditionalCutCycle import ClaimName, Serialize
from ExperimentPlan import Admission, Normalize
from NativeAcceptance.Records import ReadBytes
from OperationFields import Examples, Require
from ProgressCapture import Worktree
from Records import digest
from SwitchCounterexamples import ValidateGroups
from TangentFixtureDispatch import Canonical, WriteNew
from VerifyRules import CheckFrozen
from WorkingOffsetChallenge import Database, ERRORS, Exclusions, ReadTracked, ReviewedCase, Roster
from WorkingOffsetComparison import ARTIFACT as COMPARISON, Compare, FreezeRequest, FrozenCandidates, LoadReport, OWNER, PROPOSAL, RECIPE, STREAM
from WorkingOffsetDispatch import CHARGE, SEAL
from WorkingTangentDispatch import Present


ARTIFACT = "OffsetQualification.json"
PLAN = "OffsetValidationPlan.json"
PLAN_PIN = "OffsetValidationPin.json"
OWNER_FIELDS = dict(record_class="moFromEndSpec_c", field="f20", start_mode=5, length=4, encoding="i32le", stream=STREAM)
MATRIX = ((True, False), (False, False), (False, True))


def Reservations(learning, run):
    roots = {run.parent.parent / "Rules/ExtrusionIntents"}
    if learning.get("extrusion_intents"):
        roots.add(Path(learning["extrusion_intents"]))
    owner = learning["extrusion_owner"]
    if owner.get("directory"):
        roots.add(Path(owner["directory"]) / "Rules/ExtrusionIntents")
    return [str(Path(root / "Reservations.sqlite3").absolute()) for root in sorted(roots)]


def VerifyOwners(rows):
    Require(rows, "offset validation has no typed observations")
    for row in rows:
        projection = row["projection"]
        Require(projection["status"] == "provisional_offset_switch", "offset validation lacks a complete typed start spec")
        fields = projection["fields"]
        flag = fields["offset_reverse"]
        Require(fields["owner_name"] == OWNER
                and type(fields["owner_id"]) is int and fields["owner_id"] == projection["owner_id"] and fields["owner_id"] > 0
                and all(flag[key] == expected for key, expected in OWNER_FIELDS.items())
                and type(flag["value"]) is bool and type(fields["reverse_direction"]) is bool
                and flag["feature_offset"] <= flag["offset"] <= flag["feature_offset"] + flag["feature_length"] - 4,
                "crossed offset lacks exact typed start-spec ownership")


def DiscoveryFields(comparison):
    return {key: value for key, value in comparison.items() if key != "exclusions_sha256"}


def ReadDiscovery(learning, run, supplied, reservations, pins):
    if learning.get("offset_switch_owner"):
        directory = Canonical(learning["offset_switch_owner"]["directory"])
        charge_path = directory / CHARGE
        charge = ReadTracked(charge_path, pins)
        seal = ReadTracked(directory / SEAL, pins)
        Require(seal == dict(charge_sha256=pins[charge_path], report_sha256=supplied["report_sha256"]),
                "crossed offset discovery is outside its sealed owner charge")
        raw = charge["proposal"].encode("utf-8")
    else:
        prior = learning["offset_candidates"].get("proposal") or dict(path=str(run / PROPOSAL), sha256=supplied["proposal_sha256"])
        path = Canonical(prior["path"])
        raw = ReadBytes(path, 1024 * 1024)
        Require(sha256(raw).hexdigest() == prior["sha256"], "crossed offset discovery proposal changed")
        pins[path] = prior["sha256"]
    pin = supplied["proposal_sha256"]
    Require(sha256(raw).hexdigest() == pin, "crossed offset discovery proposal differs from its comparison")
    with TemporaryDirectory(prefix="OffsetDiscovery-", dir=run) as staging:
        path = Path(staging) / PROPOSAL
        WriteNew(path, raw)
        verified = Compare(learning, path, pin, reservations)
    Require(DiscoveryFields(verified) == DiscoveryFields(supplied) and verified["status"] == "compared" and verified["typed"]
            and not verified["typed_disagreements"], "crossed offset discovery did not independently replay")
    VerifyOwners(verified["typed"])
    return json.loads(raw)


def Choose(ctx, state, excluded):
    cases = []
    claimed = set(excluded)
    for reverse, reverse_direction in MATRIX:
        for index in range(12):
            case = ReviewedCase(index)
            if not reverse:
                case["parameters"]["offset_mm"] *= -1
            case["options"]["direction"] = -1 if reverse_direction else 1
            request = dict(case=case, snapshot=ctx.snapshot,
                           discriminator="validate the typed offset switch independently of extrusion direction and changed dimensions")
            normalized = Normalize(ctx, case)
            tokens = ControlTokens(normalized)
            if not claimed.isdisjoint(tokens):
                continue
            status, reason = Admission(ctx, request, state)
            if status == "held":
                return None, reason
            if status == "native_ready":
                cases.append(dict(request=request, normalized=digest(normalized), tokens=sorted(tokens)))
                claimed.update(tokens)
                break
        else:
            return None, "no unused reviewed offset validation controls remain"
    return cases, None


def HoldoutRequest(plan, slot, ctx):
    row = plan["cases"][slot]
    original = row["request"]
    normalized = Normalize(ctx, original["case"])
    params, options = normalized["parameters"], normalized["options"]
    reverse, reverse_direction = MATRIX[slot]
    Require(original["snapshot"] == ctx.snapshot and digest(normalized) == row["normalized"]
            and sorted(ControlTokens(normalized)) == row["tokens"] and normalized["recipe"] == RECIPE
            and params["offset_mm"] != 0 and (params["offset_mm"] < 0) is reverse
            and options["basis"] == "XY" and options["direction"] == (-1 if reverse_direction else 1),
            "offset validation case or independent switch matrix changed")
    binding = dict(role="independent_validation", reservation=digest(plan), slot=slot)
    return dict(original, offset_validation=binding), normalized


def Measure(reader, captures, build, discovery, pins, excluded):
    from convert.adapters.solidworks import SldprtArchive

    groups, files, observations = [], [], {}
    tokens = set()
    owners = {(row["pid"], row["created"]) for row in discovery["native_owners"]}
    Require(len(owners) == 2, "crossed offset discovery lacks independent owners")
    for slot, (claim, path, report, normalized) in enumerate(captures):
        fresh = {(row["pid"], row["created"]) for row in report["native_owners"]}
        Require(len(fresh) == 2 and owners.isdisjoint(fresh), "offset holdout reused a native process")
        owners.update(fresh)
        sources = {}
        checkpoint = digest(report)
        case_tokens = {"checkpoint:" + checkpoint, "checkpoint:" + pins[path], "source:" + digest(ReadTracked(claim, pins))}
        reopened = report["measurements"]["observations"]["reopened_files"]
        baselines = {f"{RECIPE}-solidworks-baseline-{suffix}.SLDPRT" for suffix in ("a", "b")}
        Require(baselines <= reopened.keys(), "offset holdout lacks two healthy baselines")
        for saved in report["archives"]:
            source = Canonical(saved["path"])
            raw = ReadBytes(source, 64 * 1024 * 1024)
            pin = saved["sha256"]
            Require(sha256(raw).hexdigest() == pin, "offset holdout archive changed")
            pins[source] = pin
            case_tokens.update({"archive:" + pin, "resolved:" + sha256(SldprtArchive.from_bytes(raw).require(STREAM)).hexdigest()})
            native = reopened[saved["file"]]
            feature, = [f for f in native["feature_tree"] if f["name"] == OWNER]
            op = feature["operation"]
            Require(feature["suppressed"] is False and feature["warning"] is False and feature["error_code"] == 0
                    and op["kind"] == "extrude" and op["from_type"] == 3 and op["end1"] == 0,
                    "offset holdout has no healthy native Boss operation")
            if saved["file"] in baselines:
                reverse, direction = MATRIX[slot]
                parameters = normalized["parameters"]
                Require(op["offset_reverse"] is reverse and op["reverse_direction"] is direction
                        and isclose(op["offset_m"], abs(parameters["offset_mm"]) / 1000, abs_tol=1e-9, rel_tol=0)
                        and isclose(op["depth1_m"], parameters["depth_mm"] / 1000, abs_tol=1e-9, rel_tol=0),
                        "native offset baseline differs from its frozen matrix control")
            observations[pin] = op
            sources[saved["file"]] = raw
            files.append(saved)
        Require((excluded | tokens).isdisjoint(case_tokens), "offset holdout archive or checkpoint was previously exposed")
        tokens.update(case_tokens)
        groups.append(Examples(report["measurements"], sources, checkpoint, observer=lambda raw, reopened: {}))
    ValidateGroups(groups, build)
    script = HERE / "WorkingOffsetComparison.py"
    rows = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script), "typed"],
                                              input=json.dumps([reader, files]).encode(), timeout=120))
    VerifyOwners(rows)
    for saved, row in zip(files, rows, strict=True):
        op = observations[saved["sha256"]]
        projection = row["projection"]
        fields = projection["fields"]
        Require(row["file"] == saved["file"] and projection["source"] == saved["sha256"]
                and fields["offset_reverse"]["value"] is op["offset_reverse"]
                and fields["reverse_direction"] is op["reverse_direction"] and fields["offset_m"] == op["offset_m"]
                and fields["depth_m"] == op["depth1_m"], "typed offset differs from independent native readback")
    return rows, tokens


def Qualify(learning, run, comparison_pin):
    pins = {}
    result = dict(status="held", capture_authorized=False, registry_admission=False, publication=False,
                  native_acceptance="not_established")
    comparison = ReadTracked(run / COMPARISON, pins, comparison_pin)
    if comparison["status"] != "compared" or not comparison.get("report_sha256"):
        return dict(result, reason="independent offset validation awaits a successful sealed discovery")
    profile = learning["extrusion_owner"]
    config = Canonical(profile["config"])
    settings = ReadTracked(config, pins, profile["sha256"])
    snapshot = comparison["snapshot"]
    state = ReadTracked(config.parent / "Status.json", pins, snapshot)
    ctx = SimpleNamespace(guard=config.parent, snapshot=snapshot, config=settings, path=config,
                          fields=ReadTracked(config.parent / "FieldCycle.json", pins), output=Path(settings["output"]))
    reservations = Reservations(learning, run)
    proposal = ReadDiscovery(learning, run, comparison, reservations, pins)
    candidate = learning["offset_candidates"]
    Require(comparison["candidates_sha256"] == candidate["sha256"], "offset validation candidate reference changed")
    _, history, _ = FrozenCandidates(ReadTracked(Canonical(candidate["path"]), pins, candidate["sha256"]), learning["build"])
    request = FreezeRequest(proposal, comparison["proposal_sha256"], comparison["candidates_sha256"], profile["sha256"], comparison["switch_reader"])
    normalized = Normalize(ctx, request["case"])
    discovery_claim = ctx.guard / "ProgressCapture" / ClaimName(normalized)
    admission = ReadTracked(discovery_claim, pins)
    Require(admission["request"] == request and admission["normalized"] == normalized, "crossed offset discovery custody changed")
    discovery = ReadTracked(Canonical(admission["folder"]) / "Report.json", pins, comparison["report_sha256"])
    scope = dict(version=1, baseline=learning["baseline"], build=learning["build"], snapshot=snapshot,
                 config=profile["sha256"], capture_revision=settings["capture_revision"], discovery=digest(DiscoveryFields(comparison)),
                 report=comparison["report_sha256"], reader=proposal["reader"], owner=OWNER_FIELDS)
    directory = run.parent.parent / "Rules" / "OffsetValidation" / digest(scope)
    plan_path = directory / PLAN
    marker = directory / PLAN_PIN
    Require(directory.resolve() == directory.absolute(), "offset validation reservation directory was redirected")
    paths = [Path(path) for path in reservations]
    databases = []
    with ExitStack() as stack:
        db = Database(stack, Path(learning["store"]).absolute() / "Exposure.sqlite3", databases)
        frozen_raw, = db.execute("SELECT payload FROM frozen WHERE identity=?", (learning["baseline"],)).fetchone() or (None,)
        Require(frozen_raw is not None, "offset validation lacks frozen exposure")
        frozen = json.loads(frozen_raw)
        Require(digest(frozen) == scope["baseline"] and frozen["registry"]["snapshot"] == snapshot
                and Path(frozen["supervisor"]).parent == ctx.guard, "offset validation exposure scope changed")
        CheckFrozen(frozen)
        roster = Roster(ctx, profile, paths)
        plan = None
        if Present(marker) or Present(plan_path):
            frozen_pin = ReadTracked(marker, pins)
            Require(frozen_pin["scope"] == digest(scope), "offset validation reservation belongs to another discovery")
            plan = ReadTracked(plan_path, pins, frozen_pin["plan_sha256"])
        controls = []
        if plan is not None:
            Require(plan["scope"] == scope and len(plan["cases"]) == len(MATRIX), "offset validation reservation changed")
            controls = [HoldoutRequest(plan, slot, ctx) for slot in range(len(MATRIX))]
        captures = [LoadReport(ctx, case, normal, pins, label="offset validation") for case, normal in controls]
        own = {path for path, _, _ in captures}
        excluded, _ = Exclusions(ctx, state, db, stack, databases, pins,
                                 (tuple(path for path in roster[0] if path not in own), *roster[1:]))
        excluded |= history | set(comparison["evidence_tokens"]) | {"archive:" + row["source"] for row in proposal["owners"]}

        def Recheck():
            CheckFrozen(frozen)
            Require(Roster(ctx, profile, paths) == roster
                    and all(db.execute("PRAGMA data_version").fetchone() == before for db, before in databases)
                    and all(sha256(ReadBytes(path)).hexdigest() == pin for path, pin in pins.items()),
                    "offset validation inputs changed")
            Worktree(Canonical(settings["capture_root"]), scope["capture_revision"])

        if plan is None:
            cases, reason = Choose(ctx, state, excluded)
            if cases is None:
                Recheck()
                return dict(result, reason=reason)
            plan = dict(scope=scope, cases=cases)
            controls = [HoldoutRequest(plan, slot, ctx) for slot in range(len(MATRIX))]
            captures = [(ctx.guard / "ProgressCapture" / ClaimName(normal), None, None) for _, normal in controls]
            Recheck()
            directory.mkdir(parents=True, exist_ok=True)
            Canonical(directory)
            plan_bytes = Serialize(plan)
            frozen_pin = dict(scope=digest(scope), plan_sha256=sha256(plan_bytes).hexdigest())
            try:
                WriteNew(marker, Serialize(frozen_pin))
                WriteNew(plan_path, plan_bytes)
            except FileExistsError:
                pass
            Require(ReadTracked(marker, pins) == frozen_pin and ReadTracked(plan_path, pins, frozen_pin["plan_sha256"]) == plan,
                    "conflicting independent offset reservation")
        planned = set()
        for _, case in controls:
            touched = ControlTokens(case)
            Require((excluded | planned).isdisjoint(touched), "offset validation control overlaps discovery or another owner")
            planned.update(touched)
        result.update(plan=dict(path=str(plan_path), sha256=pins[plan_path]), scope=scope)
        if all(report is not None for _, _, report in captures):
            measured = [(*capture, normal) for capture, (_, normal) in zip(captures, controls, strict=True)]
            typed, tokens = Measure(scope["reader"], measured, scope["build"], discovery, pins, excluded | planned)
            Recheck()
            return dict(result, status="qualified_typed_switch", reason="three disjoint native holdouts matched the typed offset owner",
                        reports=[pins[path] for _, path, _ in captures], typed=typed, evidence_tokens=sorted(tokens | planned))
        pending = []
        for slot, ((claim, _, report), (case, _)) in enumerate(zip(captures, controls, strict=True)):
            if claim in roster[0]:
                status, reason = ("sealed", None) if report is not None else ("awaiting_report", None)
            else:
                status, reason = Admission(ctx, case, state)
            pending.append(dict(slot=slot, status=status, reason=reason, request=case if status == "native_ready" else None))
        Recheck()
        return dict(result, reason="independent offset validation awaits three sealed native holdouts", controls=pending)


def Attach(learning, offset_comparison, run, save, digest_file):
    if not offset_comparison:
        return None
    try:
        comparison_pin = offset_comparison.get("sha256")
        if offset_comparison["status"] != "compared" or not comparison_pin:
            path = run / COMPARISON
            old = ReadBytes(path) if Present(path) else b"{}"
            if json.loads(old).get("status") != "compared":
                return dict(status="held", reason="independent offset validation awaits a successful sealed discovery",
                            capture_authorized=False, registry_admission=False)
            comparison_pin = sha256(old).hexdigest()
        args = (learning, str(run), comparison_pin)
        child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                               input=json.dumps(args, allow_nan=False).encode(), capture_output=True, timeout=600)
        if child.returncode:
            lines = child.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError(lines[-1][:350] if lines else "independent offset validation failed")
        result = json.loads(child.stdout)
        path = run / ARTIFACT
        prior = json.loads(ReadBytes(path)) if Present(path) else None
        if prior and prior.get("reports"):
            Require(result == prior, "sealed offset qualification changed")
        elif prior != result:
            save(path, result)
        return dict(status=result["status"], reason=result["reason"], artifact=path.name, sha256=digest_file(path),
                    capture_authorized=False, registry_admission=False)
    except ERRORS as error:
        return dict(status="held", reason=str(error)[:350], capture_authorized=False, registry_admission=False)


if __name__ == "__main__":
    learning, run, proof = json.load(sys.stdin)
    print(json.dumps(Qualify(learning, Path(run), proof), allow_nan=False))

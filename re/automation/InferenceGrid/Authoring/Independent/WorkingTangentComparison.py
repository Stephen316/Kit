# SPDX-License-Identifier: MIT
"""Score ordinary working fillet switch controls against frozen survivors."""

from contextlib import ExitStack
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from struct import error as StructError
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from CaseEvidence import ControlTokens
from ExperimentPlan import Admission, Normalize
from LearnSwitches import Observe, Predict
from NativeAcceptance.Records import ReadBytes
from OperationFields import Examples, Require, Retained
from ProgressCapture import ValidReport, ValidateRequest, Worktree
from Records import digest
from ReplayRetained import Candidates, SourceKey
from SwitchCounterexamples import Rank, ValidateGroups
from VerifyRules import CheckFrozen
from WorkingOffsetChallenge import Database, ERRORS, ReadTracked
from WorkingOffsetComparison import BitCandidates, LoadReport, Sha
from WorkingTangentFixture import CHALLENGE, FEATURE, RECIPE, ReadProposal

FIELD = "tangent_propagation@RecipeFeature"
OWNER = "RecipeFeature"
SCOPE = dict(native_type="Fillet", family_code=0, operation_code=0)
STREAM = "Contents/Config-0-ResolvedFeatures"
ARTIFACT = "TangentSwitchComparison.json"


def PriorTokens(checkpoint, archives):
    Require(Sha(checkpoint) and len(archives) >= 3 and len(set(archives)) == len(archives)
            and all(map(Sha, archives)), "invalid retained tangent source proof")
    return {"checkpoint:" + checkpoint, *("archive:" + pin for pin in archives)}


def Discovery(record, state):
    gap = record["gaps"][FIELD]
    Require(record["status"] == "held" and gap["scope"] == SCOPE and gap["owner"] == OWNER
            and gap["field"] == "tangent_propagation" and gap["reason"] == "ambiguous"
            and gap["discovery_exhausted"] is True and gap["candidates"] == len(gap["alternatives"]) > 1,
            "tangent freeze requires its exhausted ambiguous candidate roster")
    BitCandidates(gap["alternatives"])
    known = {tuple(row["source"]): (row["checkpoint"], row["archives"]) for row in record["discovery_proof"]}
    reserved = {tuple(row) for row in record["reserved_sources"]}
    Require(len(known) == len(record["discovery_proof"]) == record["discovery_cases"] > 0
            and len(reserved) == len(record["reserved_sources"]) == record["reserved_holdouts"] >= 3
            and reserved.isdisjoint(known), "tangent frozen discovery and reserved rosters changed")
    sources = reserved | known.keys()
    groups, _, catalogue = Candidates(state, sources)
    holdings = {SourceKey(row): row for entries in groups.values() for row in entries if row[2]["case"]["recipe"] == RECIPE}
    Require(holdings.keys() == sources, "tangent evidence belongs to a different catalogue recipe")
    held = {}
    for key in reserved:
        saved = Retained(holdings[key], observer=lambda raw, reopened: {})
        checkpoint, = {row["checkpoint"] for row in saved}
        held[key] = checkpoint, sorted(row["source"] for row in saved)
    tokens = set()
    for key, (checkpoint, archives) in {**known, **held}.items():
        seen = PriorTokens(checkpoint, archives) | {"source:" + digest(list(key))}
        Require(tokens.isdisjoint(seen), "tangent history reuses previously consumed saves")
        tokens.update(seen)
    return gap, tokens, sources, catalogue, known, held


def HistoricalSurvivor(spec, pins, candidate_pin, snapshot, reader, build, gap, known, reserved):
    from convert.adapters.solidworks import SldprtArchive

    path = Path(spec["path"]).absolute()
    proof = ReadTracked(path, pins, spec["sha256"])
    rule = proof["rule"]
    comparison = proof["comparison"]
    binding = rule["rules"][FIELD]
    survivors = comparison["survivors"]
    Require(proof["status"] == "verified_projection" and proof["snapshot"] == snapshot and proof["reader"] == reader
            and proof["request"]["proof"] == candidate_pin and proof["request"]["snapshot"] == snapshot
            and rule["build"] == build and rule["rules"].keys() == {FIELD}
            and binding == dict(owner=OWNER, scope=SCOPE, field=gap["field"], step=binding["step"])
            and survivors == [binding["step"]] and binding["step"] in gap["alternatives"]
            and comparison["eliminated"] == len(gap["alternatives"]) - 1,
            "historical tangent survivor is outside the frozen candidates")

    def Roster(rows):
        return {(row["checkpoint"], tuple(sorted(saved["source"] for saved in row["files"]))) for row in rows}

    Require(Roster(proof["discovery"]) == {(p, tuple(files)) for p, files in known.values()}
            and len(proof["discovery"]) == len(known)
            and Roster(proof["holdouts"]) == {(p, tuple(files)) for p, files in reserved.values()}
            and len(proof["holdouts"]) == len(reserved), "historical tangent survivor consumed a different split")
    report_path = path.with_name("Report.json")
    report = ReadTracked(report_path, pins)
    case, feature = ValidateRequest(proof["request"])
    Require(feature == FEATURE and case["options"]["variant"] == "tangent-chain-off", "invalid historical tangent control")
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

    normalized = ValidateSolid(case)
    ValidReport(report, path.parent, normalized)
    Require(digest(report) == proof["report"] and comparison["checkpoints"] == [proof["report"]]
            and comparison["sources"] == sorted(row["sha256"] for row in report["archives"]),
            "historical tangent survivor report changed")
    raw_files = {}
    tokens = ControlTokens(normalized) | PriorTokens(proof["report"], comparison["sources"])
    for row in report["archives"]:
        path = Path(row["path"])
        pins[path] = row["sha256"]
        raw = ReadBytes(path, 64 * 1024 * 1024)
        Require(sha256(raw).hexdigest() == row["sha256"], "historical tangent archive changed")
        raw_files[row["file"]] = raw
        tokens.add("resolved:" + sha256(SldprtArchive.from_bytes(raw).require(STREAM)).hexdigest())
    VerifyToggle(report, False, case["parameters"]["radius_mm"])
    samples = Examples(report["measurements"], raw_files, proof["report"], observer=Observe)
    Require(Score([samples], gap, build, gap["alternatives"])["cases"] == [comparison],
            "historical tangent survivor did not replay")
    return survivors, tokens


def FreezeControls(plan, ctx, binding):
    controls = []
    others = set()
    for slot, row in enumerate(plan["controls"]):
        original = row["pending_request"]
        request = dict(original, switch_freeze=dict(binding, slot=slot))
        case, feature = ValidateRequest(request)
        normal = Normalize(ctx, case)
        tokens = ControlTokens(normal)
        Require(feature == FEATURE and digest(normal) == row["normalized_sha256"] and sorted(tokens) == row["tokens"]
                and others.isdisjoint(tokens), "tangent frozen cases or nuisance controls overlap or changed")
        others.update(tokens)
        controls.append((request, normal, row["prediction"], tokens))
    return controls, others


def VerifyToggle(report, expected, radius):
    observations = report["measurements"]["observations"]["reopened_files"]
    program = report["case"]["options"]["program"]
    unit, = [v["program"]["operation"] for v in program["variants"] if v["name"] == "units-inch"]
    Require(type(unit["tangent_propagation"]) is bool and unit["radius_mm"] == radius,
            "compiled tangent unit variant changed")
    for name, flag in (("baseline-a", expected), ("baseline-b", expected), ("units-inch", unit["tangent_propagation"])):
        native, = [f for f in observations[f"{RECIPE}-solidworks-{name}.SLDPRT"]["feature_tree"] if f["name"] == OWNER]
        operation = native["operation"]
        Require(native["type"] == "Fillet" and native["suppressed"] is False and native["warning"] is False
                and native["error_code"] == 0 and operation["kind"] == "fillet" and operation["type"] == 0
                and operation["tangent_propagation"] is flag and operation["selected_edges_mm"]
                and isclose(operation["radius_m"], radius / 1000, abs_tol=1e-9, rel_tol=0),
                f"fresh native tangent readback missed the intended switch: {name}")


def Score(groups, gap, build, alternatives):
    ValidateGroups(groups, build)
    ranks = Rank(alternatives, groups, gap, build, Predict)
    survivors = [step for step in alternatives if all(step in row["survivors"] for row in ranks)]
    count = len(survivors)
    return dict(cases=ranks, survivors=survivors, eliminated=len(alternatives)-count,
                candidate_status="refuted" if not count else "single_survivor" if count == 1
                else "narrowed" if count < len(alternatives) else "unchanged")


def Typed(reader, files):
    from TangentFixtureComparison import CheckReader, ReadTyped

    sdk = Path(reader["root"]).resolve(strict=True)
    CheckReader(sdk, reader)
    sys.path.insert(0, str(sdk / "src"))
    import convert

    Require(Path(convert.__file__).resolve().is_relative_to(sdk / "src"), "wrong typed tangent SDK")
    result = []
    for file in files:
        path = Path(file["path"])
        raw = ReadBytes(path, 64 * 1024 * 1024)
        Require(sha256(raw).hexdigest() == file["sha256"], "tangent archive changed before typed read")
        try:
            row = dict(fields=ReadTyped(raw, OWNER))
        except (*ERRORS, StructError) as error:
            row = dict(reason=str(error)[:240])
        result.append(dict(row, source=file["sha256"]))
    CheckReader(sdk, reader)
    return result


def Excluded(state, db, claims, own, profile, pins):
    result = {token for token, in db.execute("SELECT DISTINCT token FROM exposure")}
    for path in claims:
        if path not in own:
            case = ReadTracked(path, pins)["normalized"]
            if case["recipe"] == RECIPE:
                result.update(ControlTokens(case))
    for cohort in state["cohorts"]:
        path = Path(cohort["run"]) / "AuthoringPlan.json"
        plan = ReadTracked(path, pins, cohort["hashes"]["AuthoringPlan.json"])
        for sample in plan["samples"].values():
            case = sample["case"]
            if sample["application"] == "solidworks" and case["recipe"] == RECIPE:
                result.update(ControlTokens(case))
    reservation = Path(profile["directory"]).absolute() / "Frozen.json" if profile.get("directory") else None
    if reservation and (reservation.exists() or reservation.is_symlink()):
        for item in ReadTracked(reservation, pins)["cases"]:
            case = item["selection"]["case"]
            if case["recipe"] == RECIPE:
                tokens = ControlTokens(case)
                Require(tokens == set(item["tokens"]), "tangent radius reservation changed")
                result.update(tokens)
    return result, reservation


def Compare(learning, proposal_path, proposal_pin):
    from ExtrusionCounterexamples import TokenDigest

    pins = {}
    proposal_path = Path(proposal_path).absolute()
    plan = ReadTracked(proposal_path, pins, proposal_pin)
    result = dict(status="held", role="counterexample_discovery", capture_authorized=False,
                  registry_admission=False, publication=False, native_acceptance="not_established")
    if plan["status"] == "held":
        return dict(result, reason="tangent comparison awaits an admitted working challenge")
    Require(proposal_path.name == CHALLENGE, "wrong tangent challenge artifact")
    summary = dict(status=plan["status"], artifact=proposal_path.name, sha256=proposal_pin, capture_authorized=False,
                   controls=len(plan["controls"]), owners=len(plan["owners"]))
    snapshot, _, reader = ReadProposal(learning, summary, proposal_path.parent)
    profile = learning["radius_owner"]
    config = Path(profile["config"]).resolve(strict=True)
    settings = ReadTracked(config, pins, profile["sha256"])
    guard = config.parent
    state = ReadTracked(guard / "Status.json", pins, snapshot)
    ctx = SimpleNamespace(guard=guard, path=config, config=settings, snapshot=snapshot,
                          fields=ReadTracked(guard / "FieldCycle.json", pins), output=Path(settings["output"]))
    host = ReadTracked(Path(settings["host"]).resolve(strict=True), pins, settings["host_sha256"])
    Require(host["verification_mode"] == "fresh_process", "tangent capture requires independent native reopen")
    build = learning["build"]
    candidate = learning["tangent_candidates"]
    switch_reader = settings["pins"]["reader"]
    Require(candidate.get("reader_revision", switch_reader) == switch_reader, "tangent candidate reader changed")
    sdk = Path(settings["reader"]).resolve(strict=True)
    Worktree(sdk, switch_reader)
    sys.path.insert(0, str(sdk / "src"))
    from convert.adapters.solidworks import SldprtArchive
    import convert

    Require(Path(convert.__file__).resolve().is_relative_to(sdk / "src"), "wrong historical tangent switch SDK")
    frozen_candidate = ReadTracked(Path(candidate["path"]), pins, candidate["sha256"])
    gap, history, sources, catalogue, known, reserved = Discovery(frozen_candidate, state)
    alternatives = gap["alternatives"]
    prior = candidate.get("survivors")
    if prior:
        alternatives, consumed = HistoricalSurvivor(prior, pins, candidate["sha256"], snapshot,
                                                     switch_reader, build, gap, known, reserved)
        Require(history.isdisjoint(consumed), "historical tangent capture overlaps discovery or reserved saves")
        history.update(consumed)
    binding = dict(proposal=proposal_pin, candidates=candidate["sha256"], survivors=prior["sha256"] if prior else None,
                   config=profile["sha256"], switch_reader=switch_reader, working_reader=reader["revision"])
    controls, planned = FreezeControls(plan, ctx, binding)

    def Claims():
        return tuple(sorted((guard / "ProgressCapture").glob("*.json")))

    with ExitStack() as stack:
        databases = []
        db = Database(stack, Path(learning["store"]).absolute() / "Exposure.sqlite3", databases)
        baseline = learning["baseline"]
        frozen_raw, = db.execute("SELECT payload FROM frozen WHERE identity=?", (baseline,)).fetchone() or (None,)
        Require(frozen_raw is not None, "tangent comparison lacks frozen exposure")
        frozen = json.loads(frozen_raw)
        Require(digest(frozen) == baseline and frozen["registry"]["snapshot"] == snapshot
                and Path(frozen["supervisor"]).parent == guard, "tangent comparison exposure scope changed")
        CheckFrozen(frozen)
        claims = Claims()
        reports = [LoadReport(ctx, request, normal, pins, label="tangent") for request, normal, _, _ in controls]
        own = {path for path, _, _ in reports}
        excluded, reservation = Excluded(state, db, claims, own, profile, pins)
        excluded |= history | {"archive:" + row["source"] for row in plan["owners"]}
        Require(excluded.isdisjoint(planned), "tangent control overlaps prior exposure or ownership")

        def Recheck():
            CheckFrozen(frozen)
            Require(Claims() == claims and all(db.execute("PRAGMA data_version").fetchone() == v for db, v in databases)
                    and all(sha256(ReadBytes(path)).hexdigest() == pin for path, pin in pins.items())
                    and Candidates(state, sources)[2] == catalogue
                    and (reservation is None or reservation.exists() == (reservation in pins)),
                    "tangent comparison inputs changed")
            Worktree(sdk, switch_reader)
            Worktree(Path(settings["capture_root"]).resolve(strict=True), settings["capture_revision"])

        result.update(proposal_sha256=proposal_pin, snapshot=snapshot, freeze=binding,
                      candidates_count=len(alternatives), exclusions_sha256=TokenDigest(excluded),
                      capture_revision=settings["capture_revision"])
        if not all(report is not None for _, _, report in reports):
            prepared = []
            for slot, ((path, _, report), (request, _, _, _)) in enumerate(zip(reports, controls, strict=True)):
                if path not in claims:
                    status, reason = Admission(ctx, request, state)
                else:
                    status, reason = ("sealed", None) if report is not None else ("awaiting_report", None)
                prepared.append(dict(slot=slot, status=status, reason=reason,
                                     frozen_request=request if status == "native_ready" else None))
            Recheck()
            return dict(result, reason="tangent comparison awaits all three sealed ordinary controls", controls=prepared)

        groups, files, observations, processes, report_pins = [], [], {}, set(), []
        fresh = set(planned)
        for (claim, path, report), (request, _, expected, _) in zip(reports, controls, strict=True):
            VerifyToggle(report, expected, request["case"]["parameters"]["radius_mm"])
            owners = {(row["pid"], row["created"]) for row in report["native_owners"]}
            Require(len(owners) == 2 and processes.isdisjoint(owners), "tangent controls reused a native process")
            processes.update(owners)
            report_pins.append(pins[path])
            checkpoint = digest(report)
            tokens = {"checkpoint:" + checkpoint, "checkpoint:" + pins[path], "source:" + digest(json.loads(ReadBytes(claim)))}
            raw_files = {}
            for saved in report["archives"]:
                target = Path(saved["path"])
                raw = ReadBytes(target, 64 * 1024 * 1024)
                source = saved["sha256"]
                Require(sha256(raw).hexdigest() == source, "tangent native archive changed")
                pins[target] = source
                tokens.update({"archive:" + source, "resolved:" + sha256(SldprtArchive.from_bytes(raw).require(STREAM)).hexdigest()})
                raw_files[saved["file"]] = raw
                files.append(saved)
            Require((excluded | fresh).isdisjoint(tokens), "tangent archive or checkpoint was previously exposed")
            fresh.update(tokens)
            samples = Examples(report["measurements"], raw_files, checkpoint, observer=Observe)
            observations.update({row["source"]: row["truth"][OWNER][gap["field"]] for row in samples})
            groups.append(samples)
        outcome = Score(groups, gap, build, alternatives)
        payload = json.dumps([reader, files], allow_nan=False).encode()
        typed = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "typed"],
                                                  input=payload, timeout=120))
        Require([row["source"] for row in typed] == [row["sha256"] for row in files], "tangent typed source roster changed")
        disagreements = [row["source"] for row in typed if row.get("fields", {}).get("tangent_propagation", {}).get("value")
                         is not observations[row["source"]]]
        Recheck()
    return dict(result, status="held" if disagreements else "compared", reports=report_pins, comparison=outcome,
                reason="typed tangent ownership differs from fresh readback" if disagreements else "independent qualification remains pending",
                evidence_tokens=sorted(fresh), typed=typed, typed_disagreements=disagreements)


def Attach(learning, tangent_challenge, run, save, digest_file):
    candidate = learning.get("tangent_candidates")
    if not candidate or not tangent_challenge:
        return None
    try:
        spec = candidate.get("proposal")
        if spec is None:
            Require(tangent_challenge["artifact"] == CHALLENGE, "wrong tangent proposal artifact")
            spec = dict(path=str(run / CHALLENGE), sha256=tangent_challenge["sha256"])
        args = (learning, spec["path"], spec["sha256"])
        child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                               input=json.dumps(args, allow_nan=False).encode(), capture_output=True, timeout=480)
        if child.returncode:
            lines = child.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError(lines[-1][:350] if lines else "working tangent comparison failed")
        result = json.loads(child.stdout)
        Require(result["capture_authorized"] is False and result["registry_admission"] is False
                and result["publication"] is False, "unexpected tangent comparison authority")
        path = run / ARTIFACT
        prior = json.loads(ReadBytes(path)) if path.exists() or path.is_symlink() else None
        if prior and prior.get("reports"):
            Require(prior == result, "existing tangent comparison is sealed to other evidence")
        elif prior != result:
            save(path, result)
        return dict(status=result["status"], reason=result["reason"], artifact=path.name, sha256=digest_file(path),
                    capture_authorized=False, registry_admission=False)
    except ERRORS as error:
        return dict(status="held", reason=str(error)[:350], capture_authorized=False, registry_admission=False)


if __name__ == "__main__":
    args = json.load(sys.stdin)
    print(json.dumps(Typed(*args) if sys.argv[1:] == ["typed"] else Compare(*args), allow_nan=False))

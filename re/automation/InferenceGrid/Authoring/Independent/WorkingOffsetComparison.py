# SPDX-License-Identifier: MIT
"""Compare a sealed crossed-offset control with a pre-capture candidate freeze."""

from contextlib import ExitStack
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from CaseEvidence import ControlTokens
from ExperimentPlan import Admission, Normalize
from LearnSwitches import Observe, Predict
from NativeAcceptance.Records import ReadBytes
from OperationFields import Examples, Require
from ProgressCapture import Admit, CaseKey, ValidReport, ValidateRequest, Worktree
from Records import digest
from ReplayRetained import Candidates, SourceKey
from SwitchCounterexamples import Rank, ValidateGroups
from VerifyRules import CheckFrozen
from WorkingOffsetChallenge import ARTIFACT as PROPOSAL, Database, ERRORS, Exclusions, FEATURE, ReadTracked, RECIPE, Roster

FIELD = "offset_reverse@RecipeFeature"
OWNER = "RecipeFeature"
SCOPE = dict(native_type="Extrusion", family_code=320, operation_code=0)
ARTIFACT = "OffsetSwitchComparison.json"
STREAM = "Contents/Config-0-ResolvedFeatures"


def Sha(value):
    return isinstance(value, str) and len(value) == 64 and not set(value) - set("0123456789abcdef")


def BitCandidates(alternatives):
    Require(alternatives and len(alternatives) == len({digest(s) for s in alternatives}),
            "duplicate or missing frozen switch bit candidates")
    for step in alternatives:
        Require(step.keys() == {"offset", "mask", "flip"} and type(step["offset"]) is int
                and -1024 * 1024 <= step["offset"] < 1024 * 1024 and type(step["mask"]) is int
                and step["mask"] in (1, 2, 4, 8, 16, 32, 64, 128) and type(step["flip"]) is bool,
                "unrecognized frozen switch bit candidate")


def FrozenCandidates(record, build):
    gap = record["gaps"][FIELD]
    alternatives = gap["alternatives"]
    rule = record["rule"]
    Require(rule["build"] == build and FIELD not in rule["rules"] and gap["scope"] == SCOPE
            and gap["owner"] == OWNER and gap["field"] == "offset_reverse"
            and gap["reason"] == "ambiguous" and gap["discovery_exhausted"] is True
            and 1 < gap["candidates"] == len(alternatives),
            "crossed offset comparison requires the frozen ambiguous candidate roster")
    BitCandidates(alternatives)
    discovery = {tuple(row["source"]): row for row in record["discovery_proof"]}
    reserved = {tuple(row) for row in record["reserved_sources"]}
    receipts = {tuple(row["source"]): row for row in record["proof"]}
    Require(len(discovery) == record["discovery_cases"] == len(record["discovery_proof"]) > 0
            and len(reserved) == len(record["reserved_sources"]) >= 3 and reserved.isdisjoint(discovery)
            and receipts.keys() == reserved | discovery.keys() and len(receipts) == len(record["proof"]),
            "crossed offset frozen discovery and reserved rosters changed")
    tokens = set()
    for source, row in receipts.items():
        files = [saved["source"] for saved in row["files"]]
        checkpoint = row["checkpoint"]
        Require(len(source) == 3 and source[0].startswith("solidworks:") and all(Sha(v) for v in source[1:])
                and Sha(checkpoint) and len(files) >= 3 and all(Sha(v) for v in files)
                and len(files) == len(set(files)) and row["rule"] == digest(rule), "invalid retained switch proof")
        if source in discovery:
            Require(discovery[source]["checkpoint"] == checkpoint and sorted(files) == discovery[source]["archives"],
                    "crossed offset frozen discovery proof differs")
        seen = {"source:" + digest(list(source)), "checkpoint:" + checkpoint, *("archive:" + key for key in files)}
        Require(tokens.isdisjoint(seen), "frozen offset evidence resets consumed files or checkpoints")
        tokens.update(seen)
    return gap, tokens, set(receipts)


def FreezeRequest(proposal, proposal_pin, candidate_pin, config_pin, switch_reader):
    request = proposal["request"]
    Require(proposal["capture_authorized"] is False and proposal["registry_admission"] is False
            and proposal["status"] == "proposed_inactive" and isinstance(request, dict)
            and proposal["pending_request"] == request and request["snapshot"] == proposal["snapshot"],
            "crossed offset comparison awaits an admitted working proposal")
    Require(all(Sha(pin) for pin in (proposal_pin, candidate_pin, config_pin)), "invalid crossed offset freeze digests")
    case, feature = ValidateRequest(request)
    Require(feature == FEATURE and case["recipe"] == RECIPE and case["parameters"]["offset_mm"] < 0
            and case.get("options") == {"direction": 1}, "working proposal is outside the crossed offset control")
    return dict(request, switch_freeze=dict(proposal=proposal_pin, candidates=candidate_pin, config=config_pin,
                                           switch_reader=switch_reader, working_reader=proposal["reader"]["revision"]))


def LoadReport(ctx, request, normalized, pins, *, label="crossed offset"):
    claim_id = sha256(json.dumps(CaseKey(normalized), sort_keys=True).encode()).hexdigest()
    claim_path = ctx.guard / "ProgressCapture" / (claim_id + ".json")
    if not claim_path.exists() and not claim_path.is_symlink():
        return claim_path, None, None
    claim = ReadTracked(claim_path, pins)
    folder = Path(claim["folder"])
    Require(folder.resolve(strict=True) == folder.absolute() and folder.is_absolute(), "redirected offset capture folder")
    expected = Admit(request["case"], request, normalized, ctx.config["capture_revision"], ctx.config["host_sha256"])
    Require(claim == dict(expected, folder=str(folder))
            and ReadTracked(folder / "ProgressCaptureRequest.json", pins) == request
            and ReadTracked(folder / "Admission.json", pins) == expected,
            f"{label} capture did not retain the exact pre-capture candidate freeze")
    path = folder / "Report.json"
    if not path.exists() and not path.is_symlink():
        return claim_path, None, None
    report = ValidReport(ReadTracked(path, pins), folder, normalized)
    native = folder / "Native"
    batch = report["native_batch"]
    Require(batch["case_count"] == 1 and Path(batch["directory"]) == native, f"{label} report is not a single owned case")
    config_pin = report["configuration_sha256"]
    Require(Sha(config_pin), f"invalid {label} native case pin")
    base = native / ("Case" + config_pin[:16])
    manifest = ReadTracked(native / "BatchManifest.json", pins, batch["manifest_sha256"])
    Require(manifest == {"schema": 1, "cases": [{"configuration": str(base / "ConfiguredCase.json"), "output": str(base)}]}
            and ReadTracked(base / "ConfiguredCase.json", pins, config_pin) == normalized,
            f"{label} native manifest changed")
    for phase in ("first", "second"):
        ReadTracked(base / (phase + "-owner.json"), pins)
        ReadTracked(base / (phase + "-native.json"), pins)
    ReadTracked(base / normalized["recipe"] / "measurements.json", pins)
    ReadTracked(base / normalized["recipe"] / "receipt.json", pins)
    code = (
        "import json,sys;sys.path.insert(0,sys.argv[1]);"
        "from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid;"
        "print(json.dumps(VerifySolid(json.load(sys.stdin),sys.argv[2])))"
    )
    capture = Path(ctx.config["capture_root"]).resolve(strict=True)
    verified = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-c", code,
        str(capture / "re/automation"), str(base)], cwd=capture, input=json.dumps(normalized).encode(), timeout=120))
    Require(dict(verified, native_batch=batch) == report, f"{label} report differs from independently replayed custody")
    return claim_path, path, report


def VerifyCrossing(report, request):
    observed = report["measurements"]["observations"]["reopened_files"]
    start = abs(request["case"]["parameters"]["offset_mm"]) / 1000
    depth = request["case"]["parameters"]["depth_mm"] / 1000
    for suffix, reversed_direction in (("baseline-a", False), ("baseline-b", False), ("direction-negative", True)):
        value = observed[f"{RECIPE}-solidworks-{suffix}.SLDPRT"]
        feature, = [f for f in value["feature_tree"] if f["name"] == OWNER]
        sketch, = [s for s in value["sketches"] if s["name"] == "RecipeProfile"]
        op = feature["operation"]
        Require(feature["suppressed"] is False and feature["warning"] is False and feature["error_code"] == 0
                and op["kind"] == "extrude" and op["from_type"] == 3 and op["end1"] == 0
                and op["offset_reverse"] is True and op["reverse_direction"] is reversed_direction
                and isclose(op["offset_m"], start, rel_tol=0, abs_tol=1e-9)
                and isclose(op["depth1_m"], depth, rel_tol=0, abs_tol=1e-9)
                and all(isclose(v, p, rel_tol=0, abs_tol=1e-8)
                        for v, p in zip(sketch["normal_world"], (0, 0, 1), strict=True)),
                f"fresh native offset readback missed the crossed control: {suffix}")


def CompareSamples(samples, gap, build):
    ValidateGroups([samples], build)
    ranked, = Rank(gap["alternatives"], [samples], gap, build, Predict)
    count = len(ranked["survivors"])
    status = "refuted" if not count else "single_survivor" if count == 1 else "narrowed" if ranked["eliminated"] else "unchanged"
    return dict(ranked, candidate_status=status, survivors_count=count)


def TypedSamples(reader, files):
    root = Path(reader["root"]).resolve(strict=True)
    Worktree(root, reader["revision"])
    manifest = root / "re/automation/Corpus.json"
    Require(sha256(ReadBytes(manifest)).hexdigest() == reader["manifest_sha256"], "crossed offset working reader manifest changed")
    sys.path.insert(0, str(root / "src"))
    from convert.adapters.base import ReadOptions
    from convert.adapters.solidworks.Core.Adapter import SldprtAdapter
    from WorkingOffset import Project
    import convert

    Require(Path(convert.__file__).resolve().is_relative_to(root / "src"), "wrong crossed offset typed reader")
    options = ReadOptions(strict=True, include_brep=False, include_tessellation=False,
                          values={"resolve_components": False, "discover_companions": False})
    adapter = SldprtAdapter()
    result = []
    for saved in files:
        path = Path(saved["path"])
        try:
            row, = Project(adapter.read(path, options), path, saved["sha256"])
        except ERRORS as error:
            row = dict(status="held", source=saved["sha256"], reason=str(error)[:240])
        result.append(dict(file=saved["file"], projection=row))
    Worktree(root, reader["revision"])
    return result


def Compare(learning, proposal_path, proposal_pin, reservations):
    from ExtrusionCounterexamples import TokenDigest

    result = dict(status="held", role="counterexample_discovery", capture_authorized=False,
                  registry_admission=False, publication=False, native_acceptance="not_established")
    pins = {}
    proposal = ReadTracked(Path(proposal_path), pins, proposal_pin)
    if proposal.get("pending_request") is None:
        return dict(result, reason="crossed offset comparison awaits an admitted working proposal")
    candidate = learning["offset_candidates"]
    candidate_path = Path(candidate["path"])
    build = learning["build"]
    gap, prior_tokens, roster_sources = FrozenCandidates(ReadTracked(candidate_path, pins, candidate["sha256"]), build)
    profile = learning["extrusion_owner"]
    config = Path(profile["config"]).resolve(strict=True)
    settings = ReadTracked(config, pins, profile["sha256"])
    guard = config.parent
    state = ReadTracked(guard / "Status.json", pins, proposal["snapshot"])
    groups, _, catalogue = Candidates(state, roster_sources)
    Require({SourceKey(row) for rows in groups.values() for row in rows if row[2]["case"]["recipe"] == RECIPE}
            == roster_sources, "frozen offset evidence refers to different catalogue cases")
    ctx = SimpleNamespace(guard=guard, path=config, config=settings, snapshot=proposal["snapshot"],
                          fields=ReadTracked(guard / "FieldCycle.json", pins), output=Path(settings["output"]))
    baseline = learning["baseline"]
    revision = settings["capture_revision"]
    Require(proposal["baseline"] == baseline and proposal["capture_revision"] == revision
            and proposal["recipe"] == RECIPE and proposal["feature"] == FEATURE,
            "crossed offset capture scope differs from the working proposal")
    oracle = ReadTracked(Path(settings["host"]).resolve(strict=True), pins, settings["host_sha256"])
    Require(oracle["verification_mode"] == "fresh_process", "crossed offset owner requires independent native reopen")
    sdk = Path(settings["reader"]).resolve(strict=True)
    switch_reader = settings["pins"]["reader"]
    Require(candidate.get("reader_revision", switch_reader) == switch_reader, "crossed offset candidate reader changed")
    request = FreezeRequest(proposal, proposal_pin, candidate["sha256"], profile["sha256"], switch_reader)
    normalized = Normalize(ctx, request["case"])
    planned = ControlTokens(normalized)
    Require(digest(normalized) == proposal["normalized_sha256"] and sorted(planned) == proposal["tokens"],
            "crossed offset normalized case or tokens changed")
    databases = []
    with ExitStack() as stack:
        db = Database(stack, Path(learning["store"]).absolute() / "Exposure.sqlite3", databases)
        frozen_raw, = db.execute("SELECT payload FROM frozen WHERE identity=?", (baseline,)).fetchone() or (None,)
        Require(frozen_raw is not None, "crossed offset comparison lacks its frozen exposure baseline")
        frozen = json.loads(frozen_raw)
        Require(digest(frozen) == baseline and frozen["registry"]["snapshot"] == ctx.snapshot
                and Path(frozen["supervisor"]).parent == guard, "crossed offset exposure baseline changed")
        CheckFrozen(frozen)
        claim, report_path, report = LoadReport(ctx, request, normalized, pins)
        owner_reservations = [Path(path).absolute() for path in reservations]
        roster = Roster(ctx, profile, owner_reservations)
        claims, crossed, ledgers = roster
        excluded, prior = Exclusions(ctx, state, db, stack, databases, pins,
                                      (tuple(path for path in claims if path != claim), crossed, ledgers))
        excluded |= prior_tokens | {"archive:" + row["source"] for row in proposal["owners"]}
        Require(excluded.isdisjoint(planned), "crossed offset case overlaps prior exposure or ownership")

        def Recheck():
            CheckFrozen(frozen)
            Require(Roster(ctx, profile, owner_reservations) == roster
                    and all(db.execute("PRAGMA data_version").fetchone() == before for db, before in databases)
                    and all(sha256(ReadBytes(path)).hexdigest() == pin for path, pin in pins.items())
                    and Candidates(state, roster_sources)[2] == catalogue,
                    "crossed offset comparison inputs changed")

        result.update(proposal_sha256=proposal_pin, candidates_sha256=candidate["sha256"],
                      snapshot=ctx.snapshot, exclusions_sha256=TokenDigest(excluded),
                      capture_revision=revision, switch_reader=switch_reader)
        if report is None:
            Require(not any(row["status"] not in ("failed", "cancelled", "rejected") for row in prior),
                    "another crossed offset plan already owns the contrast")
            if claim not in claims:
                admission, reason = Admission(ctx, request, state)
                if admission != "native_ready":
                    return dict(result, reason=reason, frozen_request=None)
            Recheck()
            return dict(result, reason="crossed offset comparison awaits its sealed capture",
                        frozen_request=request if claim not in claims else None)

        VerifyCrossing(report, request)
        Worktree(sdk, switch_reader)
        sys.path.insert(0, str(sdk / "src"))
        from convert.adapters.solidworks import SldprtArchive
        import convert

        Require(Path(convert.__file__).resolve().is_relative_to(sdk / "src"), "wrong crossed offset switch SDK")
        data = {}
        receipt = digest(report)
        consumed = planned | {"source:" + digest(json.loads(ReadBytes(claim))), "checkpoint:" + receipt,
                              "checkpoint:" + pins[report_path]}
        for saved in report["archives"]:
            path = Path(saved["path"])
            raw = ReadBytes(path, 64 * 1024 * 1024)
            Require(sha256(raw).hexdigest() == saved["sha256"], "crossed offset saved bytes changed")
            stream = SldprtArchive.from_bytes(raw).require(STREAM)
            data[saved["file"]] = raw
            pins[path] = saved["sha256"]
            consumed.update({"archive:" + saved["sha256"], "resolved:" + sha256(stream).hexdigest()})
        Require(excluded.isdisjoint(consumed), "crossed offset archive or checkpoint was previously exposed")
        samples = Examples(report["measurements"], data, receipt, observer=Observe)
        outcome = CompareSamples(samples, gap, build)
        payload = json.dumps([proposal["reader"], report["archives"]], allow_nan=False).encode()
        typed = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "typed"],
                                                  input=payload, timeout=120))
        native = report["measurements"]["observations"]["reopened_files"]
        disagreements = []
        for saved, row in zip(report["archives"], typed, strict=True):
            observed, = [f["operation"] for f in native[saved["file"]]["feature_tree"] if f["name"] == OWNER]
            projection = row["projection"]
            fields = projection.get("fields", {})
            if (row["file"] != saved["file"] or projection["source"] != saved["sha256"]
                    or projection["status"] != "provisional_offset_switch" or fields.get("owner_name") != OWNER
                    or fields.get("offset_reverse", {}).get("value") is not observed["offset_reverse"]
                    or fields.get("reverse_direction") is not observed["reverse_direction"]
                    or fields.get("offset_m") != observed["offset_m"] or fields.get("depth_m") != observed["depth1_m"]):
                disagreements.append(saved["file"])
        Worktree(sdk, switch_reader)
        Worktree(Path(settings["capture_root"]).resolve(strict=True), revision)
        Recheck()
    return dict(result, status="held" if disagreements else "compared", frozen_request=None,
                reason="typed offset ownership differs from crossed native readback" if disagreements
                else "independent qualification remains pending", report_sha256=pins[report_path],
                evidence_tokens=sorted(consumed), comparison=outcome, typed=typed, typed_disagreements=disagreements)


def Attach(learning, offset_challenge, run, save, digest_file):
    candidate = learning.get("offset_candidates")
    if not candidate or not offset_challenge:
        return None
    try:
        spec = candidate.get("proposal")
        if spec is None:
            Require(offset_challenge["artifact"] == PROPOSAL, "wrong crossed offset proposal artifact")
            spec = dict(path=str(run / PROPOSAL), sha256=offset_challenge["sha256"])
        reservations = {run.parent.parent / "Rules/ExtrusionIntents"}
        if learning.get("extrusion_intents"):
            reservations.add(Path(learning["extrusion_intents"]))
        profile = learning["extrusion_owner"]
        if profile.get("directory"):
            reservations.add(Path(profile["directory"]) / "Rules/ExtrusionIntents")
        payload = (learning, spec["path"], spec["sha256"], [str(root / "Reservations.sqlite3") for root in sorted(reservations)])
        child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                               input=json.dumps(payload, allow_nan=False).encode(), capture_output=True, timeout=300)
        if child.returncode:
            lines = child.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError(lines[-1][:350] if lines else "crossed offset comparison failed")
        result = json.loads(child.stdout)
        Require(result["capture_authorized"] is False and result["registry_admission"] is False
                and result["publication"] is False, "unexpected crossed offset comparison authority")
        path = run / ARTIFACT
        prior = json.loads(ReadBytes(path)) if path.exists() or path.is_symlink() else None
        if prior and prior.get("report_sha256"):
            Require(prior == result, "existing crossed offset comparison is sealed to other evidence")
        elif prior != result:
            save(path, result)
        return dict(status=result["status"], reason=result["reason"], artifact=path.name, sha256=digest_file(path),
                    capture_authorized=False, registry_admission=False)
    except ERRORS as error:
        return dict(status="held", reason=str(error)[:350], capture_authorized=False, registry_admission=False)


if __name__ == "__main__":
    args = json.load(sys.stdin)
    result = TypedSamples(*args) if sys.argv[1:] == ["typed"] else Compare(*args)
    print(json.dumps(result, allow_nan=False))

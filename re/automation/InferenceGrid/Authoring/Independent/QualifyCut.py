# SPDX-License-Identifier: MIT
"""Check conditional cut semantics against sealed fresh-process owner cases."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from CaseEvidence import Observe
from ConditionalChallenge import CutTokens
from NativeAcceptance.Records import ReadBytes
from OperationFields import Examples, Require
from P04CaptureRequest import BuildP04Request, Sha256
from ProgressCapture import CaseKey, Read, ValidReport, Worktree
from QualifiedRead import CheckFrozen, LoadProof, ROOT
from Records import digest
from RetainedCycle import Clean, Pin


def CutCheck():
    from VerifyCuts import check
    import convert

    Require(Path(convert.__file__).resolve().is_relative_to(ROOT / "src"),
            "use the pinned conditional verifier checkout in a clean process")
    return check


def CompareCutCases(cases, *, build, excluded_tokens=()):
    """Compare prechecked native observations without assigning a freshness role."""
    Require(len(cases) == 2 and isinstance(build, str) and build, "two exact-build cut cases required")
    check = CutCheck()
    used = set(excluded_tokens)
    receipts = []
    baseline_depths = set()
    for case in cases:
        planned = CutTokens(case["case"])
        tokens = set(case["tokens"]) | planned
        Require(used.isdisjoint(tokens), "cut cases overlap prior exposure or one another")
        samples = case["samples"]
        Require(len(samples) == 11 and len({s["source"] for s in samples}) == 11
                and len({s["checkpoint"] for s in samples}) == 1
                and all(s["build"] == build for s in samples), "wrong cut build or incomplete paired saves")
        results = check(case)
        blind = [item["depth_m"] for item in results if item["end_condition"] == 0]
        Require(len(blind) == 10 and len(set(blind)) >= 2
                and results[0]["end_condition"] == 0 and results[-1]["end_condition"] == 1,
                "paired cut is missing independent blind-depth edits or the final through-all variant")
        baseline_depths.add(results[0]["depth_m"])
        used.update(tokens)
        receipts.append(dict(source=case["source"], tokens=sorted(tokens), saves=results))
    Require(len(baseline_depths) == 2, "independent cases have the same baseline cut depth")
    return dict(status="conditional_checks_passed", contract="conditional-cut", scalar_status="held",
                registry_admission=False, publication=False, native_acceptance="not_established",
                build=build, counts={"blind": 20, "through_all": 2}, cases=receipts)


def CaptureReports(proposal, snapshot, settings, claims):
    """Load exact ProgressCapture seals and rerun their pinned native receipt verifier."""
    from convert.adapters.solidworks import SldprtArchive

    result, consumed, processes = [], set(), set()
    capture = Path(settings["capture_root"]).resolve(strict=True)
    for candidate in proposal["cases"]:
        request = BuildP04Request(candidate, snapshot)
        case = request["case"]
        identity = sha256(json.dumps(CaseKey(case), sort_keys=True).encode()).hexdigest() + ".json"
        Require(identity in claims, "frozen cut pair not yet sealed: missing owner claim")
        claim = json.loads(claims[identity])
        folder = Path(claim["folder"])
        Require(folder.is_absolute() and folder.resolve(strict=True) == folder, "redirected cut capture folder")
        Require(claim["case"] == case and claim["normalized"] == case and claim["request"] == request
                and claim["revision"] == settings["capture_revision"]
                and claim["host_sha256"] == settings["host_sha256"]
                and Read(folder / "ProgressCaptureRequest.json") == request
                and dict(Read(folder / "Admission.json"), folder=str(folder)) == claim,
                "cut admission differs from the frozen proposal")
        path = folder / "Report.json"
        Require(path.is_file(), "frozen cut pair not yet sealed: missing report")
        raw = ReadBytes(path)
        report = ValidReport(json.loads(raw), folder, case)
        native = folder / "Native"
        batch = report["native_batch"]
        Require(batch["case_count"] == 1 and Path(batch["directory"]) == native, "invalid cut native batch")
        manifest = Read(native / "BatchManifest.json", batch["manifest_sha256"])
        cfg = report["configuration_sha256"]
        Require(Sha256(cfg), "invalid cut configuration pin")
        base = native / ("Case" + cfg[:16])
        Require(manifest == {"schema": 1, "cases": [
            {"configuration": str(base / "ConfiguredCase.json"), "output": str(base)}]}
            and Read(base / "ConfiguredCase.json", cfg) == case, "cut native manifest or case changed")
        code = (
            "import json,sys;sys.path.insert(0,sys.argv[1]);"
            "from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid;"
            "print(json.dumps(VerifySolid(json.load(sys.stdin),sys.argv[2])))"
        )
        verified = json.loads(subprocess.check_output(
            [sys.executable, "-I", "-B", "-c", code, str(capture / "re/automation"), str(base)],
            cwd=capture, input=json.dumps(case).encode(), timeout=120,
        ))
        Require(dict(verified, native_batch=batch) == report, "sealed cut report differs from native receipts")
        owners = {(row["pid"], row["created"]) for row in report["native_owners"]}
        Require(len(owners) == 2 and processes.isdisjoint(owners), "cut cases reuse a native process")
        processes.update(owners)
        data = {a["file"]: ReadBytes(Path(a["path"])) for a in report["archives"]}
        pin = sha256(raw).hexdigest()
        samples = Examples(report["measurements"], data, digest(report), observer=Observe)
        tokens = CutTokens(case) | {"source:" + digest(claim), "checkpoint:" + digest(report)}
        Require(set(candidate["tokens"]) == CutTokens(case), "cut proposal changed its controlled inputs")
        for sample in samples:
            stream = SldprtArchive.from_bytes(sample["raw"]).streams["Contents/Config-0-ResolvedFeatures"]
            Require(stream, "missing cut resolved stream")
            tokens.update({"archive:" + sample["source"], "resolved:" + sha256(stream).hexdigest()})
        Require(ReadBytes(path) == raw, "cut capture report changed during qualification")
        consumed.add(identity)
        result.append(dict(case=candidate["selection"]["case"], source=identity, samples=samples,
                           tokens=sorted(tokens), report=pin, path=str(path)))
    return result, consumed


def ReplayCapturePlans(proposal, state, roots):
    replay = Path(__file__).with_name("ReplayChallenges.py")
    request = json.dumps(dict(revision=state["source_pin"], cases=proposal["cases"])).encode()
    expected_plans = [candidate["capture_plan_digest"] for candidate in proposal["cases"]]
    for root, pin in sorted(roots):
        Worktree(root, pin)
        plans = json.loads(subprocess.check_output(
            [sys.executable, "-I", "-B", replay], cwd=root, input=request, timeout=120,
        ))
        Require(plans == expected_plans, "cut plans differ across sealed capture checkouts")


def QualifyCutPair(proposal_path, proposal_sha256, config_path, config_sha256, db, *, build):
    """Verify a pinned cut proposal with its sealed native cases and current exclusions."""
    revision = Pin(ROOT)
    Clean(ROOT, revision)
    proposal_path = Path(proposal_path).absolute()
    raw = ReadBytes(proposal_path)
    Require(sha256(raw).hexdigest() == proposal_sha256, "cut proposal digest changed")
    payload = json.loads(raw)
    proposal = payload.get("experiments", {}).get("P04") if "experiments" in payload else payload
    reference = json.loads(ReadBytes(ROOT / "re/automation/Acceptance/MeasuredSource/ConditionalCut.json"))
    Require(proposal["contract"] == "conditional-cut" and proposal["registry_admission"] is False
            and proposal["reference_sha256"] == reference["sha256"]
            and proposal["reference_revision"] == reference["revision"]
            and len(proposal["cases"]) == 2, "wrong or incomplete conditional cut proposal")
    version = db.execute("pragma data_version").fetchone()
    baseline = proposal["baseline"]
    record = LoadProof(db, baseline, "P04")
    CheckFrozen(record)
    Require(record["fields"]["P04"] == ["cut_depth_mm@BlindCut"], "conditional cut scope changed")
    config = Path(config_path).resolve(strict=True)
    settings = Read(config, config_sha256)
    folder = Path(record["supervisor"]).parent
    Require(config.parent == folder, "cut capture configuration belongs to another guard")
    status = folder / "Status.json"
    frozen = ReadBytes(status)
    snapshot = sha256(frozen).hexdigest()
    state = json.loads(frozen)
    Require(snapshot == proposal["snapshot"] == record["registry"]["snapshot"]
            and state["source_pin"] == proposal["capture_revision"],
            "cut seal snapshot or guard revision changed")
    guard_root = Path(state["source_root"]).resolve(strict=True)
    capture_root = Path(settings["capture_root"]).resolve(strict=True)
    roots = {(guard_root, state["source_pin"]), (capture_root, settings["capture_revision"])}
    ReplayCapturePlans(proposal, state, roots)
    host = Path(settings["host"]).resolve(strict=True)
    host_record = Read(host, settings["host_sha256"])
    Require(host_record["verification_mode"] == "fresh_process" and host_record.get("desktop_workers"),
            "cut host is not an independent desktop oracle")
    decoder = Path(__file__).with_name("CutTermination.py")
    verifier = decoder.with_name("VerifyCuts.py")
    for path in (decoder, verifier):
        relative = path.relative_to(ROOT).as_posix()
        expected = subprocess.check_output(["git", "-C", ROOT, "show", reference["revision"] + ":" + relative])
        Require(ReadBytes(path).replace(b"\r\n", b"\n") == expected.replace(b"\r\n", b"\n"),
                "conditional cut verifier differs from discovery proof")
    CutCheck()

    def Claims():
        return {p.name: ReadBytes(p) for p in (folder / "ProgressCapture").glob("*.json")}

    prior = Claims()
    cases, own = CaptureReports(proposal, snapshot, settings, prior)
    excluded = {token for token, in db.execute("SELECT DISTINCT token FROM exposure")}
    for name in prior.keys() - own:
        case = json.loads(prior[name])["normalized"]
        if case["recipe"] == "P04":
            excluded.update(CutTokens(case))
    for cohort in state["cohorts"]:
        plan = ReadBytes(Path(cohort["run"]) / "AuthoringPlan.json")
        Require(sha256(plan).hexdigest() == cohort["hashes"]["AuthoringPlan.json"], "changed cut cohort")
        for sample in json.loads(plan)["samples"].values():
            if sample["application"] == "solidworks" and sample["case"]["recipe"] == "P04":
                excluded.update(CutTokens(sample["case"]))
    result = CompareCutCases(cases, build=build, excluded_tokens=excluded)
    from ProjectCut import InspectCut

    scopes = []
    for case, observation in zip(cases, result["cases"], strict=True):
        for sample, value in zip(case["samples"], observation["saves"], strict=True):
            scope = InspectCut(sample["raw"], measured=value)["scope"]
            if scope not in scopes:
                scopes.append(scope)
    CheckFrozen(record)
    Clean(ROOT, revision)
    for root, pin in sorted(roots):
        Worktree(root, pin)
    Require(Claims() == prior and Read(config, config_sha256) == settings and ReadBytes(status) == frozen
            and Read(host, settings["host_sha256"]) == host_record
            and ReadBytes(proposal_path) == raw and db.execute("pragma data_version").fetchone() == version
            and all(sha256(ReadBytes(Path(case["path"]))).hexdigest() == case["report"] for case in cases),
            "cut evidence changed while qualifying the pair")
    return dict(result, status="qualified_conditional_cut", exposure="fresh_independent_pair", scopes=scopes,
                revision=revision, snapshot=snapshot, baseline=baseline, proposal_sha256=proposal_sha256,
                report_sha256=[case["report"] for case in cases])

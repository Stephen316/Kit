import subprocess
import sys
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from Artifacts import Artifacts
from CatalogueReplay import completed_result
from EncoderRoundTrip.InvestigationPool import PROGRAMME_FILES
from GapRepair.CatalogueBinding import bind_catalogue
from Investigator.Evidence import Evidence
from Investigator.GuardDiagnostics import PROPERTY_DIAGNOSTIC
from Investigator.HostHoldouts import HostHoldouts
from Investigator.Storage import digest, git, read, record


def pin(path):
    return {"path": str(path), "sha256": digest(path.read_bytes())}


def scope_publication(state, pause):
    class PausingHoldouts(HostHoldouts):
        def marker(self, path, value):
            super().marker(path, value)
            if pause and path.parent.name == "Historical":
                record(state / "FirstProtection.json", {"case": value["case"]})
                while True:
                    time.sleep(1)

    scope = digest("legacy handleless scope")
    roster = {"samples": {"solidworks:" + digit * 16: {"native_verified": True} for digit in "ab"}}
    PausingHoldouts(state).recover_history([], investigator_sources={scope: [(digest(roster), roster)]})


def check_scope_publication(state):
    scope = digest("legacy handleless scope")
    decision = state / "Investigator" / scope / "Decision000001"
    source, request = (decision / filename for filename in ("Input.json", "Request.json"))
    record(source, {"context": {"recent_history": [{"result": {"failures": [{"reason": "legacy evidence"}]}}]}})
    record(request, {"input_sha256": digest(source.read_bytes())})
    request_sha = digest(request.read_bytes())
    holdouts = HostHoldouts(state)
    holdouts.recover_history([])
    record(holdouts.path("UnattributedScopeExposure/Resolved", [scope, request_sha]), {
        "schema": 1, "scope_sha256": scope, "request_sha256": request_sha,
        "catalogues": [digest("old unproved record")], "basis": "authenticated_scope_catalogues",
    })
    assert holdouts.independence_status()["status"] == "independent_evidence_blocked"
    command = [sys.executable, "-B", __file__, "--scope-publication-probe", str(state)]
    child = subprocess.Popen([*command, "--pause"], cwd=ROOT)
    try:
        deadline = time.monotonic() + 30
        while not (state / "FirstProtection.json").is_file():
            if child.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError("scope publication child never wrote its first protection")
            time.sleep(.05)
        assert HostHoldouts(state).independence_status()["status"] == "independent_evidence_blocked"
        assert len(list((state / "HostHoldouts/Historical").glob("*.json"))) == 1
    finally:
        if child.poll() is None:
            child.kill()
        child.wait(timeout=10)
    assert HostHoldouts(state).independence_status()["status"] == "independent_evidence_blocked"
    subprocess.run(command, cwd=ROOT, timeout=30, check=True)
    assert HostHoldouts(state).independence_status()["status"] == "independent_evidence_eligible"
    proof = next((state / "HostHoldouts/UnattributedScopeExposure/ResolvedV2").glob("*.json"))
    first = digest(proof.read_bytes())
    protection = next((state / "HostHoldouts/Historical").glob("*.json"))
    protection.unlink()
    assert HostHoldouts(state).independence_status()["status"] == "independent_evidence_blocked"
    subprocess.run(command, cwd=ROOT, timeout=30, check=True)
    assert HostHoldouts(state).independence_status()["status"] == "independent_evidence_eligible"
    assert digest(proof.read_bytes()) == first
    assert len(list((state / "HostHoldouts/Historical").glob("*.json"))) == 2
    assert list(state.rglob("Request.json")) == [request] and digest(request.read_bytes()) == request_sha


def exercise(work):
    work.mkdir(parents=True)
    check_scope_publication(work / "ScopePublication")
    programme = work / "Programme"
    capture = programme / "Catalogue"
    subprocess.run([sys.executable, "-B", str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
                    str(capture), "fresh_process", "--grouped"], cwd=ROOT, timeout=120, check=True,
                   capture_output=True)
    report_path = capture / "CatalogueResult.json"
    report = read(report_path)
    store = Artifacts(capture / "Store", create=False)
    feature = "family:extrude:boss-base-extrude"
    samples = {}
    for identity, sample in report["samples"].items():
        job = next(item for item in sample["jobs"] if item["kind"].startswith("capture."))
        _, records = completed_result(store, job)
        samples[identity] = {"feature": feature, "case": records["case"]}
    record(capture / "AuthoringPlan.json", {"inputs_sha256": report["plan_sha256"], "samples": samples,
                                          "mode": "discovery"})
    record(capture / "AuthoringRun.json", {"fixture": True})
    revision = git(ROOT, "rev-parse", "HEAD")
    record(programme / "ProgrammeCataloguePlan.json", {"source_root": str(ROOT), "source_revision": revision})
    catalogue = bind_catalogue(report_path, capture / "Store")
    evidence = Evidence([catalogue], work / "SelectFixture")
    evidence.failures(feature)
    guard = next((key, group) for key, group, _, _ in evidence.groups.values() if any(
        detail["actual"].get("diagnostic", {}).get("code") == PROPERTY_DIAGNOSTIC
        for rows in group["cases"].values() for row in rows for detail in row["failures"]
    ))
    unsupported = next((key, group) for key, group, _, _ in evidence.groups.values() if key != guard[0])
    auth = work / "Auth"
    auth.mkdir()
    authorization = {"mode": "limited", "total_calls": 5, "basis": "isolated preparation fixture",
                     "approved_at": "2026-12-09T00:00:00+00:00"}
    for name, (rule, group), share, count in (
        ("supported", guard, True, 1),
        ("unshared", guard, False, 0),
        ("unsupported", unsupported, True, 0),
        ("unknown_history", guard, True, 0),
        ("handleless_history", guard, True, 0),
        ("matching_request", guard, True, 0),
    ):
        area = work / name
        shared = area / "Shared"
        shared.mkdir(parents=True)
        retained = []
        if name in {"unknown_history", "handleless_history"}:
            decision = shared / "Investigator" / digest("unknown prior scope") / "Decision000001"
            original_input = decision / "Input.json"
            context = ({"capture_id": "capture-" + "a" * 16} if name == "unknown_history"
                       else {"recent_history": [{"result": {"failures": [{"reason": "legacy evidence"}]}}]})
            record(original_input, {"context": context})
            request = decision / "Request.json"
            record(request, {"input_sha256": digest(original_input.read_bytes())})
            retained.append(request)
        if name == "matching_request":
            request = shared / "Old" / "Scope" / "Request.json"
            record(request, {"rule": rule, "catalogue_sha256": catalogue["sha256"],
                             "finding": {"failures": [{"reason": "legacy shared failure"}]}})
            retained.append(request)
        repair = {"image": "auto", "modules": ["src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"],
                  "guidance": "offline protocol fixture", "max_calls": 3, "share_failure_evidence": share}
        request, proposal, group_path = [area / "Original" / filename for filename in (
            "Request.json", "Proposal.json", "Group.json")]
        record(request, {"rule": rule, "catalogue_sha256": catalogue["sha256"], "finding": {"reason": "reader_gap"}})
        record(proposal, {"status": "needs_evidence"})
        record(group_path, group)
        pending = {}
        for key, path in zip(("request", "proposal", "group"), (request, proposal, group_path), strict=True):
            pending.update({key: str(path), key + "_sha256": digest(path.read_bytes())})
        intake = area / "InputIntake.json"
        record(intake, {"schema": 1, "profile": repair, "pending": [pending], "catalogue": catalogue,
                        "reservations": [{"request": str(request), "request_sha256": pending["request_sha256"]}]})
        settings = {"native_root": str(ROOT), "native_revision": revision, "controller_revision": revision,
                    "shared_ledger": str(shared), "authorization": authorization, "model": "gpt-6.2-sol",
                    "effort": "medium"}
        admission = area / "Authority.json"
        record(admission, {**settings, "schema": 1, "scope": "independent_investigator",
            "programme": str(programme), "pins": {key: digest((programme / key).read_bytes()) for key in PROGRAMME_FILES},
            "codex_home": str(auth), "repair_profile": repair, "directory": str(area / "Pool"),
            "baseline_intake": {"manifest": str(intake), "sha256": digest(intake.read_bytes())},
            "progressive_authority": None})
        baseline = area / "Baseline.json"
        record(baseline, {**settings, "no_progress_limit": 3, "catalogues": [catalogue],
                          "directory": str(area / "PriorInvestigator"),
                          "repairs": {"manifest": str(intake), "sha256": digest(intake.read_bytes())}})
        output = area / "Feed"
        spec = area / "Feed.json"
        record(spec, {"admission": pin(admission), "baseline_profile": pin(baseline),
                      "progressive_authority": None, "directory": str(output)})
        command = [sys.executable, "-B", str(ROOT / "re/automation/EncoderRoundTrip/InvestigationFeed.py"),
                   "--spec", str(spec), "--sha256", digest(spec.read_bytes()), "--once", "--prepare-only"]
        for _ in range(2):
            subprocess.run(command, cwd=ROOT, timeout=120, check=True)
            rows = read(output / "Status.json")["pool"]["jobs"]
            assert len(rows) == count and all(row["attempts"] == 0 for row in rows), rows
            assert not (output / "SupervisorOwner.json").exists()
        assert sorted(shared.rglob("Request.json")) == retained
        holdouts = HostHoldouts(shared)
        if name == "unknown_history":
            assert holdouts.independence_status()["reason"] == "historical_capture_exposure_unattributed"
            assert not any(holdouts.historical(case) for case in samples)
        elif name == "handleless_history":
            assert holdouts.independence_status()["reason"] == "historical_scope_exposure_unattributed"
            assert not any(holdouts.historical(case) for case in samples)
            assert len(list((shared / "HostHoldouts/UnattributedScopeExposure/Open").glob("*.json"))) == 1
        elif name == "matching_request":
            assert all(holdouts.historical(case) for case in samples)
    record(work / "Proof.json", {"status": "passed", "repeatable_guard_queued": True,
           "same_question_reused": True, "unsupported_and_unshared_guards_refused": True,
           "unknown_scope_blocks_qualification_without_marking_fresh_cases": True,
           "unknown_handleless_scope_blocks_qualification_and_is_audited": True,
           "interrupted_scope_protection_remained_blocked_then_resumed_idempotently": True,
           "exact_legacy_request_catalogue_still_marked_historical": True,
           "real_feeder_cli_and_controller": True, "cloud_calls": 0, "native_cad_launches": 0})


if __name__ == "__main__":
    if sys.argv[1] == "--scope-publication-probe":
        scope_publication(Path(sys.argv[2]).resolve(), "--pause" in sys.argv[3:])
    elif sys.argv[1] == "--scope-publication-proof":
        check_scope_publication(Path(sys.argv[2]).resolve())
    else:
        exercise(Path(sys.argv[1]).resolve())

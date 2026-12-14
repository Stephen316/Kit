import os
import shutil
import subprocess
import sys
import time
import faulthandler
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from Artifacts import Artifacts
from CatalogueReplay import completed_result
from GapRepair.CatalogueBinding import bind_catalogue, validate_catalogue
from GapRepair.EvidenceRequests import export_requests, export_supplement
from GapRepair.Run import process as initial_repair
from Investigator.Broker import Broker
from Investigator.Evidence import Evidence
from Investigator.GuardDiagnostics import PROPERTY_DIAGNOSTIC, acquire
from Investigator.HostHoldouts import HostHoldouts
from Investigator.Native import Native
from Investigator.RepairIntake import import_charges, load_requests
from Investigator.RepairLoop import RepairLoop
from Investigator.Source import Sources
from Investigator.Storage import digest, git, read, record
from Investigator.Verify import Verification
from Records import digest as case_digest


MODULE = "src/convert/adapters/solidworks/Archive/Properties/ReadPropManager.py"


def phase(work, name):
    record(work / "Progress.json", {"phase": name, "at": time.time()})


def install_provider_fixture(work):
    binary = work / "ProviderBin"
    binary.mkdir()
    helper = binary / "Provider.py"
    helper.write_text('''import json,sys
from pathlib import Path
request=json.loads(sys.stdin.read().splitlines()[-1])
assert '--enable' in sys.argv and 'fast_mode' in sys.argv and 'service_tier="priority"' in sys.argv
if 'context' in request:
    row=request['context']['recent_history'][0]
    assert row['result']=={'status':'historical_evidence_no_longer_qualified'}
    assert row['applicability']=='current_capture_or_holdout_custody_changed'
    path=Path(sys.argv[sys.argv.index('--output-last-message')+1])
    path.write_text(json.dumps({'reason':'historical receipt is no longer qualified',
        'action':{'tool':'stop','arguments':{'summary':'old independent evidence omitted'}}}))
    sys.exit(0)
if 'acquired_evidence' in request['finding']:
    guard=next(row for row in request['finding']['acquired_evidence'] if row['action']['tool']=='replay_rejection')
    assert guard['result']['failures']['observations']
    assert 'local_only' not in guard['result'] and 'selected_case' not in guard['result']
else:
    assert request['finding']['failures']['total']==1
assert request['finding']['cases']==request['finding']['saved_files']==1
path=Path(sys.argv[sys.argv.index('--output-last-message')+1])
path.write_text(json.dumps(request['sources']))
''', encoding="utf-8")
    if os.name == "nt":
        shim = binary / "Provider.cs"
        shim.write_text('''using System; using System.Diagnostics; using System.IO;
class Provider { static int Main(string[] args) {
var binary=Process.GetCurrentProcess().MainModule.FileName;
var info=new ProcessStartInfo(Environment.GetEnvironmentVariable("FIXTURE_PYTHON"));
info.UseShellExecute=false;
info.Arguments="\\\""+Path.Combine(Path.GetDirectoryName(binary),"Provider.py")+"\\\"";
foreach(var arg in args) info.Arguments+=" \\\""+arg.Replace("\\\"","\\\\\\\"")+"\\\"";
using(var process=Process.Start(info)){process.WaitForExit();return process.ExitCode;}
} }''', encoding="utf-8")
        compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        subprocess.run([str(compiler), "/nologo", "/out:" + str(binary / "codex.exe"), str(shim)],
                       check=True, capture_output=True, timeout=30)
    else:
        shim = binary / "codex"
        shim.write_text("#!" + sys.executable + "\nimport os,sys\nfrom pathlib import Path\n"
                        "python=os.environ['FIXTURE_PYTHON']\n"
                        "os.execv(python,[python,str(Path(__file__).with_name('Provider.py')),*sys.argv[1:]])\n",
                        encoding="utf-8")
        shim.chmod(0o755)
    return binary


def broker_replay(work, evidence, gap, catalogue):
    rule, group, _, _ = evidence.groups[gap]
    original = work / "PriorRepairs" / rule
    record(original / "Request.json", {"rule": rule, "catalogue_sha256": catalogue["sha256"],
                                       "finding": {"reason": "reader_diagnostic"}})
    record(original / "Proposal.json", {"status": "needs_evidence"})
    record(original / "Group.json", group)
    profile = {"image": "auto", "modules": [MODULE], "guidance": "local process fixture", "max_calls": 1}
    spec = {"directory": str(work / "Investigation"), "shared_ledger": str(work / "Charges"),
            "controller_revision": git(ROOT, "rev-parse", "HEAD"), "model": "gpt-6.2-sol", "effort": "medium",
            "authorization": {"mode": "unlimited", "total_calls": None, "basis": "local process fixture",
                              "approved_at": "2026-12-09T00:00:00+00:00"}}
    findings = evidence.directory / "Findings"

    def loop(name, settings, sources=None):
        config = work / (name + "Profile.json")
        record(config, settings)
        binding = export_requests(original.parent, config, Path(catalogue["report"]), Path(catalogue["store"]),
                                  work / (name + "Intake.json"))
        binding.pop("requests")
        intake = load_requests(binding)
        return RepairLoop(intake, spec, sources, evidence, lambda: False)

    def call(broker, tool, arguments):
        return broker.execute({"reason": "property guard process fixture", "action": {"tool": tool, "arguments": arguments}})

    def broker_for(repair_loop, admitted_evidence):
        run = Path(spec["directory"])
        native = Native(ROOT, run, None, admitted_evidence, lambda: False)
        verification = Verification(ROOT, spec["controller_revision"], run, repair_loop.sources,
                                    admitted_evidence, None, lambda: False)
        return Broker(repair_loop.sources, admitted_evidence, native, verification, repairs=repair_loop)

    for name, settings in (("AbsentConsent", profile), ("DeniedConsent", {**profile, "share_failure_evidence": False})):
        denied = loop(name, settings)
        args = {"repair_id": next(iter(denied.requests)), "gap_id": gap}
        before = {path.name: path.stat().st_mtime_ns for path in findings.glob("*.json")}
        result = call(Broker(None, evidence, None, None, repairs=denied), "replay_rejection", args)
        assert result["status"] == "failure_evidence_not_shared" and "tool_receipt" not in result, result
        assert before == {path.name: path.stat().st_mtime_ns for path in findings.glob("*.json")}
        assert not list(Path(spec["shared_ledger"]).rglob("Request.json"))

    phase(work, "preparing_isolated_source_repository")
    source_root = work / "SourceRepo"
    git(ROOT, "clone", "--shared", "--no-checkout", str(ROOT), str(source_root))
    phase(work, "materializing_isolated_source_worktree")
    sources = Sources(source_root, Path(spec["directory"]), spec["controller_revision"])
    phase(work, "isolated_source_worktree_ready")
    permitted = loop("AllowedConsent", {**profile, "share_failure_evidence": True}, sources)
    broker = broker_for(permitted, evidence)
    repair = next(iter(permitted.requests))
    args = {"repair_id": repair, "gap_id": gap}
    result = call(broker, "replay_rejection", args)
    assert result["status"] == "guard_observed" and result["validated"] is True, result
    assert result["native_verified_cases"] == 1 and result["unchanged_decoder_outcome"] is True
    assert result["failures"]["observations"][0]["guard"] == "property_qualified_empty_graph"
    receipt = result["tool_receipt"]
    repeated = call(broker, "replay_rejection", args)
    assert repeated["tool_receipt"] == receipt
    source_args = {"path": MODULE, "start": 30, "lines": 33}
    source = call(broker, "read_source", source_args)["tool_receipt"]
    ancillary = call(broker, "failure_groups", {"feature": permitted.features[repair][0]})["tool_receipt"]
    catalogue_path = Path(catalogue["report"])
    report = read(catalogue_path)
    supplemental_report = catalogue_path.with_name("SupplementalCatalogueResult.json")
    record(supplemental_report, {**report, "native_verified_samples": sum(
        row["native_verified"] for row in report["samples"].values()
    )})
    supplemental_binding = bind_catalogue(supplemental_report, Path(catalogue["store"]))
    supplemental_evidence = Evidence([supplemental_binding], work / "SupplementalEvidence", holdout_store=work / "Reservations")
    supplemental_evidence.failures(permitted.features[repair][0])
    supplemental_gap = next(key for key, value in supplemental_evidence.groups.items() if value[0] == rule)
    supplemental_group = supplemental_evidence.groups[supplemental_gap][1]
    record(original.parent / "Supplemental" / supplemental_binding["sha256"] / rule / "Group.json",
           supplemental_group)
    supplemental = export_supplement(
        original.parent, work / "AllowedConsentProfile.json", supplemental_report,
        Path(catalogue["store"]), work / "SupplementalIntake.json", work / "AllowedConsentIntake.json",
    )
    assert supplemental and supplemental.pop("requests") == 1
    supplemental_intake = load_requests(supplemental)
    supplement_loop = RepairLoop(supplemental_intake, spec, sources, supplemental_evidence, lambda: False)
    supplement_broker = broker_for(supplement_loop, supplemental_evidence)
    supplemental_guard = call(supplement_broker, "replay_rejection", {"repair_id": repair, "gap_id": supplemental_gap})
    supplemental_source = call(supplement_broker, "read_source", source_args)["tool_receipt"]
    assert supplemental_gap != gap and supplemental_guard["evidence_id"] != result["evidence_id"]
    assert supplemental_guard["semantic_evidence_sha256"] == result["semantic_evidence_sha256"]
    assert supplemental_guard["tool_receipt"] != receipt and supplemental_source != source
    import_charges(Path(spec["shared_ledger"]), permitted.intake, spec["authorization"], lambda: False)
    binary = install_provider_fixture(work)
    previous_path = os.environ["PATH"]
    previous_python = os.environ.get("FIXTURE_PYTHON")
    os.environ["PATH"] = str(binary) + os.pathsep + previous_path
    os.environ["FIXTURE_PYTHON"] = sys.executable
    try:
        initial = work / "InitialRepair"
        image = "sha256:" + "a" * 64
        initial_profile = {**profile, "image": image, "share_failure_evidence": True}
        with patch("GapRepair.Run.qualification_image", return_value=(image, None)):
            initial_result = initial_repair(
                ROOT, Path(catalogue["report"]), catalogue["sha256"], initial_profile,
                initial, spec["controller_revision"], lambda: False, store=Path(catalogue["store"]),
            )
        assert initial_result["reserved_calls"] == 1 and "needs_evidence" in initial_result["groups"].values(), initial_result
        initial_requests = list(initial.rglob("Request.json"))
        assert len(initial_requests) == 1
        initial_request = read(initial_requests[0])
        initial_group = read(initial_requests[0].with_name("Group.json"))
        assert len(initial_group["cases"]) == 2 and initial_request["finding"]["cases"] == 1
        assert next(iter(evidence.excluded_cases())) not in str(initial_request["finding"])
        assert initial_requests[0].with_name("ProviderDispatch.json").is_file()
        request = {"repair_id": repair, "evidence_ids": [source, receipt]}
        first = call(broker, "retry_repair", request)
        second = call(broker, "retry_repair", request)
        ancillary_retry = call(broker, "retry_repair", {**request, "evidence_ids": [source, receipt, ancillary]})
        third = call(supplement_broker, "retry_repair", {"repair_id": repair,
                     "evidence_ids": [supplemental_source, supplemental_guard["tool_receipt"]]})
    finally:
        os.environ["PATH"] = previous_path
        if previous_python is None:
            os.environ.pop("FIXTURE_PYTHON", None)
        else:
            os.environ["FIXTURE_PYTHON"] = previous_python
    assert first["status"] == second["status"] == third["status"] == "needs_evidence"
    assert first["retry_id"] == second["retry_id"] == third["retry_id"]
    assert second["reused"] is True and third["reused"] is True
    assert ancillary_retry["retry_id"] == first["retry_id"] and ancillary_retry["reused"] is True
    retries = Path(spec["shared_ledger"]) / "EvidenceRetries"
    assert len(list(retries.glob("*/Request.json"))) == len(list(retries.glob("*/ProviderDispatch.json"))) == 1
    marker = permitted.evidence.holdouts.directory / "UnattributedExposure" / "Open" / (case_digest("lost legacy capture") + ".json")
    record(marker, {"schema": 1, "reason": "historical_capture_exposure_unattributed"})
    blocked = call(broker, "retry_repair", request)
    assert blocked["status"] == "independent_evidence_blocked"
    assert len(list(retries.glob("*/Request.json"))) == 1
    record(marker.parent.parent / "Resolved" / marker.name, {"schema": 1, "basis": "authenticated fixture attribution"})
    stale_evidence = Evidence([catalogue], evidence.directory, holdout_store=work / "StaleReceiptLedger")
    old_private = read(evidence.directory / "Findings" / (result["evidence_id"] + ".json"))
    old_holdout = old_private["withheld_case"]
    record(stale_evidence.holdouts.path("Historical", old_holdout), {"schema": 1, "case": old_holdout})
    stale_loop = RepairLoop(permitted.intake, spec, sources, stale_evidence, lambda: False)
    try:
        call(broker_for(stale_loop, stale_evidence), "retry_repair", request)
    except ValueError:
        pass
    else:
        raise RuntimeError("a resolved but disclosed old holdout reused its saved proposal")
    assert len(list(retries.glob("*/Request.json"))) == 1
    return {"guard_receipt": receipt, "retry_id": first["retry_id"], "provider_charges": 1,
            "consent_off_refused_before_trace": True, "repeated_guard_reused": True,
            "distinct_supplemental_custody_reused": True, "ancillary_receipt_reused": True,
            "initial_provider_holdout_excluded": True, "stale_retry_blocked_current_scope": True,
            "disclosed_holdout_cannot_reuse_saved_retry": True}


def verify_cohorts(work, feature):
    def selection(depth, width):
        case = {"recipe": "P03", "parameters": {"depth_mm": depth, "width_mm": width}}
        return "solidworks:" + case_digest(case)[:16], {"feature": feature, "case": case}

    depths = dict(selection(depth, 20) for depth in (50, 51, 52))
    widths = dict(selection(70, width) for width in (30, 31, 32))
    singleton = dict([selection(90, 90)])
    plan = {"mode": "discovery", "samples": depths | widths | singleton}
    holdouts = HostHoldouts(work)
    holdouts.admit(plan)
    original = {max(depths), max(widths), *singleton}
    assert holdouts.excluded() == original
    assert holdouts.counterparts(plan, min(depths), "depth_mm") == {max(depths)}
    assert holdouts.counterparts(plan, min(widths), "width_mm") == {max(widths)}
    public = set(plan["samples"]) - original
    assert holdouts.mark_disclosed(plan["samples"]) == public
    additional = next(pair for depth in range(100, 1000)
                      if (pair := selection(depth, 20))[0] > max(depths))
    enriched = {"mode": "discovery", "samples": plan["samples"] | dict([additional])}
    reopened = HostHoldouts(work)
    reopened.admit(enriched)
    assert reopened.excluded() == original
    assert reopened.counterparts(enriched, additional[0], "depth_mm") == {max(depths)}

    disclosed = {identity: row for identity, row in depths.items() if identity in public}
    no_fresh = {"mode": "discovery", "samples": disclosed}
    exhausted = HostHoldouts(work)
    exhausted.admit(no_fresh)
    assert exhausted.excluded() == set(disclosed)
    assert exhausted.counterparts(no_fresh, min(disclosed), "depth_mm") == set()
    assert exhausted.mark_disclosed(disclosed) == set()
    fresh = next(pair for depth in range(1000, 2000)
                 if (pair := selection(depth, 20))[0] < max(disclosed))
    overlap = {"mode": "discovery", "samples": disclosed | dict([fresh])}
    replacement = HostHoldouts(work)
    replacement.admit(overlap)
    assert max(overlap["samples"]) in disclosed
    assert replacement.counterparts(overlap, min(disclosed), "depth_mm") == {fresh[0]}
    assert replacement.mark_disclosed(overlap["samples"]) == set(disclosed)
    assert holdouts.mark_disclosed(original) == set()

    historical = work / "LegacyLedger"
    catalogue = "a" * 64
    rule = {"field": ["value"]}
    original_request = work / "LegacyOriginal" / digest(rule) / "Retry-001" / "Request.json"
    record(original_request, {"rule": digest(rule), "catalogue_sha256": catalogue,
                             "finding": {"cases": len(disclosed), "failures": {"total": len(disclosed)}}})
    record(original_request.parent.parent / "Group.json", {"rule": rule, "cases": dict.fromkeys(disclosed, [])})
    raw = original_request.read_bytes()
    request_pin = digest(raw)
    target = historical / "ImportedGapRequests" / request_pin
    target.mkdir(parents=True)
    (target / "Request.json").write_bytes(raw)
    record(target / "Origin.json", {"request": str(original_request), "sha256": request_pin})
    group_path = original_request.parent.parent / "Group.json"
    group_pin = digest(group_path.read_bytes())
    record(group_path, {"rule": rule, "cases": dict.fromkeys(widths.keys() - {max(widths)}, [])})
    rebuilt = HostHoldouts(historical)
    rebuilt.recover_history([])
    assert catalogue in rebuilt.uncertain
    assert not any(rebuilt.historical(identity) for identity in widths)
    record(group_path, {"rule": rule, "cases": dict.fromkeys(disclosed, [])})
    rebuilt = HostHoldouts(historical)
    intake = {"pending": [{"request_sha256": request_pin, "group": str(group_path), "group_sha256": group_pin}]}
    rebuilt.recover_history([], intake)
    assert rebuilt.counterparts(overlap, min(disclosed), "depth_mm") == {fresh[0]}
    assert rebuilt.mark_disclosed(overlap["samples"]) == set(disclosed)
    assert original_request.read_bytes() == (target / "Request.json").read_bytes() == raw
    exposure = read(historical / "HostHoldouts/ExposureHistoryV2" / (request_pin + ".json"))
    assert exposure["basis"] == "original_rule_group" and set(exposure["cases"]) == set(disclosed)

    uncertain = "b" * 64
    unresolved = historical / "ImportedGapRequests" / ("c" * 64) / "Request.json"
    record(unresolved, {"rule": digest(rule), "catalogue_sha256": uncertain,
                        "finding": {"cases": 1, "failures": {"total": 1}}})
    rebuild = HostHoldouts(historical)
    rebuild.recover_history([])
    assert rebuild.counterparts({"mode": "discovery", "samples": widths}, min(widths),
                                 "width_mm", catalogue_sha256=uncertain) == set()
    assert rebuild.excluded() == set(widths)
    assert rebuild.counterparts({"mode": "discovery", "samples": overlap["samples"]}, min(disclosed),
                                 "depth_mm", catalogue_sha256="d" * 64) == {fresh[0]}

    explorer = work / "LegacyInvestigator"
    scope = "e" * 64
    decisions = explorer / "Investigator" / scope
    prior = decisions / "Decision000001"
    record(prior / "Input.json", {"context": {"recent_history": [
        {"result": {"discovery_values": [5, 6], "failures": {"examples": [{"kind": "comparison"}]}}}
    ]}})
    record(prior / "Request.json", {"input_sha256": digest((prior / "Input.json").read_bytes())})
    current = decisions / "Decision000002"
    record(current / "Input.json", {"context": {"owned_native_captures": [{"values": [7]}]}})
    record(current / "Request.json", {"host_disclosure_schema": 1,
                                     "input_sha256": digest((current / "Input.json").read_bytes())})
    admitted = HostHoldouts(explorer)
    old_roster = {"samples": {identity: {"native_verified": True} for identity in disclosed}}
    admitted.recover_history([], investigator_sources={scope: [(catalogue, old_roster)]})
    assert admitted.counterparts(overlap, min(disclosed), "depth_mm") == {fresh[0]}
    receipts = list((explorer / "HostHoldouts/InvestigatorExposureV2").glob("*.json"))
    assert len(receipts) == 1
    assert set(read(receipts[0])["cases"]) == set(disclosed)


def verify_owned_history(work, capture, feature):
    revision = git(ROOT, "rev-parse", "HEAD")
    controls = [feature, "depth_mm", [12, 10], "discovery"]
    handle = "capture-" + digest(controls)[:16]
    owner = work / "OriginalRun"
    folder = owner / "Native" / handle.removeprefix("capture-")
    output = folder / "Capture"
    shutil.copytree(capture, output)
    report_path, plan_path = output / "CatalogueResult.json", output / "AuthoringPlan.json"
    plan = {**read(plan_path), "source_revision": revision, "mode": "discovery"}
    plan["samples"] = {identity: {**selection, "application": "solidworks",
                        "case": {"id": identity.split(":")[-1], **selection["case"]}}
                       for identity, selection in plan["samples"].items()}
    by_value = {selection["case"]["parameters"]["depth_mm"]: selection for selection in plan["samples"].values()}
    plan["inputs_sha256"] = case_digest([revision, "discovery", [by_value[value] for value in controls[2]]])
    record(plan_path, plan)
    record(report_path, {**read(report_path), "plan_sha256": plan["inputs_sha256"]})
    row = {"capture_id": handle, **dict(zip(("feature", "quantity", "values", "mode"), controls))}
    record(folder / "State.json", {**row, "handle": handle, "output": str(output)})
    shared = work / "Shared"
    settings = {"directory": str(owner), "native_revision": revision}
    scope = digest(settings)
    decision = shared / "Investigator" / scope / "Decision000001"
    capture_pin = digest(report_path.read_bytes())
    record(decision / "Input.json", {"context": {
        "recent_history": [{"result": {"capture_id": handle, "capture_receipt": capture_pin}}],
    }})
    record(decision / "Request.json", {"input_sha256": digest((decision / "Input.json").read_bytes())})
    holdouts = HostHoldouts(shared)
    holdouts.recover_history([], investigator_configurations={scope: {"directory": str(owner), "native_revision": revision}})
    assert all(holdouts.historical(identity) for identity in plan["samples"])
    fresh_case = {"recipe": "P03", "parameters": {"depth_mm": 55}}
    fresh = "solidworks:" + case_digest(fresh_case)[:16]
    overlap = {**plan, "samples": {**plan["samples"], fresh: {"feature": feature, "case": fresh_case}}}
    assert holdouts.counterparts(overlap, min(plan["samples"]), "depth_mm") == {fresh}

    cross = work / "CrossScope"
    direct_settings = {**settings, "objective": "fixture direct historical capture attribution"}
    unknown_scope = digest(direct_settings)
    unknown_request = cross / "Investigator" / unknown_scope / "Decision000001"
    record(unknown_request / "Input.json", {"context": {"recent_history": [{"result": {"capture_id": handle}}]}})
    record(unknown_request / "Request.json", {"input_sha256": digest((unknown_request / "Input.json").read_bytes())})
    cross_history = HostHoldouts(cross)
    cross_history.recover_history([])
    assert cross_history.independence_status()["status"] == "independent_evidence_blocked"
    shutil.copytree(decision.parent, cross / "Investigator" / scope)
    configuration = {scope: {"directory": str(owner), "native_revision": revision}}
    cross_history.recover_history([], investigator_configurations=configuration)
    assert cross_history.independence_status()["status"] == "independent_evidence_eligible"
    attribution = cross / "HostHoldouts/CrossScopeAttribution"
    original_audit = next(attribution.glob("*.json"))
    audit = read(original_audit)
    assert audit["scope_sha256"] == unknown_scope and audit["source_scope_sha256"] == scope
    assert audit["source_input_sha256"] == digest((decision / "Input.json").read_bytes())
    assert audit["source_report_sha256"] == capture_pin and audit["controls_sha256"] == digest(controls)
    assert audit["witness_set_sha256"]
    assert cross_history.counterparts(overlap, min(plan["samples"]), "depth_mm") == {fresh}
    adopted = HostHoldouts(cross)
    assert adopted.independence_status()["status"] == "independent_evidence_eligible"

    resolution = next(path for path in (cross / "HostHoldouts/UnattributedExposure/Resolved").glob("*.json")
                      if read(path)["scope_sha256"] == unknown_scope)
    original_resolution = resolution.read_bytes()
    original_audit_bytes = original_audit.read_bytes()
    expanded = {scope: settings, unknown_scope: direct_settings}
    for number in range(14):
        extra = {**settings, "objective": f"fixture archived source {number}"}
        expanded[digest(extra)] = extra
        if number == 0:
            shutil.copytree(decision.parent, cross / "Investigator" / digest(extra))
    assert len(expanded) == 16
    adopted.recover_history([], investigator_configurations=expanded)
    refreshed = [read(path) for path in attribution.glob("*.json") if path != original_audit]
    assert len(refreshed) == 1 and refreshed[0]["witness_set_sha256"] != audit["witness_set_sha256"]
    assert refreshed[0]["controls_sha256"] == audit["controls_sha256"]
    assert resolution.read_bytes() == original_resolution and original_audit.read_bytes() == original_audit_bytes
    assert adopted.independence_status()["status"] == "independent_evidence_eligible"

    direct_receipt = cross / "Investigator" / unknown_scope / "Decision000002"
    record(direct_receipt / "Input.json", {"context": {
        "recent_history": [{"result": {"capture_id": handle, "capture_receipt": capture_pin}}],
    }})
    record(direct_receipt / "Request.json", {"input_sha256": digest((direct_receipt / "Input.json").read_bytes())})
    assert adopted.independence_status()["status"] == "independent_evidence_blocked"
    adopted.recover_history([], investigator_configurations=expanded)
    audits = [read(path) for path in attribution.glob("*.json")]
    assert len({item["witness_set_sha256"] for item in audits}) == 3
    assert resolution.read_bytes() == original_resolution and original_audit.read_bytes() == original_audit_bytes
    assert adopted.independence_status()["status"] == "independent_evidence_eligible"
    assert all(item.get("direct_binding", {}).get("report_sha256") == capture_pin
               for item in audits if item["witness_set_sha256"] != audit["witness_set_sha256"])

    independent, independent_action, independent_receipt = height_guard(work / "Independent", cross, feature)
    assert independent.receipt_qualified(independent_action, independent_receipt)
    competing = cross / "Investigator" / scope / "Decision000002"
    record(competing / "Input.json", {"context": {"owned_native_captures": [{**row, "values": [77, 88]}]}})
    record(competing / "Request.json", {"host_disclosure_schema": 1,
                                       "input_sha256": digest((competing / "Input.json").read_bytes())})
    assert adopted.independence_status()["status"] == "independent_evidence_blocked"
    assert not independent.receipt_qualified(independent_action, independent_receipt)
    assert not adopted.counterparts(overlap, fresh, "depth_mm", catalogue_sha256="b" * 64)
    adopted.recover_history([])
    assert len(list((cross / "HostHoldouts/CrossScopeRevocations").glob("*.json"))) == 1
    assert len(list((cross / "HostHoldouts/UnattributedExposure/Resolved").glob("*.json"))) >= 1

    conflict = work / "ConflictingWitness"
    shutil.copytree(cross / "Investigator", conflict / "Investigator")
    refused = HostHoldouts(conflict)
    refused.recover_history([], investigator_configurations=configuration)
    assert refused.independence_status()["status"] == "independent_evidence_blocked"
    assert not list((conflict / "HostHoldouts/CrossScopeAttribution").glob("*.json"))

    forged = work / "ForgedOwner"
    shutil.copytree(decision.parent, forged / "Investigator" / scope)
    shutil.copytree(unknown_request, forged / "Investigator" / unknown_scope / unknown_request.name)
    saved_state = read(folder / "State.json")
    record(folder / "State.json", {**saved_state, "values": [77, 88]})
    bad_owner = HostHoldouts(forged)
    bad_owner.recover_history([], investigator_configurations=configuration)
    assert bad_owner.independence_status()["status"] == "independent_evidence_blocked"
    assert not list((forged / "HostHoldouts/CrossScopeAttribution").glob("*.json"))
    record(folder / "State.json", saved_state)

    direct_custody = work / "DirectCustody"
    direct_owner = work / "SeparateDirectOwner"
    direct_folder = direct_owner / "Native" / handle.removeprefix("capture-")
    shutil.copytree(output, direct_folder / "Capture")
    direct_state = direct_folder / "State.json"
    record(direct_state, {**saved_state, "output": str(direct_folder / "Capture")})
    direct_config = {**settings, "directory": str(direct_owner)}
    direct_scope = digest(direct_config)
    shutil.copytree(decision.parent, direct_custody / "Investigator" / scope)
    shutil.copytree(unknown_request, direct_custody / "Investigator" / direct_scope / unknown_request.name)
    direct_history = HostHoldouts(direct_custody)
    direct_history.recover_history([], investigator_configurations=configuration)
    assert direct_history.independence_status()["status"] == "independent_evidence_eligible"
    direct_history.recover_history([], investigator_configurations={**configuration, direct_scope: direct_config})
    direct_audit = next(read(path) for path in (direct_custody / "HostHoldouts/CrossScopeAttribution").glob("*.json")
                        if read(path).get("direct_binding"))
    assert direct_audit["direct_binding"]["state_sha256"] == digest(direct_state.read_bytes())
    fresh_evidence, fresh_action, fresh_receipt = height_guard(work / "DirectWitness", direct_custody, feature)
    assert fresh_evidence.receipt_qualified(fresh_action, fresh_receipt)
    witness = direct_history.current_cross_scope({handle})[handle][1]
    record(direct_state, {**read(direct_state), "values": [77, 88]})
    assert direct_history.current_cross_scope({handle})[handle][1] == witness
    assert direct_history.independence_status()["status"] == "independent_evidence_blocked"
    assert not direct_history.counterparts(overlap, fresh, "depth_mm", catalogue_sha256="b" * 64)
    assert not fresh_evidence.receipt_qualified(fresh_action, fresh_receipt)
    direct_history.recover_history([])
    assert direct_history.independence_status()["status"] == "independent_evidence_blocked"
    assert not fresh_evidence.receipt_qualified(fresh_action, fresh_receipt)
    assert len(list((direct_custody / "HostHoldouts/CrossScopeRevocations").glob("*.json"))) == 1

    record(report_path, {**read(report_path), "status": "changed_after_provider_input"})
    missing = work / "Unresolved"
    shutil.copytree(shared / "Investigator", missing / "Investigator")
    blocked = HostHoldouts(missing)
    blocked.recover_history([], investigator_configurations={scope: {"directory": str(owner), "native_revision": revision}})
    assert capture_pin in blocked.uncertain
    assert blocked.counterparts(overlap, min(plan["samples"]), "depth_mm") == {fresh}
    assert all(blocked.historical(identity) for identity in plan["samples"])
    unknown = work / "MissingOwner"
    shutil.copytree(shared / "Investigator", unknown / "Investigator")
    unbound = HostHoldouts(unknown)
    old_catalogue = "a" * 64
    unbound.recover_history([], investigator_sources={scope: [(old_catalogue, {"samples": {}})]})
    assert old_catalogue in unbound.uncertain
    assert not unbound.counterparts(overlap, fresh, "depth_mm", catalogue_sha256=old_catalogue)
    assert not unbound.counterparts(overlap, fresh, "depth_mm", catalogue_sha256="b" * 64)
    binding = bind_catalogue(report_path, output / "Store")
    discovery = Evidence([binding], work / "Discovery", holdout_store=unknown)
    assert discovery.failures(feature)["gaps"]
    gap = next(iter(discovery.groups))
    for result in (acquire(discovery, gap, catalogue_sha256=binding["sha256"]),
                   discovery.inventory(feature, "depth_mm"), discovery.correlate(feature, "depth_mm", "stream-unused")):
        assert result["status"] == "independent_evidence_blocked"
    assert not list((discovery.directory / "Findings").glob("*.json"))

    attributed = HostHoldouts(unknown)
    attributed.recover_history([], investigator_configurations={scope: {"directory": str(owner), "native_revision": revision}})
    assert attributed.independence_status()["status"] == "independent_evidence_eligible"
    assert attributed.counterparts(overlap, min(plan["samples"]), "depth_mm", catalogue_sha256="b" * 64) == {fresh}
    for role in ("Open", "Resolved"):
        assert len(list((unknown / "HostHoldouts/UnattributedExposure" / role).glob("*.json"))) == 1


def verify_receipt_requalification(work, evidence, gap, result, receipt, plan, feature):
    from Investigator.Transport import decide

    action = {"tool": "replay_rejection", "arguments": {"gap_id": gap, "repair_id": "repair-history-fixture"}}
    assert evidence.receipt_qualified(action, result)
    excluded_before = evidence.excluded_cases()
    private_before = digest((evidence.directory / "Findings" / (result["evidence_id"] + ".json")).read_bytes())
    heldout = receipt["withheld_case"]
    value = plan["samples"][heldout]["case"]["parameters"]["depth_mm"]
    controls = [feature, "depth_mm", [value], "discovery"]
    handle = "capture-" + digest(controls)[:16]
    scope = "d" * 64
    shared = evidence.holdouts.directory.parent
    decision = shared / "Investigator" / scope / "Decision000001"
    record(decision / "Input.json", {"context": {"recent_history": [
        {"result": {"capture_id": handle, "capture_receipt": "a" * 64}}
    ]}})
    record(decision / "Request.json", {"input_sha256": digest((decision / "Input.json").read_bytes())})
    evidence.holdouts.recover_history([])
    assert not evidence.receipt_qualified(action, result)
    assert evidence.holdouts.independence_status()["status"] == "independent_evidence_blocked"

    owner = work / "OriginalRun"
    state = owner / "Native" / handle.removeprefix("capture-") / "State.json"
    record(state, {"handle": handle, "output": str(state.parent / "Capture"),
                   **dict(zip(("feature", "quantity", "values", "mode"), controls))})
    original = next(row for row in evidence.catalogues if row["identity"] == receipt["catalogue_sha256"])
    historical_report = Path(original["descriptor"]["report"]).with_name("HistoricalProviderCatalogueResult.json")
    record(historical_report, {**original["report"], "native_verified_samples": 1,
                               "samples": {heldout: original["report"]["samples"][heldout]}})
    historical = bind_catalogue(historical_report, original["store"])
    verified_report, _ = validate_catalogue(historical)
    evidence.holdouts.recover_history([], investigator_sources={scope: [(historical["sha256"], verified_report)]},
                                      investigator_configurations={scope: {"directory": str(owner)}})
    assert evidence.holdouts.independence_status()["status"] == "independent_evidence_eligible"
    assert not evidence.receipt_qualified(action, result)
    assert evidence.holdouts.historical(heldout)
    assert evidence.excluded_cases() == excluded_before
    projected = evidence.provider_context({"recent_history": [{"action": action, "result": result,
        "applicability": "same_pinned_evidence_and_decoder"}]}, share_failure_evidence=True)
    provider_work = work / "HistoryProvider"
    provider_work.mkdir(parents=True)
    binary = install_provider_fixture(provider_work)
    next_decision = provider_work / "Decision"
    record(next_decision / "Request.json", {"schema": 1, "kind": "fixture_reserved_decision"})
    with patch.dict(os.environ, {"PATH": str(binary) + os.pathsep + os.environ["PATH"],
                                 "FIXTURE_PYTHON": sys.executable}):
        decision = decide(next_decision, projected, "gpt-6.2-sol", "medium")
    assert decision["action"]["tool"] == "stop"
    assert read(next_decision / "Input.json")["context"]["recent_history"][0]["result"] == {
        "status": "historical_evidence_no_longer_qualified"}
    assert digest((evidence.directory / "Findings" / (result["evidence_id"] + ".json")).read_bytes()) == private_before
    old_scalar = {"status": "hypothesis", "evidence_id": digest(["legacy_scalar_result"])}
    record(evidence.directory / "Findings" / (old_scalar["evidence_id"] + ".json"), ["legacy_scalar_result"])
    assert not evidence.receipt_qualified({"tool": "correlate", "arguments": {}}, old_scalar)

    current, fresh_action, fresh = height_guard(work, shared, feature, {scope: {"directory": str(owner)}})
    assert current.receipt_qualified(fresh_action, fresh), fresh


def height_guard(work, shared, feature, historical_configurations=None):
    capture = work / "HeightControls"
    subprocess.run([sys.executable, str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
                    str(capture), "fresh_process", "--height"], cwd=ROOT, timeout=120, check=True, capture_output=True)
    binding = bind_catalogue(capture / "CatalogueResult.json", capture / "Store")
    _, authored = validate_catalogue(binding)
    discovery = next(identity for identity, selection in authored["samples"].items()
                     if selection["case"]["parameters"]["height_mm"] == 20)
    assert HostHoldouts(shared).mark_disclosed({discovery}) == {discovery}
    current = Evidence([binding], work / "CurrentEvidence", holdout_store=shared,
                       historical_configurations=historical_configurations)
    current.failures(feature)
    new_gap = next(key for key, (_, group, _, _) in current.groups.items() if any(
        detail["actual"].get("diagnostic", {}).get("code") == PROPERTY_DIAGNOSTIC
        for rows in group["cases"].values() for row in rows for detail in row["failures"]
    ))
    fresh = acquire(current, new_gap, catalogue_sha256=binding["sha256"], catalogue=binding)
    return current, {"tool": "replay_rejection", "arguments": {"gap_id": new_gap}}, fresh


def exercise(work):
    work = work.resolve()
    work.mkdir(parents=True)
    capture = work / "Capture"
    subprocess.run([sys.executable, str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
                    str(capture), "fresh_process", "--grouped"], cwd=ROOT, timeout=120, check=True,
                   capture_output=True)
    report_path = capture / "CatalogueResult.json"
    report = read(report_path)
    store = Artifacts(capture / "Store", create=False)
    feature = "family:extrude:boss-base-extrude"
    phase(work, "checking_cohort_history")
    verify_cohorts(work / "CohortLedger", feature)
    samples = {}
    for identity, sample in report["samples"].items():
        job = next(item for item in sample["jobs"] if item["kind"].startswith("capture."))
        _, records = completed_result(store, job)
        samples[identity] = {"feature": feature, "case": records["case"]}
    plan_path = capture / "AuthoringPlan.json"
    plan = {"inputs_sha256": report["plan_sha256"], "samples": samples, "mode": "discovery"}
    record(plan_path, plan)
    phase(work, "checking_owned_capture_history")
    verify_owned_history(work / "OwnedHistory", capture, feature)
    phase(work, "replaying_guard_and_provider_projection")
    binding = bind_catalogue(report_path, capture / "Store")
    evidence = Evidence([binding], work / "Evidence", holdout_store=work / "Reservations")
    finding = evidence.failures(feature)
    withhold = max(samples)
    gap = next(key for key, (_, group, _, _) in evidence.groups.items() if any(
        detail["actual"].get("diagnostic", {}).get("code") == PROPERTY_DIAGNOSTIC
        for rows in group["cases"].values() for row in rows for detail in row["failures"]
    ))
    group = evidence.groups[gap][1]
    assert withhold in group["cases"]
    assert withhold not in evidence.discovery_cases(group, catalogue_sha256=binding["sha256"])
    public = next(item for item in finding["gaps"] if item["id"] == gap)
    assert public["cases"] == public["saved_files"] == public["failures"]["total"] == 1
    history = [
        {"action": {"tool": "failure_groups"}, "reason": withhold,
         "result": {"bounded_projection": {"projection": {"gaps": [{"failures": {"examples": [withhold]}}]}}}},
        {"action": {"tool": "stream_inventory"}, "result": {"discovery_values": [withhold]}},
        {"action": {"tool": "failure_groups"}, "result": finding},
    ]
    projection = evidence.provider_context({"prior_history": history, "owned_native_captures": [
        {"capture_id": "test-owned-capture", "values": [withhold]}
    ]}, share_failure_evidence=True)
    assert withhold not in str(projection)
    assert projection["prior_history"][2]["result"]["gaps"]
    assert any("failures" in row for row in projection["prior_history"][2]["result"]["gaps"])
    progressive_path = capture / "ProgressiveCatalogueResult.json"
    record(progressive_path, {**report, "samples": {withhold: report["samples"][withhold]}})
    progressive_binding = bind_catalogue(progressive_path, capture / "Store")
    partial = Evidence([progressive_binding], work / "ProgressiveEvidence", holdout_store=work / "Reservations")
    assert partial.failures(feature)["gaps"] == []
    assert withhold in partial.excluded_cases()
    result = acquire(evidence, gap, catalogue_sha256=binding["sha256"], catalogue=binding)
    assert result["status"] == "guard_observed", result
    receipt = read(evidence.directory / "Findings" / (result["evidence_id"] + ".json"))
    assert receipt["repeatable"] and receipt["untraced"]["outcome"] == "parsed"
    assert all(row == receipt["untraced"] for row in receipt["traced"])
    assert receipt["selected_case"] != withhold and receipt["withheld_case"] == withhold
    assert set(result["observations"][0]) == {"guard", "exception_type", "source_sha256"}
    assert acquire(evidence, gap, catalogue_sha256=binding["sha256"], catalogue=binding) == result
    assert acquire(evidence, gap, catalogue_sha256=binding["sha256"], excluded_cases=samples)["status"] == "no_guard_observed"
    unrelated = next(key for key in evidence.groups if key != gap)
    assert acquire(evidence, unrelated, catalogue_sha256=binding["sha256"])["status"] == "no_guard_observed"
    phase(work, "checking_broker_provider_roundtrip")
    broker_proof = broker_replay(work, evidence, gap, binding)
    recheck = Evidence([binding], evidence.directory, holdout_store=work / "ReceiptHistory")
    verify_receipt_requalification(work / "ReceiptRequalification", recheck, gap, result, receipt, plan, feature)
    phase(work, "checking_changed_input_refusals")

    record(plan_path, {**plan, "mode": "qualification"})
    qualification = bind_catalogue(report_path, capture / "Store")
    refused = Evidence([qualification], evidence.directory)
    assert acquire(refused, gap, catalogue_sha256=qualification["sha256"])["status"] == "no_guard_observed"

    record(plan_path, plan)
    sample = report["samples"][receipt["selected_case"]]
    sample["native_verified"] = False
    record(report_path, report)
    unverified = bind_catalogue(report_path, capture / "Store")
    refused = Evidence([unverified], evidence.directory)
    assert acquire(refused, gap, catalogue_sha256=unverified["sha256"])["status"] == "no_guard_observed"
    try:
        acquire(evidence, gap, catalogue_sha256=binding["sha256"], catalogue=binding)
    except ValueError:
        pass
    else:
        raise RuntimeError("changed catalogue report was accepted")

    bundle_path = store.path(receipt["bundle_sha256"])
    bundle_path.write_bytes(bundle_path.read_bytes() + b"changed")
    try:
        acquire(evidence, gap, catalogue_sha256=binding["sha256"])
    except ValueError:
        pass
    else:
        raise RuntimeError("changed native bundle was accepted")
    record(work / "Proof.json", {"status": "passed", "diagnostic": result, "neutral_unchanged": True,
                                "qualification_excluded": True, "unverified_excluded": True,
                                "withheld_excluded": True, "mutation_rejected": True, "broker": broker_proof,
                                "cohort_holdouts_persisted": True})


if __name__ == "__main__":
    faulthandler.dump_traceback_later(60, repeat=True)
    exercise(Path(sys.argv[1]))
    faulthandler.cancel_dump_traceback_later()

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from NativeAcceptance.Availability import ApiStatus
from NativeAcceptance.Assessment import AssessChecks
from NativeAcceptance.CompareDocument import CompareDocument, NumericEqual, SameValues
from NativeAcceptance.DesktopCaseRejected import DesktopCaseRejected
from NativeAcceptance.DesktopProcessIdentity import OwnedDesktopProcesses, confirmed_lifetime
from NativeAcceptance.Records import Endpoint, FileHash, ReadBytes, WriteJson
from NativeAcceptance.RunCase import RunCase


def ReadControl(root, application):
    if application == "solidworks":
        relative = "re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT"
        expected = "db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357"
    else:
        relative = "re/automation/PairedCaptures/P03/fusion-8d53584027ff/P03-fusion-baseline-a.f3d"
        expected = "9f109b98ab7d36abeda8d9f88f9b336277238ce0bb3336d99313253ad47b2745"
    data = subprocess.run(["git", "--no-replace-objects", "-C", str(root), "show", "HEAD:" + relative], check=True, capture_output=True, timeout=15).stdout
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("native healthy control differs from its reviewed research pin")
    return data


def CheckMeasurement(result):
    if result.get("status") != "measured" or result.get("load_errors") or result.get("documents_after") != 0:
        return False
    rebuilt = result["rebuilt"]
    return bool(rebuilt["bodies"] and rebuilt["features"]) and SameValues(result.get("opened"), rebuilt) and all(math.isfinite(item["volume_mm3"]) and item["volume_mm3"] > 0 and len(item["center_mm"]) == 3 and all(math.isfinite(value) for value in item["center_mm"]) for item in rebuilt["bodies"]) and all(not item["health"] and not item["message"] for item in rebuilt["features"])


def MeasureFile(application, availability, payload, suffix, role, configuration=None):
    parent = Endpoint() / "jobs" if application == "fusion" else None
    if parent is not None:
        parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        if any(not (path.parent / "response.json").is_file() for path in parent.glob("*/request.json")):
            raise ValueError("a previous Fusion verification request needs owner recovery before another native batch")
    work = Path(tempfile.mkdtemp(prefix="case-", dir=parent))
    source = work / ("source" + suffix)
    try:
        source.write_bytes(payload)
        result = RunCase(application, work, source, role, availability, configuration)
        yield work, result
    finally:
        if not (work / "request.json").exists() or (work / "response.json").exists():
            shutil.rmtree(work)


def HealthyControl(result):
    return CheckMeasurement(result) and len(result["rebuilt"]["bodies"]) == 1 and NumericEqual(result["rebuilt"]["bodies"][0]["volume_mm3"], 8000.0) and SameValues(result["rebuilt"]["bodies"][0]["center_mm"], [20.0, 10.0, 5.0])


def DesktopLoadClean(result):
    warnings = result["load_warnings"]
    if not isinstance(warnings, list) or not all(type(value) is int for value in warnings):
        raise ValueError("native desktop load warnings are malformed")
    return all(not value & ~2 for value in warnings)


def DesktopIdentity(result, digest, configuration, operations):
    nonce = result.get("nonce")
    lifetime = confirmed_lifetime(result)
    if (
        result.get("application") != "solidworks"
        or result.get("source_sha256") != digest
        or result.get("requested_configuration", configuration) != configuration
        or (lifetime.get("operation") in ("edit", "reopen") and "requested_configuration" not in result)
        or (
            configuration is not None and result.get("status") == "measured"
            and result["rebuilt"].get("configuration") != configuration
        )
        or lifetime.get("operation") not in operations
        or not isinstance(nonce, str) or not nonce
        or not isinstance(result.get("build"), str) or not result["build"].strip()
    ):
        raise ValueError("native desktop observation does not bind the input and owned process lifetime")
    return lifetime


def Revision(root):
    return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=15, check=True).stdout.strip()


def ResolveDesktopSample(sample):
    ready = sample.get("source_ready")
    if ready is None:
        return sample
    prepared = ready.result()
    if (
        type(prepared.get("trial_index")) is not int or prepared["trial_index"] != sample["trial_index"]
        or prepared.get("role") != sample["role"]
    ):
        raise ValueError("prepared native sample does not bind its trial and role")
    return prepared


def IsDesktopTransient(rejection):
    details = rejection.get("details")
    if not isinstance(details, dict) or details.get("kind") != "retry_exhausted" or not details.get("session_directory"):
        return False
    native = details.get("native_failure")
    if rejection.get("stage") not in ("editor", "reopen") or not isinstance(native, dict):
        return False
    worker = native.get("worker_failure")
    if not isinstance(worker, dict):
        return False
    if not worker:
        worker_exit = native.get("worker_exit_code")
        return (
            native.get("timed_out") is True or native.get("unexpected_native_exit") is True
            or (type(worker_exit) is int and worker_exit & 0xC0000000 == 0xC0000000)
        )
    if worker.get("retryable") is not True or worker.get("author_infrastructure") or worker.get("restore_failure"):
        return False
    errors = worker.get("load_errors", 0)
    warnings = worker.get("load_warnings", 0)
    if type(errors) is not int or type(warnings) is not int or errors:
        return False
    if worker.get("sharing_violation") is True:
        return worker.get("type") == "NativeSharingViolation" and warnings in (4, 6)
    if warnings:
        return False
    if worker.get("clean_reopen_failure") is True:
        return rejection["stage"] == "reopen" and worker.get("type") == "NativeCleanReopenFailure"
    if worker.get("edit_save_failure") is True:
        save = worker.get("save_status")
        return isinstance(save, dict) and save.get("errors") == 0 and save.get("warnings") == 0
    return True


def DesktopRetryCandidate(entry):
    rejections = entry.get("rejections", [])
    return bool(
        rejections and all(IsDesktopTransient(item) for item in rejections)
        and (
            "original_assessment" not in entry
            or entry["original_assessment"]["full_semantics_verified"]
        )
        and all(
            "rejection" in edit or (edit["measurement_status"] == "passed" and edit["full_semantics_verified"])
            for edit in entry.get("edits", [])
        )
    )


def VerifyBatch(root, application, samples, output, *, local_only=False, local_measure=None, prepare_cases=None, partial_desktop_cases=False, overlap_closing_control=False):
    if local_measure is not None and (not local_only or application != "solidworks"):
        raise ValueError("owned desktop measurement requires local SOLIDWORKS verification")
    measure = local_measure if local_measure is not None else MeasureFile
    if prepare_cases is not None and local_measure is None:
        raise ValueError("batched reopen requires local owned measurements")
    if partial_desktop_cases and prepare_cases is None:
        raise ValueError("partial desktop cases require a batched owned SOLIDWORKS provider")
    if overlap_closing_control and not partial_desktop_cases:
        raise ValueError("overlapping closing control requires owned desktop phase verification")
    if not local_only:
        from NativeAcceptance.RemoteBatch import RemoteBatch

        remote = RemoteBatch(root, application, samples, output)
        if remote is not None:
            return remote
    from NativeAcceptance.SetupFusion import SetupFusion

    if application == "fusion":
        SetupFusion(root)

    from contextlib import closing
    from convert import open_document
    from convert.adapters.solidworks.Container.SldprtFormat import SldprtFormat
    from interchange.document.Models.DocumentModel import CadDocument

    availability = ApiStatus(application)
    revision = Revision(root)
    report = {"schema": 2, "application": application, "source_revision": revision, "scope": "native_source_reader_verification", "status": "unverified", "portable_complete": False, "conversion_qualified": False, "live_batch_verified": False, "full_semantics_verified": False, "semantic_gaps": ["complete_feature_definitions", "constraint_operands", "reference_bindings"], "cases": [], "controls": {}}
    if availability["status"] != "available":
        report.update(status="api_unavailable", action=availability["action"])
        WriteJson(output, report)
        return report
    source_format = "solidworks.sldprt" if application == "solidworks" else "fusion.f3d"
    suffix = ".SLDPRT" if application == "solidworks" else ".f3d"
    control = ReadControl(root, application)
    control_digest = hashlib.sha256(control).hexdigest()
    sources = {str(path): FileHash(path) for base in (root / "src", root / "re/automation/NativeAcceptance") for path in base.rglob("*.py")}
    report["source_inventory_sha256"] = hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()
    evidence = Path(tempfile.mkdtemp(prefix=output.stem + ".Evidence-", dir=output.parent))
    report["evidence_directory"] = evidence.name
    WriteJson(output, report)

    def Persist(name, value):
        path = evidence / (name + ".json")
        WriteJson(path, value)
        return {"path": path.relative_to(output.parent).as_posix(), "sha256": FileHash(path)}

    def Decode(payload, configuration, stage):
        try:
            return open_document(payload, source_format=source_format, configuration=configuration, strict=True, include_brep=True, include_tessellation=False)
        except SldprtFormat as error:
            if not partial_desktop_cases:
                raise
            raise DesktopCaseRejected(f"strict reader refused native case: {error}", stage=stage) from error

    @contextmanager
    def HandleCaseRejection(entry, edit=None, edit_index=None):
        try:
            yield
        except DesktopCaseRejected as error:
            if not partial_desktop_cases:
                raise
            reason = str(error)[:2048]
            record = {"stage": error.stage, "reason": reason, "details": error.details}
            if edit is not None:
                record.update(edit_index=edit_index, saved_sha256=edit["saved_sha256"])
                edit["rejection"] = record
            entry.setdefault("rejections", []).append(record)
            if "rejection_stage" not in entry:
                entry.update(reason=reason, rejection_stage=error.stage, rejection_details=error.details)
            entry.update(status="failed", measurement_status="failed", full_semantics_verified=False)

    process_ids = set()
    build = None
    before_healthy = False
    before_life = None
    last_end = None
    desktop_processes = OwnedDesktopProcesses() if partial_desktop_cases else None
    retry_candidate_indexes = set()
    closing_executor = None
    closing_measurement = None

    def MeasureClosingControl():
        with closing(measure(application, availability, control, suffix, "control")) as measurement:
            return next(measurement)[1]

    def NativePhasesFinished():
        nonlocal closing_executor, closing_measurement
        if closing_measurement is not None:
            raise ValueError("desktop phases published completion more than once")
        closing_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="desktop-closing-control")
        closing_measurement = closing_executor.submit(MeasureClosingControl)

    try:
        with closing(measure(application, availability, control, suffix, "control")) as measurement:
            _, before = next(measurement)
            report["controls"]["before"] = Persist("control-before", before)
        if partial_desktop_cases:
            before_life = DesktopIdentity(before, control_digest, None, ("measure",))
            last_end = before_life["ended"]
            desktop_processes.register("control", "before", before)
        before_healthy = HealthyControl(before) and (not partial_desktop_cases or DesktopLoadClean(before))
        if not before_healthy:
            raise ValueError("starting control failed; native verification batch is invalid")
        process_ids.add(before["pid"])
        build = before["build"]
        case_measures = (
            prepare_cases(samples, on_native_complete=NativePhasesFinished)
            if overlap_closing_control else prepare_cases(samples) if prepare_cases is not None else None
        )
        if partial_desktop_cases and not callable(case_measures):
            raise ValueError("desktop case preparation did not return an owned measurement provider")
        owned_sessions = {}

        def register(result, reopening=False, *, digest=None, configuration=None, editor=None):
            nonlocal last_end
            phase = "reopen" if reopening else "editor"
            token = result.get(phase + "_session") if case_measures else None
            if partial_desktop_cases:
                lifetime = DesktopIdentity(result, digest, configuration, ("reopen",) if reopening else ("measure", "edit"))
                if (
                    token != result["nonce"]
                    or lifetime["started"] < before_life["ended"]
                ):
                    raise ValueError("native case does not bind its owned session and leading control")
                if reopening:
                    proof = {"pid": editor["pid"], "session": editor["nonce"], "ended": editor["process_lifetime"]["ended"]}
                    if (
                        result.get("editor_exit_proof") != proof
                        or lifetime["started"] < proof["ended"]
                        or token == proof["session"]
                    ):
                        raise ValueError("saved edit does not bind the observed editor exit to an independent reopen")
                last_end = max(last_end, lifetime["ended"])
                desktop_processes.register(phase, token, result)
                process_ids.add(result["pid"])
                return result["build"] == build
            if result["build"] != build:
                return False
            identity = phase, token
            if result["pid"] in process_ids:
                return bool(token and owned_sessions.get(result["pid"]) == identity)
            process_ids.add(result["pid"])
            if token:
                owned_sessions[result["pid"]] = identity
            return True

        def VerifyCase(case_index, sample, entry):
            if partial_desktop_cases:
                sample = ResolveDesktopSample(sample)
                entry.update(path=sample["path"], source_sha256=sample["sha256"])
            payload = sample["load"]()
            if hashlib.sha256(payload).hexdigest() != sample["sha256"]:
                raise ValueError("native batch source differs from its decoded input pin")
            case_measure = case_measures(case_index) if case_measures else measure
            configuration = sample.get("configuration")
            if partial_desktop_cases:
                entry["requested_configuration"] = configuration
            offline = getattr(case_measure, "offline_comparison", None) if case_measures and sample.get("neutral_path") is None else None
            if sample.get("neutral_path") is not None:
                encoded = ReadBytes(sample["neutral_path"], 64 * 1024 * 1024)
                if hashlib.sha256(encoded).hexdigest() != sample["neutral_sha256"]:
                    raise ValueError("published reader artifact changed before its native comparison")
                document = CadDocument.from_json(encoded.decode("utf-8"))
                document.assert_valid()
                if document.source.sha256 != sample["sha256"]:
                    raise ValueError("published reader document does not bind the pinned native source")
                entry["neutral_sha256"] = sample["neutral_sha256"]
            elif offline is None:
                document = Decode(payload, configuration, "read_original")
                entry["neutral_sha256"] = hashlib.sha256(document.to_json(indent=None).encode()).hexdigest()
            with closing(case_measure(application, availability, payload, suffix, "candidate", sample.get("configuration"))) as measurement:
                work, result = next(measurement)
                entry["measurement"] = Persist(f"case-{case_index}-measurement", result)
                if partial_desktop_cases and not register(result, digest=sample["sha256"], configuration=sample.get("configuration")):
                    raise ValueError("native case did not use a fresh process and the same application build")
                if not CheckMeasurement(result) or (partial_desktop_cases and not DesktopLoadClean(result)):
                    entry["reason"] = result.get("error", "native load or rebuild measurement failed")
                    return
                if not partial_desktop_cases and not register(result):
                    raise ValueError("native case did not use a fresh process and the same application build")

                if offline is None:
                    checks = CompareDocument(document, result["rebuilt"], application)
                else:
                    entry["neutral_sha256"], checks = offline(payload, result, sample.get("configuration"))
                entry["checks"] = Persist(f"case-{case_index}-checks", checks)
                verdicts = [{"field": item["field"], "status": item["status"]} for item in checks]
                if partial_desktop_cases:
                    entry["original_assessment"] = AssessChecks(verdicts)
                entry["edits"] = []
                for edit_index, edit in enumerate(result["edits"]):
                    saved = work / edit["saved"]
                    if saved.parent != work or saved.name != edit["saved"]:
                        raise ValueError("edited output escapes its private verification directory")
                    edited = ReadBytes(saved)
                    if offline is None and not partial_desktop_cases:
                        edited_document = Decode(edited, configuration, "read_edit")
                    edited_digest = hashlib.sha256(edited).hexdigest()
                    edit_entry = {"parameter": edit["parameter"], "saved_sha256": edited_digest, "status": "failed", "full_semantics_verified": False, "measurement_status": "failed"}
                    if partial_desktop_cases:
                        entry["edits"].append(edit_entry)
                    with HandleCaseRejection(entry, edit_entry, edit_index), closing(case_measure(application, availability, edited, suffix, "control", sample.get("configuration"))) as reopening:
                        _, reopened = next(reopening)
                        edit_entry["reopened"] = Persist(f"case-{case_index}-edit-{edit_index}-reopened", reopened)
                        if partial_desktop_cases and not register(reopened, reopening=True, digest=edited_digest, configuration=sample.get("configuration"), editor=result):
                            raise ValueError("saved edit did not use a fresh process and the same application build")
                        fresh = CheckMeasurement(reopened) and (partial_desktop_cases or register(reopened, reopening=True))
                        if partial_desktop_cases:
                            fresh = fresh and DesktopLoadClean(reopened)
                        if partial_desktop_cases and not fresh:
                            edit_entry["reason"] = reopened.get("error", "fresh native load or rebuild measurement failed")
                        if not partial_desktop_cases:
                            entry["edits"].append(edit_entry)

                        checks = []
                        if fresh:
                            if offline is None:
                                if partial_desktop_cases:
                                    edited_document = Decode(edited, configuration, "read_edit")
                                checks = CompareDocument(edited_document, reopened["rebuilt"], application)
                            else:
                                _, checks = offline(edited, reopened, sample.get("configuration"))
                    if "rejection" in edit_entry:
                        continue
                    restored = SameValues(edit["restored"], result["rebuilt"])
                    changed = not SameValues(edit["measured"]["bodies"], result["rebuilt"]["bodies"])
                    measured = bool(fresh and restored and changed and SameValues(edit["measured"], reopened.get("rebuilt")))
                    assessment = AssessChecks(checks)
                    checks_reference = Persist(f"case-{case_index}-edit-{edit_index}-checks", checks)
                    verdicts.extend({"field": item["field"], "status": item["status"]} for item in checks)
                    edit_entry.update(checks=checks_reference, restored=restored, geometry_changed=changed, status=assessment["status"], full_semantics_verified=assessment["full_semantics_verified"], measurement_status="passed" if measured else "failed")
                measured = bool(entry["edits"]) and all(item["measurement_status"] == "passed" for item in entry["edits"])
                entry["measurement_status"] = "passed" if measured else "failed"
                entry.update(AssessChecks(verdicts))
                gaps = entry.pop("semantic_gaps")
                entry["semantic_gap_count"] = len(gaps)
                entry["semantic_gaps"] = Persist(f"case-{case_index}-gaps", gaps)
                if not measured:
                    entry.update(status="failed", full_semantics_verified=False)
                    if partial_desktop_cases and "reason" not in entry:
                        entry["reason"] = "one or more saved edits did not pass independent native measurement"

        for case_index, sample in enumerate(samples):
            source_sha256 = sample.get("sha256") if partial_desktop_cases else sample["sha256"]
            entry = {"source_sha256": source_sha256, "path": sample["path"], "status": "failed", "measurement_status": "failed", "full_semantics_verified": False}
            report["cases"].append(entry)
            with HandleCaseRejection(entry):
                VerifyCase(case_index, sample, entry)
            if partial_desktop_cases and DesktopRetryCandidate(entry):
                retry_candidate_indexes.add(case_index)
            if partial_desktop_cases or "semantic_gaps" in entry:
                detail = Persist(f"case-{case_index}-detail", entry)
                report["cases"][-1] = {key: entry[key] for key in ("path", "source_sha256", "neutral_sha256", "status", "measurement_status", "full_semantics_verified", "semantic_gap_count", "semantic_gaps", "reason", "rejection_stage") if key in entry}
                report["cases"][-1]["evidence"] = detail
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, StopIteration, subprocess.SubprocessError) as error:
        report["error"] = f"{type(error).__name__}: {error}"[:2048]
    finally:
        try:
            after = MeasureClosingControl() if closing_measurement is None else closing_measurement.result()
            if overlap_closing_control:
                report["closing_control_overlapped"] = closing_measurement is not None
            report["controls"]["after"] = Persist("control-after", after)
            healthy = before_healthy and HealthyControl(after) and (partial_desktop_cases or after["pid"] not in process_ids) and after["build"] == build
            if partial_desktop_cases:
                after_life = DesktopIdentity(after, control_digest, None, ("measure",))
                healthy = bool(
                    healthy and DesktopLoadClean(after) and after["nonce"] not in desktop_processes.by_nonce
                    and after_life["started"] >= last_end
                    and SameValues(before["rebuilt"], after["rebuilt"])
                )
                if healthy:
                    desktop_processes.register("control", "after", after)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, StopIteration, subprocess.SubprocessError) as error:
            healthy = False
            after_evidence = report["controls"].get("after", {}) if partial_desktop_cases else {}
            report["controls"]["after"] = {**after_evidence, "status": "failed", "error": str(error)[:2048]}
        finally:
            if closing_executor is not None:
                closing_executor.shutdown(wait=True)
        try:
            current = {str(path): FileHash(path) for base in (root / "src", root / "re/automation/NativeAcceptance") for path in base.rglob("*.py")}
            stable = sources == current and (not partial_desktop_cases or Revision(root) == revision)
        except (OSError, ValueError, subprocess.SubprocessError):
            stable = False
        measured = not report.get("error") and report["cases"] and all(item["measurement_status"] == "passed" for item in report["cases"])
        invalid_batch = not healthy or not stable or (partial_desktop_cases and "error" in report)
        if not invalid_batch:
            for case_index in retry_candidate_indexes:
                report["cases"][case_index]["retry_candidate"] = True
        report["measurement_status"] = "invalid_batch" if invalid_batch else "passed" if measured else "failed"
        report["semantic_gaps"] = [{"case_index": index, "count": sample["semantic_gap_count"], "evidence": sample["semantic_gaps"]} for index, sample in enumerate(report["cases"]) if sample.get("semantic_gap_count")]
        complete = bool(measured and all(item["full_semantics_verified"] for item in report["cases"]))
        report["full_semantics_verified"] = bool(complete and healthy and stable)
        report["live_batch_verified"] = report["full_semantics_verified"]
        report["status"] = report["measurement_status"] if report["measurement_status"] != "passed" else "passed" if complete else "failed" if any(item["status"] == "failed" for item in report["cases"]) else "unverified"
        if report["status"] != "passed":
            report["action"] = "Inspect failed checks and semantic_gaps in this report; incomplete or differing observations do not verify decoding"
        report["controls_healthy"] = healthy
        report["sources_unchanged"] = stable
        WriteJson(output, report)
    return report

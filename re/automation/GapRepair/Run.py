import difflib
import json
import os
import re
import subprocess
from pathlib import Path
from time import monotonic
from time import sleep
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock

from CatalogueReplay import json_bytes, pinned_file, sha256
from CodecPatch import git
from CodecPromotion.Candidate import propose, replacements
from CodecPromotion.Contract import relative
from CodexAdvice.AdviceOptions import AdviceOptions
from CodexAdvice.ProviderEnv import provider_env
from GapRepair.Groups import collect, public_finding
from GapRepair.Offline import verify_group
from GapRepair.FailureReport import publish_failures, write_evidence
from GapRepair.Routing import routes
from InferenceInputs import parse_metadata, read_file
from InferenceGrid.BuilderDevelopment.Generation.GenerationPaths import CheckComponents
from Sessions import write_private
from Supervisor import Busy, lock


def read_profile(path):
    profile = parse_metadata(read_file(path, 64 * 1024))
    return validate_profile(profile)


def validate_profile(profile):
    if set(profile) - {"share_failure_evidence"} != {"image", "modules", "guidance", "max_calls"}:
        raise ValueError("repair profile requires image, modules, guidance and max_calls")
    if type(profile.get("share_failure_evidence", False)) is not bool:
        raise ValueError("share_failure_evidence must be a boolean")
    if not isinstance(profile["image"], str) or not re.fullmatch(r"(?:auto|sha256:[0-9a-f]{64})", profile["image"]):
        raise ValueError("use auto or a pinned local qualification image ID")
    modules = profile["modules"]
    if (not isinstance(modules, list) or not 1 <= len(modules) <= 12 or
            not all(isinstance(module, str) for module in modules) or len(set(modules)) != len(modules)):
        raise ValueError("specify one to twelve distinct repair modules")
    for path in modules:
        if not relative(path).startswith("src/convert/adapters/solidworks/") or not path.endswith(".py"):
            raise ValueError("repair modules must be tracked SOLIDWORKS adapter sources")
    if not isinstance(profile["guidance"], str) or not 1 <= len(profile["guidance"]) <= 3200:
        raise ValueError("supply bounded approved format guidance")
    if type(profile["max_calls"]) is not int or not 1 <= profile["max_calls"] <= 100:
        raise ValueError("max_calls must be between 1 and 100")
    return profile


def approved_sources(root, base, profile):
    originals = {}
    for module in profile["modules"]:
        blob = f"{base}:{module}"
        if int(git(root, "cat-file", "-s", blob, stdout=subprocess.PIPE).stdout) > 128 * 1024:
            raise ValueError("codec module exceeds 128 KiB")
        data = git(root, "cat-file", "blob", blob, stdout=subprocess.PIPE).stdout
        if len(data) > 128 * 1024:
            raise ValueError("codec module exceeds 128 KiB")
        originals[module] = data.decode("utf-8")
    if sum(len(source.encode()) for source in originals.values()) > 240 * 1024:
        raise ValueError("approved source context exceeds 240 KiB")
    return originals


def candidate(originals, finding, profile, folder, model, effort):
    options = AdviceOptions("codex", "login", model, 1)
    answer = propose(finding, profile["guidance"], originals, environment=provider_env(options),
                     model=model, effort=effort, dispatch_receipt=folder / "ProviderDispatch.json")
    if answer == originals:
        return {"status": "needs_evidence"}
    sources = replacements(answer, originals)
    patch = "".join(line for path, source in sources.items() for line in difflib.unified_diff(
        originals[path].splitlines(keepends=True), source.splitlines(keepends=True),
        fromfile="a/" + path, tofile="b/" + path))
    with (folder / "Candidate.patch").open("xb") as output:
        output.write(patch.encode())
    return {"status": "candidate", "sources": sources}


def process(root, catalogue, report_hash, profile, directory, base, stop, *, store=None, guard=None):
    validate_profile(profile)
    directory = CheckComponents(directory)
    directory.mkdir(mode=0o700, exist_ok=True)
    ownership = directory / "ScopeOwners"
    ownership.mkdir(mode=0o700, exist_ok=True)
    owner_key = sha256(json_bytes([base, {key: value for key, value in profile.items() if key != "max_calls"}, report_hash]))
    descriptor = lock(CheckComponents(ownership / (owner_key + ".lock")))
    try:
        if guard is not None:
            guard()
        return run_locked(root, catalogue, report_hash, profile, directory, base, stop,
                          catalogue.parent / "Store" if store is None else store)
    finally:
        os.close(descriptor)


def reserve_profile(directory, scope, request, value, maximum, stop):
    while True:
        try:
            descriptor = lock(directory / "Repair.lock")
            break
        except Busy:
            if stop():
                raise InterruptedError("repair paused before cumulative reservation")
            sleep(0.25)
    try:
        if stop():
            raise InterruptedError("repair paused before cumulative reservation")
        calls = sum(1 for _ in scope.rglob("Request.json"))
        if request.exists():
            raise ValueError("provider reservation already exists")
        if calls >= maximum:
            return None
        write_private(request, value)
        return calls + 1
    finally:
        os.close(descriptor)


def qualification_image(root, base, setting, scope):
    from GapRepair.Provision import provision, ProvisionError
    if setting == "auto":
        try:
            return provision(root, base, scope / "Runtime.json"), None
        except ProvisionError as error:
            return None, {"status": error.status, "message": str(error)}
    try:
        image = subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", setting], text=True, timeout=30
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None, {"status": "offline_runtime_unavailable", "message": "the pinned Docker image is unavailable"}
    if image != setting:
        return None, {"status": "image_mismatch", "message": "the inspected image differs from the profile"}
    return image, None


def run_locked(root, catalogue, report_hash, profile, directory, base, stop, store):
    report = parse_metadata(pinned_file(catalogue, report_hash))
    if report.get("samples"):
        from CatalogueReplay import decoder_identity
        reader = sha256(json_bytes(decoder_identity()))
    else:
        reader = sha256(json_bytes({"revision": base}))
    cache = directory / "Baseline" / reader
    groups, cases = collect(report, store, directory / "Grouping" / reader, baseline_cache=cache, decoder=reader)
    scope = CheckComponents(directory / sha256(json_bytes([base, {k: v for k, v in profile.items() if k != "max_calls"}])))
    scope.mkdir(mode=0o700, exist_ok=True)
    counts = {}
    originals = approved_sources(root, base, profile) if groups else {}
    runtime = None
    runtime_error = None
    provider_failed = False
    calls = sum(1 for _ in scope.rglob("Request.json"))
    priority = {"native_source_comparison_mismatch": 0, "uninterpreted_native_code": 1,
                "missing_feature_definition": 2, "reader_refusal": 2,
                "native_only_record": 4, "retained_bytes_are_not_portable_semantics": 5}
    ordered = sorted(groups.items(), key=lambda item: (
        priority.get(item[1]["rule"]["reason"], 3), -len(item[1]["cases"]), item[0]))
    failures = publish_failures(scope / ("Failures-" + report_hash + ".jsonl"), ordered)
    discovery = {}
    if groups:
        from GapRepair.CatalogueBinding import bind_catalogue, validate_catalogue
        from Investigator.HostHoldouts import HostHoldouts

        try:
            binding = bind_catalogue(catalogue, store)
            if binding["sha256"] != report_hash:
                raise ValueError("catalogue changed before holdout admission")
            _, plan = validate_catalogue(binding)
            holdouts = HostHoldouts(directory)
            holdouts.recover_history([(report_hash, report)])
            holdouts.admit(plan, report_hash)
            excluded = holdouts.excluded()
            discovery = {key: {**group, "cases": {
                identity: rows for identity, rows in group["cases"].items()
                if identity in holdouts.cases and identity not in excluded
            }} for key, group in groups.items()}
        except (OSError, ValueError, TypeError, KeyError):
            pass
    routing = routes(discovery)
    guard = Lock()
    cancelled = Event()

    def repair_group(item):
        try:
            key, group = item
            while True:
                try:
                    descriptor = lock(scope / (key + ".lock"))
                    break
                except Busy:
                    if stop():
                        raise InterruptedError("repair paused while waiting for its rule owner")
                    sleep(0.25)
            try:
                return evaluate_group(key, group)
            finally:
                os.close(descriptor)
        except BaseException:
            cancelled.set()
            raise

    def evaluate_group(key, group):
        nonlocal calls, runtime, runtime_error, provider_failed
        if cancelled.is_set() or stop():
            raise InterruptedError("repair paused before the next rule")
        folder = CheckComponents(scope / key)
        folder.mkdir(mode=0o700, exist_ok=True)
        if (folder / "Request.json").exists() and parse_metadata(read_file(folder / "Request.json", 65536))["catalogue_sha256"] != report_hash:
            supplemental_group = scope / "Supplemental" / report_hash / key / "Group.json"
            supplemental_group.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            write_evidence(supplemental_group, group)
            return "evidence_context_required"
        # Whole-document acceptance gates have no decoder field to repair.
        write_evidence(folder / "Group.json", group)
        if not group["rule"]["field"] and group["rule"]["reason"] != "reader_refusal":
            return "requires_independent_evidence"
        retries = sorted(folder.glob("Retry-*/Request.json"))
        attempt = CheckComponents(retries[-1].parent if retries else folder)
        response = CheckComponents(attempt / "Proposal.json")
        if response.exists() and parse_metadata(read_file(response, 2 * 1024 * 1024)).get("status") == "provider_failed":
            reserved = parse_metadata(read_file(attempt / "Request.json", 65536))
            if profile["max_calls"] > reserved.get("max_calls", profile["max_calls"]) and calls < profile["max_calls"]:
                attempt = CheckComponents(folder / f"Retry-{calls + 1:03}")
                attempt.mkdir(mode=0o700, exist_ok=True)
                response = attempt / "Proposal.json"
        if not response.exists():
            with guard:
                if cancelled.is_set() or stop():
                    raise InterruptedError("repair paused before reserving a request")
                request = CheckComponents(attempt / "Request.json")
                if request.exists():
                    return "interrupted_provider_request"
                if provider_failed:
                    return "provider_unavailable"
                if calls >= profile["max_calls"]:
                    return "call_budget_exhausted"
                if key not in discovery:
                    return "host_holdout_plan_required"
                public_cases = discovery[key]["cases"]
                if not public_cases:
                    return "discovery_evidence_required"
                if runtime is None and runtime_error is None:
                    runtime, runtime_error = qualification_image(root, base, profile["image"], scope)
                if runtime_error:
                    return runtime_error["status"]
                disclosed = holdouts.mark_disclosed(public_cases)
                public_cases = {identity: rows for identity, rows in public_cases.items() if identity in disclosed}
                if not public_cases:
                    return "discovery_evidence_required"
                model, effort = routing[key]
                basis = ("reader_refusal" if group["rule"]["reason"] == "reader_refusal" else
                         "multiple_measured_fields_in_one_file" if model == "gpt-6.2-sol" else "routine_rule")
                finding = public_finding(group["rule"], public_cases)
                if not profile.get("share_failure_evidence"):
                    finding.pop("failures", None)
                reserved = reserve_profile(directory, scope, request,
                    {"base": base, "rule": key, "catalogue_sha256": report_hash,
                     "max_calls": profile["max_calls"], "model": model, "effort": effort,
                     "routing_reason": basis, "finding": finding, "host_disclosure_schema": 1}, profile["max_calls"], stop)
                if reserved is None:
                    return "call_budget_exhausted"
                calls = reserved
            started = monotonic()
            try:
                proposal = candidate(originals, finding, profile, attempt, model, effort)
            except (OSError, ValueError, SyntaxError, subprocess.SubprocessError) as error:
                proposal = {"status": "provider_failed", "error": str(error)[:2048]}
            proposal["elapsed_seconds"] = round(monotonic() - started, 3)
            write_private(response, proposal)
        proposal = parse_metadata(read_file(response, 2 * 1024 * 1024))
        status = proposal["status"]
        if status not in {"candidate", "needs_evidence", "provider_failed"}:
            raise ValueError("unrecognized saved proposal state")
        if status == "provider_failed":
            with guard:
                provider_failed = True
        if status == "candidate":
            sources = replacements(proposal["sources"], originals)
            with guard:
                if runtime is None and runtime_error is None:
                    runtime, runtime_error = qualification_image(root, base, profile["image"], scope)
            if runtime_error:
                return runtime_error["status"]
            seal = sha256(json_bytes([reader, group, proposal, report_hash, runtime]))
            receipt = CheckComponents(folder / ("Offline-" + seal + ".json"))
            if not receipt.exists():
                result = verify_group(key, group, cases, store, sources, runtime, base,
                                      lambda: cancelled.is_set() or stop(), cache=cache, identity=reader)
                result["image"] = runtime
                write_evidence(receipt, result)
            status = json.loads(receipt.read_bytes())["status"]
            if status not in {"offline_candidate", "needs_evidence", "refuted"}:
                raise ValueError("unrecognized saved offline replay status")
            write_evidence(folder / "Outcome.json", {"status": status,
                "proposal_sha256": sha256(response.read_bytes()), "offline": str(receipt),
                "offline_sha256": sha256(receipt.read_bytes())})
        return status

    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="saved-repair") as workers:
        counts = dict(zip((key for key, _ in ordered), workers.map(repair_group, ordered)))
    result = {**failures, "catalogue_sha256": report_hash, "groups": counts, "reserved_calls": calls,
              "qualification_image": runtime, "runtime_error": runtime_error, "repair_workers": 2,
              "native_acceptance": "not_established",
              "offline_finished": not any(status in {"provider_failed", "provider_unavailable", "offline_runtime_unavailable",
                  "offline_runtime_provision_failed", "image_mismatch", "call_budget_exhausted",
                  "interrupted_provider_request", "host_holdout_plan_required"} for status in counts.values())}
    pinned_file(catalogue, report_hash)
    prior_intake = scope / "EvidenceRequests.json"
    if prior_intake.is_file():
        from GapRepair.EvidenceRequests import read as read_intake, digest as intake_digest, record as record_intake
        previous_intake = read_intake(prior_intake)
        record_intake(scope / "Intakes" / intake_digest(previous_intake) / "EvidenceRequests.json", previous_intake)
    if any(status == "needs_evidence" for status in counts.values()):
        from GapRepair.EvidenceRequests import export_requests
        profile_path = scope / "EvidenceProfile.json"
        write_private(profile_path, profile)
        result["evidence_requests"] = export_requests(scope, profile_path, catalogue, store,
                                                      scope / "EvidenceRequests.json")
    if any(status == "evidence_context_required" for status in counts.values()):
        from GapRepair.EvidenceRequests import export_supplement
        profile_path = scope / "EvidenceProfile.json"
        write_private(profile_path, profile)
        supplements = []
        for previous in sorted((scope / "Intakes").glob("*/EvidenceRequests.json")):
            supplement = export_supplement(scope, profile_path, catalogue, store,
                scope / "Supplemental" / report_hash / (previous.parent.name + ".Intake.json"), previous)
            if supplement:
                supplements.append(supplement)
        result["supplemental_evidence_requests"] = supplements
        requested = {key for key, status in counts.items() if status == "evidence_context_required"}
        covered = set()
        for supplement in supplements:
            manifest = parse_metadata(read_file(Path(supplement["manifest"]), 16 * 1024 * 1024))
            covered.update(parse_metadata(read_file(Path(entry["request"]), 65536))["rule"] for entry in manifest["pending"])
        missing = sorted(requested - covered)
        result["missing_supplemental_rules"] = missing
        if missing:
            result["offline_finished"] = False
            result["supplemental_blocker"] = "original pinned evidence handoff unavailable for some rules; preserve requests and await their original catalogue bindings"
    write_private(directory / "Result.json", result)
    return result
